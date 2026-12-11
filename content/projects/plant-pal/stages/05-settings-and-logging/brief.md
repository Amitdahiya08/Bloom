## What you will build

Make your studio ready for a real server. `SECRET_KEY`, `DEBUG` and the stats cache time come from environment variables (with safe local defaults), a `LOGGING` setup sends Plant Pal's log lines to the terminal, and Plant Pal's code records what it does with a logger instead of `print`.

| Piece | Contract |
|---|---|
| `SECRET_KEY` | the value of `DJANGO_SECRET_KEY` when it is set; a local default otherwise |
| `DEBUG` | `False` when `DJANGO_DEBUG=0`, `True` when it is `1` or not set |
| `PLANTS_STATS_CACHE_SECONDS` | the **number** in `PLANTS_STATS_CACHE_SECONDS`; `60` when not set |
| `LOGGING` | a dict in `studio/settings.py` with a `"plants"` entry under `"loggers"` |
| Reminders | `create_water_reminders()` logs one INFO line per reminder it creates, naming the plant |
| Watering | `water_plant()` logs one INFO line naming the plant |
| No print | no `print(...)` anywhere in the `plants` app (tests files and migrations aside) |

Log message wording, the format and the extra `PLANTS_LOG_LEVEL` variable are your choice.

## Steps

1. **Read the environment.** At the top of `studio/settings.py`, add `import os`. Replace the hard-coded lines:
   - `SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "<keep your current local key here>")`
   - `DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"`
   - `PLANTS_STATS_CACHE_SECONDS = int(os.environ.get("PLANTS_STATS_CACHE_SECONDS", "60"))` (this replaces the line you added in the caching stage)

   Edit only these lines; everything earlier projects added stays. Run your checks: the two settings checks go green.

2. **Configure logging.** At the bottom of `studio/settings.py`, add a `LOGGING` dict like the one in the lesson: `"version": 1`, `"disable_existing_loggers": False`, a `"console"` handler with `logging.StreamHandler`, and a `"plants"` logger that uses it. For nicer lines, add a formatter: `{"format": "{asctime} {levelname} {name}: {message}", "style": "{"}` and point the handler at it with `"formatter": ...`.

3. **Log from the services.** In `plants/services.py`, add `import logging` and, under the imports, `logger = logging.getLogger(__name__)`. Then:
   - in `create_water_reminders`, right after a reminder is really created: `logger.info("Reminder created: water %s on %s", plant.name, today)`
   - in `water_plant`, after saving: an INFO line with the plant's name, the amount and the date.

   Feeling thorough? A `logger.debug(...)` on a stats cache miss is a nice touch; it only shows when the level is DEBUG.

4. **Hunt for print.** Search your `plants` folder for `print(` and replace each one: `logger.info(...)` in app code, `self.stdout.write(...)` in the management command (that is output for the person running it, not a log).

5. **See it.** Run the job and watch your log lines appear above the command's own output:

   ```sh
   uv run python manage.py water_reminders --date 2030-01-01
   ```

   ```text
   2026-06-10 08:00:01,157 INFO plants.services: Reminder created: water Fernanda on 2030-01-01
   2026-06-10 08:00:01,158 INFO plants.services: Reminder created: water Monty on 2030-01-01
   Created 2 reminder(s) for 2030-01-01.
   ```

   Run your checks. ✿

## Done when

- `SECRET_KEY`, `DEBUG` and `PLANTS_STATS_CACHE_SECONDS` come from environment variables, with local defaults (DEBUG on, 60 seconds).
- `settings.LOGGING` configures a `plants` logger.
- Creating a reminder and watering a plant each log an INFO line naming the plant.
- The `plants` app contains no `print()`.

## Try it

- Turn debug off for one run (macOS: `DJANGO_DEBUG=0 uv run python manage.py runserver`; Windows PowerShell: `$env:DJANGO_DEBUG = "0"`, then the command). Open http://127.0.0.1:8000/plants/nope: a plain "Not Found" page instead of Django's yellow debug page. The styling disappears too, because with DEBUG off `runserver` stops serving static files (on real servers a web server does that). Close that terminal (or run `Remove-Item Env:DJANGO_DEBUG` on Windows) to go back.
- Quieter logs: `PLANTS_LOG_LEVEL=WARNING uv run python manage.py water_reminders --date 2030-01-02` prints only the `Created ...` line. Same code, different environment.
- Water a plant from the list page and look at the terminal where your site runs: there is your INFO line.

## If you get stuck

- **`DEBUG` is still True with `DJANGO_DEBUG=0`**: `os.environ.get(...)` returns text, and `"0"` is truthy. Compare: `== "1"`.
- **`PLANTS_STATS_CACHE_SECONDS` is the text "5" instead of 5**: wrap it in `int(...)`.
- **No log lines appear**: check the logger is named with `logging.getLogger(__name__)` inside the `plants` app (so its name starts with `plants`), and that `LOGGING["loggers"]` has a `"plants"` entry with a handler and level INFO.
- **"NameError: name 'os' is not defined"** in settings: add `import os` at the top of `studio/settings.py`.
