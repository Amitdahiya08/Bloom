"""Stage 6: Payments as a state machine, behind a gateway interface."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.core.cache import cache

from bloom_test import BloomTestCase

IST = ZoneInfo("Asia/Kolkata")


class TestClock:
    def __init__(self, at: datetime):
        self.at = at

    def now(self) -> datetime:
        return self.at


class RecordingGateway:
    """A gateway written by the test. If your code depends on the interface, it works with this too."""

    def __init__(self):
        self.charges = []

    def charge(self, *, amount, token, reference):
        self.charges.append(amount)
        return "ch_from_the_test"

    def refund(self, *, charge_id, amount):
        return None


class PaymentTests(BloomTestCase):
    def setUp(self):
        cache.clear()
        Service, Stylist, Slot = (self.model("salon", n) for n in ("Service", "Stylist", "Slot"))
        self.Booking, self.Payment = self.model("salon", "Booking"), self.model("salon", "Payment")
        self.haircut = Service.objects.create(name="Haircut", duration_minutes=45, price=600)
        self.asha = Stylist.objects.create(name="Asha")
        self.asha.services.add(self.haircut)
        start = datetime(2031, 3, 14, 10, 0, tzinfo=IST)
        self.slot = Slot.objects.create(stylist=self.asha, starts_at=start, ends_at=start + timedelta(hours=1))

    def book(self):
        response = self.client.post(
            self.url("salon:booking-list"),
            {"slot": self.slot.id, "service": self.haircut.id, "customer_name": "Mina", "customer_email": "mina@example.com"},
            content_type="application/json",
        )
        self.assert_status(response, 201, "POST /api/salon/bookings/")
        return self.json_body(response)["id"]

    def pay(self, booking_id, token):
        url = self.url("salon:booking-pay", booking_id)
        return self.client.post(url, {"token": token}, content_type="application/json")

    def booking_status(self, booking_id):
        return self.Booking.objects.get(pk=booking_id).status

    def test_01_payment_model(self):
        """A Payment has booking, amount, status and charge_id, and starts as pending"""
        self.require_fields(self.Payment, "booking", "amount", "status", "charge_id")
        field = self.Payment._meta.get_field("status")
        values = {str(v) for v, _ in (field.choices or [])}
        expected = {"pending", "paid", "failed", "refunded"}
        self.assertEqual(values, expected, f"Payment.status should have the choices {sorted(expected)}, got {sorted(values)}.")
        self.assertEqual(str(field.default), "pending", f'A new payment should start as "pending", got {field.default!r}.')

    def test_02_state_machine(self):
        """move_to() allows pending to paid to refunded, and raises InvalidTransition for anything else"""
        InvalidTransition = self.attr("salon.models", "InvalidTransition")
        booking = self.Booking.objects.create(slot=self.slot, service=self.haircut, customer_name="M",
                                              customer_email="m@example.com", status="held")
        payment = self.Payment.objects.create(booking=booking, amount=600)
        payment.move_to("paid")
        payment.move_to("refunded")
        payment.refresh_from_db()
        self.assertEqual(payment.status, "refunded", "move_to() should save the new status to the database.")
        for start, target in (("refunded", "paid"), ("failed", "paid"), ("paid", "pending"), ("pending", "refunded")):
            payment.status = start
            with self.assertRaises(InvalidTransition, msg=f"Moving a payment from {start} to {target} should raise InvalidTransition."):
                payment.move_to(target)

    def test_03_pay(self):
        """POST /api/salon/bookings/<id>/pay/ with token tok_ok answers 200, the payment is paid and the booking confirmed"""
        booking_id = self.book()
        response = self.pay(booking_id, "tok_ok")
        self.assert_status(response, 200, "paying with tok_ok")
        data = self.json_body(response)
        self.assertEqual(data.get("status"), "paid", f'Expected the payment JSON to say "status": "paid", got {data.get("status")!r}.')
        self.assertEqual(data.get("amount"), 600, f"The amount should be the service's price (600), got {data.get('amount')!r}.")
        self.assertEqual(self.booking_status(booking_id), "confirmed", "After a successful payment the booking should be confirmed.")

    def test_04_declined(self):
        """A declined card answers 402, the payment is failed, and the hold stays so she can try another card"""
        booking_id = self.book()
        response = self.pay(booking_id, "tok_declined")
        self.assert_status(response, 402, "paying with tok_declined")
        self.assertEqual(self.json_body(response).get("status"), "failed", "A declined payment should be failed.")
        self.assertEqual(self.booking_status(booking_id), "held", "After a decline the booking stays held.")
        self.assert_status(self.pay(booking_id, "tok_ok"), 200, "a second try with a good card")

    def test_05_timeout(self):
        """A gateway timeout answers 202 and leaves the payment pending, and a second payment meanwhile is 409"""
        booking_id = self.book()
        response = self.pay(booking_id, "tok_timeout")
        self.assert_status(response, 202, "paying with tok_timeout (we do not know yet, so 202 Accepted)")
        self.assertEqual(
            self.json_body(response).get("status"), "pending",
            "After a timeout the payment must stay pending: the money may or may not have moved.",
        )
        self.assertEqual(self.booking_status(booking_id), "held", "After a timeout the booking stays held.")
        self.assert_status(self.pay(booking_id, "tok_ok"), 409, "a second payment while one is still pending")

    def test_06_gateway_is_injected(self):
        """pay_for_booking(..., gateway=...) uses whatever gateway it is given"""
        pay_for_booking = self.attr("salon.services", "pay_for_booking")
        GatewayTimeout = self.attr("salon.payments", "GatewayTimeout")
        clock = TestClock(datetime(2031, 3, 10, 9, 0, tzinfo=IST))
        booking = self.Booking.objects.create(slot=self.slot, service=self.haircut, customer_name="M",
                                              customer_email="m@example.com", status="held",
                                              expires_at=clock.now() + timedelta(minutes=10))
        gateway = RecordingGateway()
        payment = pay_for_booking(booking=booking, token="anything", gateway=gateway, clock=clock)
        self.assertEqual(gateway.charges, [600], f"The test's gateway should be charged 600 once, it saw {gateway.charges}.")
        self.assertEqual((payment.status, payment.charge_id), ("paid", "ch_from_the_test"),
                         "The payment should be paid, with the charge id the gateway returned.")

        class SilentGateway(RecordingGateway):
            def charge(self, *, amount, token, reference):
                raise GatewayTimeout("no answer")

        other = self.Booking.objects.create(slot=self.model("salon", "Slot").objects.create(
            stylist=self.asha, starts_at=self.slot.ends_at, ends_at=self.slot.ends_at + timedelta(hours=1)),
            service=self.haircut, customer_name="T", customer_email="t@example.com", status="held",
            expires_at=clock.now() + timedelta(minutes=10))
        payment = pay_for_booking(booking=other, token="anything", gateway=SilentGateway(), clock=clock)
        self.assertEqual(payment.status, "pending", "When the gateway raises GatewayTimeout the payment stays pending.")

    def test_07_only_live_holds_can_be_paid(self):
        """Paying for an expired hold raises BookingNotPayable, and the API answers 409"""
        pay_for_booking = self.attr("salon.services", "pay_for_booking")
        BookingNotPayable = self.attr("salon.services", "BookingNotPayable")
        clock = TestClock(datetime(2031, 3, 10, 9, 0, tzinfo=IST))
        booking = self.Booking.objects.create(slot=self.slot, service=self.haircut, customer_name="M",
                                              customer_email="m@example.com", status="held",
                                              expires_at=clock.now() - timedelta(minutes=1))
        with self.assertRaises(BookingNotPayable, msg="A hold whose expires_at has passed must not be paid for."):
            pay_for_booking(booking=booking, token="tok_ok", gateway=RecordingGateway(), clock=clock)
        booking.status = "cancelled"
        booking.save()
        self.assert_status(self.pay(booking.id, "tok_ok"), 409, "paying for a cancelled booking")
