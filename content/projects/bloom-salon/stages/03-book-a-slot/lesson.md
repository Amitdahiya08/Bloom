---
title: Book a slot, never twice
summary: See the double-booking race as two timelines, then stop it with a transaction and a partial unique constraint.
minutes: 8
---

## Why this matters

This is the heart of the interview question. Mina and Tara both want Asha's 11:00 haircut, and they press "Book" in the same instant. Your code checks "is 11:00 free?", sees yes, and saves a booking, for both of them. Two customers, one chair. This bug is called a **race condition**: the result depends on which request gets there first, and nobody controls that. It never shows up when you test alone in your browser, which is exactly why interviewers love to ask about it.

## The idea

**The race, as two timelines.** Every web server handles many requests at once. Here is what happens when two of them run your booking code side by side:

```mermaid
sequenceDiagram
    participant M as Mina's request
    participant DB as Database
    participant T as Tara's request
    M->>DB: Is 11:00 free?
    DB-->>M: Yes
    T->>DB: Is 11:00 free?
    DB-->>T: Yes
    M->>DB: Save booking for 11:00
    T->>DB: Save booking for 11:00
    Note over DB: Two bookings, one chair
```

Each request did the right thing. The bug lives in the gap between the **check** and the **write**. Engineers call this pattern **check-then-act**, and any gap in it, however tiny, is a race.

**`transaction.atomic()` is not enough on its own.** You met it in Boba Bar: everything inside the block is saved together or not at all. That keeps a booking from being half-saved. It does not stop two complete transactions from both checking "free" before either writes. You need someone who sees both writes and refuses one.

**The database is that someone.** Your rule is "a slot has at most one *active* booking". A plain `UniqueConstraint` on `slot` would be too strict, because a slot may have old cancelled bookings. So you give the constraint a **condition**: it only counts rows where the status is held or confirmed. This is a **partial unique constraint** (the database builds a *partial index*: an index over only the rows that match the condition).

```python
models.UniqueConstraint(
    fields=["slot"],
    condition=models.Q(status__in=["held", "confirmed"]),
    name="one_active_booking_per_slot",
)
```

Now, whatever the timing, the second insert fails with `IntegrityError`. Your code catches it and answers **409 Conflict**, the HTTP status for "your request conflicts with the current state of things". The early `exists()` check stays, because it gives a friendly answer in the common case; the constraint is the guarantee for the rare one.

**What about locks?** In interviews you will be asked about `select_for_update()`. On Postgres (a database many product companies run in production), `Slot.objects.select_for_update().get(pk=...)` inside `transaction.atomic()` **locks** that slot's row: a second request that asks for the same lock *waits* until the first transaction commits, then reads the fresh data and sees the booking. That is called **pessimistic locking** (assume a clash, make others queue). Letting everyone try and having the constraint reject the loser is closer to **optimistic** concurrency (assume no clash, detect it at the end).

Your studio runs on **SQLite**, which allows only one writing transaction at a time for the whole database file, so writes queue up anyway, and Django simply leaves out `FOR UPDATE` there (SQLite does not support it). That is why the constraint is your guard here, and why it would still be your final guard on Postgres: locks protect the code paths that remember to take them; the constraint protects all of them.

## See it in code

A library (not your salon) lends each book to one member at a time. A loan is "open" until `returned_at` is set:

```python
class Loan(models.Model):
    book = models.ForeignKey(Book, on_delete=models.PROTECT, related_name="loans")
    member = models.CharField(max_length=100)
    returned_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["book"],
                condition=models.Q(returned_at__isnull=True),
                name="one_open_loan_per_book",
            ),
        ]
```

```sh
>>> Loan.objects.create(book=book, member="Mina")
<Loan: Loan object (1)>
>>> Loan.objects.create(book=book, member="Tara")
django.db.utils.IntegrityError: UNIQUE constraint failed: library_loan.book_id
>>> Loan.objects.filter(member="Mina").update(returned_at=timezone.now())
1
>>> Loan.objects.create(book=book, member="Tara")      # fine: Mina's loan is closed
<Loan: Loan object (2)>
```

The service turns the database's "no" into a word the rest of the app understands:

```python
class BookAlreadyLent(Exception):
    """Someone else has this book right now."""


def lend_book(book: Book, member: str) -> Loan:
    try:
        with transaction.atomic():
            if book.loans.filter(returned_at__isnull=True).exists():
                raise BookAlreadyLent
            return Loan.objects.create(book=book, member=member)
    except IntegrityError as exc:
        raise BookAlreadyLent from exc
```

Notice *where* `except` sits: outside the `with` block. When an error escapes the block, Django rolls the transaction back cleanly first. Catching it inside the block would leave a broken transaction behind.

## Clean code corner

**Translate errors at the boundary.** The database speaks `IntegrityError`, HTTP speaks `409`, the salon speaks "slot unavailable". Each layer should speak its own language.

```python
# Before: the view knows database details
try:
    Booking.objects.create(...)
except IntegrityError:
    return Response({"error": "Taken"}, status=409)

# After: the service speaks the salon's language, the view maps it to HTTP
try:
    booking = services.book_slot(...)
except services.SlotUnavailable:
    return Response({"error": "Sorry, this slot was just taken."}, status=409)
```

> [!CLEAN]
> Raise errors in the language of your domain, and translate them to HTTP only in the view.

## Interview corner

> [!INTERVIEW]
> "Checking that a seat is free and then inserting is a race, so I put the check and the insert in one transaction and back it with a partial unique constraint on active bookings: whatever the timing, the database accepts one booking and the other request gets a 409."

- Two users book the last seat at the same moment. What happens in your system, step by step?
- What is the difference between pessimistic and optimistic locking?
- What does `select_for_update()` do, and why is it not enough on its own?

## Remember

- A race condition hides in the gap between a check and a write (check-then-act).
- `transaction.atomic()` makes a block all-or-nothing; it does not stop two transactions from both passing the check.
- A partial `UniqueConstraint` (with `condition=`) lets the database refuse the second active booking.
- Catch `IntegrityError` outside the `atomic` block, raise a domain exception, answer 409 in the view.
- Postgres: `select_for_update()` locks rows until commit. SQLite: one writer at a time, and `FOR UPDATE` is skipped.
