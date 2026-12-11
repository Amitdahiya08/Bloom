---
title: Background workers with Celery
summary: Requests should answer in milliseconds. Slow work, like scoring events or notifying ten thousand followers, goes on a queue for background workers.
minutes: 9
---

## Why this matters

When Mina posts a reel, each of her followers should get a notification. With 20 followers you could write 20 rows inside the request. With 200,000, the request would take minutes and the app would time out. The same goes for events: a viral reel can bring thousands of likes a second, and the request that receives a like should answer instantly, not wait for every bit of scoring to finish. Every large product splits work into "answer now" and "do soon", and the "do soon" half runs on **background workers** fed by a **queue**.

## The idea

A **message queue** is a waiting line of jobs. A **producer** (your view) puts a message on it: "run `fan_out_new_post` with post 42". A **broker** (Redis or RabbitMQ) stores the line. **Workers**, separate processes you can run on many machines, take messages off and do the work. The view answers right away; the work happens a moment later.

**Celery** is the standard Python tool for this. You mark a function as a **task**, and calling `task.delay(args)` sends a message instead of running it:

```mermaid
flowchart LR
    V[View] -->|delay| B[(Broker: Redis)]
    B --> W1[Worker 1]
    B --> W2[Worker 2]
    W1 --> D[(Database)]
    W2 --> D
```

**Configured from Django settings.** The Celery app lives in `studio/celery.py` and reads every setting whose name starts with `CELERY_` from `studio/settings.py`. `studio/__init__.py` imports it, so it loads whenever Django does. Tasks live in each app's `tasks.py` with `@shared_task`, which attaches them to whichever Celery app is running.

**The local switch.** With `CELERY_TASK_ALWAYS_EAGER = True`, `delay()` runs the task immediately, in the same process, and no broker or worker is needed. That is the default on your machine and in Bloom's checks. Set `SPOTLIGHT_CELERY_EAGER=0` and a Redis URL, start a worker, and the same code goes through a real queue.

**Delivery guarantees**, the vocabulary interviewers love:
- **At-most-once**: the worker removes the message, then works. If it crashes halfway, the job is lost.
- **At-least-once**: the worker removes the message only after it finishes (`CELERY_TASK_ACKS_LATE = True`, "acknowledge late"). A crash means the job runs again, so it can run **twice**.
- **Exactly-once** delivery is not something a network can promise. What you build is an **exactly-once effect**: at-least-once delivery plus an **idempotent** task, one that gives the same result when run twice. Spotlight's fan-out is idempotent through a unique constraint on (recipient, post) and `bulk_create(..., ignore_conflicts=True)`: the second run inserts nothing new.

**Fan-out on write vs fan-out on read.** Spotlight writes one notification per follower when a post is published: **fan-out on write**. Reading notifications is then one cheap query. The opposite, **fan-out on read**, stores the post once and gathers posts from everyone you follow when you open the app. Write is fast for normal accounts; for a celebrity with ten million followers it means ten million rows per post, so big products use a **hybrid**: fan-out on write for most accounts, on read for the giant ones.

**Queue after commit.** If the view queues the task before the post is committed, a fast worker can look for a post that does not exist yet. `transaction.on_commit(lambda: task.delay(post.id))` waits until the data is saved, the same move as the salon's emails.

**Backpressure** is how a system pushes back when work arrives faster than it can be done: the queue grows. Workers take one task at a time (`CELERY_WORKER_PREFETCH_MULTIPLIER = 1`), you watch the queue length, add workers when it grows, and when it is far too long, the API can slow clients down with a 429 or 503 instead of accepting work it cannot finish.

## See it in code

A shop sends a welcome email after sign-up (not your project):

```python
# shop/tasks.py
from celery import shared_task
from django.core.mail import send_mail


@shared_task(autoretry_for=(ConnectionError,), retry_backoff=True, max_retries=5)
def send_welcome(email: str) -> str:
    send_mail("Welcome!", "Glad you are here.", None, [email])
    return email
```

```python
# shop/views.py, inside the sign-up view
transaction.on_commit(lambda: tasks.send_welcome.delay(user.email))
```

```sh
>>> from shop.tasks import send_welcome
>>> result = send_welcome.delay("mina@example.com")   # eager: runs right now
>>> result.get()
'mina@example.com'
```

`autoretry_for` retries the task when the mail server is unreachable, waiting longer each time (`retry_backoff`), at most 5 times. Pass ids and plain values to tasks, never model objects: the message is JSON, and the worker should load fresh data.

## Clean code corner

**Tasks are thin, like views.** A task is a delivery mechanism, just like a view. It calls a service function and nothing else, so the rule is testable without Celery and reusable from a management command.

```python
# Before: the rule is trapped inside the task
@shared_task
def fan_out_new_post(post_id):
    post = Post.objects.get(pk=post_id)
    for follow in Follow.objects.filter(creator=post.creator): ...

# After
@shared_task
def fan_out_new_post(post_id: int) -> int:
    return services.notify_followers(post_id)
```

> [!CLEAN]
> Views and tasks deliver; services decide.

## Interview corner

> [!INTERVIEW]
> "Slow work goes on a queue: the request enqueues a Celery task after commit and answers 202, workers process it at-least-once with late acks, and every task is idempotent, so a retry has an exactly-once effect."

- At-most-once, at-least-once, exactly-once: what does each mean, and which do you pick?
- Fan-out on write vs fan-out on read. What about an account with ten million followers?
- Your queue keeps growing. What is happening and what do you do?

## Remember

- Producer → broker → workers. `task.delay(...)` sends a message; a worker runs it later.
- Celery reads `CELERY_*` settings; eager mode runs tasks inline for local work and tests.
- At-least-once (late acks) + idempotent tasks = an exactly-once effect.
- Fan-out on write: cheap reads, expensive writes; celebrities need a hybrid.
- Queue tasks with `transaction.on_commit`, and pass ids, not objects.
