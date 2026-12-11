---
title: Ship-ready (the grand finale)
summary: Rate limits and pagination for the real world, a final look at your architecture, and how to tell the whole story in an interview.
minutes: 8
---

## Why this matters

Your booking system works. Before real customers use it, two everyday dangers need a guard: a script (or a stuck button) firing hundreds of booking requests a minute, and a list endpoint that one day returns ten thousand rows. Then comes the part that turns this project into a job offer: stepping back, looking at the whole design, and being able to explain every decision in a few calm minutes. This is the last stage of Bloom. You are ready for it.

## The idea

**Rate limiting.** A **rate limit** caps how many requests one client may make in a time window, like a cafe that serves each customer at most ten orders a minute. Above it, the server answers **429 Too Many Requests** without running your code. It protects your database from floods, bots and buggy clients, and it makes guessing attacks slow. DRF calls this **throttling**. A throttle class counts each client's recent requests in Django's cache (by user id when logged in, by IP address otherwise) and refuses the ones over the rate. You choose which endpoints it guards: booking needs it; reading the service list does not.

**Pagination.** You met `Paginator` in Glow Closet. In an API, DRF's `PageNumberPagination` does the same: `?page=2`, and the answer wraps the items with a total and links:

```json
{"count": 15, "next": "http://.../services/?page=2", "previous": null, "results": [...]}
```

Set it per viewset with `pagination_class`, so other apps in your studio keep their own behaviour.

**Versioning.** Many APIs put a version in the URL (`/api/v1/...`) so they can change shapes without breaking old mobile apps. With one client and no released app, the salon keeps `/api/salon/` and writes down the plan: if a breaking change ever comes, add `/api/salon/v2/` next to the old one. Making that decision on purpose, and writing it in your design doc, is what interviewers want to hear.

**The architecture, in one picture.** Look at what you built:

```mermaid
flowchart LR
    C[Client] --> V[views and serializers]
    V --> S[services]
    S --> M[models and constraints]
    S --> K[clock]
    S --> G[payment gateway]
    S --> N[notifications]
    M --> D[(SQLite)]
```

Each layer has one job. **Views** translate HTTP: read the request, call a service, turn the result or exception into a status code. **Services** hold every business rule and know nothing about HTTP. **Models** hold the data and the constraints that make bad data impossible. The **edges** (time, money, email) sit behind small interfaces you inject. Arrows point one way: views know services, services never import views or DRF. That is why your tests could swap the clock and the gateway in one line, and why moving to Postgres or a real payment provider would touch one file each.

**Telling the story.** When an interviewer says "design a booking system", walk this path, out loud, in this order:

1. **Requirements**: browse, see free slots, hold, pay, cancel. The rule that matters: never double-book.
2. **Entities**: Service, Stylist, Slot, Booking, Payment, and how they relate.
3. **API**: the six endpoints and their status codes.
4. **The hard parts**: the race and the constraint, holds with expiry, idempotency keys, payments as a state machine, emails after commit.
5. **Scaling up**: Postgres with `select_for_update`, an index on stylist and start time, caching availability, rate limits, a queue for emails and reconciliation.

Your `DESIGN.md` is that story on one page.

## See it in code

A bakery's review API (not your salon) limits posting and pages its list:

```python
from rest_framework.pagination import PageNumberPagination
from rest_framework.throttling import UserRateThrottle


class ReviewPagination(PageNumberPagination):
    page_size = 20


class ReviewRateThrottle(UserRateThrottle):
    scope = "reviews"
    rate = "5/minute"         # 5 per client per minute


class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.order_by("-created_at")
    serializer_class = ReviewSerializer
    pagination_class = ReviewPagination

    def get_throttles(self):
        if self.action == "create":           # limit posting, not reading
            return [ReviewRateThrottle()]
        return super().get_throttles()
```

The sixth review within a minute:

```text
HTTP 429 Too Many Requests
{"detail": "Request was throttled. Expected available in 60 seconds."}
```

Setting `rate` on the class keeps everything in one place; DRF can also read rates from a `DEFAULT_THROTTLE_RATES` setting. Because the counts live in the cache, tests that post a lot call `cache.clear()` in `setUp`.

## Clean code corner

**Dependencies point inward.** The core of your app (services and models) should not know about its outer layers (HTTP, a specific provider). If a service imports `Response`, it can no longer be called from a management command; if a view catches `IntegrityError`, database details leak into HTTP.

```python
# Before: a service that speaks HTTP
from rest_framework.response import Response

def book_slot(...):
    ...
    return Response({"error": "taken"}, status=409)

# After: the service speaks the domain, the view speaks HTTP
def book_slot(...) -> Booking:
    ...
    raise SlotUnavailable
```

> [!CLEAN]
> Business rules sit in the middle and depend on nothing outside; everything outside depends on them.

## Interview corner

> [!INTERVIEW]
> "My booking system has thin views, all rules in a service layer, constraints in the database as the final guard, and time, payments and email behind small interfaces, so every hard case (races, expiry, retries, timeouts) is handled in one place and covered by fast tests."

- Design a ticket booking system like BookMyShow. Walk me through it.
- How do you protect an API from being flooded with requests?
- What would you change to run this for a thousand salons?

## Remember

- Rate limiting (DRF throttling) answers 429 above a limit per client; guard writes like booking, not cheap reads.
- `PageNumberPagination` gives `count`, `next`, `previous`, `results`; set it per viewset.
- Version the API when you have clients to protect; write the decision down either way.
- Layers: views translate HTTP, services hold rules, models hold data and constraints, edges sit behind interfaces.
- Tell the story in order: requirements, entities, API, hard parts, scaling up.
