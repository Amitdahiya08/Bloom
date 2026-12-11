---
title: Transfers that never overdraw
summary: Keep a fast cached balance next to the ledger, update it with one atomic UPDATE, and let the database refuse any user wallet below zero, even when two transfers race.
minutes: 8
---

## Why this matters

Mina has ₹1,000. On a slow network she taps "Send ₹800 to Tara" and, at the same moment on her laptop, "Send ₹800 to Asha". Two requests, two app servers, both read "₹1,000", both say "enough money", both send. Mina is at −₹600, and Petal Pay just paid ₹600 it never had. This is the double-booking race from Bloom Salon, with money. In fintech it is called a **double spend**, and it is the bug interviewers love to ask about.

## The idea

**A cached balance.** Summing every entry on each request gets slow when a wallet has a hundred thousand entries. So each wallet also keeps a `balance` column: a **cached** copy of the sum of its entries, updated in the *same* database transaction as the entries. The entries stay the truth; the column is a fast copy you can always rebuild and check (that check is the last stage).

**The race, as two timelines:**

```mermaid
sequenceDiagram
    participant A as Request A
    participant D as Database
    participant B as Request B
    A->>D: read balance, 100000
    B->>D: read balance, 100000
    A->>D: write balance 20000
    B->>D: write balance 20000
    Note over D: two sends of 80000 each, one deduction recorded
```

"Read, check in Python, write" leaves a gap between the read and the write. Closing it takes two ideas you already have.

**1. Let the database do the arithmetic.** An `F()` expression turns the update into one SQL statement that reads and writes in a single step:

```sql
UPDATE pay_wallet SET balance = balance - 80000 WHERE id = 1
```

Two of these can never "both read 100000": the database applies them one after the other.

**2. Let the database say no.** A `CheckConstraint` on the wallet table, "a user wallet's balance is never below 0", makes the second `UPDATE` fail with `IntegrityError`. Wrapped in `transaction.atomic`, the failed transfer's journal and entries roll back with it, and you answer **409 Conflict**. Same pattern as the salon's partial unique constraint: the database is the final guard, because it is the one place every request must pass through.

System wallets like `bank` may go negative (that is their job), so the condition is "kind is system, or balance ≥ 0".

**Interview extras.** On Postgres you will also hear about `select_for_update()`, which locks the wallet row so a second transaction waits until the first commits. It is useful when the check is more complex than one number. When a transfer updates two wallets, always update them in the same order (for example by id). Otherwise transfer A locks Mina then waits for Tara, while transfer B locks Tara then waits for Mina: a **deadlock**. SQLite, which your studio uses, lets only one writer in at a time, so the race is hard to see here, but your code is written to be correct on Postgres too.

## See it in code

A concert (not your wallet) sells seats. The database refuses to sell more seats than exist:

```python
class Concert(models.Model):
    seats_left = models.IntegerField()

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(seats_left__gte=0), name="seats_never_negative"),
        ]


class SoldOut(Exception):
    pass


def sell(concert_id: int, count: int) -> None:
    try:
        with transaction.atomic():
            Concert.objects.filter(pk=concert_id).update(seats_left=F("seats_left") - count)
    except IntegrityError:
        raise SoldOut(f"Fewer than {count} seats left.")
```

```text
>>> sell(1, 2)        # 3 seats left, now 1
>>> sell(1, 2)
SoldOut: Fewer than 2 seats left.
```

`.update(...)` with `F()` never loads the row into Python, so no stale value can sneak in. `raise ... from exc` (in your version) keeps the original database error attached for whoever reads the logs.

## Clean code corner

**Translate errors at the boundary of a layer.** `IntegrityError` is a database word. The view should not need to know that "the check constraint failed" means "not enough money". The service catches the low-level error once and raises a domain exception with a business name; the view maps business names to HTTP.

```python
# Before: the view knows database internals
except IntegrityError:
    return Response({"error": "..."}, status=409)

# After: the service speaks business, the view speaks HTTP
except IntegrityError as exc:                      # services.py
    raise InsufficientFunds(...) from exc
except services.InsufficientFunds as exc:          # views.py
    return error(str(exc), status.HTTP_409_CONFLICT)
```

> [!CLEAN]
> Each layer speaks its own language: the database raises database errors, the service raises business errors, the view returns HTTP.

## Interview corner

> [!INTERVIEW]
> "I prevent double spends by doing the debit as one conditional UPDATE inside a transaction, with a check constraint that a user balance can't go below zero, so the database rejects the losing request and the whole transfer rolls back; on Postgres I'd add row locks in a consistent order where the check is more complex."

- Two transfers from the same wallet arrive at the same moment. Walk me through what happens.
- Why keep a balance column if the entries are the truth?
- What is a deadlock, and how do you avoid one when a transfer touches two accounts?

## Remember

- Read-check-write in Python has a race gap. A double spend lives in that gap.
- `F("balance") - amount` makes the database do the arithmetic in one statement.
- A `CheckConstraint` is the final guard: a user wallet never goes below 0.
- Catch `IntegrityError` in the service, raise `InsufficientFunds`, answer 409 in the view.
- Update several rows in a fixed order (by id) to avoid deadlocks.
