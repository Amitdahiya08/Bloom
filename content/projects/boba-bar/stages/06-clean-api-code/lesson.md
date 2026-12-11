---
title: Clean API code
summary: Split checking, JSON shapes and business rules out of your views, so each file has one job. Your graduation stage.
minutes: 8
---

## Why this matters

Open your `boba/views.py`. It works, every check is green, and it is long: JSON parsing, type checks, money maths, transactions and response building, all in one file. At work, a file like that is where bugs hide and where a teammate's change breaks yours. Splitting it by responsibility is what separates "it works" from "it is ready for a team". It is also the last step before you are interview-ready for your first job. ♡

## The idea

You met **Single Responsibility** in Glow Closet: one piece of code, one reason to change. An API view has four different jobs hiding in it. Give each its own home:

| File | Its one job | Knows about HTTP? |
|---|---|---|
| `validation.py` | check input from outside, turn it into clean Python values | reads the body, nothing else |
| `services.py` | the business rules: what Boba Bar *does* (place an order, delete a drink) | no |
| `serializers.py` | turn objects into JSON-ready dicts (this is called **serialising**) | no |
| `views.py` | orchestrate: call the others in order, pick the status code | yes, that is its job |

```mermaid
flowchart LR
    A[Request] --> B[View]
    B --> C[validation.py]
    C --> B
    B --> D[services.py]
    D --> E[(Database)]
    D --> B
    B --> F[serializers.py]
    F --> B
    B --> G[JSON response]
```

To **orchestrate** means to coordinate: the view does not do the work itself, it calls the right helpers in the right order, like a conductor who plays no instrument.

**Raise, do not return, errors.** So far your checks returned an `errors` dict, and every caller had to remember `if errors: return ...`. Instead, a checker can **raise** an exception, `ValidationFailed`, carrying the message and details. Your validation functions then return clean data, or raise. The caller's code only describes the happy path.

**One place catches it.** Every view would now need the same `try`/`except ValidationFailed`, the same 405 check and `@csrf_exempt`. That repetition belongs in a **decorator**: a function that wraps another function to add behaviour before or after it. You have used decorators for weeks (`@csrf_exempt`, `@admin.register`); now you write one.

## See it in code

A plant-care API, after the clean-up. First the exception, in `validation.py`:

```python
class ValidationFailed(Exception):
    def __init__(self, message: str, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


def validate_watering(data: dict) -> dict:
    amount = data.get("ml")
    if not isinstance(amount, int) or isinstance(amount, bool) or amount < 1:
        raise ValidationFailed("Some fields need fixing.", {"ml": "Use a whole number of ml, 1 or more."})
    return {"ml": amount}
```

The decorator, in a small shared `api.py`:

```python
from functools import wraps

from django.views.decorators.csrf import csrf_exempt


def json_endpoint(allowed: list[str]):
    def decorate(view):
        @csrf_exempt
        @wraps(view)  # keeps the view's name and docstring
        def wrapper(request, *args, **kwargs):
            if request.method not in allowed:
                response = error_response(f"{request.method} is not allowed here.", {"allowed": allowed}, 405)
                response["Allow"] = ", ".join(allowed)
                return response
            try:
                return view(request, *args, **kwargs)
            except ValidationFailed as problem:
                return error_response(problem.message, problem.details)
        return wrapper
    return decorate
```

And the view, which now reads like a sentence:

```python
@json_endpoint(["POST"])
def water_plant(request: HttpRequest, pk: int) -> JsonResponse:
    plant = Plant.objects.filter(pk=pk).first()
    if plant is None:
        return error_response(f"There is no plant with id {pk}.", status=404)
    watering = services.record_watering(plant, **validate_watering(read_json(request)))
    return JsonResponse(watering_to_dict(watering), status=201)
```

Read it aloud: find the plant, validate the input, record the watering, send it back. Nothing else.

> [!NOTE]
> Next level, Django REST Framework gives you all of this ready-made: its *serializers* validate and shape JSON (your `validation.py` and `serializers.py`), and its `@api_view` decorator handles methods and errors (your `json_endpoint`). Because you built each piece by hand, you will know exactly what it is doing.

## Clean code corner

**Separation of concerns** means each part of a program handles one concern (one kind of problem). The win shows up in testing: a service that takes clean Python values can be tested without fake requests, JSON or URLs.

```python
# Before: to test the price maths you must build an HTTP request with a JSON body
response = client.post("/api/boba/orders/", data=..., content_type="application/json")

# After: the business rule is a plain function call
order = place_order("Mira", [{"drink": taro, "quantity": 2}])
assert order.total == 360
```

> [!CLEAN]
> Views speak HTTP, services speak business, validation guards the door, serializers shape the output. Keep each concern in its own place.

## Interview corner

> [!INTERVIEW]
> "My views only orchestrate. Validation, serialisation and business logic live in their own modules, so each one has a single responsibility and the business rules are testable without HTTP."

Questions you may hear:
- Where should business logic live in a Django project, and why not in views?
- Tell me about a project you built. What would you improve?
- What is a decorator, and when would you write one?

## Remember

- Four jobs, four homes: validation, services, serializers, views.
- Views orchestrate: they call helpers and choose status codes.
- Raise `ValidationFailed` with details instead of returning error dicts.
- A decorator removes repeated plumbing (CSRF, 405, error handling) from every view.
- Clean code is code a teammate can change safely, and test easily.

> [!WIN]
> You built a complete JSON API by hand: methods, status codes, validation, money handled safely, transactions, pagination and clean layers. That is real backend work.
