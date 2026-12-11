## What you will build

The finishing touches that make Bloom Salon ready for real customers, and a design doc you could hand to a senior engineer (or an interviewer) tomorrow. Then the grand finale: one check walks a customer through the whole visit, from browsing to a refunded cancellation.

| Piece | Contract |
|---|---|
| Rate limit | `POST /api/salon/bookings/` allows **10 requests per minute** per client; the 11th answers `429`. Other salon endpoints (services, slots, pay, cancel) are not limited by it |
| Pagination | `GET /api/salon/services/` and `GET /api/salon/stylists/` answer `{"count", "next", "previous", "results"}` with **10** items per page and `?page=2` for the next. The free-slots list stays a plain list (a day has few slots) |
| `salon/DESIGN.md` | keeps its earlier sections and adds `##` sections whose headings contain **API**, **double booking** and **trade** (for example "Trade-offs") |
| Architecture | `salon/views.py` contains no `transaction.atomic`, `IntegrityError`, `send_mail` or `.objects.create(`. `salon/services.py` does not import `rest_framework` and never calls `timezone.now()` |
| The whole visit | browse, check free slots, book with an `Idempotency-Key` (and a retry), pay with `tok_ok`, get the confirmation email, cancel with a refund, get the cancellation email, and see the slot free again |

Set the throttle and pagination on the salon's own views (not in global `REST_FRAMEWORK` settings), so your Moodboard API keeps working exactly as before.

## Steps

1. **Pages.** In `salon/views.py`, add a `SalonPagination(PageNumberPagination)` with `page_size = 10`, and set `pagination_class = SalonPagination` on `ServiceViewSet` and `StylistViewSet`. Open http://127.0.0.1:8000/api/salon/services/: the list now sits inside `results`, with a `count`. The pagination check goes green.

2. **The rate limit.** Add a `BookingRateThrottle(UserRateThrottle)` with `scope = "salon_bookings"` and `rate = "10/minute"`. In `BookingViewSet`, override `get_throttles()` to return `[BookingRateThrottle()]` when `self.action == "create"`, and `super().get_throttles()` otherwise (see the lesson). Run the throttle check.

3. **Architecture review.** Read your `views.py` from top to bottom as a reviewer would. Every view should do three things: read and validate the request, call one service function, turn the result or exception into a Response. If you find a transaction, a database error or an email in a view, move it into `services.py` or `notifications.py`. Then read `services.py`: no DRF imports, and every "now" comes from the clock. Run the architecture check.

4. **Finish the design doc.** Add three sections to `salon/DESIGN.md`:
   - `## API`: a table of every endpoint, what it does and its status codes.
   - `## Preventing double booking`: the race in two or three sentences, then your three defences (transaction, partial unique constraint, 409), plus what you would add on Postgres (`select_for_update`) and why SQLite queues writes. Add a line on idempotency keys.
   - `## Trade-offs`: at least three decisions you made on purpose and what you gave up (fixed slots, lazy expiry, pending on timeout, no login, no version in the URL...).

   Update your Domain model section with Payment, and answer any Open questions you can now.

5. **Present it.** Set a timer for three minutes and explain Bloom Salon out loud, using only your `DESIGN.md`, in the order from the lesson: requirements, entities, API, hard parts, scaling up. Record yourself on your phone if you can. It feels odd the first time, and it is the single best interview practice there is. ♡

6. **The grand finale.** Run your checks. The last one is the whole visit. When it goes green, you have built, end to end, the system interviewers ask about most. ✿

## Done when

- The 11th booking attempt within a minute answers 429, and reading the menu is never limited.
- The services list comes in pages of 10 with count, next, previous and results.
- `salon/DESIGN.md` explains the API, how double booking is prevented, and the trade-offs.
- Views only translate HTTP; services hold the rules and know nothing about HTTP or the real clock.
- A whole customer visit works from browsing to a refunded cancellation, with both emails.

## Try it

- Open http://127.0.0.1:8000/api/salon/bookings/ and press POST on the browsable form eleven times quickly (an empty body is fine: the throttle counts attempts, not successes). The first ten say 400, the eleventh says `429 Too Many Requests`. Reading http://127.0.0.1:8000/api/salon/services/ still works.
- Open http://127.0.0.1:8000/api/salon/services/?page=2 after adding a few services in the admin.
- Show `salon/DESIGN.md` to someone (a friend, a mentor, an AI tutor) and ask them to interview you about it.

## If you get stuck

- **The 11th request is not 429**: the throttle is not attached to `create`. Check `get_throttles` compares `self.action == "create"` and returns an instance (`BookingRateThrottle()`), not the class.
- **Earlier stages' checks now get 429**: your rate is lower than 10 per minute, or you throttle every booking action, including pay and cancel. Limit only `create`.
- **Your Moodboard checks fail after this stage**: you set pagination or throttling in the global `REST_FRAMEWORK` setting. Move it onto the salon views.
- **The architecture check finds `.objects.create(` in views.py**: a view creates rows itself. Move that into a service function and call it.
