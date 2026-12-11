## Remember

- **Single Responsibility Principle**: each function, class or file has one reason to change. It is the S in SOLID.
- `views.py` handles HTTP (read the request, return a response); `forms.py` cleans input; `services.py` holds business rules; `models.py` holds the data's shape and database rules.
- `services.py` is just a Python file of plain functions. It is a convention, not a Django feature.
- A **thin view** reads the request, calls a service, renders. You can read it in seconds.
- **DRY**: each rule lives in one place. The laundry rule is written once and used by the search and the outfit check.
- Forms can call services too: the form turns the service's problems into `ValidationError`s.
- Honest names (`filter_items`, `outfit_problems`) plus type hints tell the reader what goes in and comes out.
- Service functions are easy to test: call them directly, no request needed.

## Interview questions

<details><summary>What is the Single Responsibility Principle? Give an example.</summary>
It says a unit of code should have one reason to change. In my closet app the item list view used to read the URL and also decide which items count as wearable and how search works. I moved the rules into a filter_items service, so the view only changes when the page changes, and the service only changes when the closet's rules change.
</details>

<details><summary>Where do you put business logic in a Django project, and why not in views?</summary>
Not in views, because views are about HTTP, and the same rule is often needed elsewhere: an API, a management command, a test. Common choices are a services module with plain functions, or methods on the model when the logic is about a single object (the "fat models" style). I keep views thin and put rules where they can be reused and tested without a request.
</details>

<details><summary>What does DRY mean? Is repeating code ever acceptable?</summary>
Don't Repeat Yourself: every piece of knowledge, like a business rule, should have one home, so a change happens in one place. But DRY is about knowledge, not about lines that look alike. Two pieces of code that look the same today but would change for different reasons can stay separate, and forcing them together too early makes the code harder to change.
</details>

<details><summary>How does moving logic to a service make testing easier?</summary>
I can call filter_items(color="pink") directly and check the result, without building requests, URLs or templates. The tests are faster and point straight at the rule that broke. The view then needs only a small test that it calls the service and renders.
</details>

## Traps

- **Moving code but leaving a copy behind**: after the tidy-up, `views.py` should not contain `icontains`, `Q(` or `in_laundry`. Delete the old lines and unused imports.
- **Changing behaviour while refactoring**: a refactor keeps every page working exactly as before. Run your checks after each small move; the earlier stages' checks protect you.
- **Vague names** like `helpers.py`, `utils()`, `process_data()`: name by what it does or returns.
- **Passing the request into services**: `filter_items(request)` drags web details into your rules. Pass plain values (`color`, `query`, `sort`).
