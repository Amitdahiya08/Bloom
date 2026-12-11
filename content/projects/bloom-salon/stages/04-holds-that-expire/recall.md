## Remember

- A **hold** is a booking with `status="held"` and `expires_at`. It counts only while `now < expires_at`. A claim that ends on its own is a **lease**; its lifetime is the **TTL**.
- **Lazy expiry**: every "is it taken?" query compares `expires_at` with now. No timers, exact to the second.
- An old hold still *says* `held`, so the partial constraint still counts it: mark the slot's stale holds `expired` inside the same transaction before inserting.
- **Active expiry**: a job (`expire_stale_holds`) that marks stale holds expired for tidiness and reports. Correctness does not depend on it.
- **Dependency injection**: pass the clock in (`clock: Clock = SYSTEM_CLOCK`). The site uses the real time; tests use a clock they control.
- `typing.Protocol` describes an interface by shape: any object with the right methods fits, no inheritance needed.
- `exclude(expires_at__gt=now)` also matches rows where `expires_at` is NULL.

## Interview questions

<details><summary>How do you stop a customer from holding a seat forever during checkout?</summary>

The seat is held with an expiry time, say 10 minutes. Every availability check treats a hold as live only while the current time is before its expiry, so an abandoned hold frees itself the moment it runs out, with no job needed. When someone books the seat after that, the stale hold is marked expired in the same transaction. A background job can also sweep expired holds for tidiness, reporting or "your hold lapsed" emails. Paying in time turns the hold into a confirmed booking.
</details>

<details><summary>How do you test code that depends on the current time?</summary>

I do not let the code read the clock directly. It receives a clock object (or a "now" value) as a parameter, with the real system clock as the default. Tests pass a fake clock set to a fixed moment and move it forward explicitly, so they are instant and give the same result every run, including exactly at the boundary (9:59 vs 10:00). Patching the time with a library also works, but injection makes the dependency visible in the function's signature.
</details>

<details><summary>Lazy versus active expiry: what is the difference, and when do you need active?</summary>

Lazy expiry treats an item as expired as soon as its time passes, by checking the time whenever it is read; it is exact and has no moving parts. Active expiry runs a job that changes or deletes expired items. You need active expiry when something must happen at expiry (send an email, release stock in another system) or to keep tables small. Most systems combine them: correctness from the lazy check, housekeeping from the job.
</details>

<details><summary>Whose clock should decide whether a hold has expired?</summary>

One clock, consistently. If several servers write expiry times from their own clocks and compare against another clock, small differences between machines (clock skew) become bugs. In a single Django app that is the app's clock through one injected Clock object. In bigger systems people often let the database's clock decide both writing and comparing.
</details>

## Traps

- Calling `timezone.now()` deep inside a service, so tests must wait or patch.
- Forgetting the stale-hold update before the insert: the slot looks free but booking it answers 409.
- Comparing an aware `expires_at` with a naive `datetime.now()` (Python raises `TypeError`).
- Relying on the sweeping job for correctness: if it is late, slots stay blocked.
