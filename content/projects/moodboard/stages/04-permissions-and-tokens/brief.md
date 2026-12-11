## What you will build

Open the boards API to the rest of the world, safely. Public boards become readable by every signed-in user, but only their owner may change them. And the API learns to accept tokens, so a phone app (or your terminal) can log in without a browser.

| Piece | Contract |
|---|---|
| `pins/permissions.py` | `IsOwnerOrReadOnly(BasePermission)`: `has_object_permission` allows `SAFE_METHODS` for anyone, other methods only when `obj.owner == request.user` |
| `BoardViewSet` | `authentication_classes = [TokenAuthentication, SessionAuthentication]` (token **first**); `permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]`; `get_queryset` returns her boards **plus** every public board |
| `studio/settings.py` | `"rest_framework.authtoken"` in `INSTALLED_APPS`, then `migrate` |
| `pins/api_urls.py` | `path("token/", obtain_auth_token)` so `/api/pins/token/` exists, next to the router's URLs |

| Request | Answer |
|---|---|
| no login, no token | 401 |
| `POST /api/pins/token/` with a correct `username` and `password` | 200 `{"token": "..."}`; wrong password: 400 |
| any request with `Authorization: Token <key>` | treated as that key's user |
| `GET /api/pins/boards/` | her boards and all public boards, never someone else's private ones |
| `GET` someone else's public board | 200 |
| `PATCH` or `DELETE` someone else's public board | 403 |
| anything on someone else's private board | 404 |

## Steps

1. **The permission.** Create `pins/permissions.py` with `IsOwnerOrReadOnly`, as in the table (the lesson shows the pattern). Run your checks: the first one turns green.

2. **Use it.** In `pins/api.py` add `IsOwnerOrReadOnly` to `permission_classes`, after `IsAuthenticated`.

3. **Show public boards too.** Change `get_queryset` to return her boards **or** public ones. You already wrote that exact `Q(...) | Q(...)` filter in `get_visible_board` in `pins/views.py`. Rather than copying it, give it one home:

   ```python
   # pins/models.py
   class BoardQuerySet(models.QuerySet):
       def visible_to(self, user):
           return self.filter(___)


   class Board(models.Model):
       ...
       objects = BoardQuerySet.as_manager()
   ```

   `Board.objects` is the model's **manager**, the object you have always called `.filter()` and `.all()` on. `as_manager()` builds a manager from your QuerySet class, so your own method joins them: now both places say `Board.objects.visible_to(user)`. (Changing the manager does not need a migration.) Log in as a second user, open one of your public boards in the browsable API: you can read it, but the DELETE button answers 403.

4. **Tokens.** Add `"rest_framework.authtoken",` to `INSTALLED_APPS` (below `"pins",`) and run:

   ```sh
   uv run python manage.py migrate
   ```

   In `pins/api_urls.py` turn `urlpatterns` into a list with the token path and the router's URLs:

   ```python
   urlpatterns = [
       path("token/", obtain_auth_token, name="api-token"),
       *router.urls,
   ]
   ```

   (`obtain_auth_token` comes from `rest_framework.authtoken.views`; `*router.urls` unpacks the router's list into this one.)

5. **Accept tokens, and say 401.** In `BoardViewSet` set `authentication_classes = [TokenAuthentication, SessionAuthentication]` (both from `rest_framework.authentication`). Keep the session one, so the browsable API still works when you are logged in.

6. **Log in like an app.** Get your token and use it:

   ```sh
   curl -X POST http://127.0.0.1:8000/api/pins/token/ -H "Content-Type: application/json" -d '{"username": "YOUR-NAME", "password": "YOUR-PASSWORD"}'
   curl http://127.0.0.1:8000/api/pins/boards/ -H "Authorization: Token PASTE-YOUR-TOKEN"
   ```

   Your boards come back as JSON, no browser involved. On Windows PowerShell use `curl.exe`.

## Done when

- `IsOwnerOrReadOnly` lets anyone read and only the owner change
- A stranger can GET someone's public board but gets 403 for PATCH and DELETE
- The list shows her boards plus public boards; someone else's private board is still 404
- With no login and no token, the API answers 401
- `POST /api/pins/token/` swaps a correct username and password for a token (wrong password: 400)
- `Authorization: Token <key>` works for reading and creating boards, as that key's user

## Try it

- `curl -i http://127.0.0.1:8000/api/pins/boards/` (the `-i` shows headers): look for `401 Unauthorized` and `WWW-Authenticate: Token`.
- In the admin, a new **Auth Token** section lists every token. Delete yours and your curl command stops working: that is how a "log out of all devices" button works.

## If you get stuck

- **`no such table: authtoken_token`**: you added `rest_framework.authtoken` but did not run `migrate`.
- **Signed-out callers get 403, not 401**: `TokenAuthentication` must be **first** in `authentication_classes`.
- **A stranger can still PATCH a public board**: check `IsOwnerOrReadOnly` is in `permission_classes`, and that it returns `obj.owner == request.user` (not `True`) for unsafe methods.
- **`{"detail": "Invalid token."}`**: the header must be exactly `Authorization: Token <key>`, with the word `Token`, one space, and no quotes around the key.
