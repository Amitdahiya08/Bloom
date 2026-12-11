"""
One door to Redis for the whole of Spotlight.

get_redis() returns a real redis-py client when SPOTLIGHT_REDIS_URL is set, and an
in-process fake Redis (fakeredis) when it is empty. Both speak exactly the same API,
so no other file knows or cares which one it is talking to.
"""
from functools import cache

import redis
from django.conf import settings


@cache
def get_redis() -> redis.Redis:
    """The process-wide Redis client (created once, then reused, like a connection pool)."""
    url = settings.SPOTLIGHT_REDIS_URL
    if url:
        return redis.Redis.from_url(url, decode_responses=True)
    import fakeredis  # only needed for the local version

    return fakeredis.FakeRedis(decode_responses=True)
