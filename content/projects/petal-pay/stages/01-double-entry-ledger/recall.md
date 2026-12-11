## Remember

- Money is a whole number of the smallest unit: paise. `BigIntegerField`, never `FloatField`.
- Double-entry: every movement is a journal of entries that add up to zero.
- The outside world is a system wallet (`bank`), whose negative balance mirrors what users hold.
- A balance is derived: the sum of the wallet's entries.
- The ledger is append-only. Mistakes are fixed by a new, reversing journal.
- Row rules (no zero entries) are database constraints. The cross-row rule (sum is zero) is checked by the one write path, `post_journal`.
- `post_journal` checks first, then writes everything inside one transaction.

## Interview questions

<details><summary>How do you store money in a database, and why?</summary>

As an integer count of the currency's smallest unit (paise, cents), in a 64-bit integer column, together with the currency. Binary floats cannot represent most decimal fractions exactly, so sums drift by tiny amounts that add up. Some systems use a fixed-point decimal type instead; the point is the same: exact arithmetic, never floats.
</details>

<details><summary>What is a double-entry ledger?</summary>

A record where every money movement is written as two or more entries, at least one debit and one credit, that add up to zero. Money is moved between accounts, never created. Balances are computed from the entries, the ledger is append-only, and any imbalance points straight at the movement that caused it.
</details>

<details><summary>Why keep entries instead of just updating a balance column?</summary>

An entry log explains every balance: you can answer "why is this wallet at ₹300?" by listing its entries, rebuild balances after a bug, audit history, and reconcile against the bank. A bare balance column only tells you the current number, and once it is wrong you cannot say how it got there.
</details>

<details><summary>Where does the money for a top-up come from in your ledger?</summary>

From a system account that represents the outside world (here a `bank` wallet). The top-up journal debits it and credits the user. Its balance is negative and equals, with the opposite sign, everything users hold, so the whole ledger still sums to zero.
</details>

## Traps

- Using `FloatField` (or `DecimalField` with float arithmetic) for money.
- Writing `Entry` rows from several places, so one of them forgets the zero-sum rule.
- Creating the journal before checking the lines, leaving a half-written journal behind.
- Editing or deleting entries to "fix" a balance, which destroys the history.
