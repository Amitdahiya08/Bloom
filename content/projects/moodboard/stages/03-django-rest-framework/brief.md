## What you will build

A REST API for boards, built with Django REST Framework, next to your pages. A signed-in user can list, create, read, rename and delete her own boards as JSON, and each board's JSON carries its pins.

| Piece | Contract |
|---|---|
| `pins/serializers.py` | `PinSerializer` (fields `id`, `title`, `image_url`, `note`, `created_at`) and `BoardSerializer`, a `ModelSerializer` with fields `["id", "name", "is_public", "owner", "pins", "created_at"]`. `owner` is the owner's username and read-only; `pins` is the board's pins, read-only |
| `pins/api.py` | `BoardViewSet`, a `viewsets.ModelViewSet` with `permission_classes = [IsAuthenticated]` |
| `pins/api_urls.py` | a `DefaultRouter` with `router.register("boards", BoardViewSet, basename="board")` |
| `studio/urls.py` | `path("api/pins/", include("pins.api_urls"))` |

| Method and URL | Answer |
|---|---|
| `GET /api/pins/boards/` | 200, a JSON **list** of her boards (never someone else's private boards) |
| `POST /api/pins/boards/` | 201 and the new board; the owner is the logged-in user, whatever the JSON says. Empty `name`: 400 with a `"name"` error |
| `GET /api/pins/boards/<id>/` | 200, the board with its `pins` list |
| `PATCH /api/pins/boards/<id>/` | 200, updated |
| `DELETE /api/pins/boards/<id>/` | 204 |
| any of these on someone else's private board | 404 |
| signed out | refused (401 or 403) |

Example board JSON:

```json
{"id": 3, "name": "Lilac bedroom", "is_public": false, "owner": "riya",
 "pins": [{"id": 9, "title": "Lavender curtains", "image_url": "https://example.com/c.jpg", "note": "", "created_at": "2026-12-11T10:30:00+05:30"}],
 "created_at": "2026-12-11T10:00:00+05:30"}
```

## Steps

1. **Serializers.** Create `pins/serializers.py`. Write `PinSerializer` first (a `ModelSerializer` with `Meta.model = Pin` and the five fields). Then `BoardSerializer` with two extra lines above its `Meta`:

   ```python
   owner = serializers.ReadOnlyField(source="owner.username")
   pins = PinSerializer(many=True, read_only=True)
   ```

   Try it in the shell (`uv run python manage.py shell`):

   ```python
   >>> from pins.models import Board
   >>> from pins.serializers import BoardSerializer
   >>> BoardSerializer(Board.objects.first()).data
   ```

   You see your board as a dict, pins and all. Your first check goes green.

2. **The viewset.** Create `pins/api.py` with `BoardViewSet(viewsets.ModelViewSet)`: set `serializer_class` and `permission_classes`, write `get_queryset` to return only `self.request.user`'s boards, and `perform_create` to save with `owner=self.request.user`.

3. **The router.** Create `pins/api_urls.py` with a `DefaultRouter`, register the viewset, and set `urlpatterns = router.urls`. Add the `api/pins/` line to `studio/urls.py`.

4. **Look at it.** Log in on your site, then open http://127.0.0.1:8000/api/pins/boards/. The browsable API shows your boards as JSON. Scroll down: there is a form to POST a new board. Create one, then open `/api/pins/boards/<its id>/` and try the PATCH and DELETE buttons.

5. **Compare.** Open your Boba Bar `views.py` next to `pins/api.py`. Count the lines. Everything Boba Bar did by hand (JSON, validation, 201/204/400/404) is still happening; you just did not have to write it.

## Done when

- `BoardSerializer` is a `ModelSerializer` and `/api/pins/boards/` is served by a `ModelViewSet` through a router
- Signed-out callers are refused
- POST creates a board owned by the logged-in user (201); an empty name gives 400 with a `"name"` error
- GET lists only her boards as a JSON list; GET on one board shows its pins
- PATCH renames (200) and DELETE removes (204) her board
- Someone else's private board answers 404 to GET, PATCH and DELETE

## Try it

- Browsable API: http://127.0.0.1:8000/api/pins/ lists your endpoints; click through to boards.
- Log out and open `/api/pins/boards/` again: DRF says `"Authentication credentials were not provided."`
- In the POST form, send `{"name": "", "is_public": true}` and read the 400 answer.

## If you get stuck

- **`AssertionError: basename argument not specified`**: when you write `get_queryset` instead of a `queryset` attribute, the router cannot guess a name. Pass `basename="board"` to `router.register`.
- **`'AnonymousUser' object has no attribute 'boards'`**: `permission_classes = [IsAuthenticated]` is missing, so signed-out requests reach `get_queryset`.
- **`Field name 'pins' is not valid`** or **`'Board' object has no attribute 'pins'`**: `Pin.board` needs `related_name="pins"` (from the previous stage), and `BoardSerializer` needs the `pins = PinSerializer(...)` line.
- **The JSON has `"owner": 2`** instead of a username: add the `owner = serializers.ReadOnlyField(source="owner.username")` line.
