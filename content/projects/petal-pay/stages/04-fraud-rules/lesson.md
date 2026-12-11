---
title: Fraud rules as strategies
summary: Every risk team keeps adding rules. Make each rule a small class with one question, run them through an engine, and a new rule never touches the transfer code.
minutes: 7
---

## Why this matters

Mina's phone is stolen. The thief opens Petal Pay and tries to send her whole balance to a wallet created ten minutes ago. Rate limits slow attackers down; **fraud rules** stop transfers that look wrong. Every payments company has a risk team that writes new rules every week ("block new wallets sending large amounts", "flag transfers above ₹50,000"). If each rule means editing the transfer function, that function becomes the scariest code in the company. Here you make rules plug in.

## The idea

You met the **Strategy pattern** in Plant Pal: several interchangeable classes behind one small interface, chosen at run time. Fraud rules are a perfect fit:

- A **`TransferAttempt`**: a small frozen dataclass with everything a rule may look at: `source`, `destination`, `amount` and `now`.
- A **`FraudRule`** interface: a `code` (a short name, like `"max_amount"`) and one method, `violated(attempt) -> bool`.
- Rules: `MaxAmountRule` ("no single transfer above ₹50,000") and `NewWalletRule` ("a wallet younger than a day sends at most ₹5,000 at a time").
- A **`FraudEngine`** holding a list of rules. `check(attempt)` asks each rule in turn and returns the code of the first one violated, or `None`.

```mermaid
flowchart LR
    T["transfer()"] --> E["FraudEngine.check"]
    E --> R1["MaxAmountRule"]
    E --> R2["NewWalletRule"]
    E --> R3["your next rule"]
    E -- "a code" --> B["TransferBlocked, 403"]
    E -- None --> P["post_journal"]
```

This gives you three SOLID letters at once. **Single responsibility**: each rule answers one question. **Open/Closed**: a new rule is a new class added to a list; the engine and `transfer()` stay closed for modification. **Dependency Inversion**: `transfer()` accepts any engine (`fraud=` argument), so a test can pass an engine with one rule that blocks everything, and production uses `default_engine()`.

**Why pass `now` in?** `NewWalletRule` compares `now` with the wallet's `created_at`. If the rule called `timezone.now()` itself, a test could not say "pretend it is two days later". Putting `now` on the attempt (filled by `transfer()` with the real time unless a caller passes one) keeps every rule a pure function of its input: easy to test, easy to explain. You did the same with the salon's clock.

**What happens on a block?** The service raises `TransferBlocked` carrying the rule's code; the view answers **403 Forbidden** with `{"error": "...", "rule": "new_wallet_limit"}`. 403 means "I understood you, and I refuse". Real systems often have a third outcome, **review** (hold the money until a person looks), and score-based models; a rule engine like yours is where most teams start, and those rules keep running next to any model.

**Order matters.** Fraud rules run *before* `post_journal`, so a blocked transfer writes nothing. And because the rate limit and idempotency run in the view before the service, a replayed retry of a blocked transfer gets the same 403 from Redis without re-running the rules.

## See it in code

A signup form (not your transfers) checks for bots with the same shape:

```python
@dataclass(frozen=True)
class Signup:
    email: str
    signups_from_ip_today: int


class DisposableEmailRule:
    code = "disposable_email"

    def violated(self, signup: Signup) -> bool:
        return signup.email.endswith("@mailinator.com")


class TooManyFromOneIpRule:
    code = "ip_velocity"

    def __init__(self, limit: int = 5) -> None:
        self.limit = limit

    def violated(self, signup: Signup) -> bool:
        return signup.signups_from_ip_today > self.limit
```

```text
>>> rules = [DisposableEmailRule(), TooManyFromOneIpRule()]
>>> signup = Signup("bot@mailinator.com", 9)
>>> [rule.code for rule in rules if rule.violated(signup)]
['disposable_email', 'ip_velocity']
```

Rules take their limits in `__init__` with sensible defaults, so the risk team can tune `TooManyFromOneIpRule(limit=3)` without a code change to the rule.

## Clean code corner

**Replace a growing `if` chain with a list of objects.** The "before" grows by one `if` per rule, and every new rule risks breaking the others.

```python
# Before: transfer() knows every rule
if amount > 5_000_000:
    raise TransferBlocked("max_amount")
if now - source.created_at < timedelta(days=1) and amount > 500_000:
    raise TransferBlocked("new_wallet_limit")

# After: transfer() knows one engine
if rule := engine.check(TransferAttempt(source, destination, amount, now)):
    raise TransferBlocked(rule)
```

> [!CLEAN]
> Open for extension, closed for modification: adding behaviour should mean adding code, not editing code that already works.

## Interview corner

> [!INTERVIEW]
> "Fraud checks run before the ledger write as a rule engine: each rule is a small Strategy class with a code and one method, the engine runs a configurable list, and the transfer service depends only on the engine, so the risk team adds rules without touching money movement."

- How would you add a new fraud rule without redeploying the transfer logic?
- Where do fraud checks run relative to the database write, and why?
- Block, review or allow: how would you add a "review" outcome?

## Remember

- A fraud rule: a class with a `code` and `violated(attempt) -> bool`.
- The engine runs a list of rules and returns the first broken rule's code, or `None`.
- `transfer(..., fraud=engine)` lets tests and production choose the rules (Dependency Inversion).
- `now` travels inside the attempt, so time-based rules are testable.
- A block raises `TransferBlocked`; the API answers 403 with the rule's code; nothing is written.
