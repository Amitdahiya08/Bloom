---
title: Stats with aggregations, and what an index is
summary: Let the database count, sum and average for you, and learn how an index turns a slow search into a fast one.
minutes: 8
---

## Why this matters

You want a stats page: how many plants per room, how much water each room gets on average, when it last had a drink. You *could* load every watering into Python and add them up in a loop. With a year of waterings that means moving thousands of rows over the wire to compute four numbers. Databases are built to do exactly this math, right next to the data, and send back only the answers.

## The idea

**Aggregation** means turning many rows into one number: a count, a sum, an average, a maximum. Django has two tools for it.

**`aggregate()`** squashes a whole queryset into a single dict:

```python
from django.db.models import Avg, Max, Sum

Watering.objects.aggregate(total=Sum("amount_ml"), avg=Avg("amount_ml"), latest=Max("watered_on"))
# {'total': 650, 'avg': 216.66666666666666, 'latest': datetime.date(2026, 3, 4)}
```

**`annotate()`** computes a number *per object* and attaches it as an extra attribute. In SQL this is `GROUP BY`: "group the rows by plant, then count each group".

```python
from django.db.models import Count

for plant in Plant.objects.annotate(times=Count("waterings")):
    print(plant.name, plant.times)
# Fernanda 1
# Monty 2
```

You can follow relations with double underscores, exactly like in `filter()`: `Count("plants__waterings")` on a Room counts the waterings of all its plants. One important trap: when you count *two* relations in the same query, the JOIN makes rows repeat. A room with 2 plants and 4 waterings becomes 4 joined rows, so a plain `Count("plants")` says 4. `Count("plants", distinct=True)` counts each plant once. You will meet this trap in the build.

Now, speed. When you ask for `Plant.objects.filter(name="Monty")`, how does the database find Monty? Without help it reads **every row** in the table and checks each one. That is called a **full table scan**. Fine for 10 rows, slow for 10 million.

An **index** is a sorted copy of one column (or a few), with a pointer back to each row. Think of a library's card catalogue: to find a book by title, you do not walk every shelf, you flip to the right card in the sorted drawer and it tells you the shelf. The database does the same: it jumps through the sorted index (a structure called a B-tree) in a few steps, even with millions of rows.

```mermaid
flowchart LR
    Q[filter name = Monty] --> S{Index on name?}
    S -->|no| A[SCAN: read every row]
    S -->|yes| B[SEARCH: jump in the sorted index]
    B --> C[read only matching rows]
```

Indexes are not free. Every insert or update must also update each index, and they take disk space. So you add them for columns you often **filter, sort or join on**, not for everything. ForeignKey columns get an index automatically in Django.

## See it in code

Counting per group with `values()` + `annotate()` (one row per kind):

```python
>>> Plant.objects.values("kind").annotate(n=Count("id")).order_by("kind")
<QuerySet [{'kind': 'fern', 'n': 1}, {'kind': 'tropical', 'n': 1}]>
```

You add an index in the model's `Meta`, then make a migration like any other change:

```python
class Plant(models.Model):
    name = models.CharField(max_length=80)
    # ...

    class Meta:
        indexes = [models.Index(fields=["name"], name="plant_name_idx")]
```

Want proof it helps? `.explain()` asks the database *how* it plans to run a query. On SQLite the plan is short and readable. Before the index:

```python
>>> print(Plant.objects.filter(name="Monty").order_by().explain())
2 0 216 SCAN plants_plant
```

After adding the index and migrating:

```python
>>> print(Plant.objects.filter(name="Monty").order_by().explain())
3 0 63 SEARCH plants_plant USING INDEX plant_name_idx (name=?)
```

`SCAN` means "read every row". `SEARCH ... USING INDEX` means "jump straight to the matches". (The `.order_by()` with nothing inside removes the model's default ordering, so the plan shows only the search. The numbers at the start are SQLite's internal ids; ignore them.) Other databases print longer plans, but you look for the same thing: a scan or an index.

## Clean code corner

**Let each layer do what it is best at.** Python is great at logic; the database is great at counting rows. Do not drag rows into Python to do the database's job.

```python
# Before: loads every watering into memory, then counts in Python
total = 0
for watering in Watering.objects.filter(plant__room=room):
    total += 1

# After: the database counts, one small answer comes back
total = Watering.objects.filter(plant__room=room).count()
```

> [!CLEAN]
> Push counting, summing and averaging down to the database. Bring back answers, not raw rows.

## Interview corner

> [!INTERVIEW]
> "An index is a sorted structure, usually a B-tree, that lets the database find rows without scanning the whole table. It speeds up reads on the columns you filter, sort and join on, and costs a little on every write, so I add indexes for real query patterns and check them with EXPLAIN."

- What is a database index and what does it cost?
- What is the difference between `aggregate()` and `annotate()` in Django?
- Why might `Count` return a number that is too big when you annotate two relations, and how do you fix it?

## Remember

- `aggregate()` gives one dict for the whole queryset; `annotate()` adds a number to each object (SQL `GROUP BY`).
- Follow relations with `__`: `Count("plants__waterings")`.
- Counting across two joined relations duplicates rows: use `Count(..., distinct=True)`.
- An index is a sorted lookup (like a card catalogue) that turns a `SCAN` into a `SEARCH`.
- Indexes speed up reads and slow down writes a little. Add them for columns you filter, sort or join on, and check with `.explain()`.
