---
title: Settings, secrets and logging
summary: Run the same code on your laptop and on a server by reading settings from the environment, and leave a trail with logging instead of print.
minutes: 7
---

## Why this matters

Right now your `SECRET_KEY` sits in `settings.py` in plain text, and `DEBUG` is always on. The moment that file reaches GitHub, your secret is public, and a server with `DEBUG = True` shows strangers your code and settings on every error page. Meanwhile, when the 8:00 reminder job misbehaves on a server, `print()` lines vanish into nowhere. Professional apps fix both: configuration comes from **outside** the code, and what the app does is recorded with **logging**.

## The idea

**Environment variables** are named text values that your operating system hands to every program it starts. Your laptop and a server can give the *same* code different values: debug on here, off there; a test key here, the real key there. A widely used guide for building web apps, "The Twelve-Factor App", puts it simply: keep config in the environment, not in the code.

Python reads them through `os.environ`, a dict-like object:

```python
import os

os.environ.get("DJANGO_DEBUG", "1")   # the value, or "1" if it is not set
```

Two details matter. Values are always **text**, so `"0"` is a non-empty string and would count as true: compare it (`== "1"`) or convert it (`int(...)`). And the defaults should suit your own machine, while the server sets the real values.

Setting a variable for one command:

```sh
# macOS / Linux (zsh, bash)
DJANGO_DEBUG=0 uv run python manage.py runserver

# Windows PowerShell: set it for this terminal window, then run
$env:DJANGO_DEBUG = "0"
uv run python manage.py runserver
```

**Logging** is Python's built-in way for code to report what it is doing. Instead of `print`, you ask for a **logger** by name and send it messages with a **level**, how important the message is:

| Level | Use it for |
|---|---|
| `DEBUG` | details for when you are hunting a bug |
| `INFO` | normal events worth a record: "reminder created" |
| `WARNING` | something odd, but the app copes |
| `ERROR` | something failed |
| `CRITICAL` | the app cannot go on |

Why is this better than `print`? Each line carries a time, a level and the logger's name. You can turn levels up or down **without changing code** (show DEBUG while debugging, only WARNING on a busy server), and send lines to the terminal, a file or a log service.

Logger names form a family tree by dots. `logging.getLogger(__name__)` inside `plants/services.py` is named `plants.services`, a child of `plants`. Configure `plants` once in `settings.LOGGING`, and every module in the app follows it.

```mermaid
flowchart LR
    A[logger.info in plants.services] --> B[logger plants]
    B --> C{level at least INFO?}
    C -->|yes| D[handler: console]
    C -->|no| E[dropped]
```

## See it in code

A plain Python script (not your build task) with a logger:

```python
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("plants.repotting")


def repot(name: str, pot_cm: int) -> None:
    logger.debug("Checking pot size for %s", name)
    if pot_cm < 10:
        logger.warning("%s needs a bigger pot than %s cm", name, pot_cm)
    logger.info("Repotted %s into a %s cm pot", name, pot_cm)


repot("Monty", 8)
```

```text
WARNING plants.repotting: Monty needs a bigger pot than 8 cm
INFO plants.repotting: Repotted Monty into a 8 cm pot
```

The DEBUG line is missing, because the level is INFO. Notice `%s` with arguments instead of an f-string: the logger fills them in only if the line is actually kept, and log tools can group lines with the same template.

In Django you configure logging with a `LOGGING` dict in settings. The level itself can come from the environment:

```python
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "plants": {"handlers": ["console"], "level": os.environ.get("PLANTS_LOG_LEVEL", "INFO")},
    },
}
```

And tests can check that something was logged with `assertLogs`:

```python
with self.assertLogs("plants", level="INFO") as logs:
    repot("Monty", 8)
self.assertIn("Repotted Monty", logs.output[-1])
```

## Clean code corner

**Fail loudly, and log what happened.** A bare `print` hides problems in output nobody reads; a log line has a level, a source and a time, so the problem can be found.

```python
# Before: silent on a server, no level, no source
print("could not create reminder for", plant.name)

# After: searchable, filterable, and the full error is kept
logger.exception("Could not create reminder for %s", plant.name)
```

`logger.exception(...)` logs at ERROR level and attaches the traceback. Use it inside an `except` block.

> [!CLEAN]
> Config comes from the environment, secrets never live in code, and app code logs instead of printing.

## Interview corner

> [!INTERVIEW]
> "I keep configuration and secrets out of the code, in environment variables, so the same build runs everywhere and nothing secret reaches Git. And I log with levels through named loggers instead of printing, so production behaviour can be traced and the noise tuned without a deploy."

- Why should `SECRET_KEY` and `DEBUG` not be hard-coded in settings?
- What are log levels, and which would you use for "a reminder was sent" and "the payment API timed out"?
- Why is `logger.info("Watered %s", name)` preferred over `print(f"Watered {name}")`?

## Remember

- Environment variables give the same code different settings per machine. Read them with `os.environ.get(name, default)`.
- They are always text: compare (`== "1"`) or convert (`int(...)`).
- Secrets never live in code or Git. Local defaults are fine; servers set the real values.
- `logger = logging.getLogger(__name__)`, then `logger.info(...)`, `logger.warning(...)`, `logger.exception(...)`.
- Levels: DEBUG < INFO < WARNING < ERROR < CRITICAL. Configure them in `settings.LOGGING`; test them with `assertLogs`.
