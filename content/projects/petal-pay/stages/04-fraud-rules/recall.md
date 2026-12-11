## Remember

- Fraud rules stop transfers that look wrong; rate limits only slow things down.
- Strategy pattern: each rule is a class with `code` and `violated(attempt) -> bool`.
- `FraudEngine` runs a list of rules and returns the first violated code, or `None`.
- Open/Closed: a new rule is a new class in the list; `transfer()` does not change.
- Dependency Inversion: `transfer(..., fraud=engine)` lets tests inject rules.
- `now` is part of the attempt, so time-based rules are pure and testable.
- Checks run before `post_journal`; a block raises `TransferBlocked` and the API answers 403 with the rule code.

## Interview questions

<details><summary>How would you design a fraud-check step in a payments system?</summary>

Run it synchronously before money moves, as an engine over a list of independent rules (amount limits, new-account limits, velocity, blocklists), each returning allow or block (and in larger systems a risk score or a "review" outcome). Rules get a read-only snapshot of the attempt, including the time, so they are pure and testable. Decisions are logged with the rule that fired so the risk team can tune rules and investigate. Heavier analysis (models, graph checks) can run asynchronously on the event stream.
</details>

<details><summary>Which SOLID principles does a rule engine show?</summary>

Single responsibility (each rule checks one thing), Open/Closed (new rules are added, existing code is not edited), Liskov substitution (any rule can replace any other behind the interface), and Dependency Inversion (the transfer service depends on an engine abstraction it is given, not on concrete rules).
</details>

<details><summary>Why return 403 for a blocked transfer, and what would you put in the body?</summary>

403 Forbidden says the request was understood but is refused. The body carries a stable, machine-readable code (`"rule": "new_wallet_limit"`) so the app can show the right message, plus a human-readable error. Real systems are careful not to reveal too much detail to an attacker, so the code shown to clients may be more general than the internal reason.
</details>

## Traps

- Adding each new rule as another `if` inside `transfer()`.
- Calling `timezone.now()` inside a rule, which makes it impossible to test "a day later".
- Running fraud checks after the ledger write, then trying to undo money that already moved.
- Mixing rupees and paise in limits (₹5,000 is `500_000` paise).
