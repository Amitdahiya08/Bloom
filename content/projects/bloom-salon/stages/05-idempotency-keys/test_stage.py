"""Stage 5: Safe retries with idempotency keys."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.core.cache import cache
from django.db import IntegrityError, transaction

from bloom_test import BloomTestCase

IST = ZoneInfo("Asia/Kolkata")
KEY = "3f1c9a52-7d4e-4b8a-9c11-salon-test-key"


class IdempotencyTests(BloomTestCase):
    def setUp(self):
        cache.clear()
        Service, Stylist, Slot = (self.model("salon", n) for n in ("Service", "Stylist", "Slot"))
        self.Booking = self.model("salon", "Booking")
        self.require_fields(self.Booking, "idempotency_key")
        self.haircut = Service.objects.create(name="Haircut", duration_minutes=45, price=600)
        self.asha = Stylist.objects.create(name="Asha")
        self.asha.services.add(self.haircut)
        start = datetime(2031, 3, 14, 10, 0, tzinfo=IST)
        self.ten = Slot.objects.create(stylist=self.asha, starts_at=start, ends_at=start + timedelta(hours=1))
        self.eleven = Slot.objects.create(stylist=self.asha, starts_at=start + timedelta(hours=1), ends_at=start + timedelta(hours=2))

    def post(self, slot, key=None, email="mina@example.com"):
        body = {"slot": slot.id, "service": self.haircut.id, "customer_name": "Mina", "customer_email": email}
        headers = {"Idempotency-Key": key} if key else {}
        return self.client.post(self.url("salon:booking-list"), body, content_type="application/json", headers=headers)

    def test_01_key_is_unique(self):
        """The database refuses two bookings with the same idempotency_key"""
        self.Booking.objects.create(slot=self.ten, service=self.haircut, customer_name="A", customer_email="a@example.com",
                                    status="cancelled", idempotency_key="same")
        try:
            with transaction.atomic():
                self.Booking.objects.create(slot=self.eleven, service=self.haircut, customer_name="B",
                                            customer_email="b@example.com", status="cancelled", idempotency_key="same")
        except IntegrityError:
            return
        self.fail("Two bookings were saved with the same idempotency_key. Add unique=True to the field, then makemigrations and migrate.")

    def test_02_retry_returns_the_same_booking(self):
        """Sending the same request twice with the same Idempotency-Key returns the same booking, not a 409"""
        first = self.post(self.ten, KEY)
        self.assert_status(first, 201, "the first POST with an Idempotency-Key")
        again = self.post(self.ten, KEY)
        self.assert_status(again, 201, "the retry with the same Idempotency-Key (it should replay the first answer)")
        self.assertEqual(
            self.json_body(again).get("id"), self.json_body(first).get("id"),
            "The retry should return the booking made the first time (same id).",
        )
        self.assertEqual(self.Booking.objects.count(), 1, "A retry must never create a second booking.")

    def test_03_new_key_is_a_new_booking(self):
        """A different key means a new booking attempt, so a taken slot still answers 409"""
        self.assert_status(self.post(self.ten, "key-one"), 201, "the first booking")
        self.assert_status(self.post(self.ten, "key-two", email="tara@example.com"), 409, "a new key for the same, now taken, slot")

    def test_04_key_reused_for_something_else(self):
        """Reusing a key for a different request answers 422 and books nothing new"""
        self.assert_status(self.post(self.ten, KEY), 201, "the first booking")
        response = self.post(self.eleven, KEY)
        self.assert_status(response, 422, "the same Idempotency-Key with a different slot")
        self.assertIn("error", self.json_body(response), 'A 422 needs a JSON body like {"error": "..."}.')
        self.assertEqual(self.Booking.objects.count(), 1, "A reused key must not create a second booking.")

    def test_05_no_key_no_clash(self):
        """Bookings made without a key do not clash with each other"""
        self.assert_status(self.post(self.ten), 201, "a booking without a key")
        self.assert_status(
            self.post(self.eleven, email="tara@example.com"), 201,
            "a second booking without a key (store NULL, not an empty string, when there is no key: unique "
            "allows many NULLs but only one \"\")",
        )

    def test_06_service_function(self):
        """book_slot(..., idempotency_key=...) called twice returns the same booking"""
        book_slot = self.attr("salon.services", "book_slot")
        args = dict(slot=self.ten, service=self.haircut, customer_name="Mina", customer_email="mina@example.com")
        first = book_slot(**args, idempotency_key=KEY)
        second = book_slot(**args, idempotency_key=KEY)
        self.assertEqual(second.pk, first.pk, "book_slot with the same key should return the same booking both times.")
