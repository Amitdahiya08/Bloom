## Remember

- **Naive** datetime: no time zone. **Aware** datetime: one exact moment. With `USE_TZ = True`, use aware ones everywhere; Django warns about naive ones.
- The database stores **UTC**. Django and DRF convert to the current time zone (`TIME_ZONE`) when showing values, and DRF includes the offset (`+05:30`).
- A calendar day in the salon is a range: from `datetime.combine(day, time.min, tzinfo=timezone.get_current_timezone())` up to, not including, one day later.
- "Free" means no held or confirmed booking; cancelled and expired ones do not count.
- `exclude(bookings__status__in=[...])` asks the database once (a subquery) instead of once per slot.
- A DRF `Serializer` can validate query parameters (`request.query_params`) as well as bodies.
- A `ReadOnlyModelViewSet` on a `DefaultRouter` gives you list and detail endpoints in a few lines.

## Interview questions

<details><summary>What is the difference between a naive and an aware datetime?</summary>

A naive datetime has no time zone, so "10:00" could mean 24 different moments. An aware datetime carries its time zone (or offset) and names exactly one moment. In a web app you store aware datetimes, normally in UTC, so that comparisons and arithmetic are always correct.
</details>

<details><summary>Users in India and the UK book appointments. How do you store and show times?</summary>

Store every timestamp in UTC. Each user (or each salon) has a time zone; convert to it only when showing a time or when interpreting what a user typed. In the API, send times in ISO 8601 with the offset, so clients never guess. Calendar questions like "what is on Saturday?" are answered in the relevant local time zone, by turning the local day into a UTC range.
</details>

<details><summary>How would you find a stylist's free slots for a day efficiently?</summary>

One query: filter the stylist's slots that start within the day's range, and exclude those that have an active booking, which the ORM turns into a NOT IN subquery. Add an index on (stylist, starts_at) (a unique constraint on those fields gives you one) so the range lookup is fast. No per-slot queries in a loop. If it is read very often, cache the result per stylist and day and clear it when a booking changes.
</details>

<details><summary>Why does daylight saving time make "store local time" dangerous?</summary>

In zones with daylight saving, some local times happen twice (the clocks go back) and some never happen (the clocks go forward). A local time alone can be ambiguous. UTC has no daylight saving, so storing UTC and converting at the edges avoids the whole problem. India has no daylight saving, but your users abroad may.
</details>

## Traps

- Creating datetimes with `datetime(2031, 3, 14, 10, 0)` and no `tzinfo`: naive, wrong by 5:30, and Django warns.
- Using `datetime.now()` instead of `timezone.now()` (naive local time instead of aware UTC).
- Filtering by the UTC date instead of the salon's day.
- Looping over slots and querying each one's bookings (N+1).
