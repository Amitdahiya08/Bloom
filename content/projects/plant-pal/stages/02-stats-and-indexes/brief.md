## What you will build

A room stats page at `/plants/stats/`: for every room, how many plants live there, how many times they were watered, the average amount of water, and the last watering date. The database does all the math in **one** query, written as a service function. Then you add an index for the date column that Plant Pal searches most.

| Piece | Contract |
|---|---|
| `plants/services.py` | `room_stats()` returns every room (including empty ones), ordered by name, each with `plant_count`, `watering_count`, `avg_ml` and `last_watered` |
| One query | evaluating `room_stats()` and reading those four values runs exactly 1 query |
| Page | `/plants/stats/`, URL name `plants:stats`, status 200, shows each room's name and its average ml rounded to a whole number |
| Index | `Watering.Meta.indexes` contains a `models.Index` on `watered_on` |

The template, the table layout and the index name are your choice.

## Steps

1. **The service.** Create `plants/services.py` (views ask services for data, as in Glow Closet). Write `room_stats()` that starts from `Room.objects` and uses `annotate()` with `Count`, `Avg` and `Max` from `django.db.models`. Follow the relations with double underscores: a room's waterings are `"plants__waterings"`, their amounts `"plants__waterings__amount_ml"`.

2. **Look at it in the shell.** Open `uv run python manage.py shell` and try:

   ```python
   from plants.services import room_stats
   for room in room_stats():
       print(room.name, room.plant_count, room.watering_count, room.avg_ml, room.last_watered)
   ```

   Look closely at `plant_count` for a room with more than one plant and several waterings. Too big? The JOIN repeats each plant once per watering. Fix it with `distinct=True`. Run your checks: the service checks should go green.

3. **The page.** Add a `stats` view that renders `plants/stats.html` with `{"rooms": services.room_stats()}`, and `path("stats/", views.stats, name="stats")`. Show a table: room, plants, waterings, average ml (`{{ room.avg_ml|floatformat:0 }}`), last watered. A room with no waterings has `avg_ml` of `None`; show a dash for it. Add a link to the stats page from your plant list. Open http://127.0.0.1:8000/plants/stats/.

4. **The index.** Plant Pal will often ask "which waterings happened since date X?". In `Watering`'s `class Meta`, add:

   ```python
   indexes = [models.Index(fields=["watered_on"], name="watering_date_idx")]
   ```

   Then `makemigrations` and `migrate`. Open the new migration file: it says "Create index". ✿

5. **Prove it with EXPLAIN.** In the shell:

   ```python
   from datetime import date
   print(Watering.objects.filter(watered_on__gte=date(2026, 3, 1)).explain())
   ```

   You should see `SEARCH plants_watering USING INDEX watering_date_idx`. Run your checks.

## Done when

- `room_stats()` in `plants/services.py` returns every room with correct `plant_count`, `watering_count`, `avg_ml` and `last_watered`.
- Empty rooms appear with 0 plants and 0 waterings.
- `room_stats()` runs a single query.
- `/plants/stats/` shows each room with its rounded average ml.
- `Watering` has an index on `watered_on`.

## Try it

- Open http://127.0.0.1:8000/plants/stats/, then add a watering in the admin and reload. The numbers change.
- Add a room with no plants: it shows 0 and 0, not an error.
- Compare plans: `Watering.objects.filter(amount_ml__gte=200).order_by().explain()` prints `SCAN plants_watering` (no index on `amount_ml`), while the `watered_on` filter above uses your index.

## If you get stuck

- **`plant_count` is too big**: two relations are joined in one query, so rows repeat. Use `Count("plants", distinct=True)`.
- **An empty room is missing**: you started from `Plant` or `Watering`. Start from `Room.objects.annotate(...)` so every room is a row.
- **"Cannot resolve keyword"**: check the related names. From a room it is `plants`, from a plant it is `waterings`, so `plants__waterings__amount_ml`.
- **The migrations check fails**: you added the index but did not run `makemigrations`.
