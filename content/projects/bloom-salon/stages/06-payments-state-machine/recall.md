## Remember

- A **state machine**: a fixed set of states, a fixed set of allowed transitions, everything else refused.
- Salon payments: `pending -> paid`, `pending -> failed`, `paid -> refunded`. `failed` and `refunded` are **terminal**.
- Keep `ALLOWED_TRANSITIONS` in one dict and change status only through `move_to()`, which raises `InvalidTransition`.
- Write the `pending` Payment **before** calling the provider, so a crash leaves evidence.
- Yes: `paid` (200, booking confirmed). No: `failed` (402, hold stays). No answer: stay `pending` (202). Unknown is not failed.
- Never call the network inside `transaction.atomic()`.
- **Dependency Inversion**: services depend on the `PaymentGateway` interface; `get_gateway()` chooses the class; tests pass fakes.
- A partial unique constraint allows at most one pending-or-paid payment per booking.
- Under concurrency, use a **conditional update**: `filter(pk=..., status=old).update(status=new)` returns 1 or 0.

## Interview questions

<details><summary>What states does a payment go through in your system?</summary>

A payment row is created as pending before we call the provider. The provider's answer moves it to paid or failed. A paid payment can later be refunded. Failed and refunded are terminal; a new attempt is a new payment row. The allowed transitions live in one place, and every status change goes through one method that refuses anything else, so the history can never be impossible.
</details>

<details><summary>The payment provider times out. What do you do?</summary>

I do not assume either outcome. The payment stays pending ("unknown"), and the API tells the client the result is not known yet (202). A reconciliation job later asks the provider about that charge, using our own reference or the same idempotency key, and applies the answer as a normal transition. Many providers also send a webhook when the charge settles. I never retry with a new key until I know what happened to the first charge, because that could charge the customer twice.
</details>

<details><summary>How would you switch from one payment provider to another?</summary>

The booking code only depends on my PaymentGateway interface (charge and refund). I would write a new class that implements it for the new provider, and change the one function that decides which gateway to use. Nothing in the services or views changes, and the existing tests, which use fake gateways, still pass.
</details>

<details><summary>Two parts of your system try to update the same payment at the same time. How do you keep it correct?</summary>

Every writer makes its transition conditional on the state it expects: update the row to paid only where its status is still pending, and check how many rows changed. If zero, another writer already decided, so I read the row and move on. That way, the provider's response, a webhook and a reconciliation job can arrive in any order without corrupting the state.
</details>

<details><summary>Why make the payment row before calling the provider, not after?</summary>

If the server crashes during the call, a row created afterwards would never exist, and nobody would know a charge might have happened. A pending row written first is evidence: the reconciliation job finds it and asks the provider what happened.
</details>

## Traps

- Treating a timeout as a failure (double charges) or as a success (free service).
- Changing `status` directly with `payment.status = "paid"` all over the code instead of through `move_to()`.
- Calling the gateway inside `transaction.atomic()`.
- Creating `FakeGateway()` inside the service instead of using the gateway that was passed in.
