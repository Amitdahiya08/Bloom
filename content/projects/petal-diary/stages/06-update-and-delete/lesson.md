---
title: Update and delete
summary: Finish CRUD. Edit an entry with the same form you already have, and delete only with POST, never with a link.
minutes: 7
---

## Why this matters

Typos happen, and some days you would rather forget. A diary you cannot edit or clean up is not finished. With update and delete your app can do all four basic things to data, known together as **CRUD**: Create, Read, Update, Delete. Most features you will build at work, from user profiles to product catalogues, are CRUD with extra rules on top.

## The idea

### CRUD on the web

| Action | Example URL | Method |
|---|---|---|
| Create | `/recipes/new/` | GET shows the form, POST saves |
| Read | `/recipes/` and `/recipes/3/` | GET |
| Update | `/recipes/3/edit/` | GET shows the filled form, POST saves |
| Delete | `/recipes/3/delete/` | POST deletes |

### Update: the same form, with an instance

You already have a ModelForm. Give it an existing row with `instance=` and it changes roles:

- `RecipeForm(instance=recipe)`: the form starts filled in with the recipe's current values.
- `RecipeForm(request.POST, instance=recipe)`: `save()` **updates** that row instead of creating a new one.

The rest of the view is the same shape as create: GET shows the form, a valid POST saves and redirects, an invalid POST shows the errors.

### Delete: never with GET

HTTP has a rule: GET must be **safe**, meaning it only reads and never changes data. That rule is not just good manners. Browsers, link previews in chat apps, search engine crawlers and prefetching tools all open links on their own, without anyone clicking. If `/recipes/3/delete/` deleted on GET, any of them could wipe your data by simply visiting a link.

So deleting takes a POST, sent by a form with a button. There are two common designs:

1. A small form with a Delete button right on the detail page.
2. A **confirmation page**: GET shows "Are you sure?", and its button sends the POST.

Either way, the decorator `@require_POST` (or `@require_http_methods(["GET", "POST"])`) from `django.views.decorators.http` makes Django refuse other methods with `405 Method Not Allowed`.

```mermaid
flowchart LR
  D[Detail page] -->|click Delete link GET| C[Are you sure page]
  C -->|press Yes button POST| X[Row deleted]
  X -->|302 redirect| L[List page with a message]
```

### Telling her it worked: messages

After a delete there is no page to redirect to, so you go back to the list. Django's **messages framework** lets you leave a one-time note for the next page: `messages.success(request, "Deleted.")`. Your studio's `base.html` already shows these notes at the top of every page.

## See it in code

The edit view in `recipes/views.py` is create's twin:

```python
def recipe_edit(request: HttpRequest, pk: int) -> HttpResponse:
    recipe = get_object_or_404(Recipe, pk=pk)
    if request.method == "POST":
        form = RecipeForm(request.POST, instance=recipe)
        if form.is_valid():
            form.save()
            return redirect("recipes:detail", pk=recipe.pk)
    else:
        form = RecipeForm(instance=recipe)
    return render(request, "recipes/recipe_form.html", {"form": form})
```

The delete view accepts only POST:

```python
from django.views.decorators.http import require_POST


@require_POST
def recipe_delete(request: HttpRequest, pk: int) -> HttpResponse:
    recipe = get_object_or_404(Recipe, pk=pk)
    recipe.delete()
    return redirect("recipes:list")
```

And its button lives on the detail page, in a tiny form of its own:

```html
<form method="post" action="{% url 'recipes:delete' recipe.pk %}">
  {% csrf_token %}
  <button type="submit">Delete</button>
</form>
```

`action` says where the form posts to (by default a form posts to its own page). Opening `/recipes/1/delete/` in the browser now answers `405`, and the recipe is still there. Pressing the button deletes it and lands on the list.

## Clean code corner

Create and edit look almost the same: same fields, same rules, same page. Copying the form and template would mean fixing every future change twice. Reuse them instead, and pass in only what differs.

```python
# Before: two templates that drift apart over time
render(request, "recipes/recipe_new.html", {"form": form})
render(request, "recipes/recipe_edit.html", {"form": form})

# After: one template, the heading is the only difference
render(request, "recipes/recipe_form.html", {"form": form, "heading": "A new recipe"})
render(request, "recipes/recipe_form.html", {"form": form, "heading": "Edit recipe"})
```

> [!CLEAN]
> When two things differ in one small detail, share the thing and pass the detail in.

## Interview corner

> [!INTERVIEW]
> "GET must be safe, so anything that changes data, like delete, goes through POST behind a CSRF-protected form."

Questions you may hear:

- What is CRUD, and how does it map to HTTP methods?
- What do "safe" and "idempotent" mean for HTTP methods?
- Why is a delete link (a plain `<a href>`) a bad idea?

## Remember

- CRUD = Create, Read, Update, Delete: the backbone of most apps.
- `EntryForm(instance=entry)` pre-fills; `EntryForm(request.POST, instance=entry)` updates that row.
- GET is safe: it never changes data. Delete only on POST, from a form with `{% csrf_token %}`.
- `@require_POST` / `@require_http_methods` answer 405 to other methods.
- `messages.success(request, "...")` leaves a one-time note for the next page.
