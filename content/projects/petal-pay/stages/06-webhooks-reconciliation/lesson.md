---
title: Signed webhooks and reconciliation
summary: Trust the payment provider only when its HMAC signature proves it, credit each payment once, and run a job that proves the whole ledger still balances.
minutes: 9
---

## Why this matters

Real top-ups start on a card. Mina pays ₹500 on the payment provider's checkout page, and the provider later calls *your* server to say "payment pay_123 captured". That call is a **webhook**: an HTTP request a third party sends you when something happens. Anyone on the internet can send a request to that URL too, so Petal Pay must prove each webhook really came from the provider, refuse old ones replayed by an attacker, and credit each payment once even though providers retry. Then, once a night, a careful team checks that the books still balance. This is the last piece, and it ties the whole system together.

## The idea

**HMAC signatures.** The provider and Petal Pay share a **secret** (from the provider's dashboard, stored in your settings, never in code you commit). For each webhook, the provider computes an **HMAC-SHA256**: a fingerprint of the message that can only be produced by someone who knows the secret. It sends the fingerprint in a header. You compute the same HMAC over the exact bytes you received and compare. If one byte of the body changed, or the sender did not know the secret, they do not match.

Your scheme, the same shape payment providers such as Stripe document:

```text
X-Petal-Timestamp: 1767225600
X-Petal-Signature: hex( HMAC-SHA256(secret, "1767225600." + raw body) )
```

Three details interviewers listen for:

1. **Sign the raw bytes.** Verify `request.body` exactly as it arrived, before any JSON parsing; re-encoding JSON can change spacing and break the signature.
2. **Compare in constant time.** `==` on strings stops at the first different character, and the time it takes leaks how much of a forged signature was right. `hmac.compare_digest` always takes the same time.
3. **Replay protection.** An attacker who captured one genuine webhook could send it again tomorrow. The timestamp is inside the signed message, so it cannot be changed, and you reject anything more than 5 minutes from now. Inside the window, a repeat is caught by the next idea.

**Exactly-once credit.** Providers deliver webhooks at least once and retry until you answer 2xx. So the payment id becomes the journal's unique `reference` (the column you added in stage 1). A second delivery finds it and answers `200 {"status": "duplicate"}` without crediting again. The database's unique constraint is the durable guard, even if Redis was wiped.

```mermaid
sequenceDiagram
    participant P as Provider
    participant W as Webhook view
    participant L as Ledger
    P->>W: POST, timestamp and signature
    W->>W: verify HMAC and age
    W->>L: top_up with reference pay_123
    L-->>W: journal 41
    W-->>P: 200 processed
    P->>W: same webhook again, a retry
    W-->>P: 200 duplicate, no new money
```

**Reconciliation.** A ledger makes promises; reconciliation checks them. Your job verifies three facts: every journal's entries sum to 0; all entries together sum to 0; every wallet's cached `balance` equals the sum of its entries. A mismatch is called **drift**: a bug, a manual SQL fix, a half-deployed change. The job **reports**, it does not "fix": automatically rewriting money hides the bug that caused it. It exits with an error so a scheduler (cron, from Plant Pal) alerts a human. In larger systems the same job also matches your records against the provider's settlement report and the bank statement.

## See it in code

A bakery's delivery partner (not your provider) signs its callbacks:

```python
import hashlib
import hmac

secret = b"whsec_bakery"
body = b'{"order": 7, "status": "delivered"}'
timestamp = 1900000000
signature = hmac.new(secret, f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()

forged_body = b'{"order": 7, "status": "refunded"}'
forged = hmac.new(secret, f"{timestamp}.".encode() + forged_body, hashlib.sha256).hexdigest()
```

```text
>>> len(signature)          # 32 bytes as hex
64
>>> hmac.compare_digest(signature, forged)
False
```

In a DRF view, read `request.body` **before** `request.data`: once DRF has parsed the stream, Django refuses to give you the raw body (`RawPostDataException`). And a webhook endpoint has no logged-in user; the signature is its authentication, so set `authentication_classes = []`.

## Clean code corner

**Make the real time an argument at the edge.** `verify()` takes `now` as a parameter; only the view reads the real clock. The pure function is trivial to test ("pretend it is 301 seconds later"), and the one line that touches the clock is easy to see.

```python
# Before: verify() hides a clock inside, so testing "too old" means waiting or patching
def verify(payload, timestamp, signature, secret):
    if time.time() - int(timestamp) > 300: ...

# After: the caller passes the time in
def verify(payload: bytes, *, timestamp: str, signature: str, secret: str, now: int) -> None: ...
webhooks.verify(payload, ..., now=int(time.time()))      # in the view
```

> [!CLEAN]
> Keep the core pure and push side effects (clocks, networks, randomness) to the edges.

## Interview corner

> [!INTERVIEW]
> "Webhooks are verified with an HMAC-SHA256 over the timestamp and the raw body, compared in constant time, rejected outside a five-minute window, and applied idempotently on the provider's payment id with a unique constraint; a nightly reconciliation job proves every journal sums to zero and cached balances match the entries, and alerts on drift."

- How do you know a webhook really came from the payment provider?
- What is a replay attack, and how do you stop one?
- What does your reconciliation job check, and why does it not fix problems by itself?

## Remember

- A webhook is a third party calling you. Verify before you trust.
- HMAC-SHA256 over `timestamp.raw_body` with a shared secret; compare with `hmac.compare_digest`.
- Reject timestamps more than 5 minutes away: replay protection.
- The payment id is the journal's unique `reference`: a repeat delivery is a 200 "duplicate", never a second credit.
- Reconciliation proves balanced journals, a zero-sum ledger and no drift, and alerts a human when not.
