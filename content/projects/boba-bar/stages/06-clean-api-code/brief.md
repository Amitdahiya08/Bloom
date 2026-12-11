## What you will build

No new endpoints, no new behaviour: every check from stages 1 to 5 stays green. You will reshape the code so each file has one job, and the views only orchestrate. This is a **(quality)** stage, so the checks look at structure as well as behaviour.

| File | Must contain |
|---|---|
| `boba/validation.py` | `ValidationFailed(Exception)` with `.message` (a sentence) and `.details` (a dict) · `read_json(request) -> dict` · `validate_drink(data, partial=False, current=None) -> dict` of clean fields (name stripped), raising `ValidationFailed` · `validate_order(data) -> {"customer_name": str, "items": [{"drink": <Drink>, "quantity": int}]}`, raising `ValidationFailed` |
| `boba/serializers.py` | `drink_to_dict(drink) -> dict` · `order_to_dict(order) -> dict` |
| `boba/services.py` | `place_order(customer_name, items) -> Order`, where `items` is the cleaned list from `validate_order`. It saves the order and its lines all-or-nothing (`transaction.atomic`) with the server's prices |
| `boba/views.py` | no `json.loads`, no `isinstance(`, no `.objects.create(`, no `transaction`; it mentions `validate_drink`, `validate_order`, `drink_to_dict`, `order_to_dict` and `place_order`; every function is 15 lines or fewer, counting its decorators |

Anything else is your choice. A small `boba/api.py` for `error_response` and a `json_endpoint` decorator (see the lesson), and services like `create_drink`, `update_drink`, `delete_drink` and `drink_page`, make the views short.

## Steps

Run your checks after each step: the old checks must stay green while you move code. That safety net is exactly why teams write tests.

1. **Serializers.** Create `boba/serializers.py` and move `drink_to_dict` and `order_to_dict` into it. Import them in `views.py`. Run your checks: the first new check goes green. ✿
2. **The exception.** Create `boba/validation.py` with `ValidationFailed` (the lesson shows it). Move `read_json` there and make it *raise* instead of returning `None`.
3. **Validation.** Move your drink checks there as `validate_drink`: same rules, but raise `ValidationFailed("Some fields need fixing.", errors)` when there are errors, and return a dict of only the clean fields that were sent. Then turn `check_item` and `check_order` into `validate_order`, returning `{"customer_name": ..., "items": [{"drink": drink, "quantity": n}, ...]}`. The page and filter checks can move here too.
4. **Services.** Create `boba/services.py` with `place_order(customer_name, items)`. Put `@transaction.atomic` above it (a decorator works as well as the `with` block). Move the drink saving, deleting and paging rules here too.
5. **The plumbing.** Create `boba/api.py` with `error_response` and the `json_endpoint(allowed)` decorator from the lesson. It replaces `@csrf_exempt`, your 405 code and every `try`/`except`.
6. **Thin views.** Rewrite each view as a short list of calls: read, validate, call a service, serialise, answer. Run your checks: all of them, from all six stages, should be green.

## Done when

- `serializers.py` turns drinks and orders into dicts
- `validation.py` reads JSON and validates drinks and orders, raising `ValidationFailed` with details
- `services.py` places orders all-or-nothing with the server's prices
- `views.py` only orchestrates: no parsing, type checks, saving or transactions, and no function over 15 lines
- Every earlier check still passes

## Try it

Take your API for a full spin, like a reviewer would. Start your site and, with curl or `try_api.py`:

1. Add three drinks (`POST /api/boba/drinks/`), and try one with a bad price.
2. Search and page the menu (`?q=tea`, `?page=1`).
3. Change a price (`PATCH`) and mark one drink unavailable.
4. Place an order with a fake `"total": 1` and watch the server ignore it.
5. Try to order the unavailable drink, then try to delete an ordered drink (`409`).
6. Send a `PUT` anywhere and read your polite 405.

Then open `boba/views.py` and read it top to bottom. It should take under a minute. That is what clean feels like. ♡

## If you get stuck

- **`ImportError: cannot import name ... (most likely due to a circular import)`**: two of your files import each other. Keep the direction one way: `views` imports `api`, `validation`, `services`, `serializers`; `services` may import `validation` (for `ValidationFailed`); `validation` imports only `models`.
- **Every request is now a 500 with `ValidationFailed`**: the view is not wrapped by something that catches it. Check `@json_endpoint([...])` sits above every view, or add `try`/`except`.
- **A view is over 15 lines**: look for anything that is not "call a helper": a loop, a type check, a dict being built. Move it out.
- **The "all or nothing" check fails**: `place_order` must be wrapped in `transaction.atomic`, as a decorator or a `with` block around every write.
