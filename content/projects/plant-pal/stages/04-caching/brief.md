## What you will build

Put a cache in front of your room stats, and add a "Water now" button to the plant list. Opening the stats page again costs zero queries, and pressing "Water now" clears the cached stats so the page is right the very next time you look.

| Piece | Contract |
|---|---|
| Settings | `CACHES` default backend is `django.core.cache.backends.locmem.LocMemCache`; `PLANTS_STATS_CACHE_SECONDS = 60` |
| `cached_room_stats()` | in `plants/services.py`; returns a **list of dicts**, one per room, with the keys `name`, `plant_count`, `watering_count`, `avg_ml`, `last_watered`. The second call runs 0 queries |
| `water_plant(plant, on, amount_ml=250)` | in `plants/services.py`; saves a `Watering` and makes the next `cached_room_stats()` include it |
| Water URL | `POST /plants/<id>/water/`, URL name `plants:water`; waters the plant today, redirects (302) to `/plants/`. A GET answers 405 |
| Stats page | `/plants/stats/` uses the cached stats |

Keep `room_stats()` as it is: the cache sits in front of it. The cache key and the message after watering are your choice.

## Steps

1. **Settings.** At the bottom of `studio/settings.py` add a `CACHES` dict with a `"default"` entry using `LocMemCache` (any `LOCATION` name, for example `"studio-cache"`), and `PLANTS_STATS_CACHE_SECONDS = 60`. Run your checks: the settings check is green.

2. **The cached read.** In `plants/services.py`, add a constant key such as `STATS_CACHE_KEY = "plants:room-stats:v1"` and write `cached_room_stats()`: try `cache.get(...)`; on a miss, build `list(room_stats().values("name", "plant_count", "watering_count", "avg_ml", "last_watered"))`, `cache.set(...)` it with `timeout=settings.PLANTS_STATS_CACHE_SECONDS`, and return it. (`.values(...)` turns each room into a plain dict, and your annotations come along.)

3. **Use it on the page.** Change the `stats` view to pass `services.cached_room_stats()`. Your template keeps working unchanged, because `{{ room.plant_count }}` reads a dict key just as it reads an attribute. Open http://127.0.0.1:8000/plants/stats/ twice: same page, but the second time the database rests.

4. **The write that forgets.** Add `invalidate_room_stats()` (one line: `cache.delete(STATS_CACHE_KEY)`) and `water_plant(plant, on, amount_ml=250)` that creates the `Watering` and then calls `invalidate_room_stats()`.

5. **The button.** Add a `water` view decorated with `@require_POST`: look up the plant with `get_object_or_404`, call `services.water_plant(plant, on=timezone.localdate())`, add a `messages.success(...)` if you like, and `redirect("plants:list")`. Route it as `path("<int:pk>/water/", views.water, name="water")`. In `plant_list.html`, give each plant a small form with `method="post"`, `{% csrf_token %}` and a "Water now" button.

6. **Watch the invalidation.** Open the stats page, water a plant from the list, open the stats page again: the numbers have moved. ✿ Run your checks.

## Done when

- The default cache is `LocMemCache` and `PLANTS_STATS_CACHE_SECONDS` is set.
- `cached_room_stats()` returns plain dicts, and a second call touches the database 0 times.
- `water_plant()` saves the watering and the next stats include it.
- "Water now" posts to `/plants/<id>/water/`, redirects to `/plants/`, and the stats page shows the change.
- A GET on the water URL changes nothing (405).

## Try it

- Water a plant from the list, then open the stats page: the waterings count and the average move immediately.
- Now add a watering in the **admin** instead and reload the stats page. It does not change for up to 60 seconds. That is the trap from the lesson: the admin does not call `water_plant()`, so only the timeout heals it. (Signals could fix it; the timeout is enough for Plant Pal.)
- In the shell, prove the hit: `from django.db import connection, reset_queries`, then call `cached_room_stats()` twice with `reset_queries()` in between and check `len(connection.queries)`.

## If you get stuck

- **The second call still runs a query**: check you `cache.set(...)` on a miss and that you compare `cache.get(...)` with `is None` (an empty list is a valid cached answer).
- **The stats do not change after watering**: `water_plant()` must call `cache.delete(...)` with exactly the same key you use in `cache.set(...)`. Use the constant in both places.
- **403 when pressing the button**: the form needs `{% csrf_token %}` inside it.
- **405 when pressing the button**: the form must use `method="post"`, and its `action` should be `{% url 'plants:water' plant.pk %}`.
