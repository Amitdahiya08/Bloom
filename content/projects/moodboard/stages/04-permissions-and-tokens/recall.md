## Remember

- Two gates: **authentication classes** decide *who* is calling, **permission classes** decide *whether they may*.
- `has_permission` runs on every request (`IsAuthenticated`); `has_object_permission` runs when `get_object()` loads one object.
- `SAFE_METHODS` = `GET`, `HEAD`, `OPTIONS`. `IsOwnerOrReadOnly`: safe methods for everyone, the rest only for the owner.
- `get_queryset` decides what exists for this user (private boards of others: 404); permissions decide what she may do with what she can see (403).
- **401** = "who are you?", **403** = "I know you, and no". The first class in `authentication_classes` decides which one a signed-out caller gets.
- Tokens: `rest_framework.authtoken` in `INSTALLED_APPS` plus `migrate`; `obtain_auth_token` swaps a password for a token; clients send `Authorization: Token <key>`.
- Sessions suit browsers (automatic cookies, need CSRF protection); tokens suit apps and scripts (explicit header).

## Interview questions

<details><summary>What is the difference between 401 and 403?</summary>

401 Unauthorized means the server does not know who you are: no credentials or bad ones, so authenticate and try again. It comes with a WWW-Authenticate header saying how. 403 Forbidden means the server knows who you are and you are not allowed to do this; logging in again will not help.
</details>

<details><summary>Sessions vs tokens: how do they differ?</summary>

With sessions, the server stores the login state and the browser holds a session id in a cookie that it sends automatically; good for websites, and it needs CSRF protection because the cookie is sent even on requests triggered by other sites. With tokens, the client stores a token and sends it explicitly in the Authorization header; good for mobile apps, scripts and service-to-service calls, and not open to CSRF in the same way. Both must be kept secret and sent only over HTTPS. JWTs are self-contained signed tokens that the server can verify without a database lookup, at the cost of harder revocation.
</details>

<details><summary>In DRF, what is the difference between has_permission and has_object_permission?</summary>

has_permission runs for every request before any object is loaded; use it for rules like "must be logged in". has_object_permission runs only when the view loads a single object with get_object(), so it can check that object, for example "only the owner may edit". It does not run for list views, which is why list filtering belongs in get_queryset.
</details>

<details><summary>How would you let a mobile app log in to a Django API?</summary>

Add token authentication: the app sends the username and password once to a token endpoint, stores the returned token securely, and sends it as Authorization: Token key on every request. The server can revoke access by deleting the token. In DRF that is rest_framework.authtoken with TokenAuthentication and obtain_auth_token.
</details>

## Traps

- Trusting permissions to hide objects in a list: `has_object_permission` never runs for list. Filter in `get_queryset`.
- Forgetting `migrate` after adding `rest_framework.authtoken`.
- Putting `SessionAuthentication` first: signed-out callers then get 403 instead of 401.
- Naming a permission `IsOwner` when it also lets others read: the name should say the whole rule.
