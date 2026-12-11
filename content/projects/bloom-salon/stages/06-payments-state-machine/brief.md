## What you will build

Customers pay for their hold, and a paid hold becomes a confirmed booking. Payments are a small state machine, and they go through a payment gateway that can say yes, say no, or never answer. Your services depend on the gateway's interface, never on a particular provider.

| Piece | Contract |
|---|---|
| `Payment` model | `booking` (ForeignKey to Booking, `related_name="payments"`), `amount` (PositiveIntegerField), `status`, `charge_id` (CharField, `blank=True`), timestamps of your choice |
| `Payment.status` | choices `pending`, `paid`, `failed`, `refunded`, default `pending` |
| `Payment.move_to(new_status)` | allowed: pending to paid, pending to failed, paid to refunded. Saves the new status. Anything else raises `InvalidTransition` (defined in `salon/models.py`) |
| `salon/payments.py` | `PaymentDeclined` and `GatewayTimeout` exceptions; a `PaymentGateway` Protocol with `charge(*, amount, token, reference) -> str` (the charge id) and `refund(*, charge_id, amount) -> None`; a `FakeGateway`; `get_gateway()` returning a `FakeGateway` |
| `FakeGateway.charge` | token `tok_ok`: returns a charge id. `tok_timeout`: raises `GatewayTimeout`. Any other token: raises `PaymentDeclined` |
| `salon/services.py` | `BookingNotPayable` and `pay_for_booking(*, booking, token, gateway, clock=SYSTEM_CLOCK) -> Payment` |
| `POST /api/salon/bookings/<id>/pay/` (`salon:booking-pay`) | body `{"token": "..."}`. Answers with the payment JSON (at least `status` and `amount`): `200` paid (booking confirmed), `402` declined (payment `failed`, booking stays `held`), `202` timeout (payment stays `pending`, booking stays `held`) |
| | `409` with `{"error": "..."}` when the booking is not a live hold, or a payment for it is already pending |

The amount is the service's `price`. Only a booking that is `held` and whose `expires_at` is still in the future (by the clock) can be paid.

## Steps

1. **The model.** Add `InvalidTransition` and `Payment` to `salon/models.py`, with an `ALLOWED_TRANSITIONS` dict and `move_to()` like the parcel in the lesson. Add a partial `UniqueConstraint` on `booking` with `condition=Q(status__in=["pending", "paid"])`. Make and apply the migration, and register Payment in the admin. Run your checks: the model and state-machine checks go green.

2. **The gateway.** Create `salon/payments.py` with the two exceptions, the `PaymentGateway` Protocol, `FakeGateway` and `get_gateway()`. Try it in the shell: `FakeGateway().charge(amount=600, token="tok_declined", reference="x")` raises `PaymentDeclined`.

3. **The flow.** In `salon/services.py`, write `pay_for_booking`:
   - Check the hold is live (`status` held and `expires_at > clock.now()`), else raise `BookingNotPayable`.
   - Create the `pending` Payment inside its own small `transaction.atomic()`. If that raises `IntegrityError`, a payment is already in progress: raise `BookingNotPayable`.
   - Call `gateway.charge(...)` **outside** any transaction. Use `reference=f"payment-{payment.pk}"`.
   - `PaymentDeclined`: `payment.move_to("failed")` and return it. `GatewayTimeout`: return the payment untouched.
   - Success: in one `transaction.atomic()`, set `charge_id`, `move_to("paid")`, set the booking to `confirmed` and save it.

4. **The endpoint.** Add `PaymentRequestSerializer` (a `token` CharField) and `PaymentSerializer` (a ModelSerializer) to `salon/serializers.py`. In `BookingViewSet`, add:

   ```python
   @action(detail=True, methods=["post"])
   def pay(self, request, pk):
       ...
   ```

   It validates the token, calls `services.pay_for_booking(booking=self.get_object(), token=..., gateway=get_gateway())`, maps `BookingNotPayable` to 409, and picks the status code from the payment's status (a small dict works well). The router names it `salon:booking-pay` for you.

5. **Pay for real (pretend money).** Book a slot, then open http://127.0.0.1:8000/api/salon/bookings/ followed by its id and `/pay/`, and POST `{"token": "tok_declined"}` (402), `{"token": "tok_ok"}` (200), then GET the booking: `confirmed`. ♡ Run your checks.

## Done when

- A Payment has booking, amount, status and charge_id, and starts `pending`.
- `move_to()` allows pending to paid or failed and paid to refunded, and raises `InvalidTransition` otherwise.
- Paying with `tok_ok` answers 200, the payment is paid for the service's price, and the booking is confirmed.
- A declined card answers 402, the payment is failed, and the customer can try again.
- A timeout answers 202 and leaves the payment pending; another payment meanwhile answers 409.
- `pay_for_booking` uses whatever gateway it is given, and refuses expired or cancelled bookings.

## Try it

- Pay with `tok_timeout`, then look at the payment in the admin: `pending`, with no charge id. That row is exactly what a reconciliation job would pick up later.
- Pay twice with `tok_ok`: the second answer is 409, because the booking is no longer a hold.
- Read `ALLOWED_TRANSITIONS` out loud. Could anything in your codebase move a refunded payment back to paid?

## If you get stuck

- **`InvalidTransition` is not found**: the tests import it from `salon/models.py`, next to `Payment`.
- **The timeout test gets 409 instead of 202 on the first call**: the booking is not a live hold. Check you compare `expires_at` with `clock.now()`, and that the booking was just made.
- **The second payment after a timeout answers 200 instead of 409**: the partial unique constraint on `booking` (pending or paid) is missing, or not migrated.
- **The test's own gateway is never called**: `pay_for_booking` must use the `gateway` argument, not create its own `FakeGateway()`.
