## What you will build

Every new booking becomes a 10-minute hold. While it is live, the slot is taken; once it runs out, the slot is free again with no job and no timer. All of it runs on a clock that is passed in, so the tests can jump 10 minutes ahead in no time at all.

| Piece | Contract |
|---|---|
| `Booking.expires_at` | `DateTimeField(null=True, blank=True)` |
| `salon/clock.py` | a `Clock` Protocol (`now() -> datetime`), a `SystemClock` whose `now()` returns `timezone.now()`, and `SYSTEM_CLOCK = SystemClock()` |
| `book_slot(..., clock=SYSTEM_CLOCK)` | new keyword argument `clock`. The new booking has `status="held"` and `expires_at = clock.now() + 10 minutes`. Before inserting, it marks this slot's stale holds `expired`. Raises `SlotUnavailable` while a live hold or a confirmed booking exists |
| `available_slots(stylist, day, *, clock=SYSTEM_CLOCK)` | a slot is taken by a `confirmed` booking, or by a `held` one whose `expires_at` is after `clock.now()` |
| `expire_stale_holds(*, clock=SYSTEM_CLOCK) -> int` | in `salon/services.py`: marks every held booking whose time is up as `expired`, returns how many it changed |
| `POST /api/salon/bookings/` | the 201 JSON now includes `"status": "held"` and `"expires_at"` |

The tests pass their own clock object (anything with a `now()` method). Never call `timezone.now()` inside `services.py`: always ask the clock you were given.

## Steps

1. **The field.** Add `expires_at` to `Booking`, make and apply the migration, and add `"expires_at"` to your `BookingSerializer` fields.

2. **The clock.** Create `salon/clock.py` with `Clock`, `SystemClock` and `SYSTEM_CLOCK`, as in the lesson (`SystemClock.now()` returns `django.utils.timezone.now()`). In the shell: `from salon.clock import SYSTEM_CLOCK` then `SYSTEM_CLOCK.now()`: an aware datetime in UTC. Run your checks: the clock check is your first green.

3. **Holds in `book_slot`.** In `salon/services.py`, add `HOLD_MINUTES = 10` and the `clock: Clock = SYSTEM_CLOCK` keyword argument. Read `now = clock.now()` once at the top. Inside your `atomic` block, first mark this slot's stale holds as expired (the two lines in the lesson), then do your check and create the booking with `status=Booking.Status.HELD` and `expires_at=now + timedelta(minutes=HOLD_MINUTES)`. POST a booking in the browser: `expires_at` is 10 minutes after `created_at`. ✿

4. **Free means "not live".** Write a small helper `live_bookings(now)` returning confirmed bookings plus held ones with `expires_at__gt=now` (combine them with `Q(...) | Q(...)`). In `available_slots`, add the `clock` argument and exclude the slots those bookings take:

   ```python
   taken = live_bookings(clock.now()).values("slot_id")
   ... .exclude(pk__in=taken)
   ```

   That is still one query: `taken` becomes a subquery inside it.

5. **The tidy-up.** Write `expire_stale_holds(*, clock=SYSTEM_CLOCK)`: one `filter(...).exclude(...).update(status=...)` call, returning what `update()` returns (the number of rows changed). Your `book_slot` can reuse the same "stale holds" queryset: write it once as a helper.

6. **Time travel in the shell.**

   ```sh
   uv run python manage.py shell
   >>> from datetime import timedelta
   >>> from salon.clock import SYSTEM_CLOCK
   >>> from salon.services import expire_stale_holds
   >>> class Later:
   ...     def now(self): return SYSTEM_CLOCK.now() + timedelta(minutes=11)
   ...
   >>> expire_stale_holds(clock=Later())
   ```

   Every hold you made in step 3 is now expired. Check in the admin. Run your checks.

## Done when

- A new booking is `held` and expires exactly 10 minutes after the clock's `now()`.
- The booking JSON shows `"status": "held"` and `expires_at`.
- 9 minutes 59 seconds later the slot is still taken and cannot be booked.
- 10 minutes later it is free, and booking it marks the old hold `expired`.
- `expire_stale_holds(clock=...)` expires only holds whose time is up and returns how many.
- `salon/clock.py` has a `SystemClock` giving an aware datetime.

## Try it

- POST a booking, then open the free slots for that day: the slot is gone. Wait 10 real minutes (make a tea ♡) and refresh: it is back, and nothing ran in between. That is lazy expiry.
- In the admin, edit a held booking's `expires_at` to yesterday. Book its slot again through the API: 201, and the old booking now says `expired`.

## If you get stuck

- **`book_slot() got an unexpected keyword argument 'clock'`**: add `clock: Clock = SYSTEM_CLOCK` to the signature, after the `*`.
- **`expires_at` is a few hours or days off in the tests**: you used `timezone.now()` instead of `clock.now()`. The tests' clock is set to March 2031.
- **Booking after expiry gives 409**: the old hold still says `held`, so your constraint counts it. Mark the slot's stale holds `expired` *inside* the `atomic` block, before the check and the insert.
- **"Cannot resolve keyword 'slot_id'"** in `values("slot_id")`: make sure you call it on a Booking queryset (Booking has the `slot` ForeignKey), not on Slot.
