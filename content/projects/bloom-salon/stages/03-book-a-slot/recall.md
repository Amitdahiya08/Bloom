## Remember

- A **race condition**: the result depends on which request gets there first. Check-then-act code has one in the gap between the check and the write.
- Draw it as two timelines: both requests check, both see "free", both insert.
- `transaction.atomic()` makes a block all-or-nothing. It does not, by itself, stop two transactions from passing the same check.
- A **partial unique constraint** (`UniqueConstraint(fields=["slot"], condition=Q(status__in=[...]))`) lets the database refuse a second active booking, whatever the timing.
- Catch `IntegrityError` **outside** the `atomic` block, raise a domain exception (`SlotUnavailable`), and let the view answer **409 Conflict**.
- Keep the friendly `exists()` check for the common case; the constraint is the guarantee for the rare one.
- Postgres: `select_for_update()` locks rows until commit (**pessimistic**). The constraint catching the loser is closer to **optimistic**. SQLite has one writer at a time and skips `FOR UPDATE`.

## Interview questions

<details><summary>Two users try to book the last seat at the same moment. Walk me through what happens.</summary>

Both requests run the booking code in parallel. Both check whether the seat is free and both see yes, because neither has inserted yet. Both try to insert. Because there is a unique constraint on active bookings for that seat, the database accepts the first insert and raises an integrity error for the second. The second request's transaction rolls back, my service turns the error into "seat unavailable", and the API answers 409 Conflict. The user sees "sorry, this seat was just taken" and picks another. On Postgres I could also lock the seat row with SELECT ... FOR UPDATE so the second request waits and then sees the booking, but I would keep the constraint as the final guard.
</details>

<details><summary>What is the difference between pessimistic and optimistic locking?</summary>

Pessimistic locking assumes conflicts will happen and prevents them: you lock the row (SELECT ... FOR UPDATE) before deciding, and others wait. It is simple and predictable under heavy contention, but waiting requests hold connections. Optimistic locking assumes conflicts are rare: everyone proceeds, and the conflict is detected at write time (a version number that must match, or a unique constraint), and the loser retries or gets an error. It is cheaper when conflicts are rare, and wasteful when they are common.
</details>

<details><summary>Why is a database constraint better than a check in your Python code?</summary>

Python checks and the write are separate steps, so concurrent requests can slip between them. The database checks the constraint as part of the write itself, atomically, for every writer: other endpoints, the admin, scripts, background jobs. Python validation gives the friendly message; the constraint gives the guarantee.
</details>

<details><summary>What does select_for_update() do, and what are its limits?</summary>

Inside a transaction it adds FOR UPDATE to the SELECT, locking the returned rows until the transaction commits or rolls back. Other transactions that try to lock or change those rows wait. Limits: it only protects code that takes the same lock (a code path that forgets it is unprotected), the lock is released when the outermost transaction ends (so the decision and the write must be in the same transaction), waiting requests hold database connections, and inconsistent lock order can deadlock. SQLite does not support it at all, so Django leaves it out there.
</details>

<details><summary>Why does SQLite behave differently with concurrent writes?</summary>

SQLite is a single file and allows only one writing transaction at a time for the whole database. Other writers wait (or get "database is locked" after a timeout). That makes writes effectively serial, which hides many races locally, but it does not scale to busy production systems, which is why companies use Postgres or MySQL there, where many transactions write at once and races are real.
</details>

## Traps

- Believing `transaction.atomic()` alone prevents double booking.
- Using `unique=True` on `slot`, which forbids ever re-booking after a cancellation.
- Catching `IntegrityError` inside the `atomic` block, which leaves a broken transaction.
- Testing only one request at a time in the browser and concluding "it works".
