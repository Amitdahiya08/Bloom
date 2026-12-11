---
title: SOLID part 2 and the Strategy pattern
summary: Liskov Substitution, Interface Segregation and the Strategy pattern, so new plant rules plug in without rewriting old code.
minutes: 8
---

## Why this matters

Ferns want water every 3 days, tropical plants every 7, and succulents slow down in winter. Next month someone wants "orchids: every 10 days, but never on a rainy week". If every new rule means another `if kind == ...` inside your reminder job, that function grows forever, and every change risks breaking the plants that already worked. This lesson gives you the design tools senior engineers use for exactly this, and the vocabulary interviewers expect you to have.

## The idea

In Moodboard you met two SOLID letters: **O**pen/Closed (add behaviour without editing working code) and **D**ependency Inversion (depend on a small interface, and inject the real thing). Today, two more, then a pattern that combines them.

**L: Liskov Substitution.** If code works with a type, it must keep working with *any* subtype you hand it. A subclass may do things differently, but it must keep the parent's promises: same inputs accepted, same kind of answer, no surprise exceptions. A classic violation:

```python
class Plant:
    def mist(self) -> None: ...

class Cactus(Plant):
    def mist(self) -> None:
        raise NotImplementedError("never mist a cactus")
```

Any loop that mists every `Plant` now crashes on a cactus. The subclass broke the parent's promise, so it cannot "stand in" for a `Plant`. A plain test of Liskov: can you swap in any subclass without the caller noticing or adding an `if isinstance(...)`?

**I: Interface Segregation.** Do not force a class to implement methods it does not need. Keep interfaces small and focused. The cactus problem above really started with a fat interface: `Plant` promised `mist()`, `water()`, `repot()` and `prune()` all at once. Split it into small interfaces (something that can be watered, something that can be misted), and each class signs up only for what it truly does. Small interfaces are also easier to fake in tests.

**The Strategy pattern.** When one step of an algorithm varies (how often to water), pull that step out into its own small object with one method, a **strategy**. The main code asks the strategy and never needs to know which one it has. New behaviour is a new strategy class, so old code stays closed (O), callers depend on the small interface (D), every strategy keeps the same promise (L), and the interface has one method (I).

```mermaid
flowchart LR
    J[Reminder job] --> I[WateringSchedule: next_watering]
    I --> A[EveryNDays]
    I --> B[SeasonalSchedule]
    I --> C[Your next rule]
```

One more word you will hear: **layering**. Views and commands call services, services hold business rules and use the ORM to reach the database, and strategies are plain Python with no database at all. Some teams add a **repository** layer, a class whose only job is loading and saving data, so services never write queries themselves. In Django the ORM manager already plays much of that role, so a separate repository is optional; what matters is that each layer has one job.

## See it in code

A strategy for fertiliser (not watering, that is your build): one small interface, two strategies, and code that only knows the interface.

```python
from abc import ABC, abstractmethod
from datetime import date


class FeedingPlan(ABC):
    @abstractmethod
    def grams_for(self, day: date) -> int:
        """How much fertiliser to give on this day (0 means none)."""


class MonthlyFeed(FeedingPlan):
    def __init__(self, grams: int) -> None:
        self.grams = grams

    def grams_for(self, day: date) -> int:
        return self.grams if day.day == 1 else 0


class RestInWinter(FeedingPlan):
    def __init__(self, inner: FeedingPlan) -> None:
        self.inner = inner

    def grams_for(self, day: date) -> int:
        return 0 if day.month in (11, 12, 1, 2) else self.inner.grams_for(day)
```

The caller asks, without a single `if` about plant types:

```python
def feeding_list(plants: dict[str, FeedingPlan], day: date) -> list[str]:
    return [f"{name}: {plan.grams_for(day)} g" for name, plan in plants.items() if plan.grams_for(day)]


plants = {"Monty": MonthlyFeed(5), "Spike": RestInWinter(MonthlyFeed(2))}
print(feeding_list(plants, date(2026, 6, 1)))   # ['Monty: 5 g', 'Spike: 2 g']
print(feeding_list(plants, date(2026, 12, 1)))  # ['Monty: 5 g']
```

`ABC` and `@abstractmethod` (from Python's `abc` module) make `FeedingPlan` a true interface: Python refuses to create a `FeedingPlan()` directly, or a subclass that forgot `grams_for`. And because `feeding_list` takes the plans as an argument, a test can pass a fake plan and check the logic with no database and no calendar.

## Clean code corner

**Replace a growing if/elif on types with strategies.**

```python
# Before: every new plant kind edits this function
def next_watering(kind, last):
    if kind == "fern":
        return last + timedelta(days=3)
    elif kind == "succulent":
        ...  # and winter rules, and orchids, and...

# After: each rule is its own small class, and the caller asks
schedule = schedule_for(plant.kind)
due = schedule.next_watering(plant.last_watered(), today)
```

> [!CLEAN]
> When behaviour varies by type, give each variant its own small class behind one interface, and pick it in one place.

## Interview corner

> [!INTERVIEW]
> "I used the Strategy pattern for watering schedules: one small interface with next_watering, one class per rule, and the reminder service receives the schedule from outside. New rules are new classes (open/closed), every schedule keeps the same contract so they are interchangeable (Liskov), the interface has one method (interface segregation), and tests inject fakes (dependency inversion)."

- Explain the Liskov Substitution Principle with an example of breaking it.
- What is the Interface Segregation Principle, and how does it make testing easier?
- What is the Strategy pattern, and when would you choose it over an if/elif chain?

## Remember

- **Liskov**: any subtype must work wherever its parent works; keep the parent's promises, no surprise exceptions.
- **Interface Segregation**: many small, focused interfaces beat one fat one. Nobody implements methods they do not need.
- **Strategy**: one varying step becomes a small object behind one interface; the caller just asks.
- Strategies + injection give you all of SOLID at once: new rules without edits, easy fakes in tests.
- Layers: views and commands → services → ORM; strategies are plain Python.
