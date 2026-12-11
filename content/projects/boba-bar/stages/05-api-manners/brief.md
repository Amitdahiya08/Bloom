## What you will build

Your API gets its manners. The menu becomes searchable, filterable and paginated, and every error, including a wrong method, speaks the same JSON.

`GET /api/boba/drinks/` now answers:
```json
{"drinks": [ ...at most 10 drinks, sorted by name... ], "count": 12, "page": 1, "pages": 2}
```

| Query string | Does | Bad value |
|---|---|---|
| `?page=2` | the second page of 10 (default page 1) | not a whole number from 1 to `pages`: `400`, `details` has `"page"` |
| `?available=true` / `false` | only available / only sold-out drinks | anything else: `400`, `details` has `"available"` |
| `?q=taro` | drinks whose name contains "taro", any capitalisation | |

They combine: `?available=true&q=tea&page=2`. `count` and `pages` describe the filtered list. An empty menu is still `page: 1, pages: 1`.

Wrong methods answer `405`, as your usual JSON error, with an `Allow` header:

| URL | Allowed |
|---|---|
| `/api/boba/drinks/` | `GET, POST` |
| `/api/boba/drinks/<id>/` | `GET, PATCH, DELETE` |
| `/api/boba/orders/` | `POST` |
| `/api/boba/orders/<id>/` | `GET` |

## Steps

1. **A JSON 405.** In `boba/views.py`, write `method_not_allowed(request, allowed)` that returns your error shape with status 405 and sets `response["Allow"] = ", ".join(allowed)`. Replace every `HttpResponseNotAllowed(...)` with it. Give `order_detail` a `@csrf_exempt` too, so a DELETE reaches your 405 instead of Django's CSRF 403. In `drink_list`, answer GET and POST explicitly and send everything else to the 405. Run your checks: the 405 check goes green.
2. **A list function.** Move the GET part of `drink_list` into its own `list_drinks(request)`, so `drink_list` stays a small dispatcher.
3. **Pages.** In `list_drinks`, make `PAGE_SIZE = 10` a constant, wrap the ordered drinks in `Paginator`, read `request.GET.get("page", "1")`, reject anything that is not a whole number from 1 to `paginator.num_pages` (`"2".isdigit()` helps), and add `count`, `page` and `pages` to the response. Run your checks.
4. **Filters.** Before paginating, apply `available` (only `"true"` or `"false"` allowed) and `q` (`name__icontains`). Open http://127.0.0.1:8000/api/boba/drinks/?q=tea and play with the address bar.
5. **Run your checks**, then try the 405 with curl.

## Done when

- The drink list holds 10 drinks per page with `count`, `page` and `pages`
- `?page=2` gives the next page; a bad page answers `400` with details
- `?available=true|false` filters, and any other value answers `400`
- `?q=` searches names, ignoring capitalisation
- Every URL answers wrong methods with a JSON `405` and an `Allow` header

## Try it

The browser is perfect for GET with query strings: try http://127.0.0.1:8000/api/boba/drinks/?available=true&q=milk and http://127.0.0.1:8000/api/boba/drinks/?page=99.

Add a dozen drinks quickly with your `try_api.py`:
```python
for n in range(1, 13):
    send("POST", URL, {"name": f"Test Tea {n}", "price": 100 + n})
```

The 405, on Mac:
```sh
curl -i -X PUT http://127.0.0.1:8000/api/boba/drinks/
```
On Windows: `curl.exe -i -X PUT http://127.0.0.1:8000/api/boba/drinks/`. Look for `Allow: GET, POST` among the headers.

## If you get stuck

- **`UnorderedObjectListWarning`** in the server output: paginate an ordered queryset (`order_by("name")`).
- **`EmptyPage` or `PageNotAnInteger` errors (500)**: check the page number yourself before calling `paginator.page(...)`.
- **The 405 check says the Allow header is missing**: set it on the response object, `response["Allow"] = "GET, POST"`, before returning it.
- **DELETE on an order gives 403, not 405**: `order_detail` needs `@csrf_exempt` as well.
