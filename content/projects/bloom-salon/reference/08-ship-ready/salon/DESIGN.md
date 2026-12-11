# Bloom Salon: design

A booking API for a small beauty salon. Customers pick a service, a stylist and a
free time slot, hold it for 10 minutes, pay, and can cancel. There is no login: a
customer is a name and an email on the booking.

## Domain model

- **Service**: something the salon sells (Haircut, 45 minutes, 600 rupees).
- **Stylist**: a person. Each stylist offers some services (many-to-many).
- **Slot**: one stretch of one stylist's time, with a start and an end.
- **Booking**: a customer's claim on one slot for one service, with a status.
- **Payment**: one attempt to charge for a booking, with its own status.

```mermaid
erDiagram
    SERVICE }o--o{ STYLIST : "offered by"
    STYLIST ||--o{ SLOT : has
    SLOT ||--o{ BOOKING : "claimed by"
    SERVICE ||--o{ BOOKING : "booked as"
    BOOKING ||--o{ PAYMENT : "paid by"
```

## Rules

- A service lasts more than 0 minutes. A slot ends after it starts. A stylist never
  has two slots starting at the same moment. (Check and unique constraints.)
- A slot has at most one active booking (held or confirmed). (Partial unique constraint.)
- A booking has at most one payment that is pending or paid. (Partial unique constraint.)
- A hold lasts 10 minutes. It counts only while `expires_at > now`.
- A confirmed booking can be cancelled, with a full refund, up to 24 hours before it starts.
- Times are stored in UTC and shown in salon time (Asia/Kolkata). Money is whole rupees.

Booking lifecycle: `held -> confirmed -> cancelled`, `held -> cancelled`, `held -> expired`.
Payment lifecycle: `pending -> paid -> refunded`, `pending -> failed`.

## API

All under `/api/salon/`. Errors look like `{"error": "..."}`.

| Method and path | Does | Answers |
|---|---|---|
| GET `services/`, `stylists/` | the catalogue, 10 per page | 200 |
| GET `slots/?stylist=1&date=2031-03-14` | free slots that day, salon time | 200, 400 |
| POST `bookings/` (optional `Idempotency-Key` header) | hold a slot for 10 minutes | 201, 400, 409, 422, 429 |
| GET `bookings/<id>/` | one booking | 200, 404 |
| POST `bookings/<id>/pay/` with `{"token": "tok_ok"}` | charge through the gateway | 200 paid, 402 declined, 202 unknown, 409 |
| POST `bookings/<id>/cancel/` | cancel, refund if paid | 200, 409, 503 |

## Preventing double booking

Two customers can ask for the same slot at the same moment. Both check "is it
free?", both see yes, both insert. The check alone cannot stop this race.

1. The check and the insert run inside one `transaction.atomic()` block.
2. A partial `UniqueConstraint` on `slot` (where status is held or confirmed) is the
   real guard: the database accepts only one of the two inserts.
3. The loser's `IntegrityError` becomes `SlotUnavailable`, and the API answers 409.

On SQLite only one write transaction runs at a time, so writes queue up. On
Postgres I would add `select_for_update()` to lock the slot row, and keep the
constraint as the final guard.

Retries are safe too: with an `Idempotency-Key`, a repeated request returns the
booking made the first time. The key column is unique, so two copies of one
request cannot both create a booking.

## Trade-offs

- **Fixed slots, not free-form times.** Simple to query and to protect with one
  constraint. A real salon with services of different lengths would need overlap
  checks (an exclusion constraint on Postgres).
- **Lazy expiry.** A hold is over the moment `expires_at` passes; no job is needed
  for correctness. `expire_stale_holds()` only tidies up.
- **Payment timeouts stay pending.** We never guess. A reconciliation job would ask
  the provider later and settle the payment.
- **No login.** Anyone with a booking id can see it or cancel it. Next step: token
  auth (as in Moodboard), or a secret reference code per booking.
- **No API version in the URL.** One client today. If a breaking change comes, add
  `/api/salon/v2/` next to the old version rather than changing it.

## Open questions

- Should a booking remember the price at the time of booking, in case prices change?
- What should happen if a payment succeeds after its hold has already expired?
  (Refund automatically, and tell the customer.)
- Should stylists be able to block out time (holidays) without deleting slots?
