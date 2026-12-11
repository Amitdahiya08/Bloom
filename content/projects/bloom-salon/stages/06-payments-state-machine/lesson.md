---
title: Payments as a state machine
summary: Give payments a fixed set of states and allowed moves, treat "no answer" as unknown, and keep the payment provider behind an interface.
minutes: 8
---

## Why this matters

Mina pays 600 rupees for her haircut. Your server asks the payment provider to charge her card, and waits... and waits. After ten seconds it gives up. Did the money move? If your code says "failed", she may pay again and be charged twice. If it says "paid", she gets free haircuts whenever the provider is slow. Both bugs come from the same wrong assumption: that every payment ends in yes or no. Payments are one of the most common deep-dive topics in product interviews, and the answer always starts with a **state machine**.

## The idea

A **state machine** is a thing with a fixed list of **states** (statuses) and a fixed list of allowed **transitions** (moves from one state to another). Anything else is refused. A payment in the salon:

```mermaid
stateDiagram-v2
    [*] --> pending : payment row created
    pending --> paid : provider says yes
    pending --> failed : provider says no
    paid --> refunded : booking cancelled
    paid --> [*]
    failed --> [*]
    refunded --> [*]
```

`failed` and `refunded` are **terminal**: nothing comes after them. A payment never goes from `failed` to `paid` (a new attempt is a new Payment row), and never from `refunded` back to `paid`. Write the allowed moves in **one place**, a dict, and make every status change go through one method that checks it. Then no view, admin action or job can invent an impossible history.

**Pending before the call.** Create the Payment row as `pending` *before* you talk to the provider. If your server crashes mid-call, the row is evidence that a charge may exist. Then:

- **Yes** from the provider: move to `paid`, confirm the booking.
- **No** (card declined): move to `failed`. The hold stays, so she can try another card.
- **No answer** (a **timeout**): change *nothing*. The payment stays `pending`, meaning "we do not know yet". Answer **202 Accepted** ("we got your request, the outcome is not known yet"). In a real system a **reconciliation job** later asks the provider what happened and settles it.

Never fold "no answer" into "failed". Unknown is a real state.

**No waiting inside a transaction.** The call to the provider is a network call that can take seconds. Do it *outside* `transaction.atomic()`. Holding a transaction open while you wait keeps the database busy for everyone, and on SQLite, which has one writer at a time, every other booking would queue behind your slow provider.

**The provider behind an interface.** Your services should not care whether money moves through Razorpay, Stripe or a fake. That is **Dependency Inversion** from Moodboard: the service depends on a small `PaymentGateway` interface (`charge`, `refund`), and one function, `get_gateway()`, decides which real class to use. While you learn, that is a `FakeGateway` driven by test card tokens, like the test cards real providers give developers: `tok_ok` succeeds, `tok_timeout` never answers, anything else is declined. Tests pass their own gateway objects straight in.

**At most one live payment.** The partial-unique trick works again: a `UniqueConstraint` on `booking` with `condition=Q(status__in=["pending", "paid"])` means a second "Pay" click while the first is pending is refused by the database, and your API answers 409.

## See it in code

A parcel service (not your salon) tracks deliveries:

```python
class InvalidTransition(Exception):
    """A parcel was asked to jump to a status it cannot reach from where it is."""


class Parcel(models.Model):
    class Status(models.TextChoices):
        PACKED = "packed", "Packed"
        SHIPPED = "shipped", "Shipped"
        DELIVERED = "delivered", "Delivered"
        RETURNED = "returned", "Returned"

    ALLOWED_TRANSITIONS = {
        Status.PACKED: {Status.SHIPPED},
        Status.SHIPPED: {Status.DELIVERED, Status.RETURNED},
        Status.DELIVERED: set(),
        Status.RETURNED: set(),
    }

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PACKED)

    def move_to(self, new_status: str) -> None:
        if new_status not in self.ALLOWED_TRANSITIONS[self.status]:
            raise InvalidTransition(f"A parcel cannot go from {self.status} to {new_status}.")
        self.status = new_status
        self.save()
```

```sh
>>> parcel = Parcel.objects.create()
>>> parcel.move_to("delivered")
parcels.models.InvalidTransition: A parcel cannot go from packed to delivered.
>>> parcel.move_to("shipped")
>>> parcel.move_to("delivered")
```

At larger scale, two writers (say, the provider's answer and a webhook, a message the provider sends you later) may try to move the same row at once. The production trick is a **conditional update**: `Parcel.objects.filter(pk=parcel.pk, status="shipped").update(status="returned")` changes the row only if it is still `shipped`, and returns how many rows it changed, 1 or 0. Here it returns 0, because the parcel is already delivered.

## Clean code corner

**Depend on the interface, choose the class in one place.** (SOLID's D, again.)

```python
# Before: the service is welded to one provider and cannot be tested without it
from somepay import SomePayClient

def pay_for_booking(*, booking, token):
    charge_id = SomePayClient(api_key=...).charge(...)

# After: the service accepts any gateway; the view passes get_gateway()
def pay_for_booking(*, booking, token, gateway: PaymentGateway, clock: Clock = SYSTEM_CLOCK):
    charge_id = gateway.charge(amount=payment.amount, token=token, reference=f"payment-{payment.pk}")
```

> [!CLEAN]
> Business rules should not know which company moves the money. Put outside systems behind an interface you own.

## Interview corner

> [!INTERVIEW]
> "I model payments as a state machine with explicit allowed transitions, write the pending row before calling the provider, and treat a timeout as unknown rather than failed, so a reconciliation step can settle it without ever charging twice."

- What states does a payment go through, and which transitions are forbidden?
- The payment provider times out. What do you do?
- How would you switch payment providers without rewriting your booking code?

## Remember

- A state machine: fixed states, allowed transitions in one dict, one `move_to()` that refuses everything else.
- Write `pending` before calling the provider. Yes: `paid`. No: `failed`. No answer: stay `pending` (202).
- Never call the network inside `transaction.atomic()`.
- Services depend on a `PaymentGateway` interface; `get_gateway()` picks the real class; tests pass fakes.
- Conditional updates (`filter(status=old).update(status=new)`) make transitions safe under concurrency.
