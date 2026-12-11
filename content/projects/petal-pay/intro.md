## The story

Petal Pay is a wallet for the little shops of Bloom: the salon, the boba bar, the plant nursery. Customers top up with a card, send money to each other, and pay in one tap. It sounds simple until you remember what it holds: other people's money. A wallet that loses one rupee, pays a refund twice, or lets a stolen phone empty an account in a minute does not get a second chance.

This is the project interviewers will ask you about first. "Design a payments system" or "design a wallet" is a favourite system design question at product companies and fintechs, because it needs everything a senior engineer cares about: correct data, safe retries, rate limits, events, fraud checks, third parties you cannot trust blindly, and a way to *prove* the books are right. You will build each of those pieces with the same tools payment teams use: a double-entry ledger guarded by database constraints, Redis, Kafka and HMAC signatures.

You already have the foundations: constraints and transactions from Glow Closet and Bloom Salon, DRF from Moodboard, idempotency keys from the salon, the Strategy pattern from Plant Pal. Now they meet real infrastructure. ✿

## What you will build

A wallet and payments API at `/api/pay/`, built with Django REST Framework:

- **A double-entry ledger**: every rupee that moves is two entries that add up to zero, stored as integer paise.
- **Transfers that never overdraw**, guarded by the database itself, not just by an `if`.
- **Redis guards**: idempotency keys kept in Redis, so a retried transfer moves money once, and a per-wallet rate limit.
- **Fraud rules** as small, swappable classes: a new rule never touches the transfer code.
- **A Kafka event stream** fed by a transactional outbox, so no event is ever lost or invented.
- **Signed webhooks** from a payment provider, verified with HMAC-SHA256 and protected against replays.
- **Reconciliation**: a job that proves the ledger balances and points at any drift.

Bloom checks everything with local stand-ins (fakeredis and an in-memory event bus), so you need nothing installed. Each piece also runs against a real Redis or Kafka with one `docker run` line, if you want to see it for real.

## What you will be able to do

- Explain double-entry bookkeeping and why money is stored as integers, and design a ledger table on a whiteboard
- Make a write endpoint safe to retry with an idempotency key in Redis, and rate limit it
- Use Redis from Python with redis-py: `SET NX EX`, `INCR`, `EXPIRE`, pipelines and TTLs
- Publish events to Kafka with a transactional outbox, and explain at-least-once delivery, partitions and consumer groups
- Verify signed webhooks and explain HMAC, constant-time comparison and replay attacks
- Reconcile a ledger, and walk an interviewer through a payments system from the API to the books
