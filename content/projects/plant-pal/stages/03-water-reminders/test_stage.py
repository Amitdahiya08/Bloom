"""Stage 3: Jobs that run on their own. The water_reminders command creates reminders, and running it twice is safe."""
from datetime import date
from io import StringIO

from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction

from bloom_test import BloomTestCase

TODAY = date(2026, 6, 10)


class WaterRemindersTests(BloomTestCase):
    def setUp(self):
        cache.clear()
        Room = self.model("plants", "Room")
        Plant = self.model("plants", "Plant")
        Watering = self.model("plants", "Watering")
        room = Room.objects.create(name="Living room")
        # Fern, every 3 days: watered 5 June, due 8 June. Thirsty on 10 June.
        self.fern = Plant.objects.create(name="Fernanda", kind="fern", room=room)
        Watering.objects.create(plant=self.fern, watered_on=date(2026, 6, 5))
        # Tropical, every 7 days: watered 8 June, due 15 June. Fine on 10 June.
        self.monty = Plant.objects.create(name="Monty", kind="tropical", room=room)
        Watering.objects.create(plant=self.monty, watered_on=date(2026, 6, 8))
        # Never watered: always thirsty.
        self.newbie = Plant.objects.create(name="Pip", kind="tropical", room=room)

    def run_command(self, day: date = TODAY) -> str:
        out = StringIO()
        try:
            call_command("water_reminders", "--date", day.isoformat(), stdout=out)
        except CommandError as exc:
            if "Unknown command" in str(exc):
                self.fail(
                    "Django does not know the water_reminders command yet. Create "
                    "plants/management/commands/water_reminders.py with a class called Command."
                )
            self.fail(f"The command stopped with an error: {exc}. Check it accepts --date YYYY-MM-DD.")
        return out.getvalue()

    def reminders(self) -> list[tuple[str, date]]:
        Reminder = self.model("plants", "Reminder")
        return sorted((r.plant.name, r.due_on) for r in Reminder.objects.select_related("plant"))

    def test_01_reminder_model(self):
        """A Reminder model exists with plant and due_on"""
        Reminder = self.model("plants", "Reminder")
        self.require_fields(Reminder, "plant", "due_on")

    def test_02_service_creates_reminders(self):
        """create_water_reminders(today) reminds only the thirsty plants and returns how many it made"""
        create = self.attr("plants.services", "create_water_reminders")
        created = create(TODAY)
        expected = [("Fernanda", TODAY), ("Pip", TODAY)]
        self.assertEqual(
            self.reminders(),
            expected,
            f"On 2026-06-10 Fernanda (fern, watered 06-05, every 3 days) and Pip (never watered) need water, "
            f"Monty (tropical, watered 06-08, every 7 days) does not. Expected reminders {expected}, "
            f"got {self.reminders()}.",
        )
        self.assertEqual(created, 2, f"create_water_reminders should return 2 (reminders it created), but returned {created}.")

    def test_03_command_runs(self):
        """manage.py water_reminders --date 2026-06-10 creates the reminders and says how many"""
        output = self.run_command()
        self.assertEqual(len(self.reminders()), 2, f"After the command there should be 2 reminders, found {self.reminders()}.")
        self.assertIn(
            "Created 2 reminder",
            output,
            f'The command should print something like "Created 2 reminder(s) for 2026-06-10." with '
            f"self.stdout.write(...). It printed: {output.strip() or 'nothing'}",
        )

    def test_04_idempotent(self):
        """Running the command twice on the same day creates no duplicate reminders"""
        self.run_command()
        second = self.run_command()
        self.assertEqual(
            len(self.reminders()),
            2,
            f"After running twice there should still be 2 reminders, but there are {len(self.reminders())}. "
            "Use get_or_create(plant=..., due_on=today) so a second run finds the existing reminder.",
        )
        self.assertIn(
            "Created 0 reminder",
            second,
            f'The second run should say "Created 0 reminder(s)...", but it printed: {second.strip() or "nothing"}',
        )

    def test_05_next_day(self):
        """On a later day, thirsty plants get a new reminder for that day"""
        self.run_command()
        self.run_command(date(2026, 6, 15))
        names_on_15 = [name for name, due in self.reminders() if due == date(2026, 6, 15)]
        self.assertEqual(
            names_on_15,
            ["Fernanda", "Monty", "Pip"],
            f"On 2026-06-15 all three plants need water (Monty's 7 days are up). Got reminders for {names_on_15}.",
        )

    def test_06_database_blocks_duplicates(self):
        """The database itself refuses two reminders for the same plant and day"""
        Reminder = self.model("plants", "Reminder")
        Reminder.objects.create(plant=self.fern, due_on=TODAY)
        try:
            with transaction.atomic():
                Reminder.objects.create(plant=self.fern, due_on=TODAY)
        except IntegrityError:
            return
        self.fail(
            "Two reminders for the same plant and day were saved. Add a UniqueConstraint(fields=[\"plant\", "
            "\"due_on\"], name=...) in Reminder's Meta.constraints, then run makemigrations."
        )
