## Remember

- **Redis**: an in-memory key-value server shared by all app servers; keys can expire (TTL). redis-py is the client, fakeredis the in-process stand-in.
- `SET key value NX EX seconds`: store only if absent, with an expiry. First writer wins.
- Idempotency in Redis: `idem:<key>` → fingerprint + status + body, for 24 h. Same key and body: replay. Different body: 422.
- A **fingerprint** is a hash (SHA-256) of the request body, used to spot a reused key.
- Fixed-window rate limit: `INCR` + `EXPIRE NX` in one pipeline; over the limit → 429 + `Retry-After`.
- One `get_redis()` decides local or real; the setting `PAY_REDIS_URL` flips it.
- Redis is a cache: back critical guarantees with a durable record (a unique column) too.

## Interview questions

<details><summary>How would you implement idempotency keys for a payments API?</summary>

The client sends a unique key per operation. The server atomically claims the key (for example `SET NX` in Redis, or an insert into a table with a unique key), runs the operation, and stores the response with a fingerprint of the request, with a TTL such as 24 hours. A retry with the same key and same fingerprint gets the stored response; a different fingerprint gets 422; a request that arrives while the first is still running can get 409 "in progress". For money, the operation itself also carries a durable unique reference so even a lost cache cannot cause a double charge.
</details>

<details><summary>Explain fixed window, sliding window and token bucket rate limiting.</summary>

Fixed window: count requests per clock window (per minute); simple, but allows a burst of 2N across a window boundary. Sliding window: count requests in the last N seconds (with a sorted set of timestamps, or by weighting the previous window), smoother but more work. Token bucket: each client has a bucket that refills at a steady rate up to a capacity; each request takes a token; it allows short bursts but enforces an average rate. All of them are usually kept in Redis so every server shares the counts.
</details>

<details><summary>Why return 429 with Retry-After instead of just failing?</summary>

429 Too Many Requests tells the client the request was fine but it is going too fast, and `Retry-After` says when to try again. Well-behaved clients back off instead of hammering the server, which is a form of backpressure: the system protects itself and tells callers how to cooperate.
</details>

<details><summary>What happens if Redis goes down?</summary>

You choose: fail closed (refuse transfers, safest for money) or fail open (skip rate limiting, keep serving). Idempotency memory may be lost, so a durable unique constraint on the operation (like a unique reference on the ledger journal) must still prevent a double effect. In production Redis is run with replicas and persistence to make this rare.
</details>

## Traps

- Creating a new Redis client (or a new fakeredis) on every call, so nothing is remembered.
- `INCR` without an expiry, so a wallet stays blocked forever.
- Storing the idempotency answer without a fingerprint, so a reused key silently returns the wrong transfer.
- Counting the rate limit per server instead of in shared Redis.
