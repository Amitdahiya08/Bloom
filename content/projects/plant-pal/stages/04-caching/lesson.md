---
title: Caching, and forgetting on time
summary: Keep a ready answer close by so the database rests, and clear it the moment it goes stale.
minutes: 7
---

## Why this matters

Your stats page asks the database the same question every time anyone opens it, even though the answer changes only when somebody waters a plant. Imagine a popular page opened thousands of times an hour, doing the same work each time. A **cache** keeps the answer ready so most visits skip the database entirely. That is easy. The hard part, and the part interviewers really ask about, is making sure nobody sees an old answer after the data changes.

## The idea

A **cache** is a fast key-value store, like a Python dict that lives outside your function: you put an answer under a name (the **key**), and later get it back by that name. Think of a cafe that pre-makes its most ordered drink: when someone orders it, it is handed over instantly instead of being made from scratch.

The pattern is called **cache-aside** and it has two paths:

```mermaid
flowchart TD
    R[Read stats] --> C{In the cache?}
    C -->|hit| A[Return cached answer]
    C -->|miss| D[Ask the database]
    D --> S[Store it in the cache]
    S --> A
    W[Water a plant] --> X[Save to database]
    X --> Y[Delete the cache key]
```

- **Read path**: look in the cache. Found it (a **hit**)? Return it. Not there (a **miss**)? Ask the database, store the answer, return it.
- **Write path**: after changing the data, delete the cached answer. The next read misses and builds a fresh one. This is **invalidation**: telling the cache its copy is no longer true.

Two safety nets work together. A **timeout** (also called TTL, time to live) makes every entry expire on its own after some seconds, so even a forgotten invalidation heals itself. **Delete on write** makes the common case exact immediately. Use both.

Django has a cache framework with one simple API (`cache.get`, `cache.set`, `cache.delete`) and swappable backends. The **local-memory** backend (`LocMemCache`) keeps entries in the memory of your Python process: nothing to install, perfect for learning and tests. Its limit: each process has its own copy. A real site often runs several processes, and deleting a key in one does not clear the others, so production sites point the same API at a shared cache such as Redis or Memcached. Your code does not change; only the setting does.

What to cache: **plain data**, like lists and dicts. They are simple to store and you know exactly what is inside.

## See it in code

The API in the shell:

```python
>>> from django.core.cache import cache
>>> cache.get("greeting")        # nothing yet: returns None
>>> cache.set("greeting", "hello", timeout=30)
>>> cache.get("greeting")
'hello'
>>> cache.delete("greeting")
>>> cache.get("greeting")        # gone: None again
```

A cached function and its invalidation, here for "how many plants of each kind" (a different question from the one you will cache in the build):

```python
from django.core.cache import cache
from django.db.models import Count

from .models import Plant

KIND_COUNTS_KEY = "plants:kind-counts:v1"


def kind_counts() -> list[dict]:
    counts = cache.get(KIND_COUNTS_KEY)
    if counts is None:  # a miss: do the real work once
        counts = list(Plant.objects.values("kind").annotate(n=Count("id")))
        cache.set(KIND_COUNTS_KEY, counts, timeout=300)
    return counts


def add_plant(name: str, kind: str, room) -> Plant:
    plant = Plant.objects.create(name=name, kind=kind, room=room)
    cache.delete(KIND_COUNTS_KEY)  # the cached counts are now wrong
    return plant
```

Notice the key: an app prefix, a clear name and a version (`v1`). If you ever change the shape of the cached data, bump the version and old entries are simply never read again.

A test can prove the cache works by counting queries:

```python
kind_counts()                      # miss: 1 query
with self.assertNumQueries(0):
    kind_counts()                  # hit: the database is not touched
```

One trap to know: writes that do not go through `add_plant` (for example, editing in the admin) do not delete the key. The timeout is your safety net for those. If that is not good enough, Django **signals** (`post_save`, `post_delete`) can delete the key on every save, wherever it happens.

## Clean code corner

**One place owns the key.** If the key string is typed in five files, one day someone spells it differently and invalidation silently stops working.

```python
# Before: the key is retyped wherever someone needs it
cache.set("kind_counts", counts)        # in services.py
cache.delete("kind-counts")             # in views.py (spot the bug)

# After: one constant, one helper that forgets
KIND_COUNTS_KEY = "plants:kind-counts:v1"

def invalidate_kind_counts() -> None:
    cache.delete(KIND_COUNTS_KEY)
```

> [!CLEAN]
> Name each cache key once, as a constant, and give invalidation its own small function.

## Interview corner

> [!INTERVIEW]
> "I use cache-aside: read from the cache, fall back to the database on a miss and store the result. Every write that changes the data deletes the key, and a TTL is the safety net for writes I did not foresee. In production the cache must be shared, like Redis, or each server keeps its own stale copy."

- How do you keep a cache from serving stale data?
- Why is an in-process (local-memory) cache a problem when you run several servers?
- What would you cache, and what would you never cache?

## Remember

- A cache keeps ready answers under keys: `cache.get`, `cache.set(key, value, timeout=...)`, `cache.delete`.
- Cache-aside: hit returns the cached value; miss asks the database and stores the answer.
- Invalidation: delete the key after every write that changes the data. Add a timeout as a safety net.
- `LocMemCache` lives in one process. Real sites with many processes use a shared cache like Redis.
- Cache plain data with versioned, constant keys, and prove hits with `assertNumQueries(0)`.
