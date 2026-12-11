---
title: "Read: list and detail pages"
summary: Ask the database for rows with the ORM, and give every entry its own page with a URL like /diary/3/.
minutes: 7
---

## Why this matters

Your entries live in the database, but only the admin can see them. Almost every app you use is built on two pages: a **list** (your Instagram feed, your Swiggy orders) and a **detail** page for one item (one post, one order). Today your diary gets both, so you can read your own entries on your own site.

## The idea

### Asking the database: QuerySets

Every model has a **manager** called `objects`: your doorway to that table. What it gives back is a **QuerySet**, a list-like collection of rows that you can loop over.

| You write | You get |
|---|---|
| `Recipe.objects.all()` | every row |
| `Recipe.objects.order_by("minutes")` | every row, quickest first |
| `Recipe.objects.order_by("-minutes")` | the minus sign flips it: longest first |
| `Recipe.objects.filter(minutes__lt=20)` | only rows that match (`__lt` means "less than") |
| `Recipe.objects.get(pk=1)` | exactly one row, or an error |
| `Recipe.objects.count()` | how many rows |

Behind each line, Django writes the SQL for you. A QuerySet is also **lazy**: it does not touch the database until you actually use the rows (loop over them, print them, count them). So building a query in a view is cheap; the template's `for` loop is where it runs.

### One page per entry: URL parameters

A detail page needs to know *which* entry. The URL carries it: `/recipes/3/` means "recipe number 3". In `urls.py` you mark the changing part with angle brackets:

```python
path("<int:pk>/", views.recipe_detail, name="detail"),
```

`<int:pk>` means "a whole number here, and pass it to the view as an argument called `pk`". Django also converts it from text to an `int` for you.

```mermaid
flowchart LR
  B[GET /recipes/3/] --> U[urls.py matches int pk]
  U --> V[recipe_detail with pk=3]
  V --> Q[get_object_or_404 Recipe pk=3]
  Q --> T[Template shows recipe 3]
  Q --> N[404 page if there is no recipe 3]
```

### When the row does not exist

`Recipe.objects.get(pk=99)` raises `Recipe.DoesNotExist` if there is no such row, and an uncaught error becomes a `500` page: "the server broke". But nothing broke; the visitor asked for something that is not there, which is a `404`. The shortcut `get_object_or_404(Recipe, pk=pk)` returns the row, or sends a proper 404 for you.

### Links without typing paths

In a template, `{% url 'recipes:detail' recipe.pk %}` builds the path `/recipes/3/` from the URL's **name**. If you ever move the page to a new path, every link follows automatically.

## See it in code

In the shell (`uv run python manage.py shell`) with three recipes saved:

```python
>>> from recipes.models import Recipe
>>> Recipe.objects.all()
<QuerySet [<Recipe: Mango lassi>, <Recipe: Pav bhaji>, <Recipe: Poha>]>
>>> Recipe.objects.order_by("minutes")
<QuerySet [<Recipe: Mango lassi>, <Recipe: Poha>, <Recipe: Pav bhaji>]>
>>> Recipe.objects.filter(minutes__lt=20)
<QuerySet [<Recipe: Mango lassi>, <Recipe: Poha>]>
>>> Recipe.objects.get(pk=99)
Traceback (most recent call last):
  ...
recipes.models.Recipe.DoesNotExist: Recipe matching query does not exist.
```

The two views in `recipes/views.py`:

```python
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from recipes.models import Recipe


def recipe_list(request: HttpRequest) -> HttpResponse:
    recipes = Recipe.objects.order_by("minutes")  # quickest first
    return render(request, "recipes/recipe_list.html", {"recipes": recipes})


def recipe_detail(request: HttpRequest, pk: int) -> HttpResponse:
    recipe = get_object_or_404(Recipe, pk=pk)
    return render(request, "recipes/recipe_detail.html", {"recipe": recipe})
```

And the list template links each name to its page:

```html
{% for recipe in recipes %}
  <li><a href="{% url 'recipes:detail' recipe.pk %}">{{ recipe.name }}</a> ({{ recipe.minutes }} min)</li>
{% endfor %}
```

## Clean code corner

**DRY** stands for "Don't Repeat Yourself": every piece of knowledge should live in one place. A path typed into twenty templates is the same fact twenty times, and changing it means hunting down every copy.

```html
<!-- Before: the path is copied into every template -->
<a href="/recipes/{{ recipe.pk }}/">{{ recipe.name }}</a>

<!-- After: urls.py owns the path, templates ask for it by name -->
<a href="{% url 'recipes:detail' recipe.pk %}">{{ recipe.name }}</a>
```

In Python code the same idea is `reverse("recipes:detail", args=[3])` or `redirect("recipes:detail", pk=3)`, which you meet next stage.

> [!CLEAN]
> Don't Repeat Yourself: refer to URLs by name, so each path is written exactly once, in urls.py.

## Interview corner

> [!INTERVIEW]
> "QuerySets are lazy: building one costs nothing, and Django runs the SQL only when the rows are actually used."

Questions you may hear:

- What is the difference between `get()` and `filter()` in the Django ORM?
- What does it mean that QuerySets are lazy?
- When should a page return 404, and when is it a 500?

## Remember

- `Model.objects` gives QuerySets: `all()`, `filter()`, `order_by("-field")`, `count()`; `get()` returns one row or raises.
- QuerySets are lazy: the SQL runs when you loop, print or count.
- `<int:pk>` in a path passes a number to the view as `pk`.
- `get_object_or_404` turns "no such row" into a proper 404 page instead of a crash.
- `{% url 'app:name' arg %}` builds links from URL names: DRY.
