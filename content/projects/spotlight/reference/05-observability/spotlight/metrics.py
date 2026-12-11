"""
Counters in one Redis hash. Every web process and every Celery worker adds to the
same numbers, so GET /api/spotlight/metrics shows the whole system, not one process.
"""
from spotlight.redis_client import get_redis

KEY = "spotlight:metrics"


def incr(name: str, amount: int = 1) -> None:
    get_redis().hincrby(KEY, name, amount)


def snapshot() -> dict[str, int]:
    return {name: int(value) for name, value in sorted(get_redis().hgetall(KEY).items())}
