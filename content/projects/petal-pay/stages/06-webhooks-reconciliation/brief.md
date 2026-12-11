## What you will build

The finale. The payment provider can now top up wallets through a signed webhook, and a reconciliation command proves the whole ledger balances. Then you put Petal Pay at the top of your resume.

| Piece | Contract |
|---|---|
| `studio/settings.py` | `PAY_WEBHOOK_SECRET = os.environ.get("PAY_WEBHOOK_SECRET", "whsec_petal_local_dev")` |
| `pay/webhooks.py` | `sign(payload: bytes, timestamp: int, secret: str) -> str` = hex HMAC-SHA256 of `f"{timestamp}."` + payload. `verify(payload, *, timestamp, signature, secret, now)` returns `None` or raises `WebhookRejected` (bad/missing timestamp, more than 300 s from `now`, or signature mismatch, compared with `hmac.compare_digest`) |
| `POST /api/pay/webhooks/provider/` | URL name `pay:provider-webhook`. Headers `X-Petal-Timestamp`, `X-Petal-Signature`. Body `{"id": "evt_...", "type": "payment.captured", "data": {"wallet": id, "amount": paise, "payment_id": "pay_..."}}` |
| | bad signature or stale timestamp → `400` `{"error"}`. First delivery → `200` `{"status": "processed"}`, wallet credited by a top-up whose journal `reference` is the `payment_id`. Same payment again → `200` `{"status": "duplicate"}`, no credit. Other event types → `200` `{"status": "ignored"}` |
| `pay/reconciliation.py` | `reconcile()` returns a report with `.ok` (bool), `.unbalanced_journals` (list of journal ids) and `.drifted_wallets` (list of dicts with at least `"wallet"`, the wallet id) |
| `manage.py reconcile_ledger` | prints a summary; on a healthy ledger the output includes the word "balanced"; when anything is off it lists it and raises `CommandError` |

## Steps

1. **The secret.** Add `PAY_WEBHOOK_SECRET` to settings. Run your checks: the reconciliation checks can already run, the webhook ones need the next steps.

2. **Sign and verify.** Write `pay/webhooks.py`: `WebhookRejected`, `sign`, and `verify` (parse the timestamp, check its age against `now`, then compare signatures). Try it in the shell with the lesson's example.

3. **Credit once.** In `services.py`, `record_captured_payment(wallet, amount, payment_id) -> Journal | None`: return `None` if a journal with that `reference` exists, else `top_up(wallet, amount, reference=payment_id)`; catch `IntegrityError` (two deliveries at the same instant) and return `None`.

4. **The endpoint.** A `ProviderWebhookView(APIView)` with `authentication_classes = []` and `permission_classes = [AllowAny]`. Read `request.body` first, verify with `now=int(time.time())` (400 on `WebhookRejected`), `json.loads` the body, ignore other types, validate `data` with a small `CapturedPaymentSerializer` and call the service. Add the path in `pay/urls.py`.

5. **Reconcile.** `pay/reconciliation.py`: a `Report` dataclass and `reconcile()`. Journals: `Journal.objects.annotate(total=Sum("entries__amount"))`, keep those whose `total or 0` is not 0. Wallets: annotate the sum of entries and compare with `balance`. Then `pay/management/commands/reconcile_ledger.py` prints the report and raises `CommandError` unless `report.ok`.

6. **Prove it.** Run `uv run python manage.py reconcile_ledger`: balanced. Break it on purpose (see Try it), run it again, and watch it point at the wallet. ✿ Run your checks, then read the resume section below. You earned it.

## Done when

- `verify` accepts a correct signature and rejects a changed body or a timestamp more than 5 minutes old.
- A correctly signed `payment.captured` webhook credits the wallet, with the payment id as the journal's reference.
- A wrong signature, a changed body or an hour-old timestamp answers 400 and credits nothing.
- The same payment delivered twice credits the wallet once.
- `reconcile()` passes a healthy ledger and reports drifted wallets and unbalanced journals.
- `reconcile_ledger` says "balanced" when all is well and fails loudly when it is not.

## Try it

Send yourself a signed webhook from the shell (it signs with your settings' secret and posts with Django's test client):

```sh
uv run python manage.py shell -c "import json, time; from django.conf import settings; from django.test import Client; from pay.webhooks import sign; body = json.dumps({'id': 'evt_1', 'type': 'payment.captured', 'data': {'wallet': 1, 'amount': 50000, 'payment_id': 'pay_1'}}).encode(); ts = int(time.time()); r = Client().post('/api/pay/webhooks/provider/', body, content_type='application/json', headers={'X-Petal-Timestamp': str(ts), 'X-Petal-Signature': sign(body, ts, settings.PAY_WEBHOOK_SECRET)}); print(r.status_code, r.json())"
```

`200 {'status': 'processed'}`; run it again: `duplicate`. Then break the books and catch it:

```sh
uv run python manage.py shell -c "from pay.models import Wallet; Wallet.objects.filter(pk=1).update(balance=1)"
uv run python manage.py reconcile_ledger
```

It names wallet 1 and exits with an error. Put the right number back with the shell (the sum of its entries), and it is balanced again.

## If you get stuck

- **`RawPostDataException: You cannot access body after reading from request's data stream`**: read `request.body` before touching `request.data`.
- **Every webhook answers 400 "signature does not match"**: sign exactly `f"{timestamp}.".encode() + body` with the same secret, and compare hex with hex.
- **The second delivery credits again**: the payment id is not stored as the journal's `reference`, or `record_captured_payment` does not look it up first.
- **`reconcile()` misses the stray journal**: annotate with `Sum("entries__amount")` and compare `total or 0` with 0 in Python.

## Put it on your resume

Measure your own numbers first (count your checks, endpoints and tests), then adapt:

- Built **Petal Pay**, a wallet and payments ledger in Django REST Framework: a **double-entry ledger** in integer paise with database constraints that make overdrafts impossible, verified by a reconciliation job and **41 automated checks**.
- Made money movement **safe to retry and hard to abuse**: idempotency keys and per-wallet rate limiting in **Redis** (redis-py), plus a pluggable **fraud-rule engine** (Strategy pattern) that blocks risky transfers before they reach the ledger.
- Published every ledger event to **Kafka** through a **transactional outbox** (at-least-once, keyed per wallet for ordering), and ingested payment-provider **webhooks verified with HMAC-SHA256** and replay protection, crediting each payment exactly once.

**"Tell me about this project" (60 seconds):**

> Petal Pay is a wallet and payments backend I built in Django. The core is a double-entry ledger: every movement is a journal whose entries sum to zero, money is stored as integer paise, and a check constraint means a user balance can never go negative, even when two transfers race. Around that I built the infrastructure a payments API needs. Transfers take an idempotency key that I store in Redis with the response, so a mobile retry never moves money twice, and Redis also rate limits each wallet. Before money moves, a rule engine runs fraud rules, each a small class, so new rules don't touch the transfer code. Every change writes an event to an outbox table in the same transaction, and a relay publishes it to Kafka, which solves the dual-write problem. Card top-ups arrive as webhooks that I verify with an HMAC signature and a timestamp window, and the payment id is a unique reference, so duplicates are harmless. Finally, a reconciliation command proves the ledger balances and flags any drift. Everything runs locally against fakeredis and an in-memory bus, and switches to real Redis and Kafka with one environment variable.

Practise it out loud three times. This is the project they will ask about first. ♡
