---
title: Orders with line items
summary: Nested JSON, prices the server decides, and saving many rows all together or not at all.
minutes: 8
---

## Why this matters

An order is where money changes hands, so it is where bugs cost the most. A clever customer can open the app's network traffic, change `"price": 180` to `"price": 1`, and send it. If your server believes the request, the shop sells taro tea for one rupee. And if your server crashes halfway through saving an order, the shop might have an order with half its drinks missing. This stage fixes both, the way real payment and booking systems do.

## The idea

**Nested JSON.** An order holds a list of lines, and each line is a small object. JSON nests naturally, and `json.loads` gives you a dict with a list of dicts inside:

```json
{"customer_name": "Mira", "items": [{"drink_id": 1, "quantity": 2}, {"drink_id": 3, "quantity": 1}]}
```

In the database that becomes two models: an `Order`, and an `OrderItem` for each line, with a ForeignKey to its order (exactly the one-to-many you built in Glow Closet). `related_name="items"` lets you write `order.items.all()`.

**Never trust the client's price.** The request says *what* she wants (drink ids and quantities). The server decides *how much* it costs, by reading `drink.price` from its own database. Anything else in the body, like `"price"` or `"total"`, is simply ignored. The same rule protects discounts, stock and permissions: the client asks, the server decides.

**Keep the price on the line.** Next month taro tea costs 200. Mira's old receipt must still say 180. So each `OrderItem` stores `unit_price`, copied from the drink at the moment of the order. This is called a **snapshot**: a copy of a value as it was at one moment.

**All or nothing.** An order is several rows: one `Order` plus one `OrderItem` per line. A **transaction** groups database writes so they succeed together or not at all. If anything fails in the middle, the database **rolls back** (undoes) every write in the group, as if none happened. In Django, that is `transaction.atomic()`:

```mermaid
flowchart TD
    A[Start transaction] --> B[Save Order]
    B --> C[Save line 1]
    C --> D[Save line 2]
    D -->|all good| E[Commit: everything is kept]
    D -->|error| F[Roll back: nothing is kept]
```

You will also check everything *before* you start writing, so most bad orders never reach the database. The transaction is the safety net for what you cannot check in advance: a database error, a bug, a crash in the middle.

## See it in code

A stationery shop placing an order, with the price taken from the database and the writes wrapped in a transaction:

```python
from django.db import transaction

from shop.models import Order, OrderLine, Product


def place_stationery_order(customer: str, lines: list[tuple[Product, int]]) -> Order:
    with transaction.atomic():
        order = Order.objects.create(customer=customer)
        for product, quantity in lines:
            OrderLine.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                unit_price=product.price,  # from OUR database, never from the request
            )
        order.total = sum(product.price * quantity for product, quantity in lines)
        order.save(update_fields=["total"])
    return order
```

If the second `OrderLine` fails to save, the `Order` created two lines earlier disappears too. Once your own `Order` model exists (step 1 of the brief), watch it happen in the shell (`uv run python manage.py shell`):

```python
>>> from django.db import transaction
>>> from boba.models import Order
>>> try:
...     with transaction.atomic():
...         Order.objects.create(customer_name="Asha")
...         raise ValueError("the blender broke")
... except ValueError:
...     pass
...
>>> Order.objects.filter(customer_name="Asha").count()
0
```

> [!NOTE]
> `transaction.atomic` makes a group of writes all-or-nothing. It does not, on its own, stop two people buying the last item at the same moment. That is the "race condition" you will meet, and beat, in your final project.

## Clean code corner

Your order rules have numbers in them, like "at most 20 of one drink". A bare `20` buried in an `if` is a **magic number**: the next person does not know what it means, or where else it is used.

```python
# Before: what is 20? Is it the same 20 as in the error message?
if quantity < 1 or quantity > 20:
    return "quantity must be from 1 to 20."

# After: one named constant, used everywhere
MAX_QUANTITY = 20
if not 1 <= quantity <= MAX_QUANTITY:
    return f"quantity must be a whole number from 1 to {MAX_QUANTITY}."
```

> [!CLEAN]
> Name your numbers. A constant like `MAX_QUANTITY` explains itself and changes in one place.

## Interview corner

> [!INTERVIEW]
> "The client only sends ids and quantities. The server reads prices from its own database, snapshots them on each line, and saves the order and its lines in one transaction so it is all or nothing."

Questions you may hear:
- How would you stop a user from changing the price of an item in an order request?
- What is a database transaction? What does "atomic" mean?
- Why store the unit price on the order line instead of reading the product's price later?

## Remember

- Nested JSON becomes a dict with lists of dicts; nested data becomes related models.
- The client says what and how many; the server decides the price.
- Snapshot `unit_price` on each line so old orders never change.
- `transaction.atomic()` makes many writes all-or-nothing.
- Check first, then write inside the transaction.
