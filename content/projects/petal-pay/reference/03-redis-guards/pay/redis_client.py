"""
The one place that decides which Redis Petal Pay talks to.

No PAY_REDIS_URL: fakeredis, a Redis that lives inside this Python process
(same commands, same answers, nothing to install). With PAY_REDIS_URL: a real
Redis server through redis-py. The rest of the app never knows which one it got.
"""
from functools import cache

import redis
from django.conf import settings


@cache
def get_redis() -> redis.Redis:
    """The same client on every call (redis-py clients keep a connection pool, so share one)."""
    if settings.PAY_REDIS_URL:
        return redis.Redis.from_url(settings.PAY_REDIS_URL, decode_responses=True)
    import fakeredis

    return fakeredis.FakeRedis(decode_responses=True)
