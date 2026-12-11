## Remember

- A **background job** is work nobody clicks for: reminders, clean-ups, daily reports.
- A **management command** is a `Command(BaseCommand)` class in `<app>/management/commands/<name>.py`. Django calls `handle()`; options come from `add_arguments()`; output goes through `self.stdout.write()`.
- A **scheduler** starts it on a timetable: cron on Linux/macOS (`0 8 * * *` = 08:00 daily), Task Scheduler on Windows.
- **Idempotent**: running twice has the same effect as running once. Jobs will be retried and overlapped, so they must be.
- Give each piece of work a natural key (plant + day), check it with `get_or_create`, and back it with a `UniqueConstraint`.
- Keep the command thin: it parses options and calls a service function.
- Pass "today" in, so tests use fixed dates instead of the real clock.

## Interview questions

<details><summary>What is idempotency, and where does it matter?</summary>

An operation is idempotent if doing it twice has the same effect as doing it once. It matters wherever work can be repeated: scheduled jobs that get retried, message queues that deliver a message twice, a user double-clicking "Pay", HTTP PUT and DELETE. You get it by giving the work an identity (a natural key or an idempotency key) and making a repeat find the existing result instead of creating a new one.
</details>

<details><summary>How would you schedule a daily job for a Django app?</summary>

Write the job as a management command (or a service function wrapped by one), then let a scheduler run it: a cron line on the server, a Kubernetes CronJob, or a task queue's scheduler such as Celery beat. The job itself should be idempotent, log what it did, and finish in a predictable time.
</details>

<details><summary>Two copies of your job run at the same time. What can go wrong and how do you prevent it?</summary>

Both can check "does a reminder exist?" before either has created one, and both create it: a duplicate. The fix is a unique constraint in the database on the natural key, so the second insert fails (`get_or_create` then returns the existing row on retry). For heavier jobs you can also take a lock so only one copy runs at a time.
</details>

<details><summary>Why keep business logic out of the management command?</summary>

The command is only one way in. A view, an API endpoint, a test or another job may need the same logic. In a service function it is reusable and easy to test with plain arguments; inside `handle()` it is tied to the command line.
</details>

## Traps

- Using `create()` in a job and getting duplicates on every rerun.
- Relying on a Python check alone: two runs can race between the check and the insert. Add the constraint.
- Calling `date.today()` deep inside the logic, which makes tests depend on the real date.
- Forgetting the `__init__.py` files in `management/` and `management/commands/`, so Django cannot find the command.
