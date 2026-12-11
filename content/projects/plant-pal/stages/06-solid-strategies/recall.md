## Remember

- **S**ingle Responsibility, **O**pen/Closed, **L**iskov Substitution, **I**nterface Segregation, **D**ependency Inversion. You have now used all five.
- **Liskov**: a subtype must work wherever its parent works. Keep the parent's promises; no surprise exceptions, no narrower inputs.
- **Interface Segregation**: small, focused interfaces. `WateringSchedule` asks for one method only.
- **Strategy pattern**: the varying step (how often to water) becomes a small object behind one interface; the caller only asks.
- Pick strategies in one place (`schedule_for`), and inject them with a default so tests can pass fakes.
- `ABC` + `@abstractmethod` make an interface Python enforces: no instances of the base, no subclasses missing the method.
- Layers: views and commands call services; services use the ORM; strategies are plain Python with no database.

## Interview questions

<details><summary>Explain the Liskov Substitution Principle with an example.</summary>

If code works with a base type, it must keep working with any subtype. The classic break: `Bird.fly()` and a `Penguin` subclass that raises an error, or here a `Cactus.mist()` that raises. Callers then need `isinstance` checks, which defeats the point of a shared type. The fix is usually a better design: do not promise `fly()` (or `mist()`) on the base type; put it on a smaller interface that only the right classes implement.
</details>

<details><summary>What is the Interface Segregation Principle?</summary>

Clients should not be forced to depend on methods they do not use. Prefer several small interfaces to one big one. In Plant Pal, the reminder job needs only "when is the next watering?", so `WateringSchedule` has exactly that method. Small interfaces are easier to implement, easier to fake in tests, and change less often.
</details>

<details><summary>What is the Strategy pattern, and when do you use it?</summary>

It turns a family of interchangeable behaviours into separate classes with one shared interface, and lets the caller receive one of them. Use it when a step varies by type or configuration (pricing rules, shipping fees, watering schedules, retry policies) and an if/elif chain keeps growing. New behaviour becomes a new class, and the caller never changes.
</details>

<details><summary>How do SOLID and design patterns make code easier to test?</summary>

When a function receives its collaborators (a schedule, a notifier, a payment gateway) through a small interface, a test can pass a tiny fake that returns exactly what the test needs: no database, no network, no real calendar. Plant Pal's job is tested with an "always thirsty" and a "never thirsty" schedule in a few lines.
</details>

<details><summary>What is a repository layer, and does Django need one?</summary>

A repository is a class whose only job is loading and saving domain objects, so business logic never writes queries directly. In Django the model manager and QuerySets already cover much of that, so many teams use services plus the ORM and add repositories only when they need to hide the storage (for example, to swap the database or to fake it in pure unit tests).
</details>

## Traps

- A subclass that raises `NotImplementedError` for an inherited method: a Liskov break, and usually a sign the interface is too fat.
- Injecting a dependency but then calling the imported default directly inside the function, so the injection does nothing.
- Creating a pattern where one `if` would do. Reach for Strategy when variants really multiply or must be swapped.
- Strategies that quietly reach into the database or the clock, which makes them hard to test. Pass in what they need.

> [!WIN]
> Plant Pal is complete. N+1, indexes, idempotent jobs, caching and invalidation, config and logging, SOLID and Strategy: these are the questions product companies ask, and you can now answer each one with code you wrote yourself. You are **8 LPA, product-ready**. ♡
