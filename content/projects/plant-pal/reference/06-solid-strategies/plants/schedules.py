"""Watering schedules: one small strategy per way of deciding when a plant is thirsty.

Every schedule keeps the same promise (that is what makes them swappable):
  * never watered (last_watered is None) means water today
  * otherwise the next watering is a day after last_watered
"""
from abc import ABC, abstractmethod
from datetime import date, timedelta

WINTER_MONTHS = frozenset({11, 12, 1, 2})


class WateringSchedule(ABC):
    """Decides when a plant needs water next. One job, one method."""

    @abstractmethod
    def next_watering(self, last_watered: date | None, today: date) -> date:
        """The day the plant needs water next."""


class EveryNDays(WateringSchedule):
    """Water on a fixed rhythm, for example every 3 days."""

    def __init__(self, days: int) -> None:
        if days < 1:
            raise ValueError("A schedule needs at least 1 day between waterings.")
        self.days = days

    def next_watering(self, last_watered: date | None, today: date) -> date:
        if last_watered is None:
            return today
        return last_watered + timedelta(days=self.days)


class SeasonalSchedule(WateringSchedule):
    """Water less often in winter (November to February), when plants rest."""

    def __init__(self, summer_days: int, winter_days: int) -> None:
        if summer_days < 1 or winter_days < 1:
            raise ValueError("A schedule needs at least 1 day between waterings.")
        self.summer_days = summer_days
        self.winter_days = winter_days

    def next_watering(self, last_watered: date | None, today: date) -> date:
        if last_watered is None:
            return today
        days = self.winter_days if last_watered.month in WINTER_MONTHS else self.summer_days
        return last_watered + timedelta(days=days)


SCHEDULES: dict[str, WateringSchedule] = {
    "fern": EveryNDays(3),
    "tropical": EveryNDays(7),
    "succulent": SeasonalSchedule(summer_days=14, winter_days=28),
}


def schedule_for(kind: str) -> WateringSchedule:
    """The schedule for a plant kind. A new kind is one new line in SCHEDULES."""
    return SCHEDULES[kind]
