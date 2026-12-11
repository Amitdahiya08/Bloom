---
title: Filter and search
summary: Read the query string from the URL and turn it into database filters with filter(), icontains, Q objects and exclude().
minutes: 8
---

## Why this matters

Once your closet has sixty things in it, scrolling stops working. You want "everything pink", or "anything with dress in the name", in one click. Every shop, every inbox and every search box you have used works this way: the page reads what you asked for from the URL and asks the database for just those rows.

## The idea

### The query string

Look at this URL:

```text
/closet/items/?color=pink&q=dress
```

Everything after the `?` is the **query string**: extra information for the page, written as `key=value` pairs joined by `&`. Here: `color` is `pink` and `q` is `dress`. The path (`/closet/items/`) says *which page*; the query string says *what you want to see on it*.

You almost never type query strings by hand. A form with `method="get"` builds one from its inputs: an input called `color` becomes `color=...` in the URL. That is why search results can be bookmarked and shared.

In the view, Django hands you the pairs in `request.GET`, which works like a dictionary:

```python
color = request.GET.get("color", "")   # "pink", or "" when it is missing
```

Two things to know: the values are always **text** (strings), and a missing key should not crash your page, so use `.get()` with a default.

### Asking the database for less

You know `Item.objects.all()`. A **QuerySet** (what `objects.all()` gives you) has more methods, and each returns a new, narrower QuerySet:

| You write | You get |
|---|---|
| `.filter(color="pink")` | rows where color is exactly "pink" |
| `.filter(color__iexact="Pink")` | same, ignoring capital letters |
| `.filter(name__icontains="dress")` | name contains "dress", any capitals |
| `.filter(category__name="Shoes")` | follow the foreign key, then compare the category's name |
| `.exclude(in_laundry=True)` | every row *except* those |

The double underscore `__` is Django's way to say "and then". `name__icontains` means "the name field, then the icontains test". `category__name` means "the category, then its name". Those tests (`iexact`, `icontains`, and friends like `gt` for "greater than") are called **lookups**.

### Lazy and chainable

A QuerySet is **lazy**: building it does not touch the database. Django waits until you actually need the rows (a `for` loop in your template), then runs one query. So you can build it step by step, and only add a filter when the visitor asked for one:

```mermaid
flowchart LR
    A["Browser asks for /closet/items/?color=pink"] --> B["View reads request.GET"]
    B --> C["Start: every item"]
    C --> D{"color given?"}
    D -- yes --> E["add .filter for color"]
    D -- no --> F["Template loops over items"]
    E --> F
    F --> G["Django runs ONE query"]
```

### OR with Q objects

Commas inside `filter()` mean AND: `filter(color="pink", name__icontains="dress")` needs both. For OR, wrap each condition in a `Q` object and join them with `|` (the "or" bar):

```python
from django.db.models import Q

Item.objects.filter(Q(name__icontains="shoe") | Q(category__name__icontains="shoe"))
```

That finds "Shoe Bag" (by name) *and* everything in the Shoes category.

## See it in code

The recipe book again, with four recipes and an `is_spicy` field. In the shell:

```python
>>> from django.db.models import Q
>>> Recipe.objects.filter(title__icontains="PASTA")
<QuerySet [<Recipe: Pesto Pasta>, <Recipe: Pasta Masala>]>
>>> Recipe.objects.filter(cuisine__name="Indian")
<QuerySet [<Recipe: Paneer Tikka>, <Recipe: Pasta Masala>]>
>>> Recipe.objects.filter(Q(title__icontains="tikka") | Q(cuisine__name__icontains="ital"))
<QuerySet [<Recipe: Pesto Pasta>, <Recipe: Margherita Pizza>, <Recipe: Paneer Tikka>]>
>>> Recipe.objects.exclude(is_spicy=True)
<QuerySet [<Recipe: Pesto Pasta>, <Recipe: Margherita Pizza>]>
```

Curious what Django sends to the database? Print the query:

```python
>>> print(Recipe.objects.filter(title__icontains="pasta").exclude(is_spicy=True).query)
SELECT ... FROM "kitchen_recipe" WHERE ("kitchen_recipe"."title" LIKE %pasta% ESCAPE '\'
AND NOT ("kitchen_recipe"."is_spicy"))
```

Your Python became SQL, the language databases speak. One query, however many filters you chained.

And a view that uses it:

```python
def recipe_list(request):
    query = request.GET.get("q", "").strip()
    recipes = Recipe.objects.all()
    if query:
        recipes = recipes.filter(title__icontains=query)
    return render(request, "kitchen/recipe_list.html", {"recipes": recipes, "query": query})
```

## Clean code corner

When there are several optional filters, it is tempting to write one branch for every combination. That grows fast: two filters need four branches, three need eight.

```python
# Before: a branch for every combination
if color and query:
    items = Item.objects.filter(color__iexact=color, name__icontains=query)
elif color:
    items = Item.objects.filter(color__iexact=color)
elif query:
    items = Item.objects.filter(name__icontains=query)
else:
    items = Item.objects.all()

# After: start wide, narrow one step at a time
items = Item.objects.all()
if color:
    items = items.filter(color__iexact=color)
if query:
    items = items.filter(name__icontains=query)
```

Adding a third filter to the "after" version is two lines, not four more branches.

> [!CLEAN]
> Build in small steps: one `if`, one filter. Each new option should add a line, not multiply branches.

## Interview corner

> [!INTERVIEW]
> "QuerySets are lazy: I chain filters step by step and Django runs a single SQL query only when the results are actually used."

Questions you may hear:

- What does it mean that Django QuerySets are lazy? Why is that useful?
- How do you write an OR condition with the Django ORM?
- Is it safe to pass text from a search box into `filter()`? What about SQL injection?

## Remember

- The query string is the `?key=value&key=value` part of a URL. A `method="get"` form builds it.
- `request.GET.get("q", "")` reads one value; it is always text, and the default stops crashes.
- `filter()` keeps matching rows, `exclude()` removes them; commas mean AND.
- Lookups follow `__`: `name__icontains`, `color__iexact`, `category__name`.
- `Q(...) | Q(...)` means OR. QuerySets are lazy, so chain freely.
