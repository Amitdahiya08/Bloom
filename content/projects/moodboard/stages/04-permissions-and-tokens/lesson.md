---
title: API permissions and tokens
summary: Who may do what in an API, 401 vs 403, and how a phone app logs in without cookies.
minutes: 8
---

## Why this matters

Public boards are meant to be admired, so other users should be able to *read* them through the API, but never rename or delete them. And a phone app cannot fill in your HTML login form or hold a browser cookie the easy way; it needs a different way to say "this is Riya". Permissions and tokens are how every real API handles both, and "sessions or tokens?" is a favourite interview question.

## The idea

Every DRF request goes through two gates, in order:

1. **Authentication classes** work out *who* is calling. `SessionAuthentication` reads the browser's session cookie; `TokenAuthentication` reads a header. The first one that recognises the caller wins and sets `request.user`.
2. **Permission classes** decide whether that caller *may* do this. Each one answers `True` or `False`.

Permissions are checked at two levels:

- `has_permission(request, view)`: before any object is loaded. `IsAuthenticated` lives here: "are you logged in at all?"
- `has_object_permission(request, view, obj)`: once a single object is loaded with `get_object()` (retrieve, update, delete). Rules about *this* board live here.

### Your own permission

A permission is a small class. DRF gives you `SAFE_METHODS`, the methods that only read: `GET`, `HEAD`, `OPTIONS`. "Anyone may read, only the owner may change" becomes:

```python
if request.method in SAFE_METHODS:
    return True
return obj.owner == request.user
```

Notice what this does *not* do: decide who may see private boards. That is still `get_queryset`'s job. Together they give you the rules from stage 2: someone else's private board is outside the queryset, so 404; someone else's public board is inside it, so a read is fine, but a change fails the permission check, so 403.

### 401 or 403?

- **401 Unauthorized** really means "unauthenticated": *I don't know who you are.* Log in, or send a token.
- **403 Forbidden**: *I know who you are, and the answer is no.*

DRF answers 401 only when it can tell the client *how* to authenticate, in a `WWW-Authenticate` header. `TokenAuthentication` can (`WWW-Authenticate: Token`); `SessionAuthentication` cannot. So DRF looks at the **first** class in `authentication_classes`: put `TokenAuthentication` first and signed-out callers get an honest 401.

### Tokens

A **token** is a long random string tied to one user, stored in a database table. The app sends it with every request:

```http
Authorization: Token 588477ca0dda2938d0b9480b3fd74ff71bc87dd6
```

DRF's `TokenAuthentication` looks the token up and sets `request.user`. DRF also ships a view, `obtain_auth_token`, that swaps a username and password for that user's token. The tokens live in their own table, so the app `rest_framework.authtoken` must be in `INSTALLED_APPS` and you must run `migrate`.

```mermaid
sequenceDiagram
    participant P as Phone app
    participant A as API
    P->>A: POST /token/ username and password
    A-->>P: 200 token 5884...
    P->>A: GET /boards/ with Authorization Token 5884...
    A->>A: find token, request.user is riya
    A-->>P: 200 her boards
```

**Sessions vs tokens.** A session cookie is sent by the browser automatically, which is convenient for websites and is also why websites need CSRF protection (another site could make your browser send the cookie). A token is sent only when the app adds the header on purpose, which suits phone apps, scripts and other servers. Both are "a random key that points to a user on the server". (JWTs, which you may hear about, are tokens that carry signed data inside them instead of a database lookup.)

## See it in code

The recipe-box API again: shared recipes can be read by anyone logged in, but only the owner may change them.

```python
# recipes/permissions.py
from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsOwnerOrReadOnly(BasePermission):
    message = "Only the owner can change this recipe."

    def has_object_permission(self, request, view, obj) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return obj.owner == request.user
```

```python
# recipes/api.py, inside RecipeViewSet
authentication_classes = [TokenAuthentication, SessionAuthentication]
permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]
```

Getting a token from the terminal (on Windows PowerShell type `curl.exe`, and if the quotes fight you, save the JSON in a file and send `-d "@login.json"`):

```sh
curl -X POST http://127.0.0.1:8000/api/recipes/token/ -H "Content-Type: application/json" -d '{"username": "asha", "password": "mango-lassi-42"}'
```

```json
{"token":"588477ca0dda2938d0b9480b3fd74ff71bc87dd6"}
```

A wrong password answers 400 with `{"non_field_errors":["Unable to log in with provided credentials."]}`. With no login at all you get `401` and `{"detail":"Authentication credentials were not provided."}`. Deleting someone else's shared recipe with your token gives `403` and the `message` from the permission class.

## Clean code corner

> [!CLEAN]
> Name things by exactly what they allow.

A class called `IsOwner` that also lets strangers read is a trap for the next engineer: she reads `IsOwner`, assumes strangers are blocked, and builds on a wrong belief. `IsOwnerOrReadOnly` says the whole rule in its name. The same goes for functions: `get_visible_board` and `get_own_board` from stage 2 tell you the rule without opening them. A name that tells the truth is the cheapest documentation you will ever write.

## Interview corner

> [!INTERVIEW]
> "401 means we don't know who you are, 403 means we know and the answer is no. Browsers usually use session cookies, apps use tokens in the Authorization header."

Questions you may be asked:

- What is the difference between 401 and 403?
- Sessions vs tokens: how do they differ and when would you use each?
- In DRF, what is the difference between has_permission and has_object_permission?

## Remember

- Authentication classes find out *who*; permission classes decide *may they*. Order matters: the first authentication class decides 401 vs 403.
- `has_permission` runs for every request; `has_object_permission` runs when `get_object()` loads one object.
- `SAFE_METHODS` (`GET`, `HEAD`, `OPTIONS`) only read; everything else changes data.
- Tokens: add `rest_framework.authtoken`, migrate, swap a password for a token with `obtain_auth_token`, send `Authorization: Token <key>`.
