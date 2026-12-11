## Remember

- A **cache** stores ready answers under **keys**, so repeated reads skip slow work.
- Django's API: `cache.get(key)` (None on a miss), `cache.set(key, value, timeout=seconds)`, `cache.delete(key)`.
- **Cache-aside**: on a hit, return the cached value; on a miss, compute, store, return.
- **Invalidation**: delete the key right after every write that changes the data. A **timeout (TTL)** is the safety net for writes you did not foresee.
- `LocMemCache` lives inside one process. Several processes or servers need a shared cache (Redis, Memcached); only the setting changes.
- Cache plain data (lists, dicts). Keep each key in one constant, with a version suffix.
- Prove a hit in tests with `assertNumQueries(0)`.

## Interview questions

<details><summary>How do you keep cached data from going stale?</summary>

Two layers. First, invalidate on write: every code path that changes the underlying data deletes (or updates) the cache key right after the change, ideally in one service function so no path forgets. Second, give every entry a TTL so anything missed heals after a bounded time. For data that must never be wrong (like a payment balance), do not cache it, or read it from the database when correctness matters.
</details>

<details><summary>Delete the key on write, or update it with the new value?</summary>

Deleting is simpler and safer: the next read rebuilds the value from the source of truth. Updating in place risks writing a value computed from a stale read, especially when two writes race. Most teams delete and let the next read repopulate.
</details>

<details><summary>Why is a local-memory cache a problem in production?</summary>

Each process has its own copy. With several processes or servers, a write handled by one only invalidates that one's cache; the others keep serving the old value until it expires, and users see different answers depending on which server they hit. A shared cache like Redis gives every process the same view.
</details>

<details><summary>What is a cache stampede?</summary>

When a popular key expires or is deleted, many requests miss at the same moment and all hit the database together. Fixes include letting only one request rebuild the value (a short lock), refreshing popular keys a little before they expire, and adding small random variation to TTLs so keys do not all expire at once.
</details>

## Traps

- Forgetting to invalidate on one of the write paths (admin, a script, an API) and serving stale data.
- Using different spellings of the key for `set` and `delete`.
- Treating a cached empty list as a miss with `if not value`, which defeats the cache.
- Caching per-user or private data under a shared key, so one user sees another user's data.
