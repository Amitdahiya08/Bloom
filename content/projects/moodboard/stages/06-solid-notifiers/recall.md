## Remember

- **SOLID**: Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion. You now have examples of S, O and D.
- **Open/Closed**: add features by adding code (a new notifier class), not by editing working code (no new `elif`).
- **Dependency Inversion**: the business rule (`share_board`) and the details (`EmailNotifier`) both depend on an abstraction (`Notifier`).
- **Dependency injection**: pass the dependency in (`notifier=...`); one place at the edge (`BoardViewSet.notifier`) picks the real one.
- `ABC` plus `@abstractmethod` defines an interface; it cannot be instantiated, and subclasses must implement every abstract method.
- A **fake** implements the same interface and records calls, so tests are fast and exact.
- `self.get_object()` in a custom action runs `get_queryset` and the object permissions, so 404 and 403 come for free.
- Abstract where change is expected or a fake is needed, not everywhere.

## Interview questions

<details><summary>What does SOLID stand for?</summary>

Single Responsibility (a unit has one reason to change), Open/Closed (open for extension, closed for modification), Liskov Substitution (a subclass can stand in for its parent without surprises), Interface Segregation (prefer small, focused interfaces over large ones), Dependency Inversion (depend on abstractions, not on concrete details).
</details>

<details><summary>Explain the Open/Closed Principle with an example.</summary>

In my Moodboard project, sharing a board notifies the recipient through a Notifier interface. In-app and email notifications are separate classes. When we want a new channel, such as WhatsApp, we add one new class that implements notify and choose it where the notifier is configured. The sharing function itself never changes, so its behaviour and tests stay safe.
</details>

<details><summary>What is the difference between Dependency Inversion and dependency injection?</summary>

Dependency Inversion is a design principle: high-level code should depend on abstractions, not on low-level details. Dependency injection is a technique that helps you follow it: instead of a function creating its dependencies, they are passed in from outside, through parameters, constructors or attributes. You can inject without good abstractions, and good abstractions are most useful when you inject.
</details>

<details><summary>How does dependency injection make code easier to test?</summary>

Because the code under test receives its collaborators, a test can pass a fake or stub instead of the real email service, payment gateway or clock. The test runs fast, needs no network or setup, and can assert exactly what the code asked the collaborator to do, or make the collaborator fail on purpose.
</details>

## Traps

- Creating the concrete notifier inside the business function (`InAppNotifier().notify(...)` in `share_board`): the dependency is hidden again and cannot be swapped.
- Branching on type (`if isinstance(notifier, EmailNotifier)`): that brings the details back into the rule and breaks Open/Closed.
- Loading the board with `Board.objects.get(pk=pk)` in the share action: it skips `get_queryset` and the permissions. Use `self.get_object()`.
- Building interfaces for everything "just in case": abstraction has a reading cost; pay it where change or testing needs it.
