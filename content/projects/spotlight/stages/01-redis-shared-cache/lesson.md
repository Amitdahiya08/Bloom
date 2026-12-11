---
title: Redis, the shared cache
summary: Your Plant Pal cache lived inside one Python process. Real products run many servers, so they share one cache, and that cache is almost always Redis.
minutes: 8
---

## Why this matters

Mina's profile page shows her name, her post count and her latest reels. Fans open it thousands of times an hour, and every visit runs the same database queries for an answer that changes only when she posts. In Plant Pal you fixed this with Django's local-memory cache. That works on your laptop, where one process serves everything. A real product runs ten or a hundred copies of the server behind a load balancer, and each copy would have its own private cache, with its own stale copy and its own misses. The fix every big company uses is one shared, very fast cache that all servers talk to: **Redis**.

## The idea

**Redis** is a separate server that keeps data in memory (RAM) and answers in well under a millisecond. Think of it as a giant Python dict that lives in its own program, reachable over the network by every process you run. Its values are not just strings: it also has hashes, lists, sets and **sorted sets** (next stage). Because it runs each command one at a time, a command like `INCR` is **atomic**: two servers incrementing the same counter at the same moment never lose an update.

You talk to it with **redis-py**, the official Python client:

| Python | What Redis does |
|---|---|
| `r.set("k", "v", ex=60)` | store "v" under "k", delete it after 60 seconds |
| `r.get("k")` | the value, or `None` if missing or expired |
| `r.ttl("k")` | seconds left to live (`-1` never expires, `-2` no such key) |
| `r.delete("k")` | forget it now |

**TTL** (time to live) is how long a key lives before Redis removes it on its own.

**Cache-aside** is the pattern you will use, and the one interviewers expect you to name. The application, not the cache, is in charge:

```mermaid
flowchart LR
    A[Request] --> B{In Redis?}
    B -- hit --> C[Return cached JSON]
    B -- miss --> D[Query the database]
    D --> E[SET key with a TTL]
    E --> C
```

When the data changes, you **invalidate**: delete the key, so the next read builds a fresh copy. The TTL is the safety net: even if you forget a code path, stale data lives at most that long. Other strategies you should be able to name: **write-through** (every write updates the cache and the database together) and **write-behind** (writes go to the cache first and reach the database later, fast but riskier).

**The local switch.** Spotlight never needs a Redis server to pass its checks. One function, `get_redis()`, is the only door to Redis. When `SPOTLIGHT_REDIS_URL` is set, it returns a real client; when it is empty, it returns **fakeredis**, a faithful in-process imitation of Redis with the same API. The rest of your code cannot tell the difference. That is dependency inversion from Moodboard, used for real infrastructure.

One detail matters: create the client **once** and reuse it. A real redis-py client holds a **connection pool** (open connections it reuses), and a new fakeredis instance starts with empty memory. `functools.cache` on `get_redis()` gives you "make it once, then return the same one".

## See it in code

A boba shop's menu (not your project), cached in Redis with cache-aside:

```python
import json
import fakeredis

r = fakeredis.FakeRedis(decode_responses=True)  # str in, str out (not bytes)

def slow_menu_from_database() -> dict:
    print("  (building the menu from the database...)")
    return {"drinks": ["Taro", "Matcha"]}

def menu() -> dict:
    cached = r.get("boba:menu")
    if cached is not None:
        return json.loads(cached)
    value = slow_menu_from_database()
    r.set("boba:menu", json.dumps(value), ex=300)
    return value
```

```sh
>>> menu()
  (building the menu from the database...)
{'drinks': ['Taro', 'Matcha']}
>>> menu()                      # no "building" line: answered from Redis
{'drinks': ['Taro', 'Matcha']}
>>> r.ttl("boba:menu")
300
>>> r.delete("boba:menu")       # the menu changed: invalidate
1
```

Redis stores text, so the value goes in as JSON (`json.dumps`) and comes out with `json.loads`. Dates are not plain JSON; Django's `DjangoJSONEncoder` turns them into ISO strings for you: `json.dumps(value, cls=DjangoJSONEncoder)`.

## Clean code corner

**One door to each outside system.** If ten files each build their own Redis client from the URL, switching to fakeredis, adding a timeout or changing the URL means editing ten files.

```python
# Before: every file knows how to connect
r = redis.Redis.from_url(settings.SPOTLIGHT_REDIS_URL, decode_responses=True)

# After: every file asks the one door
from spotlight.redis_client import get_redis
get_redis().get(key)
```

> [!CLEAN]
> Put each outside system behind one small function or class. The rest of the code depends on that, never on the details.

## Interview corner

> [!INTERVIEW]
> "I cache read-heavy data in Redis with cache-aside: read the cache, on a miss load from the database and set it with a TTL, and delete the key whenever the data changes, so every server shares one cache and staleness is bounded by the TTL."

- Why use Redis instead of an in-process cache once you have several servers?
- Explain cache-aside, write-through and write-behind. When would you pick each?
- What is a cache stampede, and how would you prevent it?

## Remember

- Redis is an in-memory data server shared by every process; single commands are atomic.
- Cache-aside: check Redis, on a miss build from the database, `SET` with a TTL, return.
- Invalidate by deleting the key when the data changes; the TTL bounds how stale it can ever be.
- One `get_redis()` door, created once; a setting picks real Redis or fakeredis.
- Redis stores text: JSON in, JSON out.
