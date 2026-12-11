"""
Where "now" comes from in Spotlight: seconds since 1970 (a Unix timestamp), as a float.

Every piece of Spotlight that needs the time calls clock.now(). Import the MODULE
(`from spotlight import clock`) and call `clock.now()` at the moment you need it,
so a test can swap the time with unittest.mock.patch("spotlight.clock.now", ...).
"""
import time


def now() -> float:
    return time.time()
