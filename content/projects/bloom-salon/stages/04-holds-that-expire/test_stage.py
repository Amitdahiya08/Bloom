"""Stage 4: Holds that expire, tested with a clock the test controls."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from django.core.cache import cache
from django.utils import timezone

from bloom_test import BloomTestCase

IST = ZoneInfo("Asia/Kolkata")
SLOT_DAY = date(2031, 3, 14)


class TestClock:
    """A clock the test controls. Any object with now() works: that is the point of an interface."""

    def __init__(self, at: datetime):
        self.at = at

    def now(self) -> datetime:
        return self.at

    def advance(self, **delta) -> None:
        self.at += timedelta(**delta)


class HoldTests(BloomTestCase):
    def setUp(self):
        cache.clear()
        Service, Stylist, Slot = (self.model("salon", n) for n in ("Service", "Stylist", "Slot"))
        self.Booking = self.model("salon", "Booking")
        self.require_fields(self.Booking, "expires_at")
        self.haircut = Service.objects.create(name="Haircut", duration_minutes=45, price=600)
        self.asha = Stylist.objects.create(name="Asha")
        self.asha.services.add(self.haircut)
        start = datetime(2031, 3, 14, 10, 0, tzinfo=IST)
        self.slot = Slot.objects.create(stylist=self.asha, starts_at=start, ends_at=start + timedelta(hours=1))
        self.clock = TestClock(datetime(2031, 3, 10, 9, 0, tzinfo=IST))

    def hold(self, name="Mina"):
        book_slot = self.attr("salon.services", "book_slot")
        try:
            return book_slot(
                slot=self.slot, service=self.haircut, customer_name=name,
                customer_email=f"{name.lower()}@example.com", clock=self.clock,
            )
        except TypeError as exc:
            if "clock" in str(exc):
                self.fail("book_slot() does not accept clock= yet. Add a keyword argument clock: Clock = SYSTEM_CLOCK and use clock.now().")
            raise

    def free_ids(self):
        available_slots = self.attr("salon.services", "available_slots")
        try:
            return [s.id for s in available_slots(self.asha, SLOT_DAY, clock=self.clock)]
        except TypeError as exc:
            if "clock" in str(exc):
                self.fail("available_slots() does not accept clock= yet. Add clock: Clock = SYSTEM_CLOCK and compare holds with clock.now().")
            raise

    def test_01_hold_lasts_ten_minutes(self):
        """book_slot(..., clock=...) creates a held booking that expires exactly 10 minutes after the clock's now()"""
        booking = self.hold()
        self.assertEqual(booking.status, "held", f'A new booking should be "held", got {booking.status!r}.')
        expected = self.clock.now() + timedelta(minutes=10)
        self.assertEqual(
            booking.expires_at, expected,
            f"expires_at should be clock.now() + 10 minutes ({expected}), got {booking.expires_at}. "
            f"Use the clock you were given, not timezone.now().",
        )

    def test_02_api_shows_the_hold(self):
        """POST /api/salon/bookings/ answers with status "held" and an expires_at"""
        response = self.client.post(
            self.url("salon:booking-list"),
            {"slot": self.slot.id, "service": self.haircut.id, "customer_name": "Mina", "customer_email": "mina@example.com"},
            content_type="application/json",
        )
        self.assert_status(response, 201, "POST /api/salon/bookings/")
        data = self.json_body(response)
        self.assertEqual(data.get("status"), "held", f'Expected "status": "held", got {data.get("status")!r}.')
        self.assertTrue(data.get("expires_at"), 'The booking JSON needs "expires_at" (add it to the serializer fields).')

    def test_03_live_hold_blocks_the_slot(self):
        """While a hold is live (9 minutes 59 seconds later) the slot is not free and cannot be booked"""
        SlotUnavailable = self.attr("salon.services", "SlotUnavailable")
        self.hold("Mina")
        self.clock.advance(minutes=9, seconds=59)
        self.assertNotIn(self.slot.id, self.free_ids(), "The hold is still live, so the slot must not be listed as free.")
        with self.assertRaises(SlotUnavailable, msg="Booking a slot with a live hold should raise SlotUnavailable."):
            self.hold("Tara")

    def test_04_expired_hold_frees_the_slot(self):
        """Once 10 minutes pass the slot is free again, and booking it marks the old hold expired"""
        mina = self.hold("Mina")
        self.clock.advance(minutes=10)
        self.assertIn(
            self.slot.id, self.free_ids(),
            "10 minutes passed, so Mina's hold is over and the slot should be free. A hold counts only while "
            "expires_at > now.",
        )
        tara = self.hold("Tara")
        self.assertEqual(tara.status, "held", "Tara should now hold the slot.")
        mina.refresh_from_db()
        self.assertEqual(
            mina.status, "expired",
            f'Mina\'s old hold should be marked "expired" before Tara\'s is saved (the database guard allows only one '
            f'active booking per slot), got {mina.status!r}.',
        )

    def test_05_sweep_stale_holds(self):
        """expire_stale_holds(clock=...) marks only holds whose time is up, and returns how many"""
        expire_stale_holds = self.attr("salon.services", "expire_stale_holds")
        Slot = self.model("salon", "Slot")
        stale = self.hold("Mina")
        self.clock.advance(minutes=11)
        later = Slot.objects.create(stylist=self.asha, starts_at=self.slot.starts_at + timedelta(hours=2),
                                    ends_at=self.slot.starts_at + timedelta(hours=3))
        live = self.Booking.objects.create(slot=later, service=self.haircut, customer_name="Live", customer_email="l@example.com",
                                           status="held", expires_at=self.clock.now() + timedelta(minutes=5))
        changed = expire_stale_holds(clock=self.clock)
        self.assertEqual(changed, 1, f"Exactly one hold was stale, so expire_stale_holds should return 1, got {changed!r}.")
        stale.refresh_from_db()
        live.refresh_from_db()
        self.assertEqual(stale.status, "expired", "The stale hold should now be expired.")
        self.assertEqual(live.status, "held", "A hold that is still live must not be touched.")

    def test_06_system_clock(self):
        """salon/clock.py has a SystemClock whose now() gives an aware datetime"""
        SystemClock = self.attr("salon.clock", "SystemClock")
        now = SystemClock().now()
        self.assertTrue(
            isinstance(now, datetime) and timezone.is_aware(now),
            "SystemClock().now() should return an aware datetime: use django.utils.timezone.now().",
        )
