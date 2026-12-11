---
title: Free slots, in salon time
summary: Store every moment in UTC, show it in the salon's time zone, and find a day's free slots in one query.
minutes: 7
---

## Why this matters

"Which slots are free on Saturday?" sounds like the easiest question in the salon. It hides two classic bugs. The first is **time zones**: a slot at 00:30 on Saturday in Kolkata happens on *Friday* in London, so a careless query shows it on the wrong day. The second is **speed**: checking each slot one by one works with 8 slots and crawls with 8,000. Both bugs come up in interviews, and both are easy to get right once you see them.

## The idea

**Naive and aware.** A Python `datetime` can come with or without a time zone. One without (`datetime(2031, 3, 15, 10, 0)`) is called **naive**: 10:00, but 10:00 *where*? One with a time zone attached is **aware**: it names one exact moment on Earth. Your studio has `USE_TZ = True` in `settings.py`, which tells Django: every `DateTimeField` holds aware datetimes, and the database stores them in **UTC** (the world's reference clock, with no daylight saving). Give Django a naive datetime and it warns you:

```text
RuntimeWarning: DateTimeField Slot.starts_at received a naive datetime ...
```

Treat that warning as a bug.

**Store UTC, show local.** Your studio also has `TIME_ZONE = "Asia/Kolkata"`. That is the *current time zone*: the one Django converts into when it shows a time. Django REST Framework does the same in JSON, so `starts_at` comes out as `"2031-03-15T00:30:00+05:30"`, with the offset telling every client exactly which moment it means.

```mermaid
flowchart LR
    A["Salon: 15 March, 00:30 in Kolkata"] --> B["Database: 14 March, 19:00 UTC"]
    B --> C["API: 2031-03-15T00:30:00+05:30"]
```

**A day is a range of moments.** "Slots on 15 March" really means "slots that start at or after 15 March 00:00 *salon time*, and before 16 March 00:00 salon time". Build those two boundaries as aware datetimes and filter with `__gte` and `__lt`. (Django's `starts_at__date=day` lookup does the same conversion using the current time zone; the explicit range makes the rule visible, which is why we use it here.)

**Free means "no active booking".** A slot is free when it has no booking that is held or confirmed. Cancelled and expired bookings do not count.

**One query, not one per slot.** The slow way is a loop:

```python
free = [slot for slot in slots if not slot.bookings.filter(status__in=active).exists()]
```

That is one query for the slots plus one per slot: the N+1 problem from Plant Pal. The fast way lets the database do the work in a single query, with `exclude()`:

```python
Slot.objects.filter(...).exclude(bookings__status__in=active)
```

Django turns that into one SQL statement with a **subquery** (a query inside a query): "slots whose id is NOT IN (the slot ids of active bookings)". 8 slots or 8,000, it is still one query.

## See it in code

A yoga studio (not your salon) lists classes on one day. First, the boundaries, in plain Python:

```python
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

kolkata = ZoneInfo("Asia/Kolkata")
start = datetime.combine(date(2031, 3, 15), time.min, tzinfo=kolkata)
end = start + timedelta(days=1)

print(start)                                  # 2031-03-15 00:00:00+05:30
print(start.astimezone(ZoneInfo("UTC")))      # 2031-03-14 18:30:00+00:00
print(end.astimezone(ZoneInfo("UTC")))        # 2031-03-15 18:30:00+00:00
```

The salon's 15 March runs from 18:30 UTC on the 14th to 18:30 UTC on the 15th. Inside Django, use the current time zone instead of typing its name:

```python
from django.utils import timezone


def classes_on(day: date) -> QuerySet[YogaClass]:
    start = datetime.combine(day, time.min, tzinfo=timezone.get_current_timezone())
    end = start + timedelta(days=1)
    return (
        YogaClass.objects.filter(starts_at__gte=start, starts_at__lt=end)
        .exclude(signups__status="cancelled_by_teacher")
        .order_by("starts_at")
    )
```

And to check what the API receives, a DRF serializer is not only for model data. It can check a query string too:

```python
class DayQuery(serializers.Serializer):
    date = serializers.DateField()          # "2031-03-15" -> date(2031, 3, 15), anything else -> error

query = DayQuery(data=request.query_params)
if not query.is_valid():
    return Response({"error": "Send ?date=YYYY-MM-DD.", "details": query.errors}, status=400)
```

## Clean code corner

**Give a tricky idea a name.** "The first and last moment of a salon day" is easy to get wrong and needed in more than one place. Wrap it in a tiny function with a clear name, and every caller gets it right.

```python
# Before: the boundary maths repeated inline wherever a "day" is needed
slots = Slot.objects.filter(starts_at__gte=datetime.combine(day, time.min, tzinfo=...), ...)

# After: one small, named, testable helper
def day_bounds(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time.min, tzinfo=timezone.get_current_timezone())
    return start, start + timedelta(days=1)
```

> [!CLEAN]
> When a line needs a comment to explain what it means, it usually wants to be a small function with that meaning as its name.

## Interview corner

> [!INTERVIEW]
> "I store every timestamp in UTC as an aware datetime, convert to the user's time zone only at the edges, and treat a calendar day as a range of moments in that time zone."

- What is the difference between a naive and an aware datetime?
- Your users are in India and the UK. How do you store and show appointment times?
- How would you find the free slots for a day efficiently?

## Remember

- Naive datetime: no time zone. Aware datetime: one exact moment. With `USE_TZ = True`, always use aware ones.
- The database stores UTC; Django and DRF show times in the current time zone (`TIME_ZONE`), with the offset.
- A day is a range: `starts_at >= day 00:00 local` and `starts_at < next day 00:00 local`.
- Free = no held or confirmed booking. `exclude()` across a relation does it in one query.
- A serializer can validate query parameters as well as request bodies.
