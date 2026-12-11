## What you will build

Customers can cancel. A hold is simply let go; a paid booking is refunded through the gateway, if it is at least 24 hours away. The customer gets an email when her booking is confirmed and when it is cancelled, and both emails leave only after the database has committed.

| Piece | Contract |
|---|---|
| `studio/settings.py` | `EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"` and a `DEFAULT_FROM_EMAIL` of your choice |
| `salon/services.py` | `BookingNotCancellable` and `cancel_booking(*, booking, gateway, clock=SYSTEM_CLOCK) -> Booking` |
| Policy | `held`: becomes `cancelled`, nothing to refund. `confirmed`: becomes `cancelled` and its paid payment is refunded through `gateway.refund(charge_id=..., amount=...)` and moved to `refunded`, but only if the slot starts **24 hours or more** after `clock.now()`; otherwise raise `BookingNotCancellable` and change nothing. `cancelled` or `expired`: raise `BookingNotCancellable` |
| `POST /api/salon/bookings/<id>/cancel/` (`salon:booking-cancel`) | `200` with the booking JSON (`"status": "cancelled"`), or `409` with `{"error": "..."}` |
| Emails | a successful payment sends one email to the customer, subject containing "confirmed". A cancellation sends one, subject containing "cancelled". A declined payment sends none. Both are sent through `transaction.on_commit` |

A cancelled booking frees its slot (your constraint only counts held and confirmed). If the gateway times out during a refund, answering 503 and changing nothing is a good choice (not checked). Email wording is yours.

## Steps

1. **Emails on screen.** Add the two settings to the bottom of `studio/settings.py`. In the shell:

   ```sh
   uv run python manage.py shell
   >>> from django.core.mail import send_mail
   >>> send_mail("Hello", "It works", None, ["you@example.com"])
   ```

   The whole email prints in your terminal. That is the console backend.

2. **Messages in one place.** Create `salon/notifications.py` with `send_booking_confirmed(booking)` and `send_booking_cancelled(booking, ...)`. Each calls `send_mail(...)` with a friendly subject and the service, stylist and time (`timezone.localtime(booking.slot.starts_at)` gives salon time).

3. **Confirmation email.** In your payment success code (the `atomic` block that confirms the booking), add `transaction.on_commit(lambda: notifications.send_booking_confirmed(booking))`. Pay for a hold with `tok_ok` in the browser and watch the email appear in the `runserver` terminal. ✿ Run your checks: the confirmation-email check goes green.

4. **The policy.** In `salon/services.py`, add `CANCEL_NOTICE = timedelta(hours=24)`, `BookingNotCancellable`, and a helper that applies the policy and returns the paid payment to refund (or `None` for a hold). Use `booking.slot.starts_at - now < CANCEL_NOTICE` for "too late".

5. **Cancel.** Write `cancel_booking`: apply the policy; if there is a payment, call `gateway.refund(...)` (outside any transaction); then inside one `transaction.atomic()`, `payment.move_to("refunded")`, set the booking to `cancelled` and save, and register the cancellation email with `transaction.on_commit`.

6. **The endpoint.** Add a `cancel` action to `BookingViewSet`, like `pay`: call `services.cancel_booking(booking=self.get_object(), gateway=get_gateway())`, answer 200 with the booking, or 409 on `BookingNotCancellable`.

7. **Cancel something.** Book, pay, then POST to `/api/salon/bookings/<id>/cancel/`: status `cancelled`, the payment is `refunded` in the admin, an email in your terminal, and the slot is back in the free list. Run your checks.

## Done when

- Cancelling a hold answers 200 with status `cancelled`, and the slot can be booked again.
- Cancelling a paid booking refunds it through the gateway; the payment becomes `refunded`.
- Less than 24 hours before the start, a confirmed booking cannot be cancelled, and nothing is refunded.
- Cancelling twice answers 409.
- The cancellation email is sent only after commit; the confirmation email goes out after a successful payment, and none after a declined one.

## Try it

- In the admin, edit a seeded slot so it starts in two hours, book and pay for it, then cancel: 409, "up to 24 hours before". Rules you can see.
- Look at the order of your `cancel_booking` lines. Put a `raise Exception("boom")` as the last line inside the `atomic` block, then cancel a fresh *held* booking: you get an error page, the booking is still `held` in the admin, and your terminal shows no email, because the transaction rolled back and took the `on_commit` with it. Remove the line afterwards.

## If you get stuck

- **The email check says an email went out before the commit**: you call `send_mail` (or the notifications function) directly. Wrap it: `transaction.on_commit(lambda: notifications.send_booking_cancelled(...))`.
- **No email at all in the tests**: the `on_commit` call is outside the code path that runs, or the email goes to a different address. It must go to `booking.customer_email`.
- **The 24-hour check fails in the test**: compare with `clock.now()`, not `timezone.now()`. The test's clock stands 23 hours before the slot.
- **`InvalidTransition` when cancelling**: you tried to refund a payment that is not `paid` (for example a failed one). Refund only the payment with status `paid`.
