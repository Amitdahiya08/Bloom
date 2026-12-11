"""
Where "now" comes from.

Business code never calls timezone.now() itself. It asks a Clock, which is
passed in. The real site uses SystemClock; tests pass a clock they control,
so "ten minutes later" takes no time at all.
"""
from datetime import datetime
from typing import Protocol

from django.utils import timezone


class Clock(Protocol):
    """Anything with a now() that returns an aware datetime."""

    def now(self) -> datetime: ...


class SystemClock:
    """The real time, from the computer's clock."""

    def now(self) -> datetime:
        return timezone.now()


SYSTEM_CLOCK = SystemClock()
