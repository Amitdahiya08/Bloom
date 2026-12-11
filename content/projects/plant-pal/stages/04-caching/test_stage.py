"""Stage 4: Caching. Room stats come from the cache, and every watering clears the stale copy."""
from datetime import date

from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext

from bloom_test import BloomTestCase


class CachingTests(BloomTestCase):
    def setUp(self):
        cache.clear()
        Room = self.model("plants", "Room")
        Plant = self.model("plants", "Plant")
        Watering = self.model("plants", "Watering")
        self.kitchen = Room.objects.create(name="Kitchen")
        self.monty = Plant.objects.create(name="Monty", kind="tropical", room=self.kitchen)
        Watering.objects.create(plant=self.monty, watered_on=date(2026, 3, 1), amount_ml=300)
        Watering.objects.create(plant=self.monty, watered_on=date(2026, 3, 8), amount_ml=300)

    def tearDown(self):
        cache.clear()

    def kitchen_row(self, stats) -> dict:
        if not isinstance(stats, list) or not all(isinstance(row, dict) for row in stats):
            self.fail(
                "cached_room_stats() should return a list of dicts (plain data caches safely), for example "
                f"list(room_stats().values(...)). It returned {type(stats).__name__}."
            )
        for row in stats:
            if row.get("name") == "Kitchen":
                return row
        self.fail(f'cached_room_stats() should include a dict with "name": "Kitchen". It returned {stats}.')

    def test_01_settings(self):
        """settings.py sets a local-memory cache and PLANTS_STATS_CACHE_SECONDS"""
        backend = settings.CACHES.get("default", {}).get("BACKEND", "")
        self.assertTrue(
            backend.endswith("LocMemCache"),
            f"The default cache should be django.core.cache.backends.locmem.LocMemCache, but it is {backend!r}.",
        )
        seconds = getattr(settings, "PLANTS_STATS_CACHE_SECONDS", None)
        if not isinstance(seconds, int) or seconds <= 0:
            self.fail(
                "Add PLANTS_STATS_CACHE_SECONDS = 60 to studio/settings.py (a whole number of seconds). "
                f"Found: {seconds!r}."
            )

    def test_02_cached_stats_shape(self):
        """cached_room_stats() returns each room's stats as plain dicts"""
        cached_room_stats = self.attr("plants.services", "cached_room_stats")
        row = self.kitchen_row(cached_room_stats())
        for key in ("name", "plant_count", "watering_count", "avg_ml", "last_watered"):
            if key not in row:
                self.fail(f'Each stats dict needs the key "{key}". Kitchen\'s dict has: {", ".join(row)}.')
        self.assertEqual(row["watering_count"], 2, f"Kitchen has 2 waterings, but the dict says {row['watering_count']}.")

    def test_03_second_call_skips_database(self):
        """A second call to cached_room_stats() runs zero database queries"""
        cached_room_stats = self.attr("plants.services", "cached_room_stats")
        cached_room_stats()
        with CaptureQueriesContext(connection) as ctx:
            cached_room_stats()
        self.assertEqual(
            len(ctx.captured_queries),
            0,
            f"The second call ran {len(ctx.captured_queries)} queries. On a cache hit it should return what "
            "cache.get(...) found, without touching the database. Check you cache.set(...) the result.",
        )

    def test_04_water_plant_invalidates(self):
        """water_plant() saves a watering and the next stats include it"""
        cached_room_stats = self.attr("plants.services", "cached_room_stats")
        water_plant = self.attr("plants.services", "water_plant")
        cached_room_stats()  # warm the cache
        water_plant(self.monty, on=date(2026, 3, 9), amount_ml=150)
        Watering = self.model("plants", "Watering")
        self.assertEqual(self.monty.waterings.count(), 3, "water_plant() should save a new Watering for the plant.")
        self.assertTrue(
            Watering.objects.filter(plant=self.monty, watered_on=date(2026, 3, 9), amount_ml=150).exists(),
            "water_plant(plant, on=..., amount_ml=...) should save a Watering with that date and amount.",
        )
        row = self.kitchen_row(cached_room_stats())
        self.assertEqual(
            row["watering_count"],
            3,
            "After water_plant() the stats still say "
            f"{row['watering_count']} waterings: the cache served a stale copy. Delete the cache key "
            "(cache.delete(...)) inside water_plant() after saving.",
        )

    def test_05_water_button(self):
        """POST /plants/<id>/water/ waters the plant, redirects to /plants/, and the stats page updates"""
        url = self.url("plants:water", pk=self.monty.pk)
        self.client.get("/plants/stats/")  # warm the cache through the page
        response = self.client.post(url)
        self.assertEqual(
            response.status_code,
            302,
            f"After watering, redirect back to the list (status 302), but got {response.status_code}.",
        )
        self.assertEqual(response.url, "/plants/", f"The redirect should go to /plants/, but went to {response.url}.")
        self.assertEqual(self.monty.waterings.count(), 3, "The POST should save one new Watering for Monty.")
        page = self.client.get("/plants/stats/")
        # (300 + 300 + 250) / 3 = 283.33 -> shown as 283
        self.assert_contains_text(
            page, "283", "the stats page after watering (the new average, 283 ml). Is the view using water_plant()?"
        )

    def test_06_water_only_by_post(self):
        """GET on the water URL changes nothing (405)"""
        url = self.url("plants:water", pk=self.monty.pk)
        response = self.client.get(url)
        self.assert_status(response, 405, f"GET {url} (use @require_POST)")
        self.assertEqual(self.monty.waterings.count(), 2, "A GET must never save a watering.")
