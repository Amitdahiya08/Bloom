---
title: "Safe retries: idempotency keys"
summary: A phone on shaky Wi-Fi sends the same booking twice. Give each attempt a key, and the server answers a retry with the first result.
minutes: 7
---

## Why this matters

Mina books her haircut from the metro. The request reaches your server, the booking is saved, and then the train enters a tunnel and the response never arrives. Her app shows "Something went wrong" and offers a **Retry** button. She taps it. Without protection, the retry gets a 409 ("this slot was just taken", by *her*), or, for an endpoint without a slot rule, a second booking and a second charge. Mobile apps, payment SDKs and message queues all retry on their own, so every serious API has to answer one question: what happens when the same request arrives twice?

## The idea

In Boba Bar you learned that GET, PUT and DELETE are **idempotent** (doing them twice has the same effect as once) and POST is not. In Plant Pal you made a job idempotent with a natural key. Now you make a POST idempotent, with a key chosen by the client.

The client cannot tell "my request never arrived" from "it arrived, but the answer got lost". So the client names its *intention*. Before the first attempt, the app creates a random, unique string, usually a **UUID** (`uuid.uuid4()`, like `3f1c9a52-7d4e-4b8a-...`), and sends it in a header on every attempt of that one booking:

```text
POST /api/salon/bookings/
Idempotency-Key: 3f1c9a52-7d4e-4b8a-9c11-5d0e2b7f6a10
```

Think of the cafe order ticket from Plant Pal: if ticket 42 reaches the barista twice, she makes one drink. The server's rules:

1. **First time it sees the key**: do the work, and store the key with the result. Here the result *is* the booking, so the key is a column on `Booking`.
2. **Same key again, same request**: do nothing new. Return the booking made the first time, with the same 201.
3. **Same key, different request** (another slot, say): that is a bug in the client. Refuse with **422 Unprocessable Content**, instead of quietly returning the wrong booking.
4. **No key**: behave as before.

```mermaid
sequenceDiagram
    participant P as Mina's phone
    participant A as Salon API
    participant D as Database
    P->>A: POST booking, key k42
    A->>D: create booking 7 with key k42
    A--xP: response lost in a tunnel
    P->>A: retry POST booking, key k42
    A->>D: find booking with key k42
    D-->>A: booking 7
    A-->>P: 201, booking 7
```

**Two copies at the same instant.** Sometimes the retry arrives while the first attempt is still running. Both look up the key, both find nothing, both try to create. You know this race by now, and you know the fix: make the key column `unique=True`. One insert wins; the other gets `IntegrityError`, looks the key up again, finds the winner's booking and returns it.

**Keys do not live forever.** Real APIs (payment providers, for example) delete keys after a day or so. Keeping them on the booking row is the simple version for the salon; a busy system often uses a separate table of keys and saved responses, cleaned up by a job.

## See it in code

A gift-card shop (not your salon) lets customers top up a card. Without a key, a retried top-up adds the money twice:

```python
class TopUp(models.Model):
    card = models.CharField(max_length=20)
    amount = models.PositiveIntegerField()
    idempotency_key = models.CharField(max_length=100, unique=True, null=True, blank=True)


def top_up(card: str, amount: int, key: str | None = None) -> TopUp:
    if key and (earlier := TopUp.objects.filter(idempotency_key=key).first()):
        return earlier
    return TopUp.objects.create(card=card, amount=amount, idempotency_key=key)
```

```sh
>>> top_up("GIFT-1", 500, key="k-1").id
1
>>> top_up("GIFT-1", 500, key="k-1").id      # the retry
1
>>> TopUp.objects.count()
1
```

The view reads the key from the request headers. `request.headers` ignores upper and lower case:

```python
key = request.headers.get("Idempotency-Key") or None
```

The `or None` matters, as the Clean code corner explains. (`:=` is Python's "walrus" operator: it assigns and tests in one line.)

## Clean code corner

**Use NULL for "no value", not an empty string.** A unique column allows any number of NULLs (NULL means "unknown", and two unknowns are not equal), but only one `""`. Store `""` for "no key", and your second key-less booking crashes into the first.

```python
# Before: every booking without a key stores "", and the second one breaks the unique rule
idempotency_key = models.CharField(max_length=100, unique=True, blank=True, default="")
key = request.headers.get("Idempotency-Key", "")

# After: no key is NULL, and NULLs never clash
idempotency_key = models.CharField(max_length=100, unique=True, null=True, blank=True)
key = request.headers.get("Idempotency-Key") or None
```

> [!CLEAN]
> Say what you mean in your data: "missing" is NULL, not an empty value that pretends to be real.

## Interview corner

> [!INTERVIEW]
> "Clients cannot tell a lost request from a lost response, so they retry; I make the POST idempotent with a client-generated key stored under a unique constraint, so a retry returns the original result instead of creating a second one."

- What is an idempotency key, and who generates it?
- Two requests with the same key arrive 5 ms apart. What does each one do?
- The same key arrives with a different request body. What should the server do?

## Remember

- A retry is the client's only sensible move when it cannot see the result. Your API must survive it.
- The client generates one key (a UUID) per intention and sends it as `Idempotency-Key` on every attempt.
- Same key, same request: return the original result. Same key, different request: 422. No key: business as usual.
- A unique constraint on the key settles two copies arriving at the same moment.
- Store "no key" as NULL, not `""`.
