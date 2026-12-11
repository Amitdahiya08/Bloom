## What you will build

Booking becomes safe to retry. A client may send an `Idempotency-Key` header; a repeat of the same request with the same key gets the booking made the first time, never a second booking and never a 409 for its own slot.

| Piece | Contract |
|---|---|
| `Booking.idempotency_key` | `CharField(max_length=100, unique=True, null=True, blank=True)` |
| `book_slot(..., idempotency_key=None)` | new keyword argument. With a key seen before for the same slot, service and email: returns that earlier booking. With a key seen before for a different request: raises `IdempotencyKeyReused` (a new exception in `salon/services.py`) |
| `POST /api/salon/bookings/` with header `Idempotency-Key: <key>` | first time: `201` as before, key stored. Same key and same body again: `201` with the **same** booking `id`, nothing new saved |
| | same key, different slot (or service, or email): `422` with `{"error": "..."}`, nothing saved |
| | no header: exactly as before; many bookings without a key never clash |

A different key is a different intention: a new key for a taken slot still answers `409`. Keys longer than 100 characters may answer `400` (your choice).

## Steps

1. **The column.** Add `idempotency_key` to `Booking` exactly as in the table, make and apply the migration. Run your checks: the unique-key check goes green.

2. **Read the header.** In your viewset's `create`, read `key = request.headers.get("Idempotency-Key") or None` and pass it on: `services.book_slot(**incoming.validated_data, idempotency_key=key)`.

3. **Replay in the service.** In `book_slot`, before doing any work: if there is a key and a booking with that key exists, compare its `slot_id`, `service_id` and `customer_email` with this request. Same request: return the earlier booking. Different: raise `IdempotencyKeyReused`. Small helpers keep `book_slot` readable, for example `booking_for_key(key)` and `replay(earlier, ...)`.

4. **Store the key.** Pass `idempotency_key=idempotency_key` to `Booking.objects.create(...)`.

5. **The rare race.** Two copies with the same key can both miss the lookup and both insert. One gets `IntegrityError`. In your `except IntegrityError` branch, look the key up once more: if the booking is there now, replay it; otherwise the slot was taken, so raise `SlotUnavailable` as before.

6. **422 in the view.** Catch `services.IdempotencyKeyReused` and answer `422` (`status.HTTP_422_UNPROCESSABLE_ENTITY`) with an `error` that tells the client to use a new key for a new booking.

7. **Retry like a phone would.** Send the same request twice with the same key (see Try it). Both answers have the same `id`, and the admin shows one booking. ✿ Run your checks.

## Done when

- The database refuses two bookings with the same `idempotency_key`.
- The same request sent twice with the same key returns the same booking (201 both times), and only one exists.
- A new key for an already-taken slot still answers 409.
- The same key with a different request answers 422 and saves nothing.
- Bookings without a key never clash with each other.
- `book_slot(..., idempotency_key=...)` called twice returns the same booking.

## Try it

DRF's browsable form cannot add headers, so use curl. Pick a free slot id, then run this twice:

```sh
curl -X POST http://127.0.0.1:8000/api/salon/bookings/ -H "Content-Type: application/json" -H "Idempotency-Key: my-first-key" -d "{\"slot\": 5, \"service\": 1, \"customer_name\": \"Mina\", \"customer_email\": \"mina@example.com\"}"
```

Same `id` both times. Now change `"slot": 5` to another free slot and keep the key: 422. Make your own keys in Python with `import uuid; print(uuid.uuid4())`.

## If you get stuck

- **The second booking without a key answers 409**: you store `""` instead of NULL. Use `null=True` on the field and `or None` when reading the header, then make and apply the migration.
- **The retry answers 409**: the replay check runs too late. Look the key up *before* the "is it free?" check: the first attempt's booking is what makes the slot look taken.
- **The retry answers 422 although nothing changed**: compare ids with ids (`earlier.slot_id == slot.pk`), not a model with an id.
- **`TypeError: book_slot() got an unexpected keyword argument 'idempotency_key'`**: add it to the signature with a default of `None`.
