## Remember

- **Redis**: an in-memory data server that every process shares. Sub-millisecond reads; single commands are atomic.
- **Cache-aside**: read Redis; on a miss, load from the database, `SET` with a TTL, return. The app owns the cache.
- **Invalidation**: delete the key when the data changes. The **TTL** caps how stale anything can get, even if you miss a code path.
- A per-process cache (Django locmem) goes stale across servers; a shared cache does not. That is why Redis appears the moment you scale horizontally.
- `get_redis()` is the one door: a setting picks real Redis or fakeredis, and the client is created once (connection pool).
- Redis stores text: `json.dumps` in, `json.loads` out; `DjangoJSONEncoder` handles dates.
- `ttl()`: positive = seconds left, `-1` = never expires, `-2` = no such key.

## Interview questions

<details><summary>Why Redis instead of an in-process cache?</summary>

An in-process cache lives inside one server process. With several servers behind a load balancer, each has its own copy: invalidating on one server leaves the others stale, and each server misses separately, so the database sees N times the load. Redis is one shared cache: one copy, one invalidation, one miss. It is also fast (in memory), has TTLs built in, and offers data structures like sorted sets and atomic counters that a plain dict cannot share between machines.
</details>

<details><summary>Explain cache-aside, write-through and write-behind.</summary>

Cache-aside (lazy loading): the application reads the cache, and on a miss reads the database and fills the cache; on writes it updates the database and deletes the cache key. Simple and only caches what is read; the first read after a change is slower. Write-through: every write goes to the cache and the database together, so the cache is always warm, at the cost of slower writes and caching things nobody reads. Write-behind (write-back): writes go to the cache and are flushed to the database later in batches; very fast writes, but data can be lost if the cache dies before flushing.
</details>

<details><summary>What is a cache stampede, and how do you prevent it?</summary>

When a popular key expires, hundreds of requests miss at the same moment and all hit the database to rebuild the same value. Fixes: let only one request rebuild while others wait or get the old value (a lock, for example Redis `SET key NX` with a short expiry), refresh hot keys before they expire, or add a little random jitter to TTLs so many keys do not expire together.
</details>

<details><summary>Why delete the cached value on a write instead of updating it?</summary>

Deleting is simpler and safer. Two concurrent writers that each update the cache can finish in the opposite order from their database writes and leave the older value cached. If both just delete, the next reader rebuilds from the database, which holds the truth. The TTL covers any rare leftover race.
</details>

## Traps

- Caching without a TTL: one missed invalidation and the value is wrong forever.
- Creating a new client per call: with fakeredis that forgets everything, with real Redis it opens a new connection every time.
- Reading one key and writing another (a typo in the key name): the cache never hits.
- Caching "not found" by accident, so a creator who signs up a moment later still gets 404.
