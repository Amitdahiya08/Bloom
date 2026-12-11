---
title: Holds that expire
summary: Hold a slot for 10 minutes while the customer pays, let it free itself, and test it with a clock you control.
minutes: 8
---

## Why this matters

Paying takes a minute or two. While Mina types her card number, Tara should not be able to grab her slot. But if Mina closes the tab and walks away, the slot should not stay blocked all evening either. Every booking system you have used solves this the same way: a **hold**, a booking that lasts a few minutes and then ends on its own. Cinema seats, train tickets and flash sales all work like this, and "how do you stop someone holding a seat forever?" is a favourite follow-up question.

## The idea

A hold is a booking with status `held` and an **expiry time**, `expires_at`. One rule makes it work:

> A hold counts only while `now < expires_at`.

Engineers call a claim that ends on its own a **lease**, and the length of time it lasts a **TTL** (time to live). Your salon's TTL is 10 minutes.

```mermaid
stateDiagram-v2
    [*] --> held : book
    held --> confirmed : paid in time
    held --> expired : 10 minutes passed
    held --> cancelled : customer cancels
    confirmed --> cancelled : customer cancels
```

**Lazy expiry.** You do not need a timer that wakes up at exactly 10:10 to free the slot. Every query that asks "is this slot taken?" simply compares `expires_at` with *now*. The moment the time passes, the hold stops counting, with no moving parts. This is called **lazy expiry**: the expiry is noticed when someone looks.

There is one catch, from the last stage. Your partial unique constraint counts rows whose status is `held`, and an old, timed-out hold still *says* `held` in the database. So before inserting a new hold, mark the stale holds on that slot as `expired`, inside the same transaction:

```python
stale = Booking.objects.filter(slot=slot, status="held").exclude(expires_at__gt=now)
stale.update(status="expired")
```

(`exclude(expires_at__gt=now)` also catches a hold with no `expires_at` at all, which should never count.)

**Active expiry** is the other half: a small job that marks every stale hold as expired, for tidiness and for reports. You wrote jobs like that in Plant Pal. Correctness comes from the lazy check; the job only tidies.

**Where does "now" come from?** If your code calls `timezone.now()` deep inside, how do you test "10 minutes later"? Wait 10 minutes? In Plant Pal you passed "today" in. Here you go one step further and pass in a **clock**: an object with a `now()` method. The real site uses a `SystemClock` that reads the real time. A test passes its own clock, set to any moment it likes, and moves it forward instantly. Handing a function the things it depends on, instead of letting it reach out for them, is called **dependency injection**.

To describe "an object with a `now()` method", Python has `typing.Protocol`. It is like the ABC you used for Moodboard's Notifier, with one difference: a class does not need to inherit from it. Anything with a matching `now()` fits, which is exactly what a test wants. (A Protocol is checked by tools like your editor, not when the program runs.)

## See it in code

A boutique (not your salon) holds a limited-edition lipstick in your cart for 15 minutes. Plain Python, no database (`@dataclass` writes the `__init__` for you):

```python
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol


class Clock(Protocol):
    def now(self) -> datetime: ...


@dataclass
class CartHold:
    item: str
    held_until: datetime


def hold_item(item: str, clock: Clock, minutes: int = 15) -> CartHold:
    return CartHold(item, clock.now() + timedelta(minutes=minutes))


def is_live(hold: CartHold, clock: Clock) -> bool:
    return clock.now() < hold.held_until
```

A test clock is four lines, and time travel is free:

```python
class FixedClock:
    def __init__(self, at: datetime):
        self.at = at

    def now(self) -> datetime:
        return self.at

    def advance(self, **delta) -> None:
        self.at += timedelta(**delta)


clock = FixedClock(datetime(2031, 3, 14, 10, 0, tzinfo=UTC))
hold = hold_item("Rose lipstick", clock)
clock.advance(minutes=14)
print(is_live(hold, clock))   # True
clock.advance(minutes=1)
print(is_live(hold, clock))   # False
```

`FixedClock` never mentions `Clock`, yet it fits: it has `now()`. The whole test runs in microseconds, gives the same answer every time, and checks the exact boundary (14 minutes live, 15 minutes over).

## Clean code corner

**Inject what you depend on.** A function that reaches out for the time, the network or a random number is hard to test and hard to reason about. Pass those things in, with a sensible default for the real app.

```python
# Before: the clock is hidden inside; tests can only try "right now"
def book_slot(*, slot, service, customer_name, customer_email):
    expires_at = timezone.now() + timedelta(minutes=10)
    ...

# After: the clock is a parameter; the site uses the real one, tests use their own
def book_slot(*, slot, service, customer_name, customer_email, clock: Clock = SYSTEM_CLOCK):
    expires_at = clock.now() + timedelta(minutes=HOLD_MINUTES)
    ...
```

> [!CLEAN]
> If a test would need to "wait" or "patch" something, that something wants to be a parameter.

## Interview corner

> [!INTERVIEW]
> "A seat is held with an expiry time, and every availability check treats a hold as live only while now is before expires_at, so abandoned holds free themselves; a background job just tidies up."

- How do you stop a customer from holding a seat forever during checkout?
- How do you test code that depends on the current time?
- What is the difference between lazy and active expiry, and when would you need the active one?

## Remember

- A hold is a booking with `status="held"` and `expires_at`; it counts only while `now < expires_at` (a lease with a TTL).
- Lazy expiry: queries compare with now. Before a new hold, mark the slot's stale holds `expired` so the constraint lets it in.
- Active expiry: a job that marks stale holds expired. Nice to have, not what makes it correct.
- Pass a clock in (dependency injection). The site uses `SystemClock`, tests use their own.
- `typing.Protocol` describes "anything with these methods", no inheritance needed.
