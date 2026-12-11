"""Run with: uv run python manage.py water_reminders [--date 2026-06-10]"""
from datetime import date

from django.core.management.base import BaseCommand
from django.utils import timezone

from plants.services import create_water_reminders


class Command(BaseCommand):
    help = "Create today's watering reminders for thirsty plants. Safe to run more than once."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--date",
            type=date.fromisoformat,
            help="Pretend today is this date, written YYYY-MM-DD. Defaults to today.",
        )

    def handle(self, *args, **options) -> None:
        today = options["date"] or timezone.localdate()
        created = create_water_reminders(today)
        self.stdout.write(f"Created {created} reminder(s) for {today}.")
