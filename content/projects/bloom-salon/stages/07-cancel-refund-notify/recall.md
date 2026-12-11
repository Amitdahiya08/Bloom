## Remember

- The cancellation policy is one function: held is let go, confirmed is refunded only 24 hours or more ahead, cancelled and expired cannot be cancelled. It uses the injected clock.
- Call the gateway's `refund` first, outside any transaction. If it fails, nothing has changed.
- Then one `atomic` block: payment `refunded`, booking `cancelled`, `transaction.on_commit(...)` for the email.
- A **side effect** (email, message, call to another service) cannot be rolled back, so it waits for the commit with `transaction.on_commit`.
- Outside `atomic` (autocommit), `on_commit` runs immediately; inside, after the outermost block commits; never if it rolls back.
- Email backends: console (prints, development), locmem (`mail.outbox`, tests), SMTP (production). Only the `EMAIL_BACKEND` setting changes.
- `TestCase` never commits: use `self.captureOnCommitCallbacks(execute=True)`.
- A `notifications.py` module keeps every customer message in one place.

## Interview questions

<details><summary>Why should you not send an email (or publish an event) inside a database transaction?</summary>

Because the transaction might still roll back after the email is sent, and an email cannot be unsent: the customer is told about a booking or cancellation that does not exist. The fix is to trigger side effects after the commit, with transaction.on_commit in Django. For important events in larger systems there is the "outbox pattern": write the event to a table in the same transaction, and let a separate worker send it, so it is neither lost nor sent for rolled-back data.
</details>

<details><summary>How do you test that an email is sent when a booking is cancelled?</summary>

Django's test runner uses the locmem email backend, so sent emails land in django.core.mail.outbox. In a TestCase I call the cancel endpoint inside self.captureOnCommitCallbacks(execute=True), then assert that outbox has one email, to the customer's address, with the expected subject. To prove it waits for the commit, I capture with execute=False, assert the outbox is still empty, then run the callbacks and assert the email appears.
</details>

<details><summary>The refund call fails during a cancellation. What state is the booking in?</summary>

Unchanged. My code calls the payment provider first, before touching the database, so if the refund raises, the booking is still confirmed and the payment still paid; the API answers 503 and the customer can try again. Only after the provider confirms the refund do I mark the payment refunded and the booking cancelled, together in one transaction. If the refund succeeded but my database update then failed, a reconciliation job comparing our records with the provider's would catch it.
</details>

<details><summary>Where would you put a cancellation policy like "no refunds within 24 hours"?</summary>

In one service function that every path uses (API, admin action, support tool), with the time passed in through an injected clock so it can be tested at 23 and 25 hours. Never duplicated in views or the frontend; the frontend may show the rule, but the server enforces it.
</details>

## Traps

- Sending emails inside the transaction, before the commit.
- Marking a booking cancelled before the refund succeeded, leaving a cancelled booking with the money still taken.
- Writing tests with `TestCase` and wondering why `on_commit` emails never arrive.
- Refunding a payment that is not `paid` (failed or pending).
