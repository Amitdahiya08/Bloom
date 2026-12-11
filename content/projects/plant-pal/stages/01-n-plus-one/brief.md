## What you will build

Plant Pal's first page: a list of your plants at `/plants/`, each with its room and the day it was last watered. You will build it the quick way first, *watch* it run one query per plant, then fix it so the page runs the same 2 queries whether you own 2 plants or 2,000.

The tests check exactly this:

| Piece | Contract |
|---|---|
| App | `"plants"` in `INSTALLED_APPS`; `path("plants/", include("plants.urls"))` in `studio/urls.py`; `app_name = "plants"` in `plants/urls.py` |
| `Room` | `name` (CharField) |
| `Plant` | `name` (CharField), `kind` (CharField with choices `"fern"`, `"tropical"`, `"succulent"`), `room` (ForeignKey to Room, `related_name="plants"`) |
| `Watering` | `plant` (ForeignKey to Plant, `related_name="waterings"`), `watered_on` (DateField), `amount_ml` (PositiveIntegerField, `default=250`) |
| Page | `/plants/`, URL name `plants:list`, status 200 |
| On the page | every plant's name and room name, and its newest watering as `YYYY-MM-DD` (or the word `never`) |
| Speed | the page runs the same number of queries for 2 plants and for 12 (2 is the goal) |

Template name, layout and anything else are your choice.

## Steps

1. **Switch the app on.** The `plants` folder is already in your studio. In `studio/settings.py`, add `"plants",` to `INSTALLED_APPS`. Create `plants/urls.py` with `app_name = "plants"` and an empty `urlpatterns = []`, then add `path("plants/", include("plants.urls")),` to `studio/urls.py`. Run `uv run python manage.py check`: it should say no issues.

2. **The models.** In `plants/models.py` write `Room`, `Plant` and `Watering` from the table. For `kind`, use `models.TextChoices` as you did before, with a default of `"tropical"`. Give each model a `__str__`. Then:

   ```sh
   uv run python manage.py makemigrations
   uv run python manage.py migrate
   ```

   Run your checks now: the first check (the models) should already be green. ✿

3. **Admin and some data.** Register the three models in `plants/admin.py`. Start your site, open http://127.0.0.1:8000/admin/ and add two rooms, three plants and a few waterings on different dates. Leave one plant never watered.

4. **The quick version.** In `plants/views.py` write a `plant_list` view that renders `plants/plant_list.html` (in `plants/templates/plants/`) with `Plant.objects.all()`. Wire it up as `path("", views.plant_list, name="list")`. In the template, loop over the plants and show `{{ plant.name }}` and `{{ plant.room.name }}`. Open http://127.0.0.1:8000/plants/: your plants are there.

5. **Last watered.** Add a method to `Plant` that returns the newest `watered_on` date, or `None`. Build it on `self.waterings.all()` (that detail matters in step 7). In the template, call it once with `{% with last=plant.last_watered %}` and show `{{ last|date:"Y-m-d" }}`, or `never` when there is no date.

6. **See the problem.** Run your checks. Three are green, and the speed check tells you how many queries the page ran with 2 plants and with 12. Want to see it yourself? Open `uv run python manage.py shell`, use `reset_queries()`, loop over `Plant.objects.all()` touching `plant.room.name`, then look at `len(connection.queries)`, just like in the lesson.

7. **Fix it.** In the view, add `select_related("room")` (each plant has one room) and `prefetch_related("waterings")` (each plant has many waterings). Run your checks again: the numbers match, and the page runs 2 queries no matter how many plants you add.

## Done when

- The `plants` app is installed and `/plants/` loads.
- `Room`, `Plant` and `Watering` exist with the fields and related names above.
- Each plant shows its name, its room and its newest watering date (`YYYY-MM-DD`), or `never`.
- The page runs the same number of queries for 2 plants and for 12.

## Try it

- Open http://127.0.0.1:8000/plants/ and compare it with what you entered in the admin.
- In the shell, count queries before and after your fix:

  ```python
  from django.db import connection, reset_queries
  reset_queries()
  plants = list(Plant.objects.select_related("room").prefetch_related("waterings"))
  [p.last_watered() for p in plants]
  len(connection.queries)   # 2
  ```

- Add five more plants in the admin. The page should feel exactly the same, because it runs exactly the same 2 queries.

## If you get stuck

- **"no such table: plants_plant"**: you changed models but did not migrate. Run `makemigrations`, then `migrate`.
- **`room.plants` or `plant.waterings` does not exist**: check `related_name="plants"` on `Plant.room` and `related_name="waterings"` on `Watering.plant`, then make migrations again.
- **The query count still grows after adding `prefetch_related`**: your last-watered code probably uses `.order_by(...)`, `.latest(...)` or `.first()` on `waterings`. Those start a new query per plant. Loop over `self.waterings.all()` and take the `max(...)` in Python.
- **The page shows a long date like "March 8, 2026"**: format it with `|date:"Y-m-d"`.
