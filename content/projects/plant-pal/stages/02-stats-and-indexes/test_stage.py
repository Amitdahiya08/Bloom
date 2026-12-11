"""Stage 2: Stats with aggregations. room_stats() in plants/services.py, a /plants/stats/ page and an index."""
from datetime import date

from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext

from bloom_test import BloomTestCase


class StatsTests(BloomTestCase):
    def setUp(self):
        cache.clear()
        Room = self.model("plants", "Room")
        Plant = self.model("plants", "Plant")
        Watering = self.model("plants", "Watering")
        kitchen = Room.objects.create(name="Kitchen")
        Room.objects.create(name="Attic")
        monty = Plant.objects.create(name="Monty", kind="tropical", room=kitchen)
        fernanda = Plant.objects.create(name="Fernanda", kind="fern", room=kitchen)
        for day, ml in ((1, 300), (4, 300), (7, 200)):
            Watering.objects.create(plant=monty, watered_on=date(2026, 3, day), amount_ml=ml)
        Watering.objects.create(plant=fernanda, watered_on=date(2026, 3, 9), amount_ml=300)

    def stats_by_name(self) -> dict:
        room_stats = self.attr("plants.services", "room_stats")
        return {room.name: room for room in room_stats()}

    def read(self, room, name: str):
        if not hasattr(room, name):
            self.fail(
                f"Each room from room_stats() needs a {name} value. Add it with "
                f"annotate({name}=...) on Room.objects."
            )
        return getattr(room, name)

    def test_01_room_stats_counts(self):
        """room_stats() counts plants and waterings per room correctly"""
        stats = self.stats_by_name()
        if "Kitchen" not in stats:
            self.fail(f"room_stats() should return every room, but it returned: {list(stats) or 'nothing'}.")
        kitchen = stats["Kitchen"]
        plant_count = self.read(kitchen, "plant_count")
        if plant_count == 4:
            self.fail(
                "Kitchen has 2 plants, but plant_count says 4. Counting across the waterings join counts each "
                'plant once per watering. Use Count("plants", distinct=True).'
            )
        self.assertEqual(plant_count, 2, f"Kitchen has 2 plants, but plant_count is {plant_count}.")
        watering_count = self.read(kitchen, "watering_count")
        self.assertEqual(
            watering_count, 4, f"Kitchen's plants were watered 4 times, but watering_count is {watering_count}."
        )

    def test_02_room_stats_average_and_latest(self):
        """room_stats() gives the average ml and the last watering date per room"""
        kitchen = self.stats_by_name().get("Kitchen")
        if kitchen is None:
            self.fail("room_stats() should include the Kitchen room.")
        avg_ml = self.read(kitchen, "avg_ml")
        if avg_ml is None or abs(float(avg_ml) - 275) > 0.01:
            self.fail(f'Kitchen\'s average watering is 275 ml, but avg_ml is {avg_ml}. Use Avg("plants__waterings__amount_ml").')
        last = self.read(kitchen, "last_watered")
        self.assertEqual(
            last,
            date(2026, 3, 9),
            f'Kitchen was last watered on 2026-03-09, but last_watered is {last}. Use Max("plants__waterings__watered_on").',
        )

    def test_03_empty_room(self):
        """A room with no plants still appears, with 0 plants and 0 waterings"""
        attic = self.stats_by_name().get("Attic")
        if attic is None:
            self.fail(
                "The Attic has no plants, but it should still appear in room_stats(). Start from "
                "Room.objects (not Plant or Watering) so every room is included."
            )
        self.assertEqual(self.read(attic, "plant_count"), 0, "The Attic should have plant_count 0.")
        self.assertEqual(self.read(attic, "watering_count"), 0, "The Attic should have watering_count 0.")

    def test_04_one_query(self):
        """room_stats() answers everything in a single database query"""
        room_stats = self.attr("plants.services", "room_stats")
        with CaptureQueriesContext(connection) as ctx:
            rooms = list(room_stats())
            for room in rooms:
                [getattr(room, n, None) for n in ("plant_count", "watering_count", "avg_ml", "last_watered")]
        self.assertEqual(
            len(ctx.captured_queries),
            1,
            f"room_stats() ran {len(ctx.captured_queries)} queries. Let the database do the counting: one "
            "Room.objects.annotate(...) query, with no Python loops that query again.",
        )

    def test_05_stats_page(self):
        """The stats page at /plants/stats/ shows each room with its average ml"""
        url = self.url("plants:stats")
        self.assertEqual(url, "/plants/stats/", f'The URL named "plants:stats" is {url}, but it should be /plants/stats/.')
        response = self.client.get(url)
        self.assert_status(response, 200, "GET /plants/stats/")
        self.assert_contains_text(response, "Kitchen", "the stats page")
        self.assert_contains_text(response, "Attic", "the stats page")
        self.assert_contains_text(response, "275", "the stats page (Kitchen's average ml, rounded)")

    def test_06_index_on_watered_on(self):
        """Watering has an index on watered_on in Meta.indexes"""
        Watering = self.model("plants", "Watering")
        indexed = [list(index.fields) for index in Watering._meta.indexes]
        if not any("watered_on" in fields for fields in indexed):
            self.fail(
                "Add an index to Watering: in class Meta, indexes = [models.Index(fields=[\"watered_on\"], "
                f'name="watering_date_idx")]. Then run makemigrations. Indexes found now: {indexed or "none"}.'
            )
