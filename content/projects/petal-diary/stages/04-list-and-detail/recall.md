## Remember

- `Model.objects` is the doorway to a table. It returns **QuerySets**: `all()`, `filter(...)`, `exclude(...)`, `order_by(...)`, `count()`.
- `order_by("-created_at")`: the minus sign means descending (newest first).
- `get(...)` returns exactly one row, or raises `DoesNotExist` (none) or `MultipleObjectsReturned` (more than one).
- QuerySets are **lazy**: the SQL runs only when the rows are used.
- `path("<int:pk>/", ...)` captures a number from the URL and passes it to the view as `pk`.
- `get_object_or_404(Model, pk=pk)`: a missing row becomes a 404, not a 500.
- `{% url 'diary:detail' entry.pk %}` builds links from URL names (DRY).
- `get_FOO_display()` shows the label of a field with choices.

## Interview questions

<details><summary>What is the difference between get() and filter()?</summary>

`filter()` returns a QuerySet with zero or more rows and never raises for "no match". `get()` returns a single object and raises `DoesNotExist` if nothing matches, or `MultipleObjectsReturned` if more than one row matches. Use `get()` when exactly one row must exist, typically by primary key.

</details>

<details><summary>What does it mean that QuerySets are lazy? Why does it matter?</summary>

Creating, filtering and ordering a QuerySet does not hit the database. The query runs when you evaluate it: iterate, slice with a step, call `len()`, `list()`, `bool()` or print it. This lets you build a query step by step cheaply. It also means a QuerySet used in a loop inside another loop can quietly run many queries, which you learn to spot later (the N+1 problem).

</details>

<details><summary>When should a page answer 404, and when is it 500?</summary>

404 Not Found means the client asked for something that does not exist, like an entry id that was never created. 500 Internal Server Error means the server's own code failed. A missing row is the client's mistake, so it must be a 404; letting `DoesNotExist` escape turns it into a misleading 500 and makes your error monitoring noisy.

</details>

<details><summary>Why use URL names instead of writing paths in templates?</summary>

The path is defined once in `urls.py`. Templates use `{% url %}` and Python uses `reverse()` or `redirect()` by name, so changing a path never breaks links. It is the DRY principle applied to URLs.

</details>

## Traps

- Forgetting the minus sign in `order_by` and getting the oldest entry first.
- Naming the view parameter `id` while the path says `<int:pk>`: Django passes `pk=`, so the view crashes.
- `{% url 'detail' %}` without the app prefix, or without the pk: `NoReverseMatch`.
- Using `get()` for a URL anyone can type: a typo in the id becomes a 500.
