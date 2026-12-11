"""Plant Pal's business logic. Views and commands call these functions; they never build queries themselves."""
import logging
from collections.abc import Callable
from datetime import date

from django.conf import settings
from django.core.cache import cache
from django.db.models import Avg, Count, Max, QuerySet

from .models import Plant, Reminder, Room, Watering
from .schedules import WateringSchedule
from .schedules import schedule_for as default_schedule_for

logger = logging.getLogger(__name__)

ScheduleFinder = Callable[[str], WateringSchedule]

STATS_CACHE_KEY = "plants:room-stats:v1"
STATS_FIELDS = ("name", "plant_count", "watering_count", "avg_ml", "last_watered")


def room_stats() -> QuerySet[Room]:
    """Every room with plant_count, watering_count, avg_ml and last_watered, in one query."""
    return Room.objects.annotate(
        plant_count=Count("plants", distinct=True),
        watering_count=Count("plants__waterings"),
        avg_ml=Avg("plants__waterings__amount_ml"),
        last_watered=Max("plants__waterings__watered_on"),
    ).order_by("name")


def cached_room_stats() -> list[dict]:
    """room_stats() as plain dicts, served from the cache when it can be."""
    stats = cache.get(STATS_CACHE_KEY)
    if stats is None:
        logger.debug("Room stats cache miss, asking the database")
        stats = list(room_stats().values(*STATS_FIELDS))
        cache.set(STATS_CACHE_KEY, stats, timeout=settings.PLANTS_STATS_CACHE_SECONDS)
    return stats


def invalidate_room_stats() -> None:
    """Forget the cached stats. Call this after every write that changes them."""
    cache.delete(STATS_CACHE_KEY)


def water_plant(plant: Plant, on: date, amount_ml: int = 250) -> Watering:
    """Record a watering and make sure the stats page will show it."""
    watering = Watering.objects.create(plant=plant, watered_on=on, amount_ml=amount_ml)
    invalidate_room_stats()
    logger.info("Watered %s with %s ml on %s", plant.name, amount_ml, on)
    return watering


def needs_water(plant: Plant, today: date, schedule: WateringSchedule) -> bool:
    """True when the plant's schedule says its next watering is today or already past."""
    return schedule.next_watering(plant.last_watered(), today) <= today


def create_water_reminders(today: date, schedule_for: ScheduleFinder = default_schedule_for) -> int:
    """Create one reminder per thirsty plant for `today`. Safe to run again: returns how many were new.

    schedule_for picks a WateringSchedule for a plant kind. Pass your own to change the rules
    (tests pass fakes) without touching this function.
    """
    created = 0
    for plant in Plant.objects.prefetch_related("waterings"):
        if not needs_water(plant, today, schedule_for(plant.kind)):
            continue
        _, was_created = Reminder.objects.get_or_create(plant=plant, due_on=today)
        if was_created:
            logger.info("Reminder created: water %s on %s", plant.name, today)
            created += 1
    return created
