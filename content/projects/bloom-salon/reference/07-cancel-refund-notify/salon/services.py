"""
The salon's business rules. Views call these functions; these functions never
look at a request or build a Response. That keeps every rule in one place, easy
to test without HTTP.
"""
from datetime import date, datetime, time, timedelta

from django.db import IntegrityError, transaction
from django.db.models import Q, QuerySet
from django.utils import timezone

from salon import notifications
from salon.clock import SYSTEM_CLOCK, Clock
from salon.models import Booking, Payment, Service, Slot, Stylist
from salon.payments import GatewayTimeout, PaymentDeclined, PaymentGateway

HOLD_MINUTES = 10
CANCEL_NOTICE = timedelta(hours=24)
ACTIVE_STATUSES = [Booking.Status.HELD, Booking.Status.CONFIRMED]


class SlotUnavailable(Exception):
    """Someone else already holds or booked this slot."""


class IdempotencyKeyReused(Exception):
    """The same Idempotency-Key arrived with a different request."""


class BookingNotPayable(Exception):
    """This booking cannot be paid for now (not a live hold, or a payment is in progress)."""


class BookingNotCancellable(Exception):
    """This booking cannot be cancelled (already over, or too close to its start)."""


def day_bounds(day: date) -> tuple[datetime, datetime]:
    """The first moment of a salon-time day and the first moment of the next one."""
    start = datetime.combine(day, time.min, tzinfo=timezone.get_current_timezone())
    return start, start + timedelta(days=1)


def live_bookings(now: datetime) -> QuerySet[Booking]:
    """Bookings that take their slot right now: confirmed ones, and holds not yet expired."""
    return Booking.objects.filter(
        Q(status=Booking.Status.CONFIRMED) | Q(status=Booking.Status.HELD, expires_at__gt=now)
    )


def stale_holds(now: datetime) -> QuerySet[Booking]:
    """Holds whose time is up (a hold with no expires_at never counts)."""
    return Booking.objects.filter(status=Booking.Status.HELD).exclude(expires_at__gt=now)


def available_slots(stylist: Stylist, day: date, *, clock: Clock = SYSTEM_CLOCK) -> QuerySet[Slot]:
    """A stylist's free slots on one salon-time day, earliest first. One query."""
    start, end = day_bounds(day)
    taken = live_bookings(clock.now()).values("slot_id")
    return (
        Slot.objects.filter(stylist=stylist, starts_at__gte=start, starts_at__lt=end)
        .exclude(pk__in=taken)
        .order_by("starts_at")
    )


def expire_stale_holds(*, clock: Clock = SYSTEM_CLOCK) -> int:
    """Mark every hold whose time is up as expired. Returns how many changed."""
    return stale_holds(clock.now()).update(status=Booking.Status.EXPIRED)


def book_slot(
    *,
    slot: Slot,
    service: Service,
    customer_name: str,
    customer_email: str,
    clock: Clock = SYSTEM_CLOCK,
    idempotency_key: str | None = None,
) -> Booking:
    """
    Hold one slot for HOLD_MINUTES, or raise SlotUnavailable.

    With an idempotency key, a retry of the same request returns the booking
    made the first time instead of a second one (or a 409).
    """
    request = {"slot": slot, "service": service, "customer_email": customer_email}
    if earlier := booking_for_key(idempotency_key):
        return replay(earlier, **request)
    try:
        return hold_slot(
            **request,
            customer_name=customer_name,
            idempotency_key=idempotency_key,
            now=clock.now(),
        )
    except IntegrityError as exc:
        # We lost a race: another request took the slot, or the same key, a moment ago.
        if earlier := booking_for_key(idempotency_key):
            return replay(earlier, **request)
        raise SlotUnavailable from exc


def booking_for_key(idempotency_key: str | None) -> Booking | None:
    if not idempotency_key:
        return None
    return Booking.objects.filter(idempotency_key=idempotency_key).first()


def replay(earlier: Booking, *, slot: Slot, service: Service, customer_email: str) -> Booking:
    """Return the booking made the first time, if this really is the same request."""
    same_request = (
        earlier.slot_id == slot.pk
        and earlier.service_id == service.pk
        and earlier.customer_email == customer_email
    )
    if not same_request:
        raise IdempotencyKeyReused
    return earlier


def hold_slot(
    *,
    slot: Slot,
    service: Service,
    customer_name: str,
    customer_email: str,
    idempotency_key: str | None,
    now: datetime,
) -> Booking:
    """
    The check-then-insert, inside one transaction.

    The exists() check gives a friendly answer in the common case. The partial
    UniqueConstraint is the real guard: if another request slips in between the
    check and the insert, the database raises IntegrityError.
    """
    with transaction.atomic():
        stale_holds(now).filter(slot=slot).update(status=Booking.Status.EXPIRED)
        if slot.bookings.filter(status__in=ACTIVE_STATUSES).exists():
            raise SlotUnavailable
        return Booking.objects.create(
            slot=slot,
            service=service,
            customer_name=customer_name,
            customer_email=customer_email,
            status=Booking.Status.HELD,
            expires_at=now + timedelta(minutes=HOLD_MINUTES),
            idempotency_key=idempotency_key,
        )


def pay_for_booking(
    *,
    booking: Booking,
    token: str,
    gateway: PaymentGateway,
    clock: Clock = SYSTEM_CLOCK,
) -> Payment:
    """
    Charge the customer for a held booking and return the Payment.

    paid    the booking is confirmed
    failed  the card was declined; the hold stays, so the customer may try again
    pending the provider did not answer; we do not know yet, so we change nothing
    """
    payment = start_payment(booking, now=clock.now())
    # The network call happens OUTSIDE any transaction: never hold the database
    # while waiting for someone else's server.
    try:
        charge_id = gateway.charge(amount=payment.amount, token=token, reference=f"payment-{payment.pk}")
    except PaymentDeclined:
        payment.move_to(Payment.Status.FAILED)
        return payment
    except GatewayTimeout:
        return payment
    confirm_booking(booking, payment, charge_id)
    return payment


def start_payment(booking: Booking, *, now: datetime) -> Payment:
    """Write the pending payment BEFORE calling the provider, so a crash leaves evidence."""
    hold_is_live = booking.status == Booking.Status.HELD and booking.expires_at and booking.expires_at > now
    if not hold_is_live:
        raise BookingNotPayable("Only a live hold can be paid for. Book the slot again.")
    try:
        with transaction.atomic():
            return Payment.objects.create(booking=booking, amount=booking.service.price)
    except IntegrityError as exc:
        raise BookingNotPayable("A payment for this booking is already in progress.") from exc


def confirm_booking(booking: Booking, payment: Payment, charge_id: str) -> None:
    with transaction.atomic():
        payment.charge_id = charge_id
        payment.move_to(Payment.Status.PAID)
        booking.status = Booking.Status.CONFIRMED
        booking.save(update_fields=["status"])
        transaction.on_commit(lambda: notifications.send_booking_confirmed(booking))


def cancel_booking(*, booking: Booking, gateway: PaymentGateway, clock: Clock = SYSTEM_CLOCK) -> Booking:
    """
    Cancel a booking and free its slot.

    A hold is simply let go. A confirmed booking is refunded, but only if it
    starts at least CANCEL_NOTICE from now. The email goes out after commit.
    """
    payment = payment_to_refund(booking, now=clock.now())
    if payment:
        # Outside the transaction, like the charge. If this raises, nothing changed.
        gateway.refund(charge_id=payment.charge_id, amount=payment.amount)
    with transaction.atomic():
        if payment:
            payment.move_to(Payment.Status.REFUNDED)
        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=["status"])
        refunded_amount = payment.amount if payment else None
        transaction.on_commit(
            lambda: notifications.send_booking_cancelled(booking, refunded_amount=refunded_amount)
        )
    return booking


def payment_to_refund(booking: Booking, *, now: datetime) -> Payment | None:
    """Check the cancellation rules. Return the paid payment to refund, if any."""
    if booking.status == Booking.Status.HELD:
        return None
    if booking.status != Booking.Status.CONFIRMED:
        raise BookingNotCancellable(f"This booking is already {booking.status}.")
    if booking.slot.starts_at - now < CANCEL_NOTICE:
        raise BookingNotCancellable("Bookings can be cancelled up to 24 hours before they start.")
    return booking.payments.filter(status=Payment.Status.PAID).first()
