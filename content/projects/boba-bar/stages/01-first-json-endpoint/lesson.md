---
title: Your first JSON endpoint
summary: What an API is, what JSON looks like, and how one Django view sends data instead of a page.
minutes: 7
---

## Why this matters

The boba shop's phone app needs the menu. It cannot read your beautiful HTML page: it does not want headings, colours and buttons, it wants the plain facts, "Taro Milk Tea, 180 rupees, available". An **API** (Application Programming Interface: a way for one program to ask another program for data or actions) gives it exactly that. Almost every product company's backend is mostly APIs, so this is the work you will do every day.

## The idea

Think of a restaurant. The menu card on the table is made for people: pretty fonts, photos. The order ticket that goes to the kitchen is made for the kitchen: short, exact, always the same layout. Your Petal Diary pages were menu cards. An API response is the kitchen ticket.

The journey is the same one you already know. A request arrives, Django finds the URL, runs your view, and the view returns a response. Only the body changes: instead of HTML, it is **JSON**.

```mermaid
flowchart LR
    A[Phone app] -->|GET /api/boba/drinks/| B[Django URLs]
    B --> C[drink_list view]
    C --> D[(Database)]
    D --> C
    C -->|200 OK and JSON| A
```

**JSON** (JavaScript Object Notation) is a text format for data that every language can read. It looks almost exactly like a Python dict and list:

| Python | JSON |
|---|---|
| `{"name": "Fern"}` | `{"name": "Fern"}` |
| `True` / `False` | `true` / `false` |
| `None` | `null` |
| `'single quotes'` | only `"double quotes"` |

An **endpoint** is one URL of an API that answers requests, like `/api/boba/drinks/`. Each response carries a **status code** (a three-digit number that says how it went: `200` means "OK, here you go") and a **Content-Type header** (a label on the response saying what kind of body it is). For JSON the label is `application/json`, so the app knows to parse it.

Django's `JsonResponse` does all three for you: it turns your dict into JSON text, sets the content type, and uses status `200` unless you say otherwise.

## See it in code

A tiny plant-shop API, so you can see the pieces before you build the boba one. Python's `json` module shows the translation:

```python
>>> import json
>>> json.dumps({"name": "Fern", "thirsty": True, "nickname": None})
'{"name": "Fern", "thirsty": true, "nickname": null}'
```

And a view that returns JSON:

```python
from django.http import HttpRequest, JsonResponse

from plants.models import Plant


def plant_to_dict(plant: Plant) -> dict:
    return {"id": plant.pk, "name": plant.name, "thirsty": plant.thirsty}


def plant_list(request: HttpRequest) -> JsonResponse:
    plants = Plant.objects.order_by("name")
    return JsonResponse({"plants": [plant_to_dict(p) for p in plants]})
```

Open that URL in a browser and you see the raw data:

```json
{"plants": [{"id": 2, "name": "Fern", "thirsty": true}, {"id": 1, "name": "Monstera", "thirsty": false}]}
```

Why wrap the list in `{"plants": [...]}` instead of sending the bare list? Two reasons. First, room to grow: later you can add `"count"` or `"page"` next to the list without breaking the apps that already use it. Second, `JsonResponse` insists on a dict by default; passing a list raises `TypeError: In order to allow non-dict objects to be serialized set the safe parameter to False.` Wrapping is the simpler and friendlier habit.

> [!TIP]
> Firefox shows JSON as a neat, foldable tree. Chrome shows plain text; tick "Pretty-print" at the top of the page if you see it.

## Clean code corner

Notice `plant_to_dict`. You could build the dict inline inside the view, but soon you will have five endpoints that all return plants. If each one builds its own dict, one day someone adds `"price"` to four of them and forgets the fifth, and the app breaks on one screen only.

```python
# Before: the shape is decided inside the view (and copied into every other view)
return JsonResponse({"plants": [{"id": p.pk, "name": p.name} for p in plants]})

# After: one function owns the shape, every view calls it
return JsonResponse({"plants": [plant_to_dict(p) for p in plants]})
```

> [!CLEAN]
> One shape, one function. When the JSON for a thing is decided in exactly one place, every endpoint agrees.

## Interview corner

> [!INTERVIEW]
> "An API is a contract: the client sends a request to an endpoint, and the server answers with a status code and data, usually JSON, so any app in any language can use it."

Questions you may hear:
- What is the difference between a web page and an API response?
- What is JSON, and how is it different from a Python dict?
- What does the `Content-Type: application/json` header tell the client?

## Remember

- An API returns data for programs, not pages for people.
- JSON is text: double quotes, `true`/`false`, `null`.
- `JsonResponse(dict)` sends JSON with status 200 and the right content type.
- Wrap lists in an object: `{"drinks": [...]}`.
- One `..._to_dict` function decides the JSON shape of a thing.
