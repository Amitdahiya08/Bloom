"""Stage 8: Ship-ready. Rate limits, pagination, the design doc and a final architecture review."""
from datetime import timedelta
from pathlib import Path

from django.apps import apps
from django.core import mail
from django.core.cache import cache
from django.utils import timezone

from bloom_test import BloomTestCase


def items(body):
    return body["results"] if isinstance(body, dict) and "results" in body else body


class ShipReadyTests(BloomTestCase):
    def setUp(self):
        cache.clear()
        Service, Stylist, Slot = (self.model("salon", n) for n in ("Service", "Stylist", "Slot"))
        self.Service, self.Booking = Service, self.model("salon", "Booking")
        self.haircut = Service.objects.create(name="Haircut", duration_minutes=45, price=600)
        self.asha = Stylist.objects.create(name="Asha")
        self.asha.services.add(self.haircut)
        start = (timezone.now() + timedelta(days=30)).replace(minute=0, second=0, microsecond=0)
        self.slot = Slot.objects.create(stylist=self.asha, starts_at=start, ends_at=start + timedelta(hours=1))

    def post(self, url, body=None, **headers):
        return self.client.post(url, body or {}, content_type="application/json", headers=headers)

    def test_01_booking_rate_limit(self):
        """POST /api/salon/bookings/ allows 10 tries a minute, the 11th answers 429, other endpoints are not limited"""
        url = self.url("salon:booking-list")
        codes = [self.post(url).status_code for _ in range(10)]
        self.assertNotIn(429, codes, f"The first 10 booking attempts should not be throttled, got the codes {codes}.")
        self.assert_status(self.post(url), 429, "the 11th booking attempt in one minute (add a throttle with rate \"10/minute\")")
        self.assert_status(self.client.get(self.url("salon:service-list")), 200, "GET services after the booking limit was hit")

    def test_02_pagination(self):
        """GET /api/salon/services/ comes in pages of 10 with count, next, previous and results"""
        for n in range(14):
            self.Service.objects.create(name=f"Treatment {n:02d}", duration_minutes=30, price=300)
        url = self.url("salon:service-list")
        response = self.client.get(url)
        self.assert_status(response, 200, f"GET {url}")
        data = self.json_body(response)
        if not isinstance(data, dict) or "results" not in data:
            self.fail('The services list should be paginated: {"count": ..., "next": ..., "previous": ..., "results": [...]}. '
                      "Set pagination_class on the viewset.")
        self.assertEqual((data.get("count"), len(data["results"])), (15, 10),
                         f"Expected count 15 and 10 results on page 1, got count {data.get('count')} and {len(data['results'])} results.")
        self.assertTrue(data.get("next"), "Page 1 of 2 should have a next link.")
        second = items(self.json_body(self.client.get(url, {"page": 2})))
        self.assertEqual(len(second), 5, f"Page 2 should hold the last 5 services, got {len(second)}.")

    def test_03_design_doc(self):
        """salon/DESIGN.md now also explains the API, how double booking is prevented, and the trade-offs"""
        path = Path(apps.get_app_config("salon").path) / "DESIGN.md"
        if not path.exists():
            self.fail("Bloom could not find salon/DESIGN.md.")
        found = [line[3:].strip().lower() for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("## ")]
        for wanted in ("api", "double booking", "trade"):
            if not any(wanted in heading for heading in found):
                self.fail(f'salon/DESIGN.md needs a "## " section whose heading contains "{wanted}". Its headings are: {found}.')

    def test_04_architecture(self):
        """Clean layers: views only translate HTTP, services hold the rules and know nothing about HTTP"""
        views = self.source_of("salon.views")
        services = self.source_of("salon.services")
        for word in ("transaction.atomic", "IntegrityError", "send_mail", ".objects.create("):
            self.assertNotIn(word, views, f'salon/views.py contains "{word}". That is business logic: move it into salon/services.py and call it from the view.')
        self.assertNotIn("rest_framework", services, "salon/services.py imports rest_framework. Services must not know about HTTP: return objects or raise exceptions, and let the view build the Response.")
        self.assertNotIn("timezone.now()", services, "salon/services.py calls timezone.now() directly. Ask the clock you were given instead (clock.now()).")

    def test_05_the_whole_visit(self):
        """The grand finale: browse, book (with a retry), pay, get an email, cancel with a refund, and the slot is free again"""
        services = items(self.json_body(self.client.get(self.url("salon:service-list"))))
        self.assertTrue(services, "The services list should not be empty.")
        day = timezone.localtime(self.slot.starts_at).date().isoformat()
        free = items(self.json_body(self.client.get(self.url("salon:slot-list"), {"stylist": self.asha.id, "date": day})))
        self.assertIn(self.slot.id, [s["id"] for s in free], "The slot should start out free.")

        body = {"slot": self.slot.id, "service": self.haircut.id, "customer_name": "Mina", "customer_email": "mina@example.com"}
        first = self.post(self.url("salon:booking-list"), body, **{"Idempotency-Key": "visit-1"})
        retry = self.post(self.url("salon:booking-list"), body, **{"Idempotency-Key": "visit-1"})
        self.assert_status(first, 201, "booking")
        self.assertEqual(self.json_body(retry).get("id"), self.json_body(first).get("id"), "The retry should return the same booking.")
        booking_id = self.json_body(first)["id"]

        with self.captureOnCommitCallbacks(execute=True):
            self.assert_status(self.post(self.url("salon:booking-pay", booking_id), {"token": "tok_ok"}), 200, "paying")
        self.assertEqual(self.json_body(self.client.get(self.url("salon:booking-detail", booking_id))).get("status"), "confirmed",
                         "After paying, the booking should be confirmed.")
        with self.captureOnCommitCallbacks(execute=True):
            self.assert_status(self.post(self.url("salon:booking-cancel", booking_id)), 200, "cancelling")
        self.assertEqual(len(mail.outbox), 2, f"Mina should have 2 emails (confirmed, cancelled), got {len(mail.outbox)}.")
        free = items(self.json_body(self.client.get(self.url("salon:slot-list"), {"stylist": self.asha.id, "date": day})))
        self.assertIn(self.slot.id, [s["id"] for s in free], "After the cancellation, the slot should be free again.")
