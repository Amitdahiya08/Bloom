"""
A fixed-window rate limiter in Redis: at most `limit` hits per window.

INCR counts the hit; EXPIRE ... NX starts the window's timer on the first hit
only. Both run in one MULTI/EXEC pipeline, so every app server sharing this
Redis sees the same count.
"""
from dataclasses import dataclass

from pay.redis_client import get_redis


@dataclass(frozen=True)
class RateLimit:
    allowed: bool
    retry_after: int  # seconds until the window resets


def hit(name: str, *, limit: int, window_seconds: int) -> RateLimit:
    key = f"ratelimit:{name}"
    pipe = get_redis().pipeline()
    pipe.incr(key)
    pipe.expire(key, window_seconds, nx=True)
    pipe.ttl(key)
    count, _, ttl = pipe.execute()
    return RateLimit(allowed=count <= limit, retry_after=max(ttl, 1))
