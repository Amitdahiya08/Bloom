## What you will build

Your last Plant Pal stage, and your graduation into product-ready code. You replace the `WATER_EVERY_DAYS` dict with **watering schedules**: small strategy classes behind one interface. Succulents get a seasonal schedule (they rest in winter), the reminder job asks a schedule instead of doing the math itself, and anyone can pass in a different schedule without touching the job.

| Piece | Contract |
|---|---|
| `plants/schedules.py` | new file |
| `WateringSchedule` | an abstract class (`ABC`) whose only abstract method is `next_watering(last_watered, today) -> date` |
| The promise | every schedule returns `today` when `last_watered` is `None`, and otherwise a date after `last_watered` |
| `EveryNDays(days)` | next watering = `last_watered + days` |
| `SeasonalSchedule(summer_days, winter_days)` | uses `winter_days` when `last_watered` is in November, December, January or February, `summer_days` otherwise |
| `schedule_for(kind)` | returns the schedule for a kind: fern `EveryNDays(3)`, tropical `EveryNDays(7)`, succulent `SeasonalSchedule(summer_days=14, winter_days=28)` |
| `create_water_reminders(today, schedule_for=...)` | gets a new keyword argument `schedule_for` (a function from kind to schedule), defaulting to the real one; a plant is thirsty when its schedule's `next_watering(...)` is on or before `today` |

The command, the views and everything else keep working exactly as before. Extra schedule classes are welcome.

## Steps

1. **The interface.** Create `plants/schedules.py`. Write `WateringSchedule(ABC)` with one method, `next_watering(self, last_watered: date | None, today: date) -> date`, marked `@abstractmethod`, and a docstring stating the promise. Run your checks: the interface check goes green. ✿

2. **The first strategy.** Write `EveryNDays(WateringSchedule)`. Its `__init__` stores `days`; its `next_watering` returns `today` if `last_watered` is `None`, otherwise `last_watered + timedelta(days=self.days)`. Try it in the shell: `EveryNDays(3).next_watering(date(2026, 6, 1), date(2026, 6, 10))` gives `datetime.date(2026, 6, 4)`.

3. **The seasonal strategy.** Write `SeasonalSchedule(WateringSchedule)` with `summer_days` and `winter_days`. Pick the number of days from `last_watered.month`. Keep the same promise for `None`: a strategy that broke it would break Liskov, and the job would misbehave for succulents only.

4. **Pick in one place.** Add a dict `SCHEDULES = {"fern": EveryNDays(3), ...}` and `schedule_for(kind)` that returns `SCHEDULES[kind]`. Adding a plant kind later is one new line here.

5. **Inject it into the job.** In `plants/services.py`, import it as `from .schedules import schedule_for as default_schedule_for`. Change the signature to `create_water_reminders(today, schedule_for=default_schedule_for)`, and decide thirst with `schedule_for(plant.kind).next_watering(plant.last_watered(), today) <= today`. Delete `WATER_EVERY_DAYS`: nothing needs it any more.

6. **Watch the strategy work.** Give a succulent a watering on 20 November, then:

   ```sh
   uv run python manage.py water_reminders --date 2026-12-10
   ```

   Under the old rule (14 days) it would be thirsty; with the seasonal schedule (28 winter days) it rests. Run your checks: every stage of Plant Pal should be green.

## Done when

- `WateringSchedule` is abstract, with `next_watering` as its only abstract method.
- `EveryNDays` and `SeasonalSchedule` inherit from it and keep the same promise for never-watered plants.
- `schedule_for(kind)` returns the right schedule for fern, tropical and succulent.
- The reminder job asks the schedules, so a succulent watered in late November is not reminded on 10 December.
- `create_water_reminders(today, schedule_for=...)` uses whatever schedules you pass in.

## Try it

- In the shell, swap a strategy without editing any file:

  ```python
  from datetime import date
  from plants.schedules import EveryNDays
  from plants.services import create_water_reminders
  create_water_reminders(date(2026, 6, 10), schedule_for=lambda kind: EveryNDays(1))
  ```

  Every plant not already watered on 10 June gets a reminder for that day: you changed the rules from the outside.
- Add an `orchid` kind with `EveryNDays(10)` in `SCHEDULES` (and in the model's choices, with a migration). The job needs no change at all. That is Open/Closed, live.
- Open `plants/tests.py` and write one test of your own for `SeasonalSchedule`, the way you learned in Moodboard.

> [!WIN]
> Look at what you built: a page with no N+1, stats the database computes in one indexed query, a daily job that is safe to run twice, a cache that forgets on time, settings and logs ready for a server, and rules that plug in like batteries. That is the everyday toolkit of a product engineer. When your checks go green here, you are **8 LPA, product-ready**. ♡

## If you get stuck

- **"Can't instantiate abstract class ... with abstract method next_watering"**: your strategy class does not define `next_watering` (check the spelling), or you tried to create `WateringSchedule()` itself.
- **"create_water_reminders() got an unexpected keyword argument 'schedule_for'"**: add the parameter, with the real `schedule_for` as its default.
- **The swap does nothing**: the job must call the `schedule_for` it was given (the parameter), not the imported function directly. Importing it under another name (`default_schedule_for`) avoids the mix-up.
- **Succulents are wrong in winter**: decide the season from `last_watered.month`, not from `today`.
