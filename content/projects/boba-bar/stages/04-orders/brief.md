## What you will build

Customers can now place orders. One request holds a list of drinks and quantities; your server checks it, works out every price itself, and saves the order and all its lines in one transaction.

**Models** (in `boba/models.py`):

| Model | Fields |
|---|---|
| `Order` | `customer_name` (text, max 60), `total` (`PositiveIntegerField`, default 0), `created_at` (`auto_now_add=True`) |
| `OrderItem` | `order` (ForeignKey to `Order`, `on_delete=CASCADE`, `related_name="items"`), `drink` (ForeignKey to `Drink`, `on_delete=PROTECT`, `related_name="order_items"`), `quantity`, `unit_price` (both `PositiveIntegerField`) |

**Endpoints:**

| Request | Status | Body |
|---|---|---|
| `POST /api/boba/orders/` (name `boba:order-list`) | `201` | the order (below) |
| a bad order | `400` | `{"error": ..., "details": {...}}` with a `"customer_name"` or `"items"` key; nothing saved |
| `GET /api/boba/orders/<id>/` (name `boba:order-detail`) | `200` / `404` | the order / JSON error |
| `DELETE /api/boba/drinks/<id>/` for a drink that is in an order | `409` | JSON error; the drink stays |

Request: `{"customer_name": "Mira", "items": [{"drink_id": 1, "quantity": 2}, {"drink_id": 3, "quantity": 1}]}`. Any `price`, `unit_price` or `total` in it is ignored.

Response:
```json
{"id": 1, "customer_name": "Mira",
 "items": [{"drink_id": 1, "drink_name": "Taro Milk Tea", "quantity": 2, "unit_price": 180, "line_total": 360},
           {"drink_id": 3, "drink_name": "Mango Green Tea", "quantity": 1, "unit_price": 150, "line_total": 150}],
 "total": 510, "created_at": "2026-12-11T07:41:46.712665+00:00"}
```

A bad order is: no `customer_name` (or blank, or over 60 characters); `items` missing, not a list, or empty; an item whose `quantity` is not a whole number from 1 to 20; a `drink_id` that does not exist; a drink that is not available.

## Steps

1. **Models.** Add `Order` and `OrderItem` from the table, then `makemigrations` and `migrate`. Give `OrderItem` a small `line_total` property (`unit_price * quantity`). Register `Order` in the admin; an `admin.TabularInline` for `OrderItem` (with `inlines = [...]` on the order admin) lets you add lines on the same page. Run your checks: the models check goes green.
2. **Order JSON.** In `boba/views.py`, write `order_to_dict(order)` that builds the response shape above (loop over `order.items.all()`; `created_at.isoformat()` turns the date into text).
3. **Read an order.** Add both URLs to `boba/urls.py`, and write `order_detail(request, pk)`: a JSON 404 if missing, else the order. Make an order by hand in the admin to see it at http://127.0.0.1:8000/api/boba/orders/1/ (its total will say 0, since the admin does not compute it; your API will).
4. **Check one line.** Write `check_item(raw)` that returns `(drink, quantity)` when the line is good, or a sentence saying what is wrong. Make `MAX_QUANTITY = 20` a constant at the top of the file. Check `drink_id` is a whole number *before* you query with it.
5. **Check the order.** Write `check_order(data)` that returns `(lines, errors)`: errors for `customer_name`, and for `items` the first bad line, like `"Item 2: there is no drink with id 99."`.
6. **Place it.** Write `order_list` (with `@csrf_exempt`) that, for POST, reads the body, checks it, and only then opens `with transaction.atomic():` to create the `Order`, each `OrderItem` with `unit_price=drink.price`, and the total. Answer `201` with `order_to_dict(order)`. Other methods get `HttpResponseNotAllowed(["POST"])`.
7. **Protect old receipts.** In `drink_detail`, before deleting, check `drink.order_items.exists()`. If it is in an order, answer `error_response(..., status=409)` and keep it. **409 Conflict** means "your request clashes with the current state of things". Run your checks.

## Done when

- `Order` and `OrderItem` exist with the fields above, with a migration
- A good order answers `201` with its lines, line totals and total
- Prices and totals in the request are ignored; the server's prices are used and kept on each line
- A bad order answers `400` with details and saves nothing at all
- `GET /api/boba/orders/<id>/` returns the order, or a JSON 404
- Deleting a drink that is in an order answers `409` and keeps the drink

## Try it

Mac (one line per command):
```sh
curl -i -X POST http://127.0.0.1:8000/api/boba/orders/ -H "Content-Type: application/json" -d '{"customer_name": "Mira", "items": [{"drink_id": 1, "quantity": 2, "price": 1}], "total": 1}'
```
Windows PowerShell: put that JSON in `order.json`, then `curl.exe -i -X POST http://127.0.0.1:8000/api/boba/orders/ -H "Content-Type: application/json" --data "@order.json"`.

Python: in `try_api.py`, add `send("POST", "http://127.0.0.1:8000/api/boba/orders/", {"customer_name": "Mira", "items": [{"drink_id": 1, "quantity": 2, "price": 1}]})`.

The total comes back at the real price, not 1. Then change the drink's price in the admin and open the order again: it still shows the old price. ✿

## If you get stuck

- **`ValueError: Field 'id' expected a number but got 'abc'`**: you queried `Drink.objects.filter(pk=drink_id)` before checking `drink_id` is a whole number.
- **The "saves nothing" check fails**: you created the `Order` before checking all the lines. Check everything first, then write.
- **The total is 0**: set `order.total` after creating the lines, then `order.save(update_fields=["total"])`.
- **`ProtectedError` when deleting a drink**: that is `on_delete=PROTECT` doing its job. Do the `order_items.exists()` check and answer 409.
