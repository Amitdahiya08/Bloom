## Remember

- A design has four parts: what it must do, the domain model, the rules (invariants), the lifecycle.
- The **domain model** is the set of things the business talks about and how they relate. Nouns become models.
- "One or many?" for each pair decides ForeignKey (one-to-many) or ManyToManyField (many-to-many).
- An **ER diagram** draws the models as boxes and relationships as lines (`||--o{` = one to many).
- An **invariant** is a rule that must always be true. Put it in the database: `CheckConstraint`, `UniqueConstraint`. Compare two fields with `F("other_field")`.
- Statuses go in a `TextChoices` class inside the model, with a sensible default.
- `on_delete=PROTECT` refuses to delete a row that others still point to.
- A short design doc next to the code (`DESIGN.md`) explains decisions to your future self and your team.

## Interview questions

<details><summary>How would you start designing a booking system, for example BookMyShow?</summary>

I would clarify the requirements first: users browse movies and shows, pick seats, hold them while paying, pay, and get a confirmation; and the key non-functional rule is that a seat is never sold twice for the same show. Then I would name the entities (Movie, Screen, Seat, Show, Booking, Payment), draw their relationships (a show is one movie on one screen at one time; a booking claims seats for a show), list the invariants (one active booking per seat per show, a show ends after it starts), and the booking lifecycle (held, confirmed, cancelled, expired). Only then would I talk about APIs, concurrency and scale.
</details>

<details><summary>Why enforce rules in the database if you already validate in Python?</summary>

Python validation protects the code paths that call it. The database protects every write: other views, the admin, scripts, a teammate's code next year, and two requests racing each other. Python checks give friendly error messages; database constraints give guarantees. I use both: validation for the message, the constraint as the final guard.
</details>

<details><summary>What is an invariant? Give an example from a booking system.</summary>

A rule that must be true at every moment, whatever happens. In a booking system: a slot has at most one active booking; a slot ends after it starts; a payment's amount is never negative. Good designs write invariants down early and enforce them in the database where possible.
</details>

<details><summary>Why write a design doc for a small project?</summary>

It forces you to make decisions on purpose (what a "slot" is, how long a hold lasts) instead of by accident while coding, and it lets other people review the design before the expensive part. At work, a short design doc is how you get feedback from seniors before you build.
</details>

## Traps

- Jumping into code (or into "we will use Kafka") before naming the entities and rules. Interviewers notice.
- Validating a rule only in a form or view, so the admin, a script or a race can still break it.
- Forgetting `makemigrations` and `migrate` after adding a constraint: until then, the database does not know the rule exists.
- Using `CASCADE` everywhere by habit, and deleting customers' history along with a slot.
