## Remember

- **Producer → broker → workers**: `task.delay(...)` puts a message on the queue; worker processes run it later. The request answers 202 right away.
- Celery lives in `studio/celery.py`, reads `CELERY_*` settings, and `@shared_task` functions in `tasks.py` attach to it.
- **Eager mode** (`CELERY_TASK_ALWAYS_EAGER`) runs tasks inline: no broker for local work and tests.
- **At-least-once** (`acks_late`) + **idempotent** tasks = an **exactly-once effect**. Unique constraints make inserts idempotent.
- **Fan-out on write**: one row per follower at post time; cheap reads, expensive writes. Celebrities: fan-out on read or a hybrid.
- Queue after commit (`transaction.on_commit`), pass ids not objects, keep tasks thin.
- **Backpressure**: when the queue grows, add workers, limit prefetch, and push back on clients (429/503) rather than accept unbounded work.

## Interview questions

<details><summary>At-most-once, at-least-once, exactly-once: which do you choose?</summary>

At-most-once acknowledges the message before working, so a crash loses it; fine for things like metrics samples. At-least-once acknowledges after the work, so a crash redelivers it and it can run twice; this is the usual choice for anything that matters. Exactly-once delivery cannot be guaranteed across a network, so I build an exactly-once effect: at-least-once delivery plus idempotent consumers, using unique constraints, idempotency keys or "already processed" checks.
</details>

<details><summary>Fan-out on write vs fan-out on read, and the celebrity problem.</summary>

Fan-out on write copies each new post (or notification) into every follower's inbox at write time; reading a feed is a single cheap query. Fan-out on read stores the post once and assembles the feed at read time from everyone the user follows; writes are cheap, reads are expensive. For an account with millions of followers, write fan-out creates millions of rows per post, so products use a hybrid: fan-out on write for normal accounts, and merge celebrity posts in at read time.
</details>

<details><summary>Your task queue keeps growing. What is going on and what do you do?</summary>

Work arrives faster than workers finish it. First measure: queue length, task duration and failure rate. If tasks are slow, find out why (a slow query, an external API). Scale workers horizontally, since they are stateless. Keep prefetch low so one worker does not hoard tasks. Split queues so slow tasks do not block urgent ones. If it is still too much, apply backpressure: rate limit or reject new work at the API (429/503) instead of letting the backlog grow without bound.
</details>

<details><summary>Why not call the slow work directly in the view?</summary>

The user waits for it, the request can hit a timeout, a failure halfway loses the work, and a traffic spike ties up every web process. A queue decouples receiving work from doing it: the API stays fast, workers scale separately, failed tasks retry, and bursts are absorbed by the queue.
</details>

## Traps

- Calling the function directly (`fan_out_new_post(id)`) when you meant `fan_out_new_post.delay(id)`, so nothing goes through the queue.
- Queuing before commit, so the worker cannot find the row yet.
- Passing a model instance to `delay()`; it must be JSON (ids and plain values).
- Assuming a task runs once. With retries and late acks, it may run twice.
