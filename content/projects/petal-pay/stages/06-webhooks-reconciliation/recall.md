## Remember

- A **webhook** is a third party calling your API when something happens. Verify before you trust.
- **HMAC-SHA256** with a shared secret over `timestamp.raw_body`; only the secret's holders can produce it.
- Verify the raw `request.body`, compare with `hmac.compare_digest` (constant time).
- **Replay protection**: the timestamp is signed; reject anything more than 5 minutes from now.
- Providers retry until 2xx: use the payment id as a unique journal `reference`, answer 200 "duplicate" to repeats.
- **Reconciliation** proves: every journal sums to 0, the whole ledger sums to 0, cached balances equal their entries (no **drift**).
- Reconciliation reports and alerts; people fix the cause. It never quietly rewrites money.

## Interview questions

<details><summary>How do you secure a webhook endpoint?</summary>

Require a signature: the sender computes an HMAC (for example SHA-256) of a timestamp plus the raw request body with a shared secret and sends it in a header. The receiver recomputes it over the exact bytes received, compares in constant time, and rejects requests whose timestamp is outside a small window (a few minutes) to stop replays. Serve it over HTTPS, keep the secret out of source control, support rotating it, and process events idempotently because the sender retries.
</details>

<details><summary>Why compare signatures with hmac.compare_digest instead of ==?</summary>

`==` can return as soon as it finds the first different character, so response timing leaks how many leading characters of a guess were right. Over many attempts an attacker could build a valid signature character by character. `compare_digest` takes the same time regardless of where the strings differ.
</details>

<details><summary>Webhooks arrive at least once and maybe out of order. How do you handle that?</summary>

Make processing idempotent: key the effect on a stable id from the provider (event id or payment id) with a unique constraint, and answer 200 for duplicates so the sender stops retrying. For ordering, do not assume arrival order; use the object's current state (or fetch it from the provider's API) and only allow valid state transitions, so a late "payment.created" cannot undo a "payment.captured".
</details>

<details><summary>What does a reconciliation job do in a payments system?</summary>

It independently checks that records agree: internally (every journal balances, cached balances match entries) and externally (your ledger against the provider's settlement reports and the bank statement, matched by shared references). It classifies mismatches (missing on one side, amount differences, stuck states), applies only safe, idempotent repairs, and alerts people for the rest. It runs on a schedule and on demand after incidents.
</details>

## Traps

- Verifying the signature against re-serialised JSON instead of the raw body.
- Comparing signatures with `==`.
- Answering 4xx or 5xx to a duplicate webhook, so the provider keeps retrying.
- "Fixing" drift automatically and losing the evidence of the bug that caused it.
