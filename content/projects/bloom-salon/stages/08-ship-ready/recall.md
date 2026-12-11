## Remember

- **Rate limiting** (DRF **throttling**) caps requests per client per time window and answers **429**. Guard expensive writes (booking), not cheap reads.
- A throttle counts requests in Django's cache, per user or per IP address. Tests that post a lot call `cache.clear()` first.
- `PageNumberPagination` (`page_size`, `?page=2`) answers `{"count", "next", "previous", "results"}`. Set it per viewset.
- **Versioning**: add `/v2/` next to the old API when a breaking change must reach clients you cannot update. Decide on purpose and write it down.
- **Layers**: views translate HTTP, services hold every rule, models hold data and constraints, and the edges (clock, payment gateway, notifications) sit behind interfaces you inject.
- **Dependencies point inward**: services never import DRF; views never touch transactions or database errors.
- A design doc is your interview script: requirements, entities, API, hard parts, scaling up.

## Interview questions

<details><summary>Design a ticket booking system like BookMyShow. Walk me through it.</summary>

**Requirements.** Users browse movies and shows, see free seats, hold seats while paying, pay, get a confirmation, and can cancel by a deadline. The rule that matters most: a seat is never sold twice for the same show. It must also survive retries and slow payment providers.

**Entities.** Movie, Screen, Seat (belongs to a screen), Show (a movie on a screen at a time), Booking (a customer's claim on seats for a show, with status held, confirmed, cancelled or expired, and an expiry time), Payment (pending, paid, failed, refunded). Times stored in UTC.

**API.** List shows; get free seats for a show; POST a booking (with an Idempotency-Key header); POST pay; POST cancel. Clear status codes: 201, 409 when a seat was just taken, 402 for a declined card, 202 when the payment outcome is unknown, 429 when rate limited.

**Double booking.** Checking then inserting is a race. I do the check and the insert in one transaction and back it with a unique constraint on active bookings per seat and show, so the database accepts only one; the loser gets a 409. On Postgres I can also lock rows with SELECT ... FOR UPDATE, keeping the constraint as the final guard.

**Holds.** A booking starts as a hold that expires after a few minutes. Availability treats it as taken only while now is before its expiry, so abandoned checkouts free themselves; a job tidies up.

**Retries.** Clients send an idempotency key; the key is stored with the booking under a unique constraint, so a retry returns the original booking.

**Payments.** A state machine. The pending row is written before calling the provider; a timeout stays pending and is settled later by reconciliation or a webhook, never guessed. The provider sits behind an interface.

**Notifications.** Emails go out after commit, through a queue at scale.

**Scaling up.** Postgres with indexes on (show, seat) and (show, start time); cache the free-seat map per show and invalidate on booking; rate limit booking per user; for a hugely popular show, a virtual waiting room (a queue that lets customers in a few at a time) in front of the booking endpoint; read replicas (read-only copies of the database) for browsing; background workers for emails and reconciliation.
</details>

<details><summary>How do you protect an API from being flooded with requests?</summary>

Rate limiting: count each client's requests per time window (per user, API key or IP address), usually in a fast shared store like Redis (Django's cache locally), and answer 429 Too Many Requests above the limit, with a Retry-After hint. Apply stricter limits to expensive or sensitive endpoints (booking, login) than to cheap reads. Add pagination so no single request can ask for unlimited rows, and timeouts so slow requests cannot pile up.
</details>

<details><summary>What would you change to run this for a thousand salons?</summary>

Move from SQLite to Postgres so many requests can write at once, and keep the constraints (they carry over). Add a salon foreign key to stylists, services and slots, and index the availability query (salon, stylist, start time). Cache availability per stylist and day, invalidated when a booking changes. Send emails and run expiry and reconciliation jobs through a task queue. Add authentication for customers and staff, and per-salon time zones. Monitor 409 and 429 rates and payment states that stay pending.
</details>

<details><summary>Walk me through the layers of your project and why they are separated.</summary>

Views translate HTTP: they validate input with serializers, call one service function, and map the result or a domain exception to a status code. Services hold all the business rules: availability, booking, holds, payments, cancellation. Models hold the data and the database constraints that make bad data impossible. Time, the payment provider and email sit behind small interfaces that are injected, so tests can control them. Dependencies point inward, so I could add a management command or swap the payment provider without touching the rules, and every hard case is tested without HTTP or real time.
</details>

<details><summary>When would you version an API, and how?</summary>

When I must make a breaking change (rename or remove a field, change a meaning) while clients I cannot update immediately, like released mobile apps, still use the old shape. The common way is a version in the URL (/api/v2/) or a header; the old version keeps working until clients have moved, then it is retired. Additive changes, like a new optional field, do not need a new version.
</details>

## Traps

- Throttling every endpoint, including the cheap reads customers need to browse.
- Turning on pagination or throttling globally and breaking another app's API.
- Letting business logic creep back into views "just this once".
- Answering a design question with technology names before requirements and entities.
