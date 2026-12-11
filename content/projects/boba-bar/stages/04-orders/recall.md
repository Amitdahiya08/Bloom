## Remember

- Nested JSON (a list of objects inside an object) maps to a parent model plus child rows with a ForeignKey.
- **Never trust the client's price.** The client sends ids and quantities; the server reads prices from the database.
- Snapshot `unit_price` on each line, so old orders never change when the menu does.
- A **transaction** groups writes; `transaction.atomic()` keeps all or none of them (**rollback** undoes them).
- Validate everything first, then write inside the transaction.
- `on_delete=PROTECT` keeps drinks that are in orders; answer `409 Conflict` instead of crashing.
- Name your limits: `MAX_QUANTITY = 20`, not a bare `20`.

## Interview questions

<details><summary>How do you stop a user from changing the price in an order request?</summary>

The server never uses prices from the request. The client sends only product ids and quantities; the server looks up each price in its own database, computes line totals and the order total itself, and stores them. The same rule applies to discounts and anything else that affects money or permissions.
</details>

<details><summary>What is a database transaction? What does atomic mean?</summary>

A transaction is a group of database operations treated as one unit. Atomic means all of them succeed (commit) or none of them do (rollback), so the database never holds half an order. In Django I wrap the writes in `transaction.atomic()`. Atomicity is the A in ACID, together with Consistency, Isolation and Durability.
</details>

<details><summary>Why store unit_price on each order line?</summary>

Prices change over time, but an order is a record of what happened. Copying the price at the time of the order (a snapshot) keeps receipts, refunds and reports correct even after the menu price changes.
</details>

<details><summary>What status code would you return when a request conflicts with the current state, like deleting a product that has orders?</summary>

`409 Conflict`, with a clear message and, ideally, what to do instead ("mark it unavailable"). It is the client's request that cannot be applied right now, not a server failure, so it must not be a 500.
</details>

## Traps

- Creating the `Order` before checking every line leaves half-saved orders without a transaction.
- Querying `filter(pk="abc")` raises `ValueError`; check the type first.
- `transaction.atomic` does not stop two customers from buying the last item at the same moment: that is a race condition, solved later with locks and constraints.
- Reading `drink.price` when displaying an old order shows today's price; use the line's `unit_price`.
