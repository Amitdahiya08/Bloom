## What you will build

The salon's shop window: read-only endpoints for services and stylists, and the one every customer starts with, "which slots are free for this stylist on this day?". Times are stored in UTC and shown in salon time, and the free-slot query costs the same however many slots exist.

| Endpoint | URL name | Answers |
|---|---|---|
| `GET /api/salon/services/` | `salon:service-list` | `200`, a list of `{"id", "name", "duration_minutes", "price"}` |
| `GET /api/salon/stylists/` | `salon:stylist-list` | `200`, a list of `{"id", "name", "services"}`, where `services` is a list of service ids |
| `GET /api/salon/slots/?stylist=<id>&date=YYYY-MM-DD` | `salon:slot-list` | `200`, that stylist's **free** slots on that **salon-time** day, earliest first: `{"id", "starts_at", "ends_at"}` |
| the same, with a missing or unreadable `stylist` or `date` | | `400`, `{"error": "...", ...}` |

Rules the tests check:

- `starts_at` and `ends_at` come back in salon time with the offset, like `"2031-03-14T10:00:00+05:30"` (DRF does this for you when `TIME_ZONE` is set).
- A slot with a `held` or `confirmed` booking is not free. A slot whose bookings are all `cancelled` or `expired` is free.
- The number of database queries for the free-slot list does not grow with the number of slots.
- The free-slot logic lives in `salon/services.py` as `available_slots(stylist, day)`, returning a queryset. The view calls it.

Detail endpoints (`/api/salon/services/1/`) come free with a router; extra fields are your choice.

## Steps

1. **Connect the URLs.** In `studio/urls.py`, below "Your apps go below this line", add `path("api/salon/", include("salon.urls")),`. Your `salon/urls.py` already has `app_name = "salon"`.

2. **Serializers.** Create `salon/serializers.py` with a `ServiceSerializer` and a `StylistSerializer` (both `ModelSerializer`, `fields` as in the table). A ManyToManyField comes out as a list of ids by default.

3. **The catalogue.** In `salon/views.py`, write a `ServiceViewSet` and a `StylistViewSet`, both `viewsets.ReadOnlyModelViewSet` with `permission_classes = [AllowAny]` (the salon's menu is public, whatever your Moodboard settings say). In `salon/urls.py`, register them on a `DefaultRouter` with `basename="service"` and `basename="stylist"`, and add `path("", include(router.urls))` to `urlpatterns`. Open http://127.0.0.1:8000/api/salon/services/: your seeded services, in DRF's browsable API. ✿ The first two checks go green.

4. **The rule.** Create `salon/services.py` with:
   - `day_bounds(day)`: the aware start of that salon-time day, and the start of the next one (see the lesson).
   - `available_slots(stylist, day)`: the stylist's slots in that range, excluding those with a held or confirmed booking, ordered by `starts_at`. One queryset, no loop.

   Try it in `uv run python manage.py shell` with `from salon.services import available_slots` and a stylist from your seed data.

5. **The endpoint.** In `serializers.py`, add a `SlotSerializer` (`id`, `starts_at`, `ends_at`) and an `AvailabilityQuerySerializer` with `stylist = serializers.PrimaryKeyRelatedField(queryset=Stylist.objects.all())` and `date = serializers.DateField()`. In `views.py`, write an `APIView` whose `get` validates `request.query_params` with it, answers 400 with `{"error": ..., "details": query.errors}` when invalid, and otherwise returns the serialized result of `available_slots(...)`. Route it in `salon/urls.py` as `path("slots/", ..., name="slot-list")`.

6. **See it.** Open http://127.0.0.1:8000/api/salon/stylists/ to find a stylist id, then http://127.0.0.1:8000/api/salon/slots/?stylist=1&date= followed by today's date (YYYY-MM-DD). Eight slots from 10:00, each ending in `+05:30`. Run your checks.

## Done when

- `GET /api/salon/services/` and `GET /api/salon/stylists/` list the catalogue with the fields in the table.
- `GET /api/salon/slots/?stylist=<id>&date=YYYY-MM-DD` lists only that stylist's slots on that salon-time day, earliest first.
- A slot at 00:30 salon time belongs to its own salon day, not the UTC day before.
- Slots with held or confirmed bookings are hidden; cancelled bookings do not hide a slot.
- A missing or bad `stylist` or `date` answers 400 with an `error`.
- The query count stays the same with 4 slots or 31.

## Try it

- In the admin, add a booking with status `confirmed` to one of today's slots. Refresh the slots URL: it is gone. Change the booking to `cancelled`: it is back.
- Try `?stylist=1&date=tomorrow`: a 400 with DRF's own message about the date format, inside `details`.
- With curl: `curl "http://127.0.0.1:8000/api/salon/slots/?stylist=1&date=2031-03-14"` (an empty list `[]` is a correct answer for a day with no slots).

## If you get stuck

- **404 for /api/salon/services/**: the `include("salon.urls")` line is missing in `studio/urls.py`, or the router's URLs are not in `urlpatterns`.
- **403 "Authentication credentials were not provided"**: your settings make DRF require login by default (from Moodboard). Add `permission_classes = [AllowAny]` to each salon view.
- **The 00:30 slot shows up on the wrong day**: you built the day boundaries without a time zone, or with UTC. Use `timezone.get_current_timezone()` in `datetime.combine(..., tzinfo=...)`.
- **The query-count check fails**: you loop over slots and query bookings for each one. Use `.exclude(bookings__status__in=[...])` on the queryset instead.
