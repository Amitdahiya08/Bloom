## What you will build

A `water_reminders` command that finds every thirsty plant and creates one reminder for it for today. Run it twice and nothing doubles. The decision logic lives in a service function, the command is a thin door to it, and the database refuses duplicates.

| Piece | Contract |
|---|---|
| `Reminder` model | `plant` (ForeignKey to Plant, `related_name="reminders"`), `due_on` (DateField), plus a `UniqueConstraint` on `plant` and `due_on` |
| `plants/services.py` | `create_water_reminders(today)` takes a `date`, creates the missing reminders for `today`, and returns how many it created |
| Thirsty rule | never watered, or last watered + interval <= today. Intervals: fern 3 days, tropical 7, succulent 14 |
| Command | `uv run python manage.py water_reminders` with an optional `--date YYYY-MM-DD` (defaults to today); prints `Created N reminder(s) for <date>.` |
| Idempotent | running it again for the same day creates nothing and prints `Created 0 reminder(s) ...` |

A `created_at` field, the admin and the exact wording after the number are up to you.

## Steps

1. **The model.** Add `Reminder` to `plants/models.py` with `plant`, `due_on` and a `created_at = models.DateTimeField(auto_now_add=True)`. In its `Meta`, add `constraints = [models.UniqueConstraint(fields=["plant", "due_on"], name="one_reminder_per_plant_per_day")]`. Make and apply the migration, register it in the admin. Run your checks: the model check goes green.

2. **Who is thirsty?** In `plants/services.py`, add a dict `WATER_EVERY_DAYS = {"fern": 3, "tropical": 7, "succulent": 14}` and a small function `needs_water(plant, today)` that returns `True` when `plant.last_watered()` is `None`, or when `last + timedelta(days=...) <= today`. Try it in the shell on one of your plants with a few different dates.

3. **The service.** Write `create_water_reminders(today)`: loop over `Plant.objects.prefetch_related("waterings")` (no N+1 here either), skip plants that do not need water, and call `Reminder.objects.get_or_create(plant=plant, due_on=today)`. Count only the reminders that were really created, and return that number.

4. **The command.** Create `plants/management/commands/water_reminders.py` (the folders and their `__init__.py` files are already there). Write a `Command(BaseCommand)` with:
   - `add_arguments`: `parser.add_argument("--date", type=date.fromisoformat, help=...)`
   - `handle`: `today = options["date"] or timezone.localdate()`, call your service, then `self.stdout.write(f"Created {created} reminder(s) for {today}.")`

5. **Run it. Twice.**

   ```sh
   uv run python manage.py water_reminders
   uv run python manage.py water_reminders
   ```

   The first run creates reminders, the second says `Created 0 reminder(s)`. Open http://127.0.0.1:8000/admin/ and look at your reminders: one per thirsty plant. ✿ Run your checks.

## Done when

- A `Reminder` model exists with `plant` and `due_on`, and the database refuses two reminders for the same plant and day.
- `create_water_reminders(today)` reminds exactly the thirsty plants and returns how many it created.
- `manage.py water_reminders --date 2026-06-10` creates them and prints `Created N reminder(s) ...`.
- Running it twice for the same day creates no duplicates.
- On a later day, plants that are thirsty again get a new reminder for that day.

## Try it

- Time travel: `uv run python manage.py water_reminders --date 2030-01-01`. Every plant is thirsty by then.
- `uv run python manage.py help water_reminders` shows your `help` text and the `--date` option.
- Want it every morning? On macOS, `crontab -e` and add `0 8 * * * cd /path/to/your/studio && uv run python manage.py water_reminders` (use your real path). On Windows, open Task Scheduler, create a basic task with a daily trigger at 08:00 that runs `uv` with the arguments `run python manage.py water_reminders`, starting in your studio folder. Entirely optional.

## If you get stuck

- **"Unknown command: 'water_reminders'"**: the file must be exactly `plants/management/commands/water_reminders.py`, both folders need an `__init__.py`, and the class must be called `Command`.
- **The second run creates duplicates**: use `get_or_create(plant=plant, due_on=today)`, not `create(...)`. And check the `UniqueConstraint` migration was made and applied.
- **"error: argument --date: invalid fromisoformat value"**: write the date as `2026-06-10` (year, month, day with dashes).
- **The count is wrong on the second run**: `get_or_create` returns `(reminder, created)`. Add 1 only when `created` is `True`.
