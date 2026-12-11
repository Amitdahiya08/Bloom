---
title: Templates
summary: Keep HTML in its own files, fill it with data from Python, and give every page the same look.
minutes: 7
---

## Why this matters

Writing a whole page inside a Python string gets messy fast: one missing quote and nothing works, and every page needs its own copy of the header. Real sites keep HTML in **templates**: HTML files with blanks that Python fills in. Today your diary greets you with the date and a row of moods, and it wears your studio's soft pink look.

## The idea

A **template** is an HTML file with placeholders. Think of a birthday card with "Dear ____": the card is printed once, and you write a different name each time. The view decides *what* to show; the template decides *how it looks*.

The view hands data to the template in a **context**: a plain Python dictionary. Each key becomes a name the template can use.

```mermaid
flowchart LR
  V[View builds a context dict] --> R[render]
  T[Template file with blanks] --> R
  R --> H[Finished HTML page]
```

`render(request, "diary/home.html", context)` does the filling in and returns an `HttpResponse` for you.

### Template language in four pieces

| You write | It means |
|---|---|
| `{{ name }}` | print the value of `name` from the context |
| `{{ name\|upper }}` | print it through a **filter**, a small transformer (`upper`, `date`, `length`...) |
| `{% for x in items %}...{% endfor %}` | repeat for each item, like a Python `for` |
| `{% if x %}...{% else %}...{% endif %}` | show a part only sometimes |

Double curly braces **print** something. Curly-percent tags **do** something. Note that templates need an explicit `{% endfor %}` and `{% endif %}`, because HTML has no indentation rules.

### One look for every page: extends and blocks

Your studio already has `templates/base.html`: the pink top bar, the styles and an empty **block** called `content`. A page template says "I am base.html, but with this in the content block":

```html
{% extends "base.html" %}
{% block content %}
  <h1>My page</h1>
{% endblock %}
```

Change `base.html` once and every page changes. This is called **template inheritance**.

### Where template files live

Django looks inside each app's `templates` folder. By convention you add one more folder with the app's name, so the path is `diary/templates/diary/home.html` and you refer to it as `"diary/home.html"`. The doubled name stops two apps that both have a `home.html` from clashing.

## See it in code

The recipes app gets a menu page. The view, in `recipes/views.py`:

```python
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render


def menu(request: HttpRequest) -> HttpResponse:
    context = {
        "dishes": ["Masala dosa", "Pav bhaji", "Mango lassi"],
        "is_weekend": True,
    }
    return render(request, "recipes/menu.html", context)
```

The template, in `recipes/templates/recipes/menu.html`:

```html
{% extends "base.html" %}

{% block content %}
  <h1>Today's menu</h1>
  {% if is_weekend %}
    <p>It's the weekend, so dessert is on the house.</p>
  {% endif %}
  <ul>
    {% for dish in dishes %}
      <li>{{ dish|upper }}</li>
    {% empty %}
      <li>The kitchen is closed.</li>
    {% endfor %}
  </ul>
{% endblock %}
```

The page shows the pink studio bar, the weekend line, and `MASALA DOSA`, `PAV BHAJI`, `MANGO LASSI`. `{% empty %}` is a shortcut inside a `for`: it shows only when the list has nothing in it.

Dates get the `date` filter: `{{ today|date:"l, j F Y" }}` prints something like `Friday, 11 December 2026` (`l` is the weekday, `j` the day, `F` the month, `Y` the year).

## Clean code corner

**Separation of concerns** means each part of your code has one job. The view gathers data; the template presents it. When HTML creeps into Python strings, a small design change means editing Python, and a typo in a quote breaks the page.

```python
# Before: the view does the designer's job too
return HttpResponse("<ul>" + "".join(f"<li>{d}</li>" for d in dishes) + "</ul>")

# After: the view hands over data, the template draws it
return render(request, "recipes/menu.html", {"dishes": dishes})
```

> [!CLEAN]
> Views decide what to show. Templates decide how it looks. Keep each in its own place.

## Interview corner

> [!INTERVIEW]
> "Django follows MVT: models hold the data, views hold the logic for a request, and templates hold the presentation."

Questions you may hear:

- What is MVT in Django, and how does it compare to MVC?
- What is template inheritance and why is it useful?
- What is the context in `render()`?

## Remember

- A template is HTML with blanks; `render()` fills it with a context dict and returns an `HttpResponse`.
- `{{ }}` prints a value (filters like `|date` reshape it); `{% %}` runs a tag like `for` or `if`.
- `{% extends "base.html" %}` plus `{% block content %}` gives every page the same frame.
- Templates live in `app/templates/app/name.html` and are named `"app/name.html"`.
