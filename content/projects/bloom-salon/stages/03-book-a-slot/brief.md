## What you will build

The booking endpoint, and the guarantee behind it: however the requests are timed, one slot gets at most one active booking. The tests even replay the race in slow motion: they slip another booking in *between* your "is it free?" check and your insert, and expect a calm 409, not a crash.

| Piece | Contract |
|---|---|
| Constraint | a `UniqueConstraint` on Booking's `slot` with `condition=Q(status__in=["held", "confirmed"])` |
| `salon/services.py` | `class SlotUnavailable(Exception)` and `book_slot(*, slot, service, customer_name, customer_email) -> Booking` that raises `SlotUnavailable` when the slot is taken |
| `POST /api/salon/bookings/` (`salon:booking-list`) | body `{"slot": <id>, "service": <id>, "customer_name": "...", "customer_email": "..."}` |
| | `201` with the booking: at least `id`, `slot`, `service`, `customer_name`, `customer_email`, `status` |
| | `409` with `{"error": "..."}` when the slot is taken, and nothing is saved |
| | `400` for an unknown slot, an empty name, a bad email, or a service the slot's stylist does not offer |
| `GET /api/salon/bookings/<id>/` (`salon:booking-detail`) | `200` with the same booking JSON |

New bookings start with the default status, `held`. (They learn to expire in the next stage, and payment confirms them later.) Extra fields in the JSON, like `starts_at`, are welcome.

## Steps

1. **The guard first.** Add the partial `UniqueConstraint` to `Booking.Meta.constraints` (copy the shape from the lesson), then make and apply the migration. In the shell, create two `confirmed` bookings for one slot and watch the second fail with `IntegrityError`. Run your checks: the "database guard" check is green.

2. **The input.** In `salon/serializers.py`, add a `BookingRequestSerializer(serializers.Serializer)` with `slot` and `service` as `PrimaryKeyRelatedField`s, `customer_name` (`CharField(max_length=100)`) and `customer_email` (`EmailField`). In its `validate(self, data)` method, raise `serializers.ValidationError(...)` when `data["slot"].stylist.services` does not include `data["service"]`. Add a `BookingSerializer` (a `ModelSerializer`) for the output.

3. **The service.** In `salon/services.py`, add `SlotUnavailable` and `book_slot(...)`. Inside `with transaction.atomic():`, check for an active booking on the slot (raise `SlotUnavailable`), then `Booking.objects.create(...)`. Wrap the whole `with` block in `try` / `except IntegrityError` and raise `SlotUnavailable` from it. Try it in the shell: call it twice for one slot.

4. **The endpoint.** In `salon/views.py`, write a `BookingViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet)` with `queryset`, `serializer_class = BookingSerializer` and `permission_classes = [AllowAny]`, plus a `create(self, request)` method: validate with `BookingRequestSerializer` (`is_valid(raise_exception=True)` gives you the 400s for free), call `services.book_slot(**incoming.validated_data)`, answer 201, or 409 on `SlotUnavailable`. Register it on the router with `basename="booking"`.

5. **Book something.** Open http://127.0.0.1:8000/api/salon/bookings/ in the browser. The page says `405 Method Not Allowed` for GET (there is no public list of everyone's bookings, on purpose), but DRF still shows a form at the bottom; paste a JSON body with a slot id from your seed data and POST it: `201 Created`. POST it again: `409 Conflict`. ♡ Run your checks.

## Done when

- The database refuses a second held or confirmed booking for one slot, but cancelled bookings do not block it.
- `POST /api/salon/bookings/` books a free slot (201) and `GET /api/salon/bookings/<id>/` shows it.
- The booked slot disappears from the free slots.
- Booking a taken slot answers 409 with an `error`, and saves nothing.
- If another booking sneaks in between your check and your insert, you still answer 409, not 500.
- Bad input answers 400 and saves nothing.

## Try it

- With curl:

  ```sh
  curl -X POST http://127.0.0.1:8000/api/salon/bookings/ -H "Content-Type: application/json" -d "{\"slot\": 1, \"service\": 1, \"customer_name\": \"Mina\", \"customer_email\": \"mina@example.com\"}"
  ```

  Run it twice and compare the answers.
- Open the free slots for that stylist and day: the slot is gone. In the admin, set the booking's status to `cancelled`, and it is back.
- Read your own `book_slot` out loud as two timelines, like the diagram in the lesson. Where exactly would Tara's request fail now?

## If you get stuck

- **500 with `IntegrityError` in the race check**: your `except IntegrityError` is missing, or it is inside the `with transaction.atomic():` block. Put the `try` around the whole `with`.
- **"An error occurred in the current transaction. You can't execute queries until the end of the 'atomic' block."**: same cause. The error must leave the `atomic` block before you catch it.
- **The migration has no constraint**: check the `condition=` spelling and that the constraint is inside `class Meta:` of `Booking`, then `makemigrations` again.
- **405 Method Not Allowed on POST**: your viewset has no `create` method, or the router registration is missing.
