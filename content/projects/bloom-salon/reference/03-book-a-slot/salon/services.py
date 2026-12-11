"""
The salon's business rules. Views call these functions; these functions never
look at a request or build a Response. That keeps every rule in one place, easy
to test without HTTP.
"""
from datetime import date, datetime, time, timedelta

from django.db import IntegrityError, transaction
from django.db.models import QuerySet
from django.utils import timezone

from salon.models import Booking, Service, Slot, Stylist

ACTIVE_STATUSES = [Booking.Status.HELD, Booking.Status.CONFIRMED]


class SlotUnavailable(Exception):
    """Someone else already holds or booked this slot."""


def day_bounds(day: date) -> tuple[datetime, datetime]:
    """The first moment of a salon-time day and the first moment of the next one."""
    start = datetime.combine(day, time.min, tzinfo=timezone.get_current_timezone())
    return start, start + timedelta(days=1)


def available_slots(stylist: Stylist, day: date) -> QuerySet[Slot]:
    """A stylist's free slots on one salon-time day, earliest first. One query."""
    start, end = day_bounds(day)
    return (
        Slot.objects.filter(stylist=stylist, starts_at__gte=start, starts_at__lt=end)
        .exclude(bookings__status__in=ACTIVE_STATUSES)
        .order_by("starts_at")
    )


def book_slot(*, slot: Slot, service: Service, customer_name: str, customer_email: str) -> Booking:
    """
    Book one slot, or raise SlotUnavailable.

    The exists() check gives a friendly answer in the common case. The partial
    UniqueConstraint is the real guard: if another request slips in between our
    check and our insert, the database raises IntegrityError and we say "taken".
    """
    try:
        with transaction.atomic():
            if slot.bookings.filter(status__in=ACTIVE_STATUSES).exists():
                raise SlotUnavailable
            return Booking.objects.create(
                slot=slot,
                service=service,
                customer_name=customer_name,
                customer_email=customer_email,
            )
    except IntegrityError as exc:
        raise SlotUnavailable from exc
