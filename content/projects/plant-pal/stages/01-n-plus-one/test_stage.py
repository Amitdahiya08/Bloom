"""Stage 1: The N+1 problem. /plants/ lists every plant with its room and last watering, in a fixed number of queries."""
from datetime import date

from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext

from bloom_test import BloomTestCase


class NPlusOneTests(BloomTestCase):
    def setUp(self):
        cache.clear()

    def add_plants(self, count: int, start: int = 0) -> None:
        """Create `count` plants, each in its own room, each watered twice."""
        Room = self.model("plants", "Room")
        Plant = self.model("plants", "Plant")
        Watering = self.model("plants", "Watering")
        for i in range(start, start + count):
            room = Room.objects.create(name=f"Room {i}")
            plant = Plant.objects.create(name=f"Plant {i}", kind="tropical", room=room)
            Watering.objects.create(plant=plant, watered_on=date(2026, 3, 1), amount_ml=200)
            Watering.objects.create(plant=plant, watered_on=date(2026, 3, 8), amount_ml=300)

    def count_page_queries(self) -> int:
        with CaptureQueriesContext(connection) as ctx:
            response = self.client.get("/plants/")
        self.assert_status(response, 200, "GET /plants/")
        return len(ctx.captured_queries)

    def test_01_models(self):
        """Room, Plant and Watering models exist with the fields from the brief"""
        Room = self.model("plants", "Room")
        Plant = self.model("plants", "Plant")
        Watering = self.model("plants", "Watering")
        self.require_fields(Room, "name")
        self.require_fields(Plant, "name", "kind", "room")
        self.require_fields(Watering, "plant", "watered_on", "amount_ml")
        room = Room.objects.create(name="Bedroom")
        plant = Plant.objects.create(name="Fernanda", kind="fern", room=room)
        watering = Watering.objects.create(plant=plant, watered_on=date(2026, 3, 1))
        self.assertEqual(
            watering.amount_ml,
            250,
            f"A watering without an amount should default to 250 ml, but it was {watering.amount_ml}. "
            "Give amount_ml default=250.",
        )
        if not hasattr(room, "plants") or not hasattr(plant, "waterings"):
            self.fail(
                'Give the foreign keys related_name="plants" (Plant.room) and related_name="waterings" '
                "(Watering.plant), so room.plants.all() and plant.waterings.all() work."
            )
        self.assertEqual(list(room.plants.all()), [plant], "room.plants.all() should return the room's plants.")
        self.assertEqual(
            list(plant.waterings.all()), [watering], "plant.waterings.all() should return the plant's waterings."
        )

    def test_02_list_page(self):
        """The plant list answers at /plants/ and shows each plant with its room"""
        url = self.url("plants:list")
        self.assertEqual(
            url,
            "/plants/",
            f'The URL named "plants:list" is {url}, but it should be /plants/. Check path("plants/", ...) in '
            'studio/urls.py and path("", ..., name="list") in plants/urls.py.',
        )
        self.add_plants(2)
        response = self.client.get(url)
        self.assert_status(response, 200, "GET /plants/")
        for text in ("Plant 0", "Plant 1", "Room 0", "Room 1"):
            self.assert_contains_text(response, text, "the plant list")

    def test_03_last_watered(self):
        """Each plant shows its newest watering date as YYYY-MM-DD, or "never\""""
        Room = self.model("plants", "Room")
        Plant = self.model("plants", "Plant")
        self.add_plants(1)
        Plant.objects.create(name="Thirsty Thea", kind="fern", room=Room.objects.create(name="Hall"))
        response = self.client.get("/plants/")
        self.assert_status(response, 200, "GET /plants/")
        self.assert_contains_text(response, "2026-03-08", 'the plant list (the newest watering of "Plant 0")')
        body = response.content.decode(errors="replace")
        if "2026-03-01" in body:
            self.fail(
                "The page shows 2026-03-01, an older watering. Show only the newest one: the largest "
                'watered_on date of that plant, formatted with |date:"Y-m-d".'
            )
        self.assertIn(
            "never",
            body.lower(),
            'A plant that was never watered should show "never" as its last watering.',
        )

    def test_04_no_n_plus_one(self):
        """The list page runs the same small number of queries for 2 plants and for 12"""
        self.add_plants(2)
        few = self.count_page_queries()
        self.add_plants(10, start=2)
        many = self.count_page_queries()
        if many != few:
            self.fail(
                f"With 2 plants the page ran {few} queries, with 12 plants it ran {many}. That is the N+1 "
                "problem: every plant triggers extra queries. Load rooms with select_related(\"room\") and "
                "waterings with prefetch_related(\"waterings\"), and read waterings with .all() (not "
                ".order_by() or .first(), which start a new query)."
            )
        self.assertLessEqual(
            many,
            5,
            f"The page runs {many} queries every time. One for plants with their rooms and one for all "
            "waterings is enough (2 in total). Look for other queries in the view or template.",
        )
