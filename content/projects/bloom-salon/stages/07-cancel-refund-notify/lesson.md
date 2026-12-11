---
title: Cancel, refund and notify
summary: Turn the cancellation policy into code, refund through the gateway, and send emails only after the data is safely committed.
minutes: 7
---

## Why this matters

Plans change. Mina cancels her haircut, gets her 600 rupees back, and receives an email saying so. Three small things, and each one hides a trap. The policy ("no refunds within 24 hours") must be the same everywhere. The refund is another company's server that might not answer. And the email is the sneakiest: if you send it and *then* your database save fails, Mina holds an email that says "cancelled" about a booking that is not. You cannot unsend an email.

## The idea

**The policy is code.** "A held booking can always be let go. A confirmed booking can be cancelled with a full refund up to 24 hours before it starts. Anything already cancelled or expired cannot be cancelled again." Write that as one function that either returns what to refund or raises `BookingNotCancellable`. It uses the clock you inject, so tests can stand 23 or 25 hours before a slot. The slot frees itself: a `cancelled` booking does not count for your partial unique constraint.

**The refund goes first.** Like the charge, the refund is a network call, so it happens outside any transaction. If the gateway raises (a timeout, say), nothing in your database has changed yet: answer 503 ("try again") and the customer's booking is still intact. Only after the gateway says yes do you, in one transaction, move the payment to `refunded` and the booking to `cancelled`.

**Side effects after commit.** An email is a **side effect**: something that leaves your system and cannot be rolled back. Inside a transaction, nothing is final until the commit. Django's `transaction.on_commit(func)` says "run this function after the current transaction commits successfully, and never if it rolls back".

```mermaid
flowchart TD
    A[POST cancel] --> B{Policy allows it?}
    B -->|no| C[409 Conflict]
    B -->|yes| D[Refund through the gateway]
    D --> E[atomic: payment refunded and booking cancelled]
    E --> F[commit]
    F --> G[on_commit: send the email]
```

If anything inside the `atomic` block raises, the transaction rolls back and the email is simply forgotten. Outside any `atomic` block (Django's normal autocommit mode), `on_commit` runs the function straight away, because every statement has already committed.

**Where emails go.** `django.core.mail.send_mail(subject, message, from_email, recipient_list)` hands the email to an **email backend**. In development you set the console backend, which prints each email in your `runserver` terminal. In tests, Django swaps in the **locmem** backend (local memory), which keeps emails in a list, `django.core.mail.outbox`, so tests can read them. In production you would use SMTP or an email provider. Your code never changes; only the `EMAIL_BACKEND` setting does.

**Testing on_commit.** Django's `TestCase` wraps every test in a transaction that is rolled back at the end, so it never commits and your `on_commit` functions never run. `self.captureOnCommitCallbacks(execute=True)` collects them during a block and runs them at the end of it, as if the commit had happened.

## See it in code

A welcome email on sign-up (not your salon). The user and the profile are saved together, and the email waits for the commit:

```python
from django.core.mail import send_mail
from django.db import transaction


def sign_up(email: str, password: str) -> User:
    with transaction.atomic():
        user = User.objects.create_user(username=email, email=email, password=password)
        Profile.objects.create(user=user)
        transaction.on_commit(lambda: send_mail("Welcome!", "So glad you are here.", None, [email]))
    return user
```

If `Profile.objects.create` fails, the user is rolled back and nobody gets welcomed to an account that does not exist. A test checks the email went out after commit, and only then:

```python
from django.core import mail


class SignUpTests(TestCase):
    def test_welcome_email_after_commit(self):
        with self.captureOnCommitCallbacks(execute=False) as callbacks:
            sign_up("mina@example.com", "a-long-password")
        self.assertEqual(len(mail.outbox), 0)      # nothing sent before the commit
        for callback in callbacks:
            callback()                             # pretend the commit happened
        self.assertEqual(mail.outbox[0].to, ["mina@example.com"])
```

`from_email=None` uses your `DEFAULT_FROM_EMAIL` setting.

## Clean code corner

**One home for every message.** When emails are written inline in views and services, the wording drifts, and finding "every place we email customers" means searching the whole codebase. Give notifications their own small module, one function per message.

```python
# Before: formatting and sending tangled into the business logic
send_mail("Cancelled", f"Hi {b.customer_name}, your {b.service.name} on ...", None, [b.customer_email])

# After: the service says what happened, notifications.py says how to tell her
transaction.on_commit(lambda: notifications.send_booking_cancelled(booking, refunded_amount=600))
```

> [!CLEAN]
> Separate deciding from telling: services decide, a notifications module talks to the outside world.

## Interview corner

> [!INTERVIEW]
> "Anything that leaves the system, like an email or a message to another service, I trigger with transaction.on_commit, so it happens only if the data it describes was really saved."

- Why should you not send an email inside a database transaction?
- How would you test that an email is sent when a booking is cancelled?
- The refund call fails halfway through a cancellation. What state is the booking in?

## Remember

- The cancellation policy is one function, using the injected clock.
- Refund through the gateway first, outside the transaction; if it fails, nothing has changed.
- Then, in one `atomic` block: payment `refunded`, booking `cancelled`, and `transaction.on_commit(...)` for the email.
- Email backends: console in development, locmem (`mail.outbox`) in tests, SMTP in production.
- In `TestCase`, use `self.captureOnCommitCallbacks(execute=True)` to run on-commit functions.
