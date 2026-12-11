---
title: Django REST Framework
summary: Serializers, viewsets and routers, and how they replace the API code you wrote by hand in Boba Bar.
minutes: 8
---

## Why this matters

Moodboard needs a phone app one day, and phone apps talk to APIs, not HTML pages. In Boba Bar you built a JSON API by hand: turning drinks into dicts, checking every field, picking status codes, matching methods with `if request.method == ...`. It worked, and now you know what an API really does. Most Django teams use **Django REST Framework** (DRF) for this, and it is already installed in your studio. Seeing it as "the Boba Bar code, written once for everyone" is exactly the understanding interviewers look for.

## The idea

DRF has three main pieces. Each one replaces something you wrote by hand:

| DRF piece | What it does | Your Boba Bar version |
|---|---|---|
| **Serializer** | turns model objects into JSON, and checks and turns incoming JSON into objects | `drink_to_dict()` plus `drink_errors()` |
| **ViewSet** | one class with list, create, retrieve, update and delete | several view functions with `if request.method == ...` |
| **Router** | writes the URLs for a viewset | the `path(...)` lines in `urls.py` |

A **`ModelSerializer`** reads your model and builds the fields for you: a `CharField(max_length=80)` becomes a field that rejects empty strings and 81 characters, with clear error messages. You list which fields to show in `Meta.fields`.

A **`ModelViewSet`** gives you five actions. You tell it two things: which serializer to use, and which rows the current user may work with (`get_queryset`). A router then connects them to URLs:

| Method and URL | Action | Success status |
|---|---|---|
| `GET /boards/` | list | 200 |
| `POST /boards/` | create | 201 |
| `GET /boards/<id>/` | retrieve | 200 |
| `PUT` or `PATCH /boards/<id>/` | update | 200 |
| `DELETE /boards/<id>/` | destroy | 204 |

Invalid data answers 400 with `{"field": ["what is wrong"]}`, and an id outside `get_queryset` answers 404. All the status codes you chose by hand in Boba Bar, chosen for you.

```mermaid
flowchart LR
    A[Request] --> B[Router]
    B --> C[ViewSet]
    C --> D[Permission check]
    D --> E[get_queryset]
    E --> F[Serializer]
    F --> G[JSON Response]
```

Two hooks matter most:

- **`get_queryset(self)`**: the rows this request may touch. Filter by `self.request.user` here and other people's data becomes a 404, the same rule you wrote for your pages.
- **`perform_create(self, serializer)`**: runs when a valid object is about to be saved. `serializer.save(owner=self.request.user)` sets the owner from the login, never from the JSON.

`permission_classes = [IsAuthenticated]` is the API's `@login_required`: signed-out callers are refused. More about that in the next stage.

## See it in code

A recipe-box API. The whole thing:

```python
# recipes/serializers.py
from rest_framework import serializers

from recipes.models import Recipe


class RecipeSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source="owner.username")

    class Meta:
        model = Recipe
        fields = ["id", "title", "minutes", "owner"]
```

```python
# recipes/api.py
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from recipes.serializers import RecipeSerializer


class RecipeViewSet(viewsets.ModelViewSet):
    serializer_class = RecipeSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return self.request.user.recipes.all()

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
```

```python
# recipes/api_urls.py
from rest_framework.routers import DefaultRouter

from recipes.api import RecipeViewSet

router = DefaultRouter()
router.register("recipes", RecipeViewSet, basename="recipe")
urlpatterns = router.urls
```

Include `recipes.api_urls` under `api/` in `studio/urls.py`, and you have `/api/recipes/` and `/api/recipes/<id>/` with five working actions. Posting `{"title": ""}` answers:

```json
{"title": ["This field may not be blank."], "minutes": ["This field is required."]}
```

`ReadOnlyField(source="owner.username")` shows the owner's name in the JSON but ignores any `owner` the client sends.

**Nested data**: a serializer can contain another serializer. `pins = PinSerializer(many=True, read_only=True)` inside a board serializer puts the list of the board's pins (through `related_name="pins"`) right into the board's JSON.

And a gift: open the API in your browser while logged in. DRF shows the **browsable API**, a page where you can read the JSON and send POST, PATCH and DELETE requests from a form. No curl needed.

## Clean code corner

> [!CLEAN]
> Declarative beats repetitive: describe *what* you want, let tested code do the *how*.

Before, from Boba Bar, every rule is a hand-written `if`:

```python
name = data.get("name")
if not isinstance(name, str) or not name.strip():
    errors["name"] = "Give the drink a name."
elif len(name.strip()) > 80:
    errors["name"] = "Keep the name to 80 characters or fewer."
```

After, the rule lives in one place, the model, and the serializer reads it:

```python
class Meta:
    model = Board
    fields = ["id", "name", "is_public"]
```

Fewer lines means fewer places for bugs. Keep hand-written checks for real business rules, not for "is this a string".

## Interview corner

> [!INTERVIEW]
> "A serializer converts and validates data, a viewset groups the CRUD actions, and a router builds the URLs. I filter get_queryset by the user so other people's data is a 404."

Questions you may be asked:

- What does a DRF serializer do, and how is a ModelSerializer different from a Serializer?
- What is the difference between PUT and PATCH?
- Where do you make sure users only see their own objects in a ModelViewSet?

## Remember

- Serializer = to JSON and from JSON, with validation. `ModelSerializer` builds fields from the model.
- `ModelViewSet` = list, create, retrieve, update, destroy in one class. A router writes its URLs.
- `get_queryset` decides which rows a request may touch; `perform_create` sets the owner.
- Read-only fields (`ReadOnlyField`, `read_only=True`) are shown but never accepted from the client.
