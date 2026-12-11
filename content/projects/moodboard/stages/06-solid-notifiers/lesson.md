---
title: SOLID, part 1, pluggable notifiers
summary: Open/Closed and Dependency Inversion, by building notifications you can swap without touching old code.
minutes: 8
---

## Why this matters

Riya shares a board with Meera, and Meera should hear about it. Today that means a note in the app. Next month the product team wants email, then WhatsApp, then a weekly digest. If every new way means editing the sharing code again, every change risks breaking sharing itself, and testing it means sending real emails. Two of the five **SOLID** principles (five classic rules for code that stays easy to change) solve exactly this, and "explain a SOLID principle with an example from your own code" is a very common interview question. After today you have that example.

## The idea

You already know the **S**: Single Responsibility, from Glow Closet. Today: **O** and **D**.

**Open/Closed Principle (OCP)**: code should be *open for extension, closed for modification*. Adding a feature should mean *adding* new code, not *editing* code that already works.

**Dependency Inversion Principle (DIP)**: high-level code (the business rule: "when a board is shared, tell the recipient") should not depend on low-level details (how an email is sent). Both should depend on a small **abstraction**: an agreed shape, like "something with a `notify(user, message)` method".

In Python, that agreed shape is an **abstract base class**: a class from the `abc` module that only declares methods. A method marked `@abstractmethod` *must* be written by every subclass, and the abstract class itself cannot be created:

```python
from abc import ABC, abstractmethod


class Notifier(ABC):
    @abstractmethod
    def notify(self, user, message: str) -> None: ...
```

Then the business rule receives a notifier as a parameter instead of choosing one itself. Handing a function the things it depends on, instead of letting it create them, is called **dependency injection**. Only one place, at the edge of the app (here: the API view), decides which real notifier to use.

```mermaid
flowchart TD
    V[BoardViewSet picks one] --> S[share_board]
    S --> N[Notifier: notify user, message]
    E[EmailNotifier] -.implements.-> N
    I[InAppNotifier] -.implements.-> N
    F[FakeNotifier in tests] -.implements.-> N
```

Look at the arrows: `share_board` points to `Notifier`, and the concrete classes point to `Notifier` too. Nothing points from the business rule to email. That is the "inversion".

What you gain:

- **Extension without edits** (OCP): WhatsApp tomorrow is one new class. `share_board` never changes.
- **Easy tests** (DIP): pass a fake notifier that just remembers messages. No email server, no database rows, and you can check exactly what was sent.

## See it in code

Boba Bar wants to tell customers their order is ready. First, the version that breaks both rules:

```python
def order_ready(order, channel: str) -> None:
    message = f"Your {order.drink} is ready!"
    if channel == "email":
        send_mail("Order ready", message, None, [order.customer.email])
    elif channel == "sms":
        sms_client.send(order.customer.phone, message)
    # WhatsApp? Edit this function again, and every test of it.
```

Now with an abstraction and injection:

```python
class EmailNotifier(Notifier):
    def notify(self, user, message: str) -> None:
        send_mail("Order ready", message, None, [user.email])


def order_ready(order, notifier: Notifier) -> None:
    notifier.notify(order.customer, f"Your {order.drink} is ready!")
```

And the test needs no email at all:

```python
class FakeNotifier(Notifier):
    def __init__(self):
        self.sent = []

    def notify(self, user, message: str) -> None:
        self.sent.append((user, message))


def test_order_ready_tells_the_customer(self):
    fake = FakeNotifier()
    order_ready(self.order, notifier=fake)
    self.assertEqual(fake.sent, [(self.customer, "Your taro milk tea is ready!")])
```

In DRF, a class attribute is a neat injection point: `notifier: Notifier = InAppNotifier()` on the viewset, used as `self.notifier`. Switching the whole app to email is one line, and a test can swap in a fake.

By the way, Django's own email works this way. `send_mail` hands the message to an **email backend** chosen in settings: real SMTP in production, the console while developing, and an in-memory outbox (`django.core.mail.outbox`) during tests. You have been using dependency inversion all along.

## Clean code corner

> [!CLEAN]
> Depend on the smallest interface you need, and let the caller choose the details.

`share_board` needs exactly one thing: something it can call `notify(user, message)` on. So that is all it knows. It never imports `send_mail`, `Notification` or `EmailNotifier`. A quick way to check yourself: read a business function's imports. If you see a delivery detail (email, SMS, an HTTP client) in a function about *rules*, a dependency probably wants to be injected.

Don't overdo it, though. One interface with two real implementations and a fake is a great trade. Wrapping every single function in an abstract class "just in case" makes code harder to read. Abstract where you expect change or need a fake in tests.

## Interview corner

> [!INTERVIEW]
> "In my Moodboard project, sharing depends on a Notifier interface, not on email. New channels are new classes (Open/Closed), and the concrete notifier is injected, so tests use a fake (Dependency Inversion)."

Questions you may be asked:

- What does SOLID stand for? Explain one principle with an example.
- What is dependency injection, and why does it make code easier to test?
- What is the difference between Dependency Inversion and dependency injection?

## Remember

- **Open/Closed**: add features by adding code, not by editing working code.
- **Dependency Inversion**: business rules depend on abstractions; details implement them.
- An abstract base class (`ABC` plus `@abstractmethod`) defines the shape; subclasses must fill it in.
- **Dependency injection**: pass the dependency in (`notifier=...`); one place at the edge chooses the real one.
- Fakes that implement the same interface make tests fast and precise.
