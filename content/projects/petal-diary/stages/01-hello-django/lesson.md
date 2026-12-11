---
title: Hello, Django
summary: How a web page really reaches your browser, and the three small pieces Django needs to show one.
minutes: 7
---

## Why this matters

Every website you have ever used, from Instagram to your bank, does the same small thing millions of times a day: a browser asks for a page and a server answers. Today your computer becomes that server. By the end of this stage, typing `/diary/` into your browser shows a page that **you** wrote. This is exactly what backend engineers do every day.

## The idea

### A request and a response

Think of a restaurant. You (the **browser**) give the waiter an order: "one masala dosa, please". The kitchen (the **server**) cooks it and the waiter brings back a plate.

On the web:

- The order is a **request**: "please give me the page at `/diary/`".
- The plate is a **response**: the page itself, written in HTML (the language browsers draw pages from), plus a **status code**, a number that says how it went. `200` means "here you go", `404` means "no such page".
- The address you type is a **URL**. The part after the site name, like `/diary/`, is the **path**.

### What Django does with a request

**Django** is a Python framework: a big box of ready-made code that handles the boring parts of a website (reading requests, talking to databases, security) so you write only the interesting parts. When a request arrives, Django does three things:

```mermaid
flowchart LR
  B[Browser asks for /diary/] --> U[urls.py finds the path]
  U --> V[views.py runs your function]
  V --> R[Response with HTML]
  R --> B
```

1. **URLs** (`urls.py`): a list that matches paths to functions, like the restaurant menu matching a dish name to a recipe.
2. **View** (`views.py`): a normal Python function. It receives the request and returns a response. That is all a view is.
3. **Response**: what the view returns. Django sends it back to the browser.

### Projects and apps

Your **studio** is one Django **project**: the whole website, with its settings in `studio/settings.py` and its front door in `studio/urls.py`. Inside it you build **apps**: one folder per feature. Petal Diary is the app `diary`. Later projects add more apps to the same studio.

An app only counts once you **switch it on** by adding its name to `INSTALLED_APPS` in `studio/settings.py`. And its URLs only work once the studio's front door **includes** them.

### The terminal, your new best friend

The **terminal** is a window where you type commands instead of clicking. Engineers use it all day. The one you need today starts your site:

```sh
uv run python manage.py runserver
```

Read it left to right: `uv run` uses your studio's own Python, `python manage.py` is Django's helper tool, and `runserver` starts a small web server on your computer. While it runs, your site lives at http://127.0.0.1:8000 (`127.0.0.1` means "this computer"). The brief walks you through opening the terminal step by step.

## See it in code

Here is a tiny recipes app (a different app, so your diary is still yours to write). First, the view in `recipes/views.py`:

```python
from django.http import HttpRequest, HttpResponse


def recipe_of_the_day(request: HttpRequest) -> HttpResponse:
    return HttpResponse("<h1>Mango lassi</h1><p>Blend mango, yogurt and a pinch of cardamom.</p>")
```

`request: HttpRequest` is a **type hint**: a note that says what kind of value this is. Python runs fine without it, but it helps you and your editor.

Then the app's own URL list, in a new file `recipes/urls.py`:

```python
from django.urls import path

from recipes import views

app_name = "recipes"

urlpatterns = [
    path("today/", views.recipe_of_the_day, name="today"),
]
```

`app_name` gives the app's URLs a family name, so this one is known as `"recipes:today"`. Finally, the studio's front door, `studio/urls.py`, sends every path starting with `recipes/` to that list:

```python
path("recipes/", include("recipes.urls")),
```

The paths join up: `recipes/` + `today/` = http://127.0.0.1:8000/recipes/today/. Open it and you see "Mango lassi". When it works, the terminal prints one line per request:

```text
[11/Dec/2026 13:09:51] "GET /recipes/today/ HTTP/1.1" 200 71
```

That is the whole web in one line: a `GET` request for a path, and a `200` response.

## Clean code corner

Names are the first thing the next reader sees, and the next reader is usually you, a week later. A view's name should say which page it shows.

```python
# Before: what page is this?
def page1(request):
    ...

# After: you know without opening it
def recipe_of_the_day(request):
    ...
```

> [!CLEAN]
> Name things for what they mean, not for when you wrote them. `home`, `entry_detail` and `recipe_of_the_day` beat `view1`, `page2` and `test`.

## Interview corner

> [!INTERVIEW]
> "The browser sends an HTTP request for a URL, Django matches the path in urls.py to a view, the view returns an HttpResponse, and Django sends it back with a status code."

Questions you may hear:

- What happens when you type a URL into the browser and press Enter?
- What is the difference between a Django project and a Django app?
- What does a view do, and what must it return?

## Remember

- The web is request and response: the browser asks, the server answers with a page and a status code.
- `urls.py` matches a path to a view; a view is a Python function that returns an `HttpResponse`.
- A project (your studio) holds many apps; switch an app on in `INSTALLED_APPS`, then `include()` its URLs.
- `uv run python manage.py runserver` starts your site at http://127.0.0.1:8000. Ctrl+C stops it.
