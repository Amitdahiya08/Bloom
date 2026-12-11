---
title: The N+1 problem
summary: Why a page that loads 1 list can quietly run 101 queries, and the two methods that fix it.
minutes: 7
---

## Why this matters

Your plant list shows each plant with its room. With 3 plants it is instant. With 300 plants it crawls, even though the page looks exactly the same. Nothing is "broken", so nobody notices until users complain. This slow-down has a name, the **N+1 problem**, and it is the most common performance bug in Django apps. Fixing it is everyday backend work, and interviewers love asking about it.

## The idea

A **query** is one question your code sends to the database ("give me all plants"). Each query is a round trip: Django builds SQL, the database reads its data, the answer travels back. One query is cheap. Hundreds of them on one page are not.

Remember how a ForeignKey works: a `Plant` row stores only `room_id`, a number. When your template writes `{{ plant.room.name }}`, Django does not have the room yet, so it quietly asks the database for it right then. Inside a loop, that happens once per plant:

```mermaid
flowchart LR
    A[Page loads] --> B[1 query: all plants]
    B --> C[plant 1: query its room]
    B --> D[plant 2: query its room]
    B --> E[... one query per plant]
```

That is **1** query for the list plus **N** queries for the rooms (N = number of plants): N+1. Django is not being silly. It is being **lazy**: it fetches related data only when you touch it. Lazy is great when you touch one object, and terrible inside a loop.

Django gives you two ways to say "I will need this, fetch it up front":

- **`select_related("room")`** follows a ForeignKey *forwards* (each plant has **one** room). Django adds a SQL **JOIN**, which glues each plant row to its room row, so everything comes back in **1 query**.
- **`prefetch_related("waterings")`** follows a relation *backwards* or a ManyToMany (each plant has **many** waterings). A JOIN would repeat each plant once per watering, so Django runs **1 extra query** for all waterings at once (`WHERE plant_id IN (1, 2, 3, ...)`) and sorts them onto the right plants in Python.

Rule of thumb: **one** related object, `select_related`. **Many** related objects, `prefetch_related`.

One trap: a prefetch only fills `.all()`. If you then write `plant.waterings.order_by("-watered_on").first()`, that is a *new* question, so Django runs a new query per plant and your N+1 is back. Work with `.all()` in Python instead (for example `max(...)` over it).

## See it in code

How do you *see* queries? With `DEBUG = True` (your studio's setting), Django records every query in `connection.queries`. Open the Django shell, a Python prompt with your project loaded:

```sh
uv run python manage.py shell
```

Here the database has 3 waterings, of 2 plants:

```python
>>> from django.db import connection, reset_queries
>>> reset_queries()
>>> for w in Watering.objects.all():
...     print(w.watered_on, w.plant.name)
...
2026-03-04 Monty
2026-03-02 Fernanda
2026-03-01 Monty
>>> len(connection.queries)
4
```

Four queries for three rows: 1 for the waterings, then 1 per watering for its plant. Now ask up front:

```python
>>> reset_queries()
>>> for w in Watering.objects.select_related("plant"):
...     print(w.watered_on, w.plant.name)
...
2026-03-04 Monty
2026-03-02 Fernanda
2026-03-01 Monty
>>> len(connection.queries)
1
```

Print `connection.queries[0]["sql"]` and you will see a single `SELECT ... INNER JOIN "plants_plant" ...`: the plants came along with the waterings.

Going the other way (a room has many plants), prefetch:

```python
>>> reset_queries()
>>> for room in Room.objects.prefetch_related("plants"):
...     print(room.name, [p.name for p in room.plants.all()])
...
Balcony ['Fernanda']
Kitchen ['Monty']
>>> len(connection.queries)
2
```

Seeing it once is good. Making sure it *stays* fixed is better: a test that counts queries. `assertNumQueries` fails if the code inside runs a different number:

```python
from django.test import TestCase


class RoomPageTests(TestCase):
    def test_room_page_query_count(self):
        # ... create a few rooms and plants first ...
        with self.assertNumQueries(2):
            self.client.get("/rooms/")
```

Add ten more plants and the count must stay at 2. If someone later adds `{{ plant.room.name }}` to the template without `select_related`, this test goes red before users ever feel it.

## Clean code corner

**Explicit over implicit.** Lazy loading hides database work behind innocent-looking attribute access. Make the data a page needs visible in one place: the view's query.

```python
# Before: the template decides, invisibly, how many queries run
plants = Plant.objects.all()

# After: the view says exactly what the page needs, up front
plants = Plant.objects.select_related("room").prefetch_related("waterings")
```

> [!CLEAN]
> Load what a page needs in one visible place, the query in the view, not by accident inside a template loop.

## Interview corner

> [!INTERVIEW]
> "N+1 is one query for a list plus one more query per item for its related data. In Django I fix it with select_related for foreign keys (a JOIN) and prefetch_related for reverse and many-to-many relations (one extra IN query), and I lock it in with assertNumQueries."

- What is the N+1 query problem, and how would you find it in a Django app?
- What is the difference between `select_related` and `prefetch_related`?
- How would you stop a fixed N+1 problem from coming back?

## Remember

- N+1 = 1 query for the list + 1 query per item for related data. It grows with your data.
- `select_related` for "one" relations (ForeignKey forwards): one query with a JOIN.
- `prefetch_related` for "many" relations (reverse FK, ManyToMany): one extra query, joined up in Python.
- A prefetch fills `.all()` only. `.filter()`, `.order_by()` or `.first()` on it runs a new query.
- See queries with `connection.queries` (DEBUG on); lock the count in with `assertNumQueries`.
