---
title: Your first model
summary: Give your diary a memory. A model describes your data, a migration saves its shape, and the admin lets you see it.
minutes: 8
---

## Why this matters

Right now your diary forgets everything: a Python list disappears when the server stops. Real apps keep data in a **database**, a program built to store information safely and find it fast. Today your diary gets one, and you write your first entries in Django's admin. Designing what a database stores is one of the most important skills a backend engineer has.

## The idea

### Tables, rows and columns

A database stores data in **tables**, like a spreadsheet. Each **column** is one kind of information (title, body, mood) and each **row** is one thing (one diary entry). Your studio uses **SQLite**, a whole database in one file, `db.sqlite3`, with nothing to install.

### A model is a table written in Python

Databases speak their own language, **SQL**. Django lets you skip it with an **ORM** (object-relational mapper): you describe a table as a Python class, and Django translates.

- The class is the table: `class Recipe(models.Model)`.
- Each **field** is a column: `name = models.CharField(max_length=80)`.
- Each object is a row: `Recipe.objects.create(name="Poha", ...)`.

Common field types: `CharField` (short text, with a `max_length` limit), `TextField` (long text), `IntegerField` / `PositiveIntegerField` (whole numbers), `DateTimeField` (a moment in time). Django also adds an `id` column for you, a number that is unique for every row. You will often see it called `pk`, the **primary key**.

### Migrations: saving the shape of your data

Your class describes the shape you *want*. The database file still has the old shape. A **migration** is a small Python file that records one change of shape, like "create the table Recipe with these columns". Two commands:

```mermaid
flowchart LR
  M[You edit models.py] --> MK[makemigrations writes a migration file]
  MK --> MG[migrate applies it to db.sqlite3]
  MG --> D[(The database has the new shape)]
```

1. `makemigrations`: Django compares your models with the migrations so far and writes a new file for the difference.
2. `migrate`: Django runs the files the database has not seen yet.

Migration files are part of your code. Teammates run `migrate` and their database gets the same shape as yours. That is how a whole team changes a database safely.

### The admin: a free control panel

Django ships with an **admin** site at `/admin/` where you can add, edit and delete rows. You register a model once and Django builds the pages. You log in with a **superuser**, an account allowed to do everything.

## See it in code

The recipes app gets a `Recipe` model in `recipes/models.py`:

```python
from django.db import models


class Recipe(models.Model):
    name = models.CharField(max_length=80)
    steps = models.TextField()
    minutes = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.name
```

`auto_now_add=True` fills `created_at` automatically the moment a row is first saved. `__str__` is the Python method you may know from classes: it decides how an object prints. Without it, the admin lists rows as `Recipe object (1)`.

Save the shape, then apply it:

```sh
uv run python manage.py makemigrations
```

```text
Migrations for 'recipes':
  recipes/migrations/0001_initial.py
    + Create model Recipe
```

```sh
uv run python manage.py migrate
```

```text
Running migrations:
  Applying recipes.0001_initial... OK
```

Register it in `recipes/admin.py`:

```python
from django.contrib import admin

from recipes.models import Recipe

admin.site.register(Recipe)
```

You can also talk to the database straight from Python with `uv run python manage.py shell`:

```python
>>> from recipes.models import Recipe
>>> r = Recipe.objects.create(name="Mango lassi", steps="Blend everything.", minutes=5)
>>> r.pk
1
>>> print(r)
Mango lassi
```

## Clean code corner

When only a few values are allowed, like moods, do not scatter loose strings through your code. One typo (`"hapy"`) and a bug hides for weeks. Name the allowed values once with `TextChoices`, a Django class made for this:

```python
# Before: magic strings, easy to mistype
level = models.CharField(max_length=10)  # "easy" or "medium", hopefully

# After: one source of truth
class Level(models.TextChoices):
    EASY = "easy", "Easy"      # value stored in the database, label people see
    MEDIUM = "medium", "Medium"

level = models.CharField(max_length=10, choices=Level.choices, default=Level.EASY)
```

Now forms and the admin show a dropdown and refuse anything not on the list, and your code says `Level.EASY` instead of a loose string.

> [!CLEAN]
> Write each fact once. When a list of allowed values lives in one place, every other part of the code asks that place.

## Interview corner

> [!INTERVIEW]
> "A model describes a table; makemigrations records a change to it as a migration file, which goes into version control, and migrate applies it, so every database ends up with the same schema."

Questions you may hear:

- What is an ORM? What are its advantages and drawbacks?
- What is a migration, and why do you commit migration files?
- What is a primary key?

## Remember

- A model class is a table, a field is a column, an object is a row.
- `makemigrations` writes down a change in shape; `migrate` applies it to the database.
- Run both every time you change `models.py`.
- `__str__` decides how a row is shown; `TextChoices` keeps allowed values in one place.
- Register a model in `admin.py` to manage it at `/admin/`.
