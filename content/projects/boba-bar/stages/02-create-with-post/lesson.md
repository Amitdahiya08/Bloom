---
title: Create with POST
summary: HTTP methods, reading a JSON body, checking it, and answering 201 or 400 with a helpful error.
minutes: 8
---

## Why this matters

The shop owner wants to add a new seasonal drink from her tablet. That means the app *sends* data to your API, and anything sent from outside can be wrong: a missing name, a price typed as `"abc"`, a negative price. A good API checks everything and answers with a clear, consistent error. This is the heart of backend work: never trust input.

## The idea

Every HTTP request has a **method**, a verb that says what the client wants to do. The same URL can do different things depending on the method:

| Method | Meaning | Example |
|---|---|---|
| `GET` | read, change nothing | `GET /api/boba/drinks/` lists the menu |
| `POST` | create something new | `POST /api/boba/drinks/` adds a drink |

In a Django view, `request.method` is the method as text, `"GET"` or `"POST"`. With JSON APIs the data arrives in the **request body** (the content sent after the request line and headers) as raw bytes in `request.body`. `json.loads` turns those bytes into a Python dict. If the text is not valid JSON, it raises `ValueError`.

Then you **validate**: check every field before you save anything. The answer depends on the result:

```mermaid
flowchart TD
    A[POST arrives] --> B{Body is a JSON object?}
    B -->|no| E[400 Bad Request]
    B -->|yes| C{Fields valid?}
    C -->|no| E
    C -->|yes| D[Save the drink]
    D --> F[201 Created and the new drink]
```

`201 Created` means "done, and here is the new thing". `400 Bad Request` means "you, the client, sent something wrong". Errors should always have the same shape so the app can show them easily. In Boba Bar every error looks like this:

```json
{"error": "Some fields need fixing.", "details": {"price": "Price must be a whole number of rupees, 1 or more."}}
```

`error` is one sentence for a human. `details` maps each field to its problem (an empty `{}` when there is nothing field-specific).

**CSRF, honestly.** In Petal Diary every form had `{% csrf_token %}`. **CSRF** (cross-site request forgery) is a trick where a bad website makes your logged-in browser secretly submit a form to another site, using your login cookie. Django blocks any POST without a matching secret token, with `403 Forbidden`. An app or `curl` calling your API has no form and no token, so Django would block it too. The **decorator** `@csrf_exempt` (a line starting with `@` above a function, which adds behaviour to it) switches that check off for one view. That is safe here because Boba Bar's API uses no login cookies, so there is nothing for a bad site to borrow. The day an API uses cookie logins, the protection must come back; in the next level you will use tokens instead of cookies for exactly that reason.

## See it in code

A plant shop's create endpoint, shown as two small functions:

```python
import json

from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from plants.models import Plant  # plant_to_dict is the one from the last lesson


def error_response(message: str, details: dict | None = None, status: int = 400) -> JsonResponse:
    return JsonResponse({"error": message, "details": details or {}}, status=status)


@csrf_exempt
def plant_list(request: HttpRequest) -> JsonResponse:
    if request.method == "POST":
        try:
            data = json.loads(request.body)
        except ValueError:
            return error_response("The request body is not valid JSON.")
        if not isinstance(data, dict) or not isinstance(data.get("name"), str):
            return error_response("Some fields need fixing.", {"name": "Give the plant a name."})
        plant = Plant.objects.create(name=data["name"])
        return JsonResponse(plant_to_dict(plant), status=201)
    ...  # GET: the list, as before
```

Trying it with `curl` on a Mac (`-X` picks the method, `-H` adds a header, `-d` is the body, `-i` shows the status line):

```sh
curl -i -X POST http://127.0.0.1:8000/api/plants/ -H "Content-Type: application/json" -d '{"name": "Fern"}'
```
```text
HTTP/1.1 201 Created
Content-Type: application/json
(a few more headers)

{"id": 3, "name": "Fern", "thirsty": false}
```

> [!WARNING]
> In Python, `isinstance(True, int)` is `True`, because `True` is secretly the number 1. When you check that a price is a whole number, also reject booleans: `isinstance(price, int) and not isinstance(price, bool)`.

## Clean code corner

Validation code gets messy fast when it is nested. Use **guard clauses**: check for a problem, return early, and keep the happy path flat at the bottom.

```python
# Before: the real work hides three levels deep
if data is not None:
    if "name" in data:
        if data["name"].strip():
            return save(data)

# After: each problem leaves early, the happy path reads straight down
if data is None:
    return error_response("The request body must be a JSON object.")
if not data.get("name", "").strip():
    return error_response("Some fields need fixing.", {"name": "Give the plant a name."})
return save(data)
```

> [!CLEAN]
> Fail early and loudly: handle each problem at the top with a clear message, so the happy path stays flat.

## Interview corner

> [!INTERVIEW]
> "4xx means the client sent something wrong and can fix it; 5xx means the server broke. Bad input should always be a 400 with a clear message, never a 500."

Questions you may hear:
- What is the difference between GET and POST?
- When do you return 200, 201, 400 and 500?
- What is CSRF, and when is it safe to turn the check off?

## Remember

- The method says the intent: GET reads, POST creates.
- `json.loads(request.body)` reads the JSON body; it raises `ValueError` for bad JSON.
- Validate every field before saving. Good input gets `201`, bad input gets `400`.
- Every error has the same shape: `{"error": ..., "details": {...}}`.
- `@csrf_exempt` is fine for an API without login cookies; know why before you use it.
