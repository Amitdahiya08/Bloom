## Remember

- **Idempotent**: doing it twice has the same effect as doing it once. GET, PUT and DELETE are; POST is not, unless you make it.
- Clients retry because they cannot tell a lost request from a lost response.
- An **idempotency key** is a random string (a UUID) the client creates once per intention and sends as the `Idempotency-Key` header on every attempt.
- Same key + same request: return the original result (same booking, same 201). Same key + different request: 422. No key: normal behaviour.
- `unique=True` on the key settles two copies arriving at once: the loser gets `IntegrityError`, looks the key up again and replays.
- Look the key up *before* checking availability, or the retry sees its own booking as a conflict.
- NULL for "no key": unique columns allow many NULLs but only one `""`.
- Real systems expire keys after a while (often about a day) and may store the full response in a separate table.

## Interview questions

<details><summary>What is an idempotency key, and how does the server use it?</summary>

A unique value the client generates once per logical operation (for example, one booking) and sends with every attempt of it. The server stores the key together with the result of the first successful attempt. When a request arrives with a key it has seen, it returns the stored result instead of doing the work again. A unique constraint on the key makes this safe even when two attempts arrive at the same moment.
</details>

<details><summary>Two requests with the same key arrive 5 ms apart. What happens?</summary>

Both look up the key and may both find nothing, because neither has committed yet. Both try to insert. The unique constraint lets one insert succeed; the other gets an integrity error, its transaction rolls back, and it looks the key up again. Now it finds the winner's booking and returns it, so both clients see the same booking and only one exists. (In some designs the server instead answers 409 "request in progress" and the client retries a moment later.)
</details>

<details><summary>Same key, different request body: what should the server return, and why?</summary>

An error, typically 422, saying the key was already used for a different request. The client has a bug (it reused a key for a new operation). Returning the old result would silently give the user the wrong thing, and doing the new work would break the promise that one key means one operation. Servers detect this by comparing the important fields, or a hash ("fingerprint") of the request.
</details>

<details><summary>Why are PUT and DELETE idempotent but POST is not?</summary>

PUT says "make this resource look like this": sending it twice leaves the same final state. DELETE says "this should not exist": the second time it is already gone. POST says "create a new thing" or "do this action", so each call can create something new. That is why POST is the method that needs idempotency keys.
</details>

## Traps

- Generating a new key for each retry, which defeats the purpose.
- Checking availability before the key, so the retry gets a 409 for its own booking.
- Storing `""` for "no key" in a unique column.
- Replaying the old result for a different request instead of answering 422.
