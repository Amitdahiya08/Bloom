---
title: Trending now, with sorted sets
summary: A leaderboard that updates on every like, ranks millions of posts instantly and lets old activity fade. Redis sorted sets plus hourly buckets do all three.
minutes: 8
---

## Why this matters

"Trending" is the most-viewed shelf in any content app, and "design a leaderboard" or "design trending hashtags" is a favourite system design question. The naive version is a SQL query: count every like and view per post, sort, take ten. That query reads every event ever recorded, on every page load, while thousands of new events arrive each second. Big products keep a running score instead, updated on every event and sorted all the time, and they let yesterday's hits cool down so today's can rise.

## The idea

**A sorted set** is a Redis value that holds unique members, each with a number called its **score**, always kept in order by score. Internally it is a skip list plus a hash, so adding points is O(log N) and reading the top K is O(log N + K), even with millions of members.

| Command | redis-py | Does |
|---|---|---|
| `ZINCRBY key 5 member` | `r.zincrby(key, 5, member)` | add 5 to the member's score (creates it at 0 first) |
| `ZREVRANGE key 0 9 WITHSCORES` | `r.zrevrange(key, 0, 9, withscores=True)` | the 10 highest, highest first |
| `ZUNIONSTORE dest k1 k2 WEIGHTS 1 0.5` | `r.zunionstore(dest, {k1: 1, k2: 0.5})` | add several sets into one, multiplying each set's scores by its weight |

Members are stored as text, so post 7 is stored as `"7"`; convert back with `int()`.

**Points.** A like says more than a view, so Spotlight gives a view 1 point and a like 5.

**Time decay.** A post that got 1,000 likes last week should not beat one getting 50 likes this hour. Spotlight keeps **one sorted set per hour**, a **bucket**: an event at Unix time `at` goes into `spotlight:trending:<at // 3600>`. "Trending now" adds up the last 6 buckets (the **window**), and each hour back counts half as much: weights 1, 0.5, 0.25, 0.125… This is **exponential decay** over a **sliding window**.

```mermaid
flowchart LR
    E[Like at 14:20] -->|ZINCRBY 5| H14[bucket 14:00 x1]
    H13[bucket 13:00 x0.5] --> U[ZUNIONSTORE with weights]
    H14 --> U
    H12[bucket 12:00 x0.25] --> U
    U --> T[ZREVRANGE top 10]
```

Old buckets clean themselves up: give each bucket an `EXPIRE` of 7 hours (the window plus one) every time you write to it.

**Pipelines and MULTI/EXEC.** Every Redis command is a network round trip. A **pipeline** sends several commands in one trip. redis-py pipelines are also **transactions** by default (`MULTI`/`EXEC`): Redis runs the queued commands back to back with nothing from other clients in between. Spotlight builds trending in a temporary key (`ZUNIONSTORE`, then `ZREVRANGE`, then `DELETE`) inside one pipeline, so two requests can never trip over each other's half-built key.

**Testing time.** Scores depend on *when* things happen, so nothing in Spotlight calls `time.time()` directly. The scaffold gave you `spotlight/clock.py` with `now()`. Code calls `clock.now()` at the moment it needs the time; a test replaces it with `mock.patch("spotlight.clock.now", return_value=...)`. Same idea as the salon's clock, in one line.

## See it in code

A quiz game's weekly leaderboard (not your project):

```python
>>> r.zincrby("quiz:scores", 10, "asha")
10.0
>>> r.zincrby("quiz:scores", 30, "mina")
30.0
>>> r.zincrby("quiz:scores", 15, "asha")
25.0
>>> r.zrevrange("quiz:scores", 0, 1, withscores=True)
[('mina', 30.0), ('asha', 25.0)]
>>> r.zrevrank("quiz:scores", "asha")      # 0 is first place
1
```

Two weekly buckets, last week at half weight:

```python
>>> _ = r.zincrby("week:1", 40, "tara"), r.zincrby("week:2", 10, "tara"), r.zincrby("week:2", 25, "zoe")
>>> r.zunionstore("recent", {"week:2": 1.0, "week:1": 0.5})
2
>>> r.zrevrange("recent", 0, -1, withscores=True)
[('tara', 30.0), ('zoe', 25.0)]
```

Tara: 10 × 1 + 40 × 0.5 = 30.

## Clean code corner

**Name the numbers.** A bare `0.5` or `3600` in the middle of a function is a puzzle. Constants at the top of the module say what they mean and are changed in one place.

```python
# Before
weights = {f"t:{int((at - a * 3600) // 3600)}": 0.5**a for a in range(6)}

# After
HOUR = 3600
WINDOW_HOURS = 6
DECAY = 0.5
weights = {bucket_key(at - age * HOUR): DECAY**age for age in range(WINDOW_HOURS)}
```

> [!CLEAN]
> No magic numbers: give every tuning knob a name.

## Interview corner

> [!INTERVIEW]
> "I keep trending in Redis sorted sets, one per hour: each event does a ZINCRBY on the current bucket, and reading trending does a weighted ZUNIONSTORE of the last few buckets, so recent activity counts more, writes are O(log N) and reading the top K never scans the events."

- How would you design a top-10 leaderboard for millions of posts?
- How do you make old activity count less (time decay)? Tumbling vs sliding windows?
- What is a hot key, and what happens when one post gets most of the traffic?

## Remember

- A sorted set keeps members ordered by score: `ZINCRBY` to add, `ZREVRANGE ... WITHSCORES` for the top K.
- Hourly buckets + weighted `ZUNIONSTORE` = a sliding window with exponential decay.
- `EXPIRE` each bucket so old hours delete themselves.
- A pipeline sends many commands in one trip; with MULTI/EXEC they run together, uninterrupted.
- Time comes from `clock.now()`, looked up at call time, so tests can fix it.
