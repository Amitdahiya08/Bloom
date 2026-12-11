"""Stage 7: Cancel, refund and notify (after commit)."""
from datetime import timedelta

from django.core import mail
from django.core.cache import cache
from django.utils import timezone

from bloom_test import BloomTestCase


class TestClock:
    def __init__(self, at):
        self.at = at

    def now(self):
        return self.at


class RecordingGateway:
    def __init__(self):
        self.refunds = []

    def charge(self, *, amount, token, reference):
        return "ch_test"

    def refund(self, *, charge_id, amount):
        self.refunds.append((charge_id, amount))


class CancelTests(BloomTestCase):
    def setUp(self):
        cache.clear()
        Service, Stylist, Slot = (self.model("salon", n) for n in ("Service", "Stylist", "Slot"))
        self.Booking, self.Payment = self.model("salon", "Booking"), self.model("salon", "Payment")
        self.haircut = Service.objects.create(name="Haircut", duration_minutes=45, price=600)
        self.asha = Stylist.objects.create(name="Asha")
        self.asha.services.add(self.haircut)
        # A month from now, so "more than 24 hours before" always holds in the HTTP tests.
        start = (timezone.now() + timedelta(days=30)).replace(minute=0, second=0, microsecond=0)
        self.slot = Slot.objects.create(stylist=self.asha, starts_at=start, ends_at=start + timedelta(hours=1))

    def book(self, email="mina@example.com"):
        response = self.client.post(
            self.url("salon:booking-list"),
            {"slot": self.slot.id, "service": self.haircut.id, "customer_name": "Mina", "customer_email": email},
            content_type="application/json",
        )
        self.assert_status(response, 201, "POST /api/salon/bookings/")
        return self.json_body(response)["id"]

    def pay(self, booking_id, token="tok_ok"):
        return self.client.post(self.url("salon:booking-pay", booking_id), {"token": token}, content_type="application/json")

    def cancel(self, booking_id):
        return self.client.post(self.url("salon:booking-cancel", booking_id), content_type="application/json")

    def confirmed_booking(self):
        booking = self.Booking.objects.create(slot=self.slot, service=self.haircut, customer_name="Mina",
                                              customer_email="mina@example.com", status="confirmed")
        payment = self.Payment.objects.create(booking=booking, amount=600, status="paid", charge_id="ch_test")
        return booking, payment

    def test_01_cancel_a_hold(self):
        """POST /api/salon/bookings/<id>/cancel/ cancels a hold (200) and the slot can be booked again"""
        booking_id = self.book()
        response = self.cancel(booking_id)
        self.assert_status(response, 200, "cancelling a held booking")
        self.assertEqual(self.json_body(response).get("status"), "cancelled", 'The answer should show "status": "cancelled".')
        self.book(email="tara@example.com")

    def test_02_cancel_paid_booking_refunds(self):
        """Cancelling a paid booking refunds the payment"""
        booking_id = self.book()
        self.assert_status(self.pay(booking_id), 200, "paying with tok_ok")
        self.assert_status(self.cancel(booking_id), 200, "cancelling a confirmed booking a month ahead")
        payment = self.Payment.objects.get(booking_id=booking_id)
        self.assertEqual(payment.status, "refunded", f'The payment should now be "refunded", got {payment.status!r}.')
        self.assertEqual(self.Booking.objects.get(pk=booking_id).status, "cancelled", "The booking should be cancelled.")

    def test_03_refund_goes_through_the_gateway(self):
        """cancel_booking(..., gateway=..., clock=...) asks the gateway for the refund"""
        cancel_booking = self.attr("salon.services", "cancel_booking")
        booking, payment = self.confirmed_booking()
        gateway = RecordingGateway()
        cancel_booking(booking=booking, gateway=gateway, clock=TestClock(self.slot.starts_at - timedelta(days=2)))
        self.assertEqual(gateway.refunds, [("ch_test", 600)],
                         f"The gateway should be asked once to refund charge ch_test for 600, it saw {gateway.refunds}.")

    def test_04_too_late_to_cancel(self):
        """A confirmed booking cannot be cancelled less than 24 hours before it starts"""
        cancel_booking = self.attr("salon.services", "cancel_booking")
        BookingNotCancellable = self.attr("salon.services", "BookingNotCancellable")
        booking, payment = self.confirmed_booking()
        gateway = RecordingGateway()
        with self.assertRaises(BookingNotCancellable, msg="23 hours before the start is too late: raise BookingNotCancellable."):
            cancel_booking(booking=booking, gateway=gateway, clock=TestClock(self.slot.starts_at - timedelta(hours=23)))
        payment.refresh_from_db()
        self.assertEqual((payment.status, gateway.refunds), ("paid", []), "A refused cancellation must not refund anything.")

    def test_05_cannot_cancel_twice(self):
        """Cancelling a booking that is already cancelled answers 409"""
        booking_id = self.book()
        self.assert_status(self.cancel(booking_id), 200, "the first cancel")
        self.assert_status(self.cancel(booking_id), 409, "cancelling the same booking again")

    def test_06_email_after_commit(self):
        """The cancellation email is sent only after the transaction commits (transaction.on_commit)"""
        booking_id = self.book()
        with self.captureOnCommitCallbacks(execute=False) as callbacks:
            self.assert_status(self.cancel(booking_id), 200, "cancelling")
        self.assertEqual(
            len(mail.outbox), 0,
            "An email went out before the transaction committed. Send it with transaction.on_commit(lambda: ...), "
            "so a rollback can never leave a customer with a false email.",
        )
        for callback in callbacks:
            callback()
        sent = [m for m in mail.outbox if "mina@example.com" in m.to]
        self.assertEqual(len(sent), 1, f"After commit, exactly one email should go to mina@example.com, got {len(sent)}.")
        self.assertIn("cancel", sent[0].subject.lower(), f'The subject should mention "cancelled", got {sent[0].subject!r}.')

    def test_07_confirmation_email(self):
        """A successful payment emails a confirmation, a declined one emails nothing"""
        booking_id = self.book()
        with self.captureOnCommitCallbacks(execute=True):
            self.assert_status(self.pay(booking_id, "tok_declined"), 402, "a declined payment")
        self.assertEqual(len(mail.outbox), 0, "A declined payment must not send an email.")
        with self.captureOnCommitCallbacks(execute=True):
            self.assert_status(self.pay(booking_id, "tok_ok"), 200, "a good payment")
        self.assertEqual(len(mail.outbox), 1, f"A successful payment should send one email, got {len(mail.outbox)}.")
        self.assertIn("confirm", mail.outbox[0].subject.lower(), f'The subject should mention "confirmed", got {mail.outbox[0].subject!r}.')
        self.assertEqual(mail.outbox[0].to, ["mina@example.com"], "The email should go to the customer's email.")
