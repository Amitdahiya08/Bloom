"""Plant Pal's business logic. Views and commands call these functions; they never build queries themselves."""
from datetime import date, timedelta

from django.db.models import Avg, Count, Max, QuerySet

from .models import Plant, Reminder, Room

WATER_EVERY_DAYS = {"fern": 3, "tropical": 7, "succulent": 14}


def room_stats() -> QuerySet[Room]:
    """Every room with plant_count, watering_count, avg_ml and last_watered, in one query."""
    return Room.objects.annotate(
        plant_count=Count("plants", distinct=True),
        watering_count=Count("plants__waterings"),
        avg_ml=Avg("plants__waterings__amount_ml"),
        last_watered=Max("plants__waterings__watered_on"),
    ).order_by("name")


def needs_water(plant: Plant, today: date) -> bool:
    """True when the plant was never watered, or its interval has passed by `today`."""
    last = plant.last_watered()
    if last is None:
        return True
    return last + timedelta(days=WATER_EVERY_DAYS[plant.kind]) <= today


def create_water_reminders(today: date) -> int:
    """Create one reminder per thirsty plant for `today`. Safe to run again: returns how many were new."""
    created = 0
    for plant in Plant.objects.prefetch_related("waterings"):
        if not needs_water(plant, today):
            continue
        _, was_created = Reminder.objects.get_or_create(plant=plant, due_on=today)
        if was_created:
            created += 1
    return created
