---
title: Create with a form
summary: Let your site accept writing. GET shows a form, POST sends it, Django checks it, and a redirect keeps it from being sent twice.
minutes: 8
---

## Why this matters

So far only the admin can write entries. Real users never see an admin: they type into forms on the site itself. Signing up, posting a comment, placing an order: every one is a form. Today your diary gets its own "Write a new entry" page, built the way professional Django apps do it.

## The idea

### GET and POST

Every request has a **method**, a verb that says what the browser wants:

- **GET** means "give me something". Opening a page, clicking a link. It must never change data.
- **POST** means "here is something to save". Submitting a form.

One URL can handle both. `/diary/new/` answers a GET with an empty form, and a POST by saving what was typed. In the view, `request.method` tells you which one arrived, and `request.POST` holds the typed values, like a dict.

### A ModelForm does the hard work

Checking input by hand is tedious: is the title there? Is it too long? Is the mood one of the allowed values? A **ModelForm** reads your model and builds a form with the same fields and the same rules:

- `form.as_p` draws the inputs as HTML (a dropdown for choices, a big box for a `TextField`).
- `form.is_valid()` checks everything the browser sent and returns `True` or `False`.
- If it is invalid, `form.errors` holds friendly messages like "This field is required.", and drawing the form again shows them next to the right inputs, with what she typed still filled in.
- If it is valid, `form.save()` creates the row and returns it.

Never trust the browser: anyone can send any data to your URL, so the server always checks. That is what `is_valid()` is for.

### CSRF: proof the form came from your site

Imagine another website with a hidden form that posts to *your* diary. Your browser would happily send it, logged in as you. This attack is **CSRF** (cross-site request forgery). Django blocks it: every form on your site carries a secret token, and a POST without the right token gets `403 Forbidden`. You add the token with one tag, `{% csrf_token %}`, inside every `<form method="post">`.

### Redirect after POST

After a successful save, do not draw a page directly. Send a **redirect** (status `302`): "go and GET this other page instead". If she then presses refresh, the browser repeats the harmless GET, not the POST, so the entry is not saved twice. This is the **Post/Redirect/Get** pattern (PRG).

```mermaid
sequenceDiagram
  participant B as Browser
  participant D as Django
  B->>D: GET /recipes/new/
  D-->>B: 200 empty form
  B->>D: POST /recipes/new/ with the typed data
  D-->>B: 302 redirect to /recipes/7/
  B->>D: GET /recipes/7/
  D-->>B: 200 the new recipe
```

## See it in code

The form, in a new file `recipes/forms.py`:

```python
from django import forms

from recipes.models import Recipe


class RecipeForm(forms.ModelForm):
    class Meta:
        model = Recipe
        fields = ["name", "steps", "minutes"]
```

The view handles both methods:

```python
def recipe_create(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = RecipeForm(request.POST)  # the data she typed
        if form.is_valid():
            recipe = form.save()
            return redirect("recipes:detail", pk=recipe.pk)
    else:
        form = RecipeForm()  # an empty form
    return render(request, "recipes/recipe_form.html", {"form": form})
```

Read the shape carefully: an invalid POST falls through to the last line, which draws the same form again, now carrying its errors. `redirect` comes from `django.shortcuts` and takes a URL name, like `{% url %}`.

The template:

```html
{% extends "base.html" %}

{% block content %}
  <h1>A new recipe</h1>
  <form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button type="submit">Save</button>
  </form>
{% endblock %}
```

Posting an empty name and `abc` as minutes shows "This field is required." and "Enter a whole number." next to the right fields. Posting good data answers `302` and lands on `/recipes/1/`.

## Clean code corner

The **Single Responsibility Principle** (the S in SOLID) says each piece of code should have one reason to change. Here the form owns "is this data acceptable?" and the view owns "what happens next?".

```python
# Before: the view checks every field by hand
name = request.POST.get("name", "")
if not name:
    errors.append("Name is required")
if not request.POST.get("minutes", "").isdigit():
    errors.append("Minutes must be a number")

# After: the form validates, the view only directs traffic
form = RecipeForm(request.POST)
if form.is_valid():
    ...
```

When a rule changes (say, recipes need a name of at least 3 letters) you change the form, and every view that uses it follows.

> [!CLEAN]
> One job per piece: forms validate, views decide what happens next, templates draw.

## Interview corner

> [!INTERVIEW]
> "After a successful POST, I redirect with a 302 so a refresh repeats a safe GET instead of submitting the form again: the Post/Redirect/Get pattern."

Questions you may hear:

- What is the difference between GET and POST?
- What is CSRF, and how does Django protect against it?
- Why should you validate input on the server even if the browser already checks it?

## Remember

- GET reads, POST sends data to save. `request.method` tells you which one arrived.
- A ModelForm builds fields and validation from your model: `is_valid()`, `errors`, `save()`.
- Every POST form needs `{% csrf_token %}`; without it Django answers 403.
- Redirect after a successful POST (PRG), so refresh never saves twice.
- Never trust the browser: the server always validates.
