## What you will build

Spotlight's background workers. Events are handed to a Celery task instead of being scored inside the request, and publishing a post fans out one notification to every follower in another task, queued after commit and safe to run twice. Followers read their notifications from a new endpoint.

| Piece | Contract |
|---|---|
| `studio/celery.py` | `app = Celery("studio")`, configured with `app.config_from_object("django.conf:settings", namespace="CELERY")` and `app.autodiscover_tasks()`; `studio/__init__.py` imports it |
| `studio/settings.py` | `CELERY_BROKER_URL = SPOTLIGHT_REDIS_URL or "memory://"`; `CELERY_TASK_ALWAYS_EAGER` = `True` unless the env var `SPOTLIGHT_CELERY_EAGER` is `"0"`; `CELERY_TASK_EAGER_PROPAGATES = True`; `CELERY_TASK_ACKS_LATE = True`; `CELERY_WORKER_PREFETCH_MULTIPLIER = 1` |
| `Follow` | `follower` (FK `Creator`, `related_name="following"`), `creator` (FK `Creator`, `related_name="followers"`); unique together |
| `Notification` | `recipient` (FK `Creator`, `related_name="notifications"`), `post` (FK `Post`), `created_at`; newest first; unique (`recipient`, `post`) |
| `spotlight/tasks.py` | `process_event(post_id, kind, at)` scores the event (as `record_event` did); `fan_out_new_post(post_id) -> int` creates one notification per follower and returns the number of followers. Both `@shared_task` |
| Events endpoint | same contract (202), but now calls `tasks.process_event.delay(post.id, kind, clock.now())` |
| Publishing a post | after saving, queues `fan_out_new_post.delay(post.id)` with `transaction.on_commit` |
| `GET /api/spotlight/creators/<handle>/notifications/` (`spotlight:creator-notifications`) | a list, newest first: `[{"id", "post_id", "post_title", "creator", "created_at"}]` (`creator` = who posted) |

## Steps

1. **The Celery app.** Create `studio/celery.py` (5 lines, see the table) and make `studio/__init__.py`:

   ```python
   from studio.celery import app as celery_app

   __all__ = ("celery_app",)
   ```

   Add the `CELERY_*` settings at the bottom of `studio/settings.py`. Run your checks: the Celery app check goes green. ✿

2. **Models.** `Follow` and `Notification` with their `UniqueConstraint`s, then `makemigrations` and `migrate`. Register them in the admin and make Tara follow Mina there.

3. **The fan-out rule.** In `spotlight/services.py`, `notify_followers(post_id) -> int`: load the post, find its creator's followers, `Notification.objects.bulk_create([...], ignore_conflicts=True)`, return how many followers there are. And `notifications_for(handle)` that returns the list from the table (`select_related("post__creator")` keeps it to one query).

4. **Tasks.** In `spotlight/tasks.py`, two thin `@shared_task` functions that call `services.record_event` and `services.notify_followers`. Give `process_event` `autoretry_for=(redis.ConnectionError,), retry_backoff=True, max_retries=5`: if Redis blips, it tries again.

5. **Hand work to the queue.** In `views.py`, the events action calls `tasks.process_event.delay(...)` instead of the service. In `perform_create`, after `publish_post`, add `transaction.on_commit(lambda: tasks.fan_out_new_post.delay(post.id))`.

6. **Read notifications.** An `@action(detail=True)` called `notifications` on `CreatorViewSet` that answers `services.notifications_for(handle)` (404 for an unknown handle). Run your checks. ✿

## Done when

- `studio.celery.app` is a Celery app reading `CELERY_TASK_ALWAYS_EAGER = True` from settings.
- A duplicate follow is refused by the database.
- `process_event.delay(post_id, "like", at)` puts the post on the board; the events endpoint calls it with `clock.now()`.
- Publishing a post registers an on-commit callback, and every follower (only followers) gets one notification.
- Running `fan_out_new_post` twice still leaves one notification per follower, and it returns the follower count.
- The notifications endpoint lists `post_title` and `creator`, newest first.

## Try it

In the admin, make Tara follow Mina. Publish a post as Mina at http://127.0.0.1:8000/api/spotlight/posts/, then open http://127.0.0.1:8000/api/spotlight/creators/tara/notifications/. In eager mode the task ran inside your request, so the notification is already there.

## If you get stuck

- **`Received unregistered task` or tasks not found by a worker**: `studio/__init__.py` must import the Celery app, and the file must be called `tasks.py`.
- **The fan-out check finds no on-commit callback**: you called `delay()` directly. Wrap it: `transaction.on_commit(lambda: tasks.fan_out_new_post.delay(post.id))`.
- **`IntegrityError` on the second fan-out**: add `ignore_conflicts=True` to `bulk_create`.
- **`kombu.exceptions.OperationalError` / connection refused**: eager mode is off and no broker is running. Unset `SPOTLIGHT_CELERY_EAGER` or start Redis (see Run it for real).

## Run it for real

Optional, never needed for the checks. Start Redis (`docker run --name spotlight-redis -p 6379:6379 -d redis:7-alpine`) and, in **two** terminals in your studio folder, set the same two variables (macOS: `export SPOTLIGHT_REDIS_URL=redis://localhost:6379/0` and `export SPOTLIGHT_CELERY_EAGER=0`; Windows PowerShell: `$env:SPOTLIGHT_REDIS_URL = "redis://localhost:6379/0"` and `$env:SPOTLIGHT_CELERY_EAGER = "0"`). Then:

```sh
uv run python manage.py runserver                  # terminal 1: the web server (the producer)
uv run celery -A studio worker --loglevel=INFO     # terminal 2: the worker (the consumer)
```

On Windows, start the worker with `--pool=solo` (`uv run celery -A studio worker --loglevel=INFO --pool=solo`): Celery's default process pool does not support Windows. Post an event and watch the worker's terminal print `Task spotlight.tasks.process_event[...] succeeded`. Stop the worker, post a few events, start it again: the queued events are processed then. That is a queue absorbing a burst.
