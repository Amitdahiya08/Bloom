## What you will build

A URL for each drink, `/api/boba/drinks/<id>/`, that can read the drink, change part of it, or remove it. Missing drinks get a JSON 404, and PATCH reuses your checks from the last stage.

| Request | Status | Body |
|---|---|---|
| `GET /api/boba/drinks/<id>/` | `200` | the drink (same shape as in the list) |
| `PATCH /api/boba/drinks/<id>/` with some of `name`, `price`, `is_available` | `200` | the updated drink |
| PATCH with a bad value | `400` | `{"error": ..., "details": {<field>: ...}}`, drink unchanged |
| `DELETE /api/boba/drinks/<id>/` | `204` | empty |
| any of these for an id that does not exist | `404` | `{"error": ..., "details": {}}` as JSON |

URL name: `boba:drink-detail`, path `"drinks/<int:pk>/"`. PATCH and DELETE must work without a CSRF token. The rules for each field are the same as for POST; fields that are not sent are not checked and not changed.

## Steps

1. **The URL.** In `boba/urls.py`, add `path("drinks/<int:pk>/", views.drink_detail, name="drink-detail")`.
2. **Read one.** In `boba/views.py`, write `drink_detail(request, pk)` with `@csrf_exempt`. Look the drink up with `Drink.objects.filter(pk=pk).first()`; if it is `None`, return `error_response(..., status=404)`. For GET, return `JsonResponse(drink_to_dict(drink))`. Open http://127.0.0.1:8000/api/boba/drinks/1/ and then `/api/boba/drinks/999/`. Run your checks: the first three go green.
3. **Delete.** For DELETE, call `drink.delete()` and return `HttpResponse(status=204)`. For any other method, return `HttpResponseNotAllowed(["GET", "PATCH", "DELETE"])` (stage 5 makes this JSON).
4. **Make your checks partial.** Give `drink_errors` two extra parameters, `partial=False` and `current=None`. When `partial` is true, only check the keys present in `data`. For the duplicate name, search `Drink.objects.exclude(pk=current.pk)` when `current` is given. Your POST code keeps working unchanged.
5. **Update.** Write `update_drink(request, drink)`: read the JSON body (move your body-reading code from `create_drink` into a small shared `read_json(request)` helper that returns the dict or `None`), check it with `partial=True`, set only the fields that were sent, `drink.save()`, and return the drink.
6. **Try it** with curl below, then run your checks.

## Done when

- `GET /api/boba/drinks/<id>/` returns the drink, named `boba:drink-detail`
- A missing drink answers `404` as JSON with an `error`
- PATCH changes only the fields sent, and a bad PATCH answers `400` and changes nothing
- DELETE answers `204` with an empty body, and the drink is gone
- PATCH and DELETE work without a CSRF token

## Try it

Mac:
```sh
curl -i -X PATCH http://127.0.0.1:8000/api/boba/drinks/1/ -H "Content-Type: application/json" -d '{"price": 190}'
curl -i -X DELETE http://127.0.0.1:8000/api/boba/drinks/1/
curl -i -X DELETE http://127.0.0.1:8000/api/boba/drinks/1/
```
The last two show idempotency with your own eyes: `204`, then `404`, and the menu is the same after both.

Windows PowerShell: put `{"price": 190}` in a file `patch.json`, then:
```sh
curl.exe -i -X PATCH http://127.0.0.1:8000/api/boba/drinks/1/ -H "Content-Type: application/json" --data "@patch.json"
curl.exe -i -X DELETE http://127.0.0.1:8000/api/boba/drinks/1/
```

Or add lines to your `try_api.py`: `send("PATCH", URL + "1/", {"price": 190})` and `send("DELETE", URL + "1/")`. Check the admin afterwards to see the change.

## If you get stuck

- **The 404 check fails with "came back as an HTML page"**: you used `get_object_or_404`. Use `.filter(pk=pk).first()` and your `error_response`.
- **PATCH says "A drink with this name is already on the menu" for its own name**: exclude the current drink from the duplicate search.
- **PATCH wipes other fields or says name is missing**: `partial=True` is not being passed, or `update_drink` sets every field instead of only the keys in `data`.
- **DELETE check says the body should be empty**: return `HttpResponse(status=204)`, not `JsonResponse({}, status=204)`.
