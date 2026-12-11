---
title: One drink, update, delete
summary: A URL for each drink, PATCH and DELETE, 404 and 204, and what idempotent means.
minutes: 7
---

## Why this matters

Prices change, a drink sells out, a winter special leaves the menu. The owner's app needs to read one drink, change part of it, or remove it. These three actions on one URL are the daily bread of every API you will touch at work, and "what is idempotency?" is one of the most common API questions in interviews.

## The idea

In API language a **resource** is one thing your API manages, like a drink. A collection URL holds many of them; an item URL points at exactly one, using its id:

| URL | Method | Does | Success |
|---|---|---|---|
| `/drinks/` | `GET` | list | `200` |
| `/drinks/` | `POST` | create | `201` |
| `/drinks/7/` | `GET` | read drink 7 | `200` |
| `/drinks/7/` | `PATCH` | change some fields of drink 7 | `200` |
| `/drinks/7/` | `DELETE` | remove drink 7 | `204` |

`PATCH` means "change only what I send". `{"price": 200}` changes the price and leaves the name alone. Its cousin `PUT` means "replace the whole thing": you would have to send every field. Boba Bar uses PATCH, which is what most apps want.

`204 No Content` means "done, and I have nothing to send back". The body is empty. And when drink 7 does not exist, the answer is `404 Not Found`, as JSON. Careful: Django's `get_object_or_404` produces an HTML error page, which an app cannot read. In an API, look the object up yourself and return your usual JSON error.

**Idempotent** means "doing it twice has the same effect as doing it once". Think of pressing the lift button: press it five times, one lift still comes.

```mermaid
flowchart LR
    A[DELETE drink 7] --> B[Drink 7 gone]
    B --> C[DELETE drink 7 again]
    C --> D[Still gone, answers 404]
    E[POST a drink] --> F[One new drink]
    F --> G[POST it again]
    G --> H[Two drinks]
```

GET, PUT and DELETE are idempotent: repeating them leaves the server in the same state (the second DELETE answers 404, but the drink is just as gone). POST is not: two taps, two drinks. This matters because phones lose signal and apps retry. A retried DELETE is harmless; a retried POST can double an order. You will solve that properly with idempotency keys in your final project.

## See it in code

Django passes the id from the URL into your view, as you did with `<int:pk>` in Petal Diary. One view handles all three methods:

```python
from django.http import HttpRequest, HttpResponse, HttpResponseNotAllowed, JsonResponse


@csrf_exempt
def plant_detail(request: HttpRequest, pk: int) -> HttpResponse:
    plant = Plant.objects.filter(pk=pk).first()  # None if it does not exist
    if plant is None:
        return error_response(f"There is no plant with id {pk}.", status=404)
    if request.method == "GET":
        return JsonResponse(plant_to_dict(plant))
    if request.method == "PATCH":
        return update_plant(request, plant)
    if request.method == "DELETE":
        plant.delete()
        return HttpResponse(status=204)
    return HttpResponseNotAllowed(["GET", "PATCH", "DELETE"])  # 405 for any other method
```

PATCH with curl, and the real answers:

```sh
curl -i -X PATCH http://127.0.0.1:8000/api/plants/3/ -H "Content-Type: application/json" -d '{"thirsty": true}'
# HTTP/1.1 200 OK  ...  {"id": 3, "name": "Fern", "thirsty": true}
curl -i -X DELETE http://127.0.0.1:8000/api/plants/3/
# HTTP/1.1 204 No Content
curl -i http://127.0.0.1:8000/api/plants/3/
# HTTP/1.1 404 Not Found  ...  {"error": "There is no plant with id 3.", "details": {}}
```

For PATCH, the checks you wrote for POST almost work. The difference: a missing field is fine, because the client only sends what changes. A small flag does it: `drink_errors(data, partial=True)` checks only the keys that are present. And the duplicate-name check must ignore the drink itself, otherwise renaming "Taro" to "Taro" would clash with itself: `Drink.objects.exclude(pk=drink.pk)`.

## Clean code corner

A view that handles three methods can grow into one long function. Keep the view as a small **dispatcher** (a function whose only job is to send each case to the right helper) and give each action its own small function.

```python
# Before: one 40-line view, with PATCH parsing and validation in the middle of it
def plant_detail(request, pk):
    ...  # lookup, GET, 25 lines of PATCH, DELETE, all tangled together

# After: the view reads like a table of contents
if request.method == "PATCH":
    return update_plant(request, plant)
```

> [!CLEAN]
> Small functions with one job each. If you cannot name a function in a few words, it is doing too much.

## Interview corner

> [!INTERVIEW]
> "An operation is idempotent when repeating it leaves the server in the same state. GET, PUT and DELETE are idempotent, POST is not, which is why retried POSTs can create duplicates."

Questions you may hear:
- What is the difference between PUT and PATCH?
- What should DELETE return, and what happens if you call it twice?
- Why return 404 as JSON instead of Django's default page?

## Remember

- Collection URL `/drinks/`, item URL `/drinks/<id>/`.
- PATCH changes only the fields sent; PUT replaces the whole resource.
- DELETE answers `204` with an empty body; a missing item is a JSON `404`.
- Idempotent: twice has the same effect as once. GET, PUT, DELETE yes; POST no.
- Reuse your checks with a `partial` flag instead of writing them twice.
