---
title: "Redis guards: safe retries and rate limits"
summary: Redis is the shared, in-memory notebook every app server can read in microseconds. Use it to remember idempotency keys for a day and to count transfers per wallet per minute.
minutes: 9
---

## Why this matters

Payment apps retry. A phone loses signal after Petal Pay moved Mina's ₹200, the app retries, and without protection Tara gets ₹400. You solved this in the salon by storing the key on the booking row. A payments platform has the same need on every write endpoint, and it also needs to slow down a stolen phone that fires a hundred transfers a minute. Both need a fast memory that every app server shares. That is **Redis**, and "we keep idempotency keys and rate limits in Redis" is a sentence you will say in interviews.

## The idea

**Redis** is a server that keeps data in memory and answers simple commands over the network in well under a millisecond. Think of it as one giant Python dict that all your app servers share, where each key can have an expiry time (a **TTL**, time to live) after which Redis deletes it by itself. The Python client is **redis-py**: `r.set(...)`, `r.get(...)`, `r.incr(...)`.

Why not a Python dict, or Django's local-memory cache? Real apps run on many servers, each with its own memory. A retry that lands on server 2 must see the key that server 1 saved. Redis is the one place they all share.

**Three commands do most of the work:**

| Command | Does |
|---|---|
| `SET key value NX EX 86400` | store only if the key does **N**ot e**X**ist, expire in 86400 s. Returns `True` for the first writer, `None` for everyone after |
| `INCR key` | add 1 and return the new number, atomically (two servers never both get "3") |
| `EXPIRE key 60 NX` | set a TTL only if the key has none yet |

**Idempotency in Redis.** Same rules as the salon: same key + same request → the same answer; same key + different request → 422. What is new is *what* you store: the HTTP answer itself (status and body) plus a **fingerprint** of the request (a SHA-256 hash of the body), under `idem:<key>` with a 24-hour TTL. Any endpoint can use this, not just one with a natural unique column, and Redis cleans up old keys for you.

**Rate limiting.** A **fixed window** limiter allows N hits per window per name: `INCR ratelimit:transfers:wallet:7`; on the first hit, start a 60-second TTL; if the count is above 10, refuse with **429 Too Many Requests** and a `Retry-After` header (seconds until the window resets, which is the key's TTL). Send `INCR` and `EXPIRE` in one **pipeline**: redis-py sends them together inside `MULTI`/`EXEC`, so they run as one unit.

```mermaid
flowchart TD
    R["POST transfer"] --> L{"INCR ratelimit key, over 10?"}
    L -- yes --> T["429 with Retry-After"]
    L -- no --> K{"idem key in Redis?"}
    K -- "same fingerprint" --> S["replay saved answer"]
    K -- "different fingerprint" --> U["422"]
    K -- none --> M["move the money, save the answer"]
```

**Local or real.** Your checks must not need a Redis server, so one function, `get_redis()`, decides: with `PAY_REDIS_URL` empty it returns **fakeredis**, a Redis that lives inside your Python process and speaks the same commands; with a URL it returns a real redis-py client. Nothing else in Petal Pay knows which one it got. That is Dependency Inversion from Moodboard, now choosing real infrastructure.

**For interviews:** fixed windows allow a burst at the edge (10 at 0:59 and 10 at 1:00). A **sliding window** or a **token bucket** (a bucket refills at a steady rate, each request takes a token) smooths that. Also: Redis is a cache, so if it is wiped, idempotency memory is gone. Payment systems back the most dangerous operations with a durable record too (your stage 6 webhook will use the journal's unique `reference` for exactly that).

## See it in code

An OTP screen (not your transfers) allows three attempts per phone per 10 minutes, and a receipt email goes out once per order:

```python
import fakeredis

r = fakeredis.FakeRedis(decode_responses=True)

def otp_attempt(phone: str) -> bool:
    key = f"otp-attempts:{phone}"
    pipe = r.pipeline()
    pipe.incr(key)
    pipe.expire(key, 600, nx=True)
    count, _ = pipe.execute()
    return count <= 3
```

```text
>>> [otp_attempt("98450") for _ in range(4)]
[True, True, True, False]
>>> r.get("otp-attempts:98450"), r.ttl("otp-attempts:98450")
('4', 600)
>>> r.set("receipt:order-42", "sent", nx=True, ex=86400)
True
>>> r.set("receipt:order-42", "sent", nx=True, ex=86400)    # second time: None
>>> r.ttl("receipt:order-42")
86400
```

`decode_responses=True` makes Redis hand back `str` instead of `bytes`.

## Clean code corner

**One factory for infrastructure.** If five files each write `redis.Redis(host="localhost")`, switching to fakeredis for tests, or to a cloud Redis, means editing five files. One function decides, everybody asks it.

```python
# Before: every module builds its own client
r = redis.Redis(host="localhost", port=6379)

# After: one place chooses; @cache makes it one shared client (and pool)
@cache
def get_redis() -> redis.Redis:
    if settings.PAY_REDIS_URL:
        return redis.Redis.from_url(settings.PAY_REDIS_URL, decode_responses=True)
    return fakeredis.FakeRedis(decode_responses=True)
```

> [!CLEAN]
> Create infrastructure clients in one place and inject or look them up from there; never scatter connection details.

## Interview corner

> [!INTERVIEW]
> "I keep idempotency keys in Redis with SET NX and a 24-hour TTL, storing the response and a request fingerprint, and I rate limit per account with an atomic INCR plus EXPIRE, returning 429 with Retry-After, so retries are safe and abuse is slowed across every app server."

- Why Redis and not the app server's memory for rate limits?
- Fixed window, sliding window, token bucket: what is the difference?
- What happens to your idempotency guarantees if Redis restarts?

## Remember

- Redis: shared, in-memory key-value store with TTLs. redis-py is the client; fakeredis is the in-process stand-in.
- `SET NX EX`: first writer wins, and the key cleans itself up.
- `INCR` + `EXPIRE NX` in a pipeline: an atomic fixed-window counter.
- Idempotency: store status, body and a request fingerprint under `idem:<key>` for 24 h.
- Over the limit: 429 with `Retry-After`. One `get_redis()` decides local or real.
