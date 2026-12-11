## The story

Bloom Salon is a little beauty salon with three stylists, a pink door and a waiting list that lives in a notebook. Twice last month two customers turned up for the same 11:00 haircut, because two people wrote in the notebook at the same time. The owner wants online booking, and she wants it to never, ever double-book.

This is the big one. "Design a booking system" (for a cinema, a doctor, a hotel, a salon) is one of the most common questions in entry-level interviews at product companies, because it touches everything at once: data modelling, APIs, time zones, concurrency, payments, retries and emails. Most candidates can draw boxes. Very few can say *exactly* how their design stops two people booking the same seat. After this project, you can, because you will have built it and watched it hold.

Everything you have learned comes together here: models and constraints from Glow Closet, JSON APIs from Boba Bar, Django REST Framework and tests from Moodboard, clean layers and patterns from Plant Pal. ✿

## What you will build

A booking API for the salon, at `/api/salon/`, built with Django REST Framework:

- **A design doc first**: the domain model, an ER diagram and the rules your data must follow.
- **Availability**: free slots for a stylist on a day, with time zones done right.
- **Booking that never double-books**, even when two customers press "Book" in the same millisecond.
- **Holds that expire**: a slot is yours for 10 minutes while you pay, then it frees itself.
- **Safe retries**: a phone that resends a request on shaky Wi-Fi gets the same booking back, never a second one.
- **Payments as a state machine**, through a payment gateway that can say yes, say no, or never answer.
- **Cancel, refund and notify**, with emails that go out only after the data is safely saved.
- **Ship-ready polish**: rate limits, pagination and a final architecture review you can present.

## What you will be able to do

- Answer "design a booking system" in an interview with a structure: requirements, entities, API, then the hard parts
- Explain a race condition with two timelines, and fix it with a transaction and a database constraint
- Test rules that depend on time, by passing a clock in instead of reading the real one
- Make any write endpoint safe to retry with an idempotency key
- Model payments (and anything with a lifecycle) as a state machine with allowed transitions
- Keep a growing codebase clean: thin views, rules in services, outside systems behind interfaces
