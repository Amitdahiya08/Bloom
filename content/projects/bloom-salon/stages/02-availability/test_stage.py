"""Stage 2: Availability. Services, stylists and free slots for a day, in salon time."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.db import connection
from django.test.utils import CaptureQueriesContext

from bloom_test import BloomTestCase

IST = ZoneInfo("Asia/Kolkata")


def at(day: int, hour: int, minute: int = 0) -> datetime:
    """A salon-time moment in March 2031."""
    return datetime(2031, 3, day, hour, minute, tzinfo=IST)


def items(body):
    """A list endpoint's items, whether or not it is paginated."""
    return body["results"] if isinstance(body, dict) and "results" in body else body


class AvailabilityTests(BloomTestCase):
    def setUp(self):
        Service, Stylist, Slot = (self.model("salon", n) for n in ("Service", "Stylist", "Slot"))
        self.Slot, self.Booking = Slot, self.model("salon", "Booking")
        self.haircut = Service.objects.create(name="Haircut", duration_minutes=45, price=600)
        self.manicure = Service.objects.create(name="Manicure", duration_minutes=45, price=500)
        self.asha = Stylist.objects.create(name="Asha")
        self.asha.services.add(self.haircut)
        self.meera = Stylist.objects.create(name="Meera")
        self.meera.services.add(self.manicure)

        def slot(stylist, start):
            return Slot.objects.create(stylist=stylist, starts_at=start, ends_at=start + timedelta(hours=1))

        # Created out of order on purpose: the API must sort them.
        self.noon = slot(self.asha, at(14, 12))
        self.ten = slot(self.asha, at(14, 10))
        self.eleven = slot(self.asha, at(14, 11))
        self.bridal = slot(self.asha, at(14, 5))  # 05:00 salon time is still the 13th in UTC
        self.after_midnight = slot(self.asha, at(15, 0, 30))  # 00:30 on the 15th is the 14th in UTC
        self.meera_ten = slot(self.meera, at(14, 10))

    def free(self, stylist_id, date):
        url = self.url("salon:slot-list")
        response = self.client.get(url, {"stylist": stylist_id, "date": date})
        self.assert_status(response, 200, f"GET {url}?stylist={stylist_id}&date={date}")
        return items(self.json_body(response))

    def test_01_services(self):
        """GET /api/salon/services/ lists every service with id, name, duration_minutes and price"""
        url = self.url("salon:service-list")
        response = self.client.get(url)
        self.assert_status(response, 200, f"GET {url}")
        data = items(self.json_body(response))
        names = sorted(s.get("name") for s in data)
        self.assertEqual(names, ["Haircut", "Manicure"], f"Expected the services Haircut and Manicure, got {names}.")
        missing = {"id", "name", "duration_minutes", "price"} - set(data[0])
        self.assertFalse(missing, f"Each service needs the keys id, name, duration_minutes, price. Missing: {sorted(missing)}.")

    def test_02_stylists(self):
        """GET /api/salon/stylists/ lists every stylist with the ids of the services they offer"""
        url = self.url("salon:stylist-list")
        response = self.client.get(url)
        self.assert_status(response, 200, f"GET {url}")
        data = {s.get("name"): s for s in items(self.json_body(response))}
        self.assertIn("Asha", data, f"Expected Asha in the stylist list, got {sorted(data)}.")
        self.assertEqual(
            data["Asha"].get("services"), [self.haircut.id],
            f'Asha\'s "services" should be the list of service ids she offers ([{self.haircut.id}]), '
            f"got {data['Asha'].get('services')!r}.",
        )

    def test_03_free_slots_for_a_day(self):
        """GET /api/salon/slots/?stylist=<id>&date=YYYY-MM-DD lists that stylist's slots that day, earliest first"""
        data = self.free(self.asha.id, "2031-03-14")
        got = [s.get("id") for s in data]
        expected = [self.bridal.id, self.ten.id, self.eleven.id, self.noon.id]
        self.assertEqual(
            got, expected,
            f"Expected Asha's four slots on 14 March, earliest first (ids {expected}), got {got}. Check you filter "
            f"by stylist, by the salon-time day, and order_by(\"starts_at\").",
        )
        missing = {"id", "starts_at", "ends_at"} - set(data[0])
        self.assertFalse(missing, f"Each slot needs the keys id, starts_at, ends_at. Missing: {sorted(missing)}.")

    def test_04_salon_time(self):
        """A "day" means a day in salon time (Asia/Kolkata), and times come back with +05:30"""
        on_15th = [s.get("id") for s in self.free(self.asha.id, "2031-03-15")]
        self.assertEqual(
            on_15th, [self.after_midnight.id],
            "The 00:30 slot on 15 March (salon time) should be listed for 2031-03-15 only. It is still the 14th in "
            "UTC, so build the day's start and end as aware datetimes in the salon's time zone (or use starts_at__date).",
        )
        first = self.free(self.asha.id, "2031-03-14")[0]
        self.assertEqual(
            first.get("starts_at"), "2031-03-14T05:00:00+05:30",
            f'Expected starts_at "2031-03-14T05:00:00+05:30" (salon time, with its offset), got {first.get("starts_at")!r}.',
        )

    def test_05_booked_slots_are_hidden(self):
        """A slot with a held or confirmed booking is not free, a cancelled booking frees it again"""
        self.Booking.objects.create(
            slot=self.ten, service=self.haircut, customer_name="Mina",
            customer_email="mina@example.com", status="confirmed",
        )
        self.Booking.objects.create(
            slot=self.eleven, service=self.haircut, customer_name="Tara",
            customer_email="tara@example.com", status="cancelled",
        )
        got = [s.get("id") for s in self.free(self.asha.id, "2031-03-14")]
        self.assertNotIn(self.ten.id, got, "The 10:00 slot has a confirmed booking, so it must not be listed as free.")
        self.assertIn(self.eleven.id, got, "The 11:00 slot only has a cancelled booking, so it is free again and must be listed.")

    def test_06_bad_query(self):
        """A missing or unreadable stylist or date answers 400 with an error"""
        url = self.url("salon:slot-list")
        for params, what in (
            ({"stylist": self.asha.id}, "no date"),
            ({"stylist": self.asha.id, "date": "next tuesday"}, 'date "next tuesday"'),
            ({"date": "2031-03-14"}, "no stylist"),
        ):
            response = self.client.get(url, params)
            self.assert_status(response, 400, f"GET {url} with {what}")

    def test_07_query_count(self):
        """Listing free slots costs the same number of queries for 3 slots or 30"""
        url = self.url("salon:slot-list")
        params = {"stylist": self.asha.id, "date": "2031-03-14"}
        with CaptureQueriesContext(connection) as few:
            self.client.get(url, params)
        for hour in range(13, 22):
            for minute in (0, 20, 40):
                self.Slot.objects.create(stylist=self.asha, starts_at=at(14, hour, minute), ends_at=at(14, hour, minute) + timedelta(minutes=20))
        with CaptureQueriesContext(connection) as many:
            self.client.get(url, params)
        self.assertEqual(
            len(many), len(few),
            f"With 4 slots the endpoint ran {len(few)} queries, with 31 slots it ran {len(many)}. The number should not "
            f"grow with the slots: filter and exclude in one queryset instead of checking each slot in a loop.",
        )
