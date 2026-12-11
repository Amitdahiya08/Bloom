## What you will build

A small fraud engine in `pay/fraud.py`, wired into every transfer. Two rules ship today; the design lets the risk team add more without touching `transfer()`.

| Piece | Contract |
|---|---|
| `TransferAttempt` | frozen dataclass: `source`, `destination`, `amount` (paise), `now` (aware datetime) |
| `MaxAmountRule()` | `code = "max_amount"`; violated when `amount` is above `5_000_000` (₹50,000) |
| `NewWalletRule()` | `code = "new_wallet_limit"`; violated when the source wallet is younger than 1 day (`now - source.created_at`) **and** `amount` is above `500_000` (₹5,000) |
| `FraudEngine(rules)` | `check(attempt) -> str \| None`: the code of the first violated rule, or `None`. Works with any object that has `code` and `violated(attempt)` |
| `default_engine()` | an engine with both rules |
| `services.transfer(..., *, memo="", fraud=None, now=None)` | runs `fraud` (or `default_engine()`) with `now` (or the current time) **before** posting. Raises `TransferBlocked`, whose `.rule` is the code |
| `POST /api/pay/transfers/` | a blocked transfer → `403` `{"error": "...", "rule": "<code>"}`, nothing saved |

## Steps

1. **The attempt and one rule.** Create `pay/fraud.py` with `TransferAttempt`, a `FraudRule` Protocol and `MaxAmountRule` (limit in `__init__`, default `5_000_000`). Run your checks: the first one goes green.

2. **The time-based rule.** `NewWalletRule(limit=500_000, min_age=timedelta(days=1))`. It reads `attempt.now`, never the clock.

3. **The engine.** `FraudEngine` stores its rules and returns the first violated rule's `code`. Add `default_engine()`.

4. **Wire it in.** In `services.transfer`, add `TransferBlocked` (store the code on `self.rule`), the `fraud` and `now` keyword arguments, and check the attempt right after the amount and same-wallet checks, before `post_journal`. The walrus operator reads nicely: `if rule := engine.check(attempt): raise TransferBlocked(rule)`.

5. **403 in the view.** In `send_money`, catch `services.TransferBlocked` and answer 403 with `error` and `rule`.

6. **Get blocked.** Open a fresh wallet, top it up with ₹10,000 and try to send ₹6,000 (see Try it): 403, `new_wallet_limit`. ✿ Run your checks.

## Done when

- `MaxAmountRule` flags transfers above ₹50,000 and allows exactly ₹50,000.
- `NewWalletRule` limits wallets younger than a day to ₹5,000 per transfer.
- `FraudEngine` runs any rule object and returns the first violated code, or `None`.
- `services.transfer(..., fraud=engine)` raises `TransferBlocked` and moves nothing.
- A blocked transfer through the API answers 403 with the rule's code.

## Try it

Create a wallet (POST `{"name": "Thief"}` to `/api/pay/wallets/`), top it up with `{"amount": 1000000}`, then POST to `/api/pay/transfers/` (use your new wallet's id as `from_wallet`; here it is 5):

```json
{"from_wallet": 5, "to_wallet": 1, "amount": 600000}
```

`403` with `"rule": "new_wallet_limit"`. Now make the wallet older in the shell and try again:

```sh
uv run python manage.py shell -c "from datetime import timedelta; from django.utils import timezone; from pay.models import Wallet; Wallet.objects.filter(pk=5).update(created_at=timezone.now() - timedelta(days=3))"
```

It goes through. ₹60,000 (`6000000`) is still blocked by `max_amount`.

## If you get stuck

- **`can't subtract offset-naive and offset-aware datetimes`**: `now` must be aware. Use `django.utils.timezone.now()`, and aware datetimes in your own tests.
- **Earlier checks now answer 403**: a limit is off by one or in rupees instead of paise. Above `500_000` paise is blocked; exactly `500_000` is allowed.
- **The engine check does not stop the transfer**: `check` must return the rule's `code` (a non-empty string), and `transfer` must raise when it gets one.
- **A custom rule in the checks is ignored**: `transfer` must use the `fraud` engine it was given, and only fall back to `default_engine()` when it is `None`.
