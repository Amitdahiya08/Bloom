---
title: Design first
summary: Before any code, name the things, draw how they connect, and write down the rules that must always be true.
minutes: 7
---

## Why this matters

When an interviewer says "design a booking system for a cinema", the worst first move is to start typing code. The best candidates spend the first five minutes on paper: what are the *things* in this system, how do they connect, and which rules must never break? That habit is not just for interviews. At work, changing a design on paper costs five minutes; changing it after a month of real bookings costs a migration, a data clean-up and a nervous evening.

## The idea

A small design has four parts. You will write all four for the salon in a file called `salon/DESIGN.md`. A **design doc** is just that: a short note, next to the code, that explains the decisions.

**1. What must it do?** A few plain sentences. Customers see services and stylists, see free time slots, book one, pay, and can cancel. And one sentence that matters more than all the others: *a slot is never booked twice.*

**2. The domain model.** The **domain** is the real-world business your code is about (a salon), and the **domain model** is the set of things that business talks about, and how they relate. A trick that works every time: underline the nouns in step 1. Customer, service, stylist, slot, booking, payment. Each noun is a candidate model. Then ask, for each pair, "one or many?". That gives you the relationships you already know from Glow Closet: ForeignKey for one-to-many, ManyToManyField for many-to-many.

You draw it as an **ER diagram** (entity-relationship diagram): boxes for the things, lines for the relationships. Here is the classic interview version, a cinema:

```mermaid
erDiagram
    MOVIE ||--o{ SHOW : "is screened in"
    SCREEN ||--o{ SEAT : has
    SCREEN ||--o{ SHOW : hosts
    SHOW ||--o{ BOOKING : "is booked as"
    SEAT ||--o{ BOOKING : "is held by"
```

Read `||--o{` as "one to zero-or-many": one show has many bookings.

**3. The rules.** Every system has rules that must *always* be true. Engineers call them **invariants**. A show starts before it ends. A seat number is unique in its screen. A seat has at most one active booking per show. Write each one down, then decide who enforces it. You met the answer in Glow Closet: whenever you can, **the database**. A `CheckConstraint` or `UniqueConstraint` is checked on every insert and update, from every view, every admin form, every script, forever. Python checks are polite; database constraints are guarantees.

**4. The lifecycle.** Some things change over time. A booking starts as *held* (reserved while the customer pays), becomes *confirmed* (paid), and may end *cancelled* or *expired* (the hold ran out). Writing these statuses down now saves you from inventing them in a hurry later. You will build each transition in a later stage; today you only name them.

Notice what is *not* in a first design: screens, buttons, caching, servers. Those come later, and they hang off this skeleton.

## See it in code

A cafe that takes table reservations (not your salon) writes its rules as constraints:

```python
# cafe/models.py
from django.db import models


class Table(models.Model):
    number = models.PositiveIntegerField(unique=True)
    seats = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(seats__gt=0), name="table_has_seats"),
        ]
```

After `makemigrations` and `migrate`, the database itself refuses a table with no seats:

```sh
uv run python manage.py shell
>>> from cafe.models import Table
>>> Table.objects.create(number=1, seats=0)
django.db.utils.IntegrityError: CHECK constraint failed: table_has_seats
```

The error names the rule. Comparing two fields uses `F`: `models.Q(ends_at__gt=models.F("starts_at"))` means "ends_at must be later than starts_at, on this same row".

The statuses go in a `TextChoices` class inside the model, so they live next to the field that uses them:

```python
class Reservation(models.Model):
    class Status(models.TextChoices):
        REQUESTED = "requested", "Requested"
        SEATED = "seated", "Seated"

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.REQUESTED)
```

## Clean code corner

**Name rules like sentences.** A constraint's name is the error message someone reads in a log at 2 a.m. Make it say what broke.

```python
# Before: what failed? Nobody knows without opening the code.
models.CheckConstraint(condition=models.Q(ends_at__gt=models.F("starts_at")), name="check2")

# After: the log line explains itself.
models.CheckConstraint(condition=models.Q(ends_at__gt=models.F("starts_at")), name="slot_ends_after_it_starts")
```

> [!CLEAN]
> Names are the cheapest documentation you will ever write. Name constraints after the rule they protect.

## Interview corner

> [!INTERVIEW]
> "Before any code, I list the entities and the rules that must always hold, and I push those rules into the database as constraints, so bad data is impossible, not just unlikely."

- How would you start designing a booking system for a cinema or a salon?
- What are the entities and relationships in your design, and why?
- Why enforce a rule in the database when you already validate it in Python?

## Remember

- Design in four parts: what it must do, the domain model, the rules (invariants), the lifecycle.
- Nouns become models; "one or many?" decides ForeignKey or ManyToManyField.
- An ER diagram shows the models as boxes and their relationships as lines.
- Rules that must always hold belong in the database: `CheckConstraint`, `UniqueConstraint`.
- Name statuses with `TextChoices` and name constraints like sentences.
