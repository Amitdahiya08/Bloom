---
title: Jobs that run on their own
summary: Write a management command, let a scheduler run it every morning, and make it safe to run twice.
minutes: 7
---

## Why this matters

Plant Pal should tell you every morning which plants are thirsty. Nobody clicks a button for that: it has to happen on its own, at 8:00, even while you sleep. Work like this is called a **background job**: sending reminder emails, cleaning old data, building a daily report. Every product company runs hundreds of them, and the first thing a senior engineer asks about one is: "What happens if it runs twice?"

## The idea

You already run Django's built-in jobs: `migrate`, `makemigrations`, `createsuperuser`. Each one is a **management command**, a Python class Django can run from the terminal. You can write your own. Django finds them by folder:

```
plants/
  management/
    __init__.py
    commands/
      __init__.py
      water_reminders.py    ->  uv run python manage.py water_reminders
```

The file holds a class called `Command` that inherits from `BaseCommand`. Django calls its `handle()` method. You talk to the person running it with `self.stdout.write(...)`, and accept options in `add_arguments()`, the same way `argparse` works in plain Python.

**Who presses the button at 8:00?** A **scheduler**: a program whose only job is to start other programs on a timetable. On Linux and macOS servers that is **cron**. You give it one line per job:

```text
0 8 * * * cd /home/you/studio && uv run python manage.py water_reminders
```

The five fields are minute, hour, day of month, month and weekday, so `0 8 * * *` means "at 08:00, every day". On Windows the same role is played by **Task Scheduler** (a daily trigger that runs `uv run python manage.py water_reminders` in your studio folder). In bigger companies you will meet the same idea under other names, such as Kubernetes CronJobs or Celery beat, but the job itself is still "run this code on a timetable".

Now the important part. Jobs **do** run twice. A server restarts mid-run and the scheduler retries. Two servers both have the cron line. A teammate re-runs it by hand "just to be sure". A job that creates duplicate reminders each time is a bug waiting for its day.

So good jobs are **idempotent**: running them twice gives the same result as running them once. Think of a cafe order ticket: if the same ticket number reaches the barista twice, she makes one drink, not two. The ticket number identifies the work.

```mermaid
flowchart LR
    A[Scheduler 08:00] --> B[water_reminders]
    B --> C{Reminder for this plant and day exists?}
    C -->|yes| D[skip]
    C -->|no| E[create it]
```

In Django, `get_or_create(plant=..., due_on=today)` is that check: it returns the existing row, or creates one, and tells you which happened. And because two runs could check at the very same moment, you also put a `UniqueConstraint` on `(plant, due_on)`, so the database itself refuses a duplicate. Your code is the polite check; the constraint is the final guard.

One more habit: **pass "today" in**. If the job calls `date.today()` deep inside, a test can only check today's behaviour. Accept a `--date` option and a `today` parameter instead, and tests (and you, when debugging) can pretend it is any day.

## See it in code

A small idempotent command (not the one you will build) that makes sure some default rooms exist:

```python
# plants/management/commands/ensure_rooms.py
from django.core.management.base import BaseCommand

from plants.models import Room

DEFAULT_ROOMS = ["Bedroom", "Kitchen", "Balcony"]


class Command(BaseCommand):
    help = "Make sure the default rooms exist. Safe to run any number of times."

    def handle(self, *args, **options):
        created = 0
        for name in DEFAULT_ROOMS:
            _, was_created = Room.objects.get_or_create(name=name)
            if was_created:
                created += 1
        self.stdout.write(f"Created {created} room(s).")
```

Run it twice:

```sh
uv run python manage.py ensure_rooms
Created 3 room(s).
uv run python manage.py ensure_rooms
Created 0 room(s).
```

The second run changes nothing. That is idempotency you can see. Tests run commands with `call_command`, and capture what they print:

```python
from io import StringIO
from django.core.management import call_command

out = StringIO()
call_command("ensure_rooms", stdout=out)
assert "Created 3" in out.getvalue()
```

## Clean code corner

**Keep the command thin.** A command is just another door into your app, like a view. The logic belongs in a service function that a view, a test or another job can call too.

```python
# Before: all the logic trapped inside the command
def handle(self, *args, **options):
    for plant in Plant.objects.all():
        ...  # 20 lines deciding and creating reminders

# After: the command reads options, calls the service, reports
def handle(self, *args, **options):
    today = options["date"] or timezone.localdate()
    created = create_water_reminders(today)
    self.stdout.write(f"Created {created} reminder(s) for {today}.")
```

> [!CLEAN]
> Commands and views are doors. Business logic lives in services, so every door shares it.

## Interview corner

> [!INTERVIEW]
> "Scheduled jobs will run twice sooner or later, through retries, overlaps or manual reruns, so I make them idempotent: each piece of work has a natural key, the code checks it with get_or_create, and a unique constraint in the database is the final guard."

- What does idempotent mean, and why does it matter for background jobs?
- How would you run a task every morning at 8:00 in a Django project?
- Two copies of your job start at the same moment. How do you stop duplicate rows?

## Remember

- A management command is a `Command(BaseCommand)` class in `<app>/management/commands/<name>.py`; Django calls `handle()`.
- A scheduler (cron, Windows Task Scheduler) runs it on a timetable. `0 8 * * *` = every day at 08:00.
- Idempotent = running twice gives the same result as once. Jobs must be.
- `get_or_create` is the check; a `UniqueConstraint` is the database's final guard.
- Pass "today" in (`--date`, a `today` parameter) so the job is testable on any day.
