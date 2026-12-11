## Remember

- **Single Responsibility**: each file has one job. Validation guards input, services hold business rules, serializers shape JSON, views orchestrate.
- A view that **orchestrates** calls helpers in order and picks status codes; it does no work itself.
- **Raise** `ValidationFailed(message, details)` instead of returning error dicts; one place turns it into a 400.
- A **decorator** wraps a function to add behaviour around it; `json_endpoint` removes repeated CSRF, 405 and error code.
- `@transaction.atomic` works as a decorator on a service function.
- Services take plain Python values, so business rules can be tested without HTTP.
- Moving code while tests stay green is called **refactoring**: changing the shape of code without changing what it does.
- DRF's serializers and `@api_view` are the ready-made versions of what you just built.

## Interview questions

<details><summary>Tell me about a project you built.</summary>

"I built Boba Bar, a JSON API for a bubble-tea shop in Django, without a framework, to understand HTTP properly. It has a menu with search, filters and pagination, full create/read/update/delete with the right status codes, and orders with line items. The server computes all prices from the database and snapshots them on each line, and an order and its lines are saved in one transaction. Errors use one consistent JSON shape. At the end I refactored it into validation, services and serializers, so the views only orchestrate. Next I would add authentication and move to Django REST Framework." Keep it to about a minute, then let them ask.
</details>

<details><summary>Where should business logic live in a Django project?</summary>

Not in views: views handle HTTP. Business rules go in a service layer (`services.py`) or model methods, taking plain Python values. That way the same rule works from an API, the admin, a management command or a test, and it can be tested without HTTP.
</details>

<details><summary>What is a decorator? When would you write one?</summary>

A function that takes a function and returns a new function wrapping it, to add behaviour before or after: logging, timing, permission checks, error handling. I wrote `json_endpoint` to give every API view CSRF exemption, a JSON 405 for wrong methods, and conversion of validation exceptions into 400 responses, instead of repeating that in every view.
</details>

<details><summary>What is refactoring, and how do you do it safely?</summary>

Changing the structure of code without changing its behaviour. You do it in small steps with tests running after each one, so a mistake shows up immediately and you know which step caused it.
</details>

<details><summary>What would you improve in Boba Bar?</summary>

Authentication and permissions (only staff can change the menu), automated tests I write myself, Django REST Framework to remove boilerplate, idempotency keys so a retried order is not placed twice, and protection against two customers racing for the last item of limited stock.
</details>

## Traps

- Moving code without running the checks after each step: three moves later you cannot tell which one broke it.
- Circular imports between `views`, `services` and `validation`; keep imports flowing one way.
- A "service" that takes `request` is still a view in disguise; pass it clean values.
- Swallowing exceptions with a bare `except:` hides real bugs; catch the specific `ValidationFailed`.
