# Bloom Salon: design

A booking API for a small beauty salon. Customers pick a service, a stylist and a
free time slot, hold it, pay, and can cancel. No login: a customer is a name and
an email on the booking.

## Domain model

- **Service**: something the salon sells (Haircut, 45 minutes, 600 rupees).
- **Stylist**: a person. Each stylist offers some services (many-to-many).
- **Slot**: one stretch of one stylist's time, with a start and an end.
- **Booking**: a customer's claim on one slot for one service, with a status.

```mermaid
erDiagram
    SERVICE }o--o{ STYLIST : "offered by"
    STYLIST ||--o{ SLOT : has
    SLOT ||--o{ BOOKING : "claimed by"
    SERVICE ||--o{ BOOKING : "booked as"
```

A slot can have many bookings over time (a cancelled one, then a new one), but at
most one *active* booking at a time.

## Rules

- A service lasts more than 0 minutes (CheckConstraint).
- A slot ends after it starts (CheckConstraint).
- A stylist never has two slots starting at the same moment (UniqueConstraint).
- A booking's status is one of held, confirmed, cancelled, expired (choices).
- A slot has at most one active booking (held or confirmed). This is the rule that
  stops double booking; it becomes a database constraint when booking is built.
- All times are stored in UTC and shown in salon time (Asia/Kolkata).
- Money is whole rupees in an integer, never a float.

## Open questions

- How long may a customer hold a slot before paying? (Decided later: 10 minutes.)
- What happens if a customer pays and the payment provider does not answer?
- How late may a customer cancel and still get a refund?
- Should a booking remember the price at the time of booking, in case prices change?
