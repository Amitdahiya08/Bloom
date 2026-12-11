"""
The trending leaderboard: Redis sorted sets, one per hour, with time decay.

Every event adds points to its post in the current hour's sorted set. "Trending now"
adds up the last WINDOW_HOURS sets, and each older hour counts half as much as the
one after it, so fresh activity beats old activity.
"""
import redis

HOUR = 3600
WINDOW_HOURS = 6
DECAY = 0.5
POINTS = {"view": 1, "like": 5}


def bucket_key(at: float) -> str:
    """The sorted set for the hour that contains the moment `at` (a Unix timestamp)."""
    return f"spotlight:trending:{int(at // HOUR)}"


def record(r: redis.Redis, post_id: int, kind: str, at: float) -> None:
    """Add the event's points to the post in this hour's sorted set."""
    key = bucket_key(at)
    pipe = r.pipeline()
    pipe.zincrby(key, POINTS[kind], post_id)
    pipe.expire(key, (WINDOW_HOURS + 1) * HOUR)  # old hours clean themselves up
    pipe.execute()


def top(r: redis.Redis, limit: int, at: float) -> list[tuple[int, float]]:
    """The `limit` hottest posts at moment `at`, as (post_id, score), hottest first."""
    weights = {bucket_key(at - age * HOUR): DECAY**age for age in range(WINDOW_HOURS)}
    tmp = "spotlight:trending:tmp"
    pipe = r.pipeline()  # MULTI/EXEC: no other client sees our temporary key half-built
    pipe.zunionstore(tmp, weights)
    pipe.zrevrange(tmp, 0, limit - 1, withscores=True)
    pipe.delete(tmp)
    _, ranked, _ = pipe.execute()
    return [(int(member), score) for member, score in ranked]
