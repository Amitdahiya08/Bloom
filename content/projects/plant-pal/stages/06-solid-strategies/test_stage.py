"""Stage 6 (quality): SOLID part 2. Watering schedules are strategies that can be swapped without touching the job."""
import inspect
from datetime import date, timedelta

from django.core.cache import cache

from bloom_test import BloomTestCase

JUNE = date(2026, 6, 1)
DECEMBER = date(2026, 12, 1)
TODAY = date(2026, 12, 10)


class StrategyTests(BloomTestCase):
    def setUp(self):
        cache.clear()

    def schedules(self):
        return self.module("plants.schedules")

    def base_class(self):
        return self.attr("plants.schedules", "WateringSchedule")

    def make(self, class_name: str, **kwargs):
        cls = self.attr("plants.schedules", class_name)
        try:
            return cls(**kwargs)
        except TypeError as exc:
            args = ", ".join(f"{k}={v}" for k, v in kwargs.items())
            self.fail(f"Bloom could not create {class_name}({args}): {exc}. Check the __init__ parameter names.")

    def make_plant(self, name: str, kind: str, watered_on: date | None = None):
        Room = self.model("plants", "Room")
        Plant = self.model("plants", "Plant")
        Watering = self.model("plants", "Watering")
        room, _ = Room.objects.get_or_create(name="Sunroom")
        plant = Plant.objects.create(name=name, kind=kind, room=room)
        if watered_on:
            Watering.objects.create(plant=plant, watered_on=watered_on)
        return plant

    def reminded(self) -> list[str]:
        Reminder = self.model("plants", "Reminder")
        return sorted(Reminder.objects.values_list("plant__name", flat=True))

    def test_01_small_interface(self):
        """WateringSchedule is an abstract class with exactly one job: next_watering"""
        base = self.base_class()
        if not inspect.isabstract(base):
            self.fail(
                "WateringSchedule should be abstract: inherit from ABC and mark next_watering with @abstractmethod, "
                "so nobody can use the base class by mistake."
            )
        abstract = set(getattr(base, "__abstractmethods__", ()))
        self.assertEqual(
            abstract,
            {"next_watering"},
            f"WateringSchedule should ask for one method only, next_watering (Interface Segregation). "
            f"It asks for: {sorted(abstract)}.",
        )

    def test_02_every_n_days(self):
        """EveryNDays(days=3) waters 3 days after the last watering, or today if never watered"""
        schedule = self.make("EveryNDays", days=3)
        self.assertIsInstance(schedule, self.base_class(), "EveryNDays should inherit from WateringSchedule.")
        result = schedule.next_watering(JUNE, TODAY)
        self.assertEqual(result, JUNE + timedelta(days=3), f"EveryNDays(3) after 2026-06-01 should be 2026-06-04, got {result}.")
        result = schedule.next_watering(None, TODAY)
        self.assertEqual(result, TODAY, f"A plant that was never watered needs water today ({TODAY}), got {result}.")

    def test_03_seasonal(self):
        """SeasonalSchedule waters every summer_days, but every winter_days from November to February"""
        schedule = self.make("SeasonalSchedule", summer_days=14, winter_days=28)
        self.assertIsInstance(schedule, self.base_class(), "SeasonalSchedule should inherit from WateringSchedule.")
        summer = schedule.next_watering(JUNE, TODAY)
        self.assertEqual(summer, date(2026, 6, 15), f"Watered 2026-06-01 (summer): next should be 2026-06-15, got {summer}.")
        winter = schedule.next_watering(DECEMBER, TODAY)
        self.assertEqual(winter, date(2026, 12, 29), f"Watered 2026-12-01 (winter): next should be 2026-12-29, got {winter}.")
        never = schedule.next_watering(None, TODAY)
        self.assertEqual(never, TODAY, f"Never watered means today ({TODAY}) for every schedule, got {never}.")

    def test_04_every_kind_keeps_the_promise(self):
        """Every kind's schedule keeps the same promise, so any one can stand in for another (Liskov)"""
        schedule_for = self.attr("plants.schedules", "schedule_for")
        expected_days = {"fern": 3, "tropical": 7, "succulent": 14}
        for kind, days in expected_days.items():
            schedule = schedule_for(kind)
            self.assertIsInstance(schedule, self.base_class(), f'schedule_for("{kind}") should return a WateringSchedule.')
            self.assertEqual(schedule.next_watering(None, TODAY), TODAY, f'schedule_for("{kind}"): never watered should mean today.')
            got = schedule.next_watering(JUNE, TODAY)
            self.assertEqual(
                got,
                JUNE + timedelta(days=days),
                f'schedule_for("{kind}") after 2026-06-01 should give {JUNE + timedelta(days=days)} ({days} days), got {got}.',
            )
        succulent = schedule_for("succulent").next_watering(DECEMBER, TODAY)
        self.assertEqual(
            succulent,
            date(2026, 12, 29),
            f"Succulents rest in winter: after 2026-12-01 the next watering is 2026-12-29, got {succulent}.",
        )

    def test_05_reminders_use_the_schedules(self):
        """The reminder job follows the schedules: a succulent watered in late November is fine on 10 December"""
        create = self.attr("plants.services", "create_water_reminders")
        self.make_plant("Spike", "succulent", date(2026, 11, 20))  # winter: due 18 Dec
        self.make_plant("Fernanda", "fern", date(2026, 12, 5))  # due 8 Dec
        create(TODAY)
        self.assertEqual(
            self.reminded(),
            ["Fernanda"],
            "On 2026-12-10 only Fernanda needs water. Spike (succulent, watered 2026-11-20) waits 28 winter days. "
            f"Got reminders for {self.reminded()}. Does create_water_reminders ask schedule_for(plant.kind)?",
        )

    def test_06_strategies_are_swappable(self):
        """create_water_reminders(today, schedule_for=...) uses whatever schedule you pass in"""
        create = self.attr("plants.services", "create_water_reminders")
        base = self.base_class()

        class AlwaysThirsty(base):
            def next_watering(self, last_watered, today):
                return today

        class NeverThirsty(base):
            def next_watering(self, last_watered, today):
                return today + timedelta(days=365)

        self.make_plant("Spike", "succulent", date(2026, 12, 9))
        self.make_plant("Pip", "tropical")
        try:
            created = create(TODAY, schedule_for=lambda kind: NeverThirsty())
        except TypeError:
            self.fail(
                "create_water_reminders should accept a schedule_for= argument: a function that takes a plant "
                "kind and returns a WateringSchedule. Give it a default so the command still works."
            )
        self.assertEqual(
            (created, self.reminded()),
            (0, []),
            f"With a schedule that is never thirsty, no reminders should be made. Got {self.reminded()}.",
        )
        created = create(TODAY, schedule_for=lambda kind: AlwaysThirsty())
        self.assertEqual(
            (created, self.reminded()),
            (2, ["Pip", "Spike"]),
            "With a schedule that is always thirsty, every plant gets a reminder (even Spike, watered yesterday). "
            f"Got {self.reminded()}. Make sure you use the schedule you are given, not a fixed table.",
        )
