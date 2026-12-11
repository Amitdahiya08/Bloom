## Remember

- **Sorted set**: unique members ordered by score. `ZINCRBY` adds points in O(log N); `ZREVRANGE 0 K-1 WITHSCORES` reads the top K.
- Precompute on write (a running score) so the hot read never scans events.
- **Buckets** per hour + **weighted `ZUNIONSTORE`** = a sliding window with exponential decay. Points: view 1, like 5.
- `EXPIRE` buckets so old data deletes itself and memory stays bounded.
- **Pipeline**: many commands, one round trip; in redis-py also a MULTI/EXEC transaction.
- **202 Accepted**: "taken, will be processed", the honest answer for event ingestion.
- Time comes from `clock.now()`, patched in tests.

## Interview questions

<details><summary>Design a top-10 leaderboard for millions of posts.</summary>

Keep a Redis sorted set keyed by post id with the score as the value. Every like or view does `ZINCRBY` (O(log N)); the top 10 is `ZREVRANGE 0 9 WITHSCORES` (O(log N + 10)). The database stays the source of truth for post details, which I load in one query for the ten ids. For time-based rankings I keep one sorted set per time bucket with an expiry and combine recent buckets with `ZUNIONSTORE`. If one Redis is not enough, I shard by bucket or region and merge the small top-K lists.
</details>

<details><summary>Tumbling window vs sliding window vs decay?</summary>

A tumbling window resets at fixed boundaries ("this hour"): simple, but at 14:00 everything drops to zero. A sliding window always covers "the last N hours", built here by adding the last N hourly buckets, so rankings move smoothly. Decay weights older activity less inside the window (1, 0.5, 0.25…), so a burst right now beats the same burst five hours ago. Another well-known approach scores each post with a formula of votes and age that is computed once on write.
</details>

<details><summary>What is a hot key and how would you handle one?</summary>

A single key that receives a huge share of the traffic, like the current trending bucket or one viral post's counter. One Redis server handles a lot, but a key lives on one shard, so it can become the bottleneck. Fixes: batch increments in the application or a worker and write every second instead of per event, split the key into several sub-keys and sum on read, and cache the computed trending list for a few seconds so reads do not recompute it each time.
</details>

<details><summary>Why answer 202 instead of 201 for an event?</summary>

201 means a resource was created and the response describes it. Event ingestion only promises to process the event; it may be queued and scored a moment later. 202 Accepted says exactly that, and it lets the system move the work to a queue without changing the API.
</details>

## Traps

- Forgetting `EXPIRE`, so every hour since launch stays in Redis forever.
- Off-by-one windows: six buckets are ages 0 to 5.
- Returning Redis members as strings when the API promises integer ids.
- Loading each trending post with its own query (an N+1 on the hottest page you have).
