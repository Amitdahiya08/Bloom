## Remember

- A **double spend** is two debits that each saw the old balance. It lives in the gap between read and write.
- The cached `balance` column is a fast copy of the sum of entries, updated in the same transaction.
- `update(balance=F("balance") + amount)` does the arithmetic inside the database, in one statement.
- A `CheckConstraint` (system wallet, or balance ≥ 0) is the final guard; a violation raises `IntegrityError`.
- `transaction.atomic` rolls back the journal, entries and balances together when any part fails.
- The service turns `IntegrityError` into `InsufficientFunds`; the view turns that into 409.
- Update wallets in a fixed order to avoid deadlocks. On Postgres, `select_for_update()` locks rows when a check needs more than one number.

## Interview questions

<details><summary>How do you prevent a double spend in a wallet?</summary>

Never decide in application code from a value read earlier. Do the debit as one atomic, conditional statement in the database (an `UPDATE ... SET balance = balance - x` guarded by a check constraint, or `WHERE balance >= x`), inside the same transaction that writes the ledger entries. If the condition fails, the whole transaction rolls back and the API answers 409. For more complex checks, lock the account row with `SELECT ... FOR UPDATE` first.
</details>

<details><summary>Why have a balance column if balances are derived from entries?</summary>

Speed. Summing all entries on every request gets slower as history grows. The column is a cache maintained in the same transaction as the entries, so it is always consistent with them, and it gives the database something to put a constraint on. Because the entries remain the source of truth, the cache can be verified and rebuilt at any time (reconciliation).
</details>

<details><summary>What is a deadlock and how do you avoid it in transfers?</summary>

Two transactions each hold a lock the other needs, so both wait forever (the database eventually kills one). A transfer A→B and a transfer B→A that lock their source first can do exactly this. Taking locks in one global order, for example by account id, removes the cycle.
</details>

<details><summary>Why answer 409 for insufficient funds rather than 400?</summary>

The request is well-formed (400 is for malformed input); it conflicts with the current state of the resource, the balance. 409 Conflict says "valid request, but not possible right now". Some payment APIs use 402 or a 4xx with an error code like `insufficient_funds`; what matters is a consistent, documented choice.
</details>

## Traps

- Checking `if wallet.balance >= amount` in Python and trusting it, with no database guard.
- Forgetting that system wallets must be allowed below zero, so every top-up fails.
- Updating balances outside the transaction that writes the entries, so a failure leaves them out of step.
- Catching `IntegrityError` in the view instead of translating it in the service.
