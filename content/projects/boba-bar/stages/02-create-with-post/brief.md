## What you will build

The same URL learns a second verb. `GET /api/boba/drinks/` still lists the menu, and now `POST /api/boba/drinks/` adds a drink, after checking every field. Good input answers `201`; bad input answers `400` with a helpful error, and saves nothing.

| Case | Status | Body |
|---|---|---|
| Valid drink, e.g. `{"name": "Taro Milk Tea", "price": 180}` | `201` | the new drink, same shape as in the list |
| Body is not JSON, or not a JSON object | `400` | `{"error": "...", "details": {}}` |
| `name` missing, blank, over 80 characters, or already on the menu (any capitalisation) | `400` | `details` has a `"name"` key |
| `price` not a whole number of 1 or more (`"180"`, `0`, `-5`, `true` are all wrong) | `400` | `details` has a `"price"` key |
| `is_available` sent but not `true`/`false` | `400` | `details` has an `"is_available"` key |

`is_available` is optional and defaults to `true`. Every error body has the shape `{"error": "<one sentence>", "details": {<field>: "<problem>"}}`. POST must work without a CSRF token.

## Steps

1. **Let POST in.** In `boba/views.py`, put `@csrf_exempt` (from `django.views.decorators.csrf`) above `drink_list`. Inside, if `request.method == "POST"`, return a placeholder for now: `JsonResponse({"hello": "post"}, status=201)`. The GET code stays below. Run your checks: the CSRF check goes green.
2. **One error helper.** Write `error_response(message, details=None, status=400)` that returns `JsonResponse({"error": message, "details": details or {}}, status=status)`. Every error from now on goes through it.
3. **Read the body.** Move the POST work into its own function, `create_drink(request)`, and call it from `drink_list`. Start it with `json.loads(request.body)` inside `try`/`except ValueError`, returning a 400 for bad JSON, and another 400 if the result is not a `dict`. Run your checks: the bad-JSON check goes green.
4. **Check the fields.** Write `drink_errors(data) -> dict` that returns `{}` when all is well, or `{"price": "Price must be ..."}` and so on. Use the rules in the table. For the duplicate check, `Drink.objects.filter(name__iexact=...).exists()`.
5. **Save.** If there are errors, return `error_response("Some fields need fixing.", errors)`. Otherwise `Drink.objects.create(...)` (strip spaces from the name) and return `JsonResponse(drink_to_dict(drink), status=201)`.
6. **Try it** with curl (below), then run your checks.

## Done when

- A valid POST answers `201` with the new drink and saves it
- `is_available` defaults to `true`, and `false` is saved when sent
- Bad JSON, a missing name, a bad price or a duplicate name answer `400` with `error` and `details`
- Nothing is saved when the input is wrong
- POST works without a CSRF token

## Try it

Keep the server running in one terminal and use a second one.

**Mac (Terminal):**
```sh
curl -i -X POST http://127.0.0.1:8000/api/boba/drinks/ -H "Content-Type: application/json" -d '{"name": "Taro Milk Tea", "price": 180}'
curl -i -X POST http://127.0.0.1:8000/api/boba/drinks/ -H "Content-Type: application/json" -d '{"name": "Oops", "price": "180"}'
```
The first answers `HTTP/1.1 201 Created`; the second answers `400 Bad Request` with your price message.

**Windows (PowerShell):** use `curl.exe`, and put the JSON in a file, because Windows PowerShell mangles double quotes inside arguments. Make a file `drink.json` in your studio folder containing `{"name": "Taro Milk Tea", "price": 180}`, then:
```sh
curl.exe -i -X POST http://127.0.0.1:8000/api/boba/drinks/ -H "Content-Type: application/json" --data "@drink.json"
```
The `@` tells curl "read the body from this file". Keep the quotes around `"@drink.json"`: in PowerShell a bare `@` means something else.

**Any computer, with Python:** save this as `try_api.py` in your studio folder and run `uv run python try_api.py`. It uses only Python's standard library.
```python
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen

URL = "http://127.0.0.1:8000/api/boba/drinks/"


def send(method: str, url: str, payload: dict | None = None) -> None:
    body = json.dumps(payload).encode() if payload is not None else None
    request = Request(url, data=body, method=method, headers={"Content-Type": "application/json"})
    try:
        with urlopen(request) as response:
            print(response.status, response.read().decode())
    except HTTPError as error:  # urllib raises for 4xx and 5xx answers
        print(error.code, error.read().decode())


send("POST", URL, {"name": "Brown Sugar Boba", "price": 200})
send("POST", URL, {"name": "Brown Sugar Boba", "price": 200})
send("GET", URL)
```
You should see `201`, then `400` with "A drink with this name is already on the menu.", then `200` and the list.

## If you get stuck

- **403 Forbidden, "CSRF cookie not set"** in the server output: `@csrf_exempt` is missing, or it sits above a different function. It must be directly above `def drink_list`.
- **500 and "RuntimeError ... APPEND_SLASH"**: you posted to `/api/boba/drinks` without the final slash. Django can redirect a GET to the slash version, but not a POST. Add the `/`.
- **500 "IntegrityError: UNIQUE constraint failed"**: the database caught a duplicate name your validation missed. Check for an existing name *before* calling `create`.
- **Windows: a red `Invoke-WebRequest` error about a parameter**: you typed `curl` instead of `curl.exe`. Plain `curl` in Windows PowerShell runs `Invoke-WebRequest`, which does not understand curl's options.
