"""Stage 3: Book a slot, never twice."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models.signals import pre_save
from django.db.transaction import TransactionManagementError

from bloom_test import BloomTestCase

IST = ZoneInfo("Asia/Kolkata")


def items(body):
    return body["results"] if isinstance(body, dict) and "results" in body else body


class BookingTests(BloomTestCase):
    def setUp(self):
        cache.clear()  # rate limits (a later stage) must not leak between tests
        Service, Stylist, Slot = (self.model("salon", n) for n in ("Service", "Stylist", "Slot"))
        self.Booking = self.model("salon", "Booking")
        self.haircut = Service.objects.create(name="Haircut", duration_minutes=45, price=600)
        self.manicure = Service.objects.create(name="Manicure", duration_minutes=45, price=500)
        self.asha = Stylist.objects.create(name="Asha")
        self.asha.services.add(self.haircut)
        start = datetime(2031, 3, 14, 10, 0, tzinfo=IST)
        self.slot = Slot.objects.create(stylist=self.asha, starts_at=start, ends_at=start + timedelta(hours=1))

    def body(self, **changes):
        data = {
            "slot": self.slot.id,
            "service": self.haircut.id,
            "customer_name": "Mina",
            "customer_email": "mina@example.com",
        }
        data.update(changes)
        return data

    def book(self, **changes):
        return self.client.post(self.url("salon:booking-list"), self.body(**changes), content_type="application/json")

    def test_01_book(self):
        """POST /api/salon/bookings/ books a slot (201) and GET /api/salon/bookings/<id>/ shows it"""
        response = self.book()
        self.assert_status(response, 201, "POST /api/salon/bookings/ with a free slot")
        data = self.json_body(response)
        missing = {"id", "slot", "service", "customer_name", "customer_email", "status"} - set(data)
        self.assertFalse(missing, f"The new booking's JSON is missing: {sorted(missing)}.")
        self.assertEqual(self.Booking.objects.count(), 1, "Expected exactly one Booking row after one POST.")
        detail = self.client.get(self.url("salon:booking-detail", data["id"]))
        self.assert_status(detail, 200, f"GET /api/salon/bookings/{data['id']}/")
        self.assertEqual(self.json_body(detail).get("id"), data["id"], "The detail page should show the same booking.")

    def test_02_booked_slot_is_not_free(self):
        """After a booking, its slot disappears from the free slots"""
        self.assert_status(self.book(), 201, "POST /api/salon/bookings/")
        response = self.client.get(self.url("salon:slot-list"), {"stylist": self.asha.id, "date": "2031-03-14"})
        free = [s.get("id") for s in items(self.json_body(response))]
        self.assertNotIn(self.slot.id, free, "The booked slot is still listed as free. Exclude slots with a held or confirmed booking.")

    def test_03_second_booking_is_409(self):
        """Booking a taken slot answers 409 Conflict with an error, and saves nothing"""
        self.assert_status(self.book(), 201, "the first booking")
        response = self.book(customer_name="Tara", customer_email="tara@example.com")
        self.assert_status(response, 409, "a second booking of the same slot")
        self.assertIn("error", self.json_body(response), 'A 409 needs a JSON body like {"error": "This slot was just taken."}.')
        self.assertEqual(self.Booking.objects.count(), 1, "The slot was taken, so no second Booking row should exist.")

    def test_04_database_guard(self):
        """The database itself refuses two active bookings for one slot, but cancelled ones do not block"""
        make = lambda status, email: self.Booking.objects.create(  # noqa: E731
            slot=self.slot, service=self.haircut, customer_name="X", customer_email=email, status=status,
        )
        make("cancelled", "a@example.com")
        make("cancelled", "b@example.com")
        make("confirmed", "c@example.com")
        try:
            with transaction.atomic():
                make("held", "d@example.com")
        except IntegrityError:
            return
        self.fail(
            "The database stored a second active booking for one slot. Add a UniqueConstraint on slot with "
            'condition=Q(status__in=["held", "confirmed"]) to Booking.Meta.constraints, then makemigrations and migrate.'
        )

    def test_05_the_race(self):
        """The race in slow motion: someone books between your check and your insert, and you answer 409, not 500"""
        Booking = self.Booking

        def sneak_in(sender, instance, **kwargs):
            # Runs just before YOUR insert, after your "is it free?" check said yes.
            if instance.pk is None and instance.customer_email != "sneaky@example.com":
                Booking.objects.bulk_create([Booking(
                    slot=instance.slot, service=instance.service, customer_name="Sneaky",
                    customer_email="sneaky@example.com", status="confirmed",
                )])

        pre_save.connect(sneak_in, sender=Booking, weak=False, dispatch_uid="bloom-sneak-in")
        try:
            response = self.book()
        except IntegrityError:
            self.fail(
                "Your code crashed with IntegrityError when another booking slipped in first. Catch IntegrityError "
                "around transaction.atomic() in book_slot, raise SlotUnavailable, and answer 409 in the view."
            )
        finally:
            pre_save.disconnect(sender=Booking, dispatch_uid="bloom-sneak-in")
        self.assert_status(response, 409, "a booking that lost the race")
        try:
            mine = Booking.objects.filter(customer_email="mina@example.com").count()
        except TransactionManagementError:
            self.fail(
                "After the IntegrityError the database transaction was left broken. Put the check and the insert "
                "inside `with transaction.atomic():` and catch IntegrityError OUTSIDE that block."
            )
        self.assertEqual(mine, 0, "The losing booking must not be saved.")

    def test_06_validation(self):
        """Bad input answers 400: a service the stylist does not offer, a bad email, an unknown slot"""
        for changes, what in (
            ({"service": self.manicure.id}, "a service Asha does not offer"),
            ({"customer_email": "not-an-email"}, "customer_email 'not-an-email'"),
            ({"slot": 99999}, "a slot id that does not exist"),
            ({"customer_name": ""}, "an empty customer_name"),
        ):
            self.assert_status(self.book(**changes), 400, f"POST /api/salon/bookings/ with {what}")
        self.assertEqual(self.Booking.objects.count(), 0, "Invalid requests must not create bookings.")
