## Remember

- Tests live in `pins/tests.py`: classes that inherit from `django.test.TestCase`, methods named `test_...`.
- Run them with `uv run python manage.py test pins` (add `-v 2` to see every name).
- Each test gets a fresh test database and is rolled back afterwards; your real data is never touched.
- `self.client` is a pretend browser; `force_login(user)` signs in without a password.
- **Arrange, act, assert**: set up, do one thing, check the result.
- Useful asserts: `assertEqual`, `assertIn`, `assertContains`, `assertNotContains`, `assertRedirects`.
- One behaviour per test, named like a sentence. Test the rules that protect people first.
- Break the code once to watch each new test fail: a test that cannot fail is worthless.

## Interview questions

<details><summary>What is the difference between a unit test and an integration test?</summary>

A unit test checks one small piece in isolation, such as one function or one permission class, often with fakes for its dependencies. An integration test checks several pieces working together, such as a request going through URLs, view, database and template with Django's test client. Unit tests are faster and pinpoint failures; integration tests catch problems in how the pieces connect. A healthy suite has many unit tests and enough integration tests for the important flows (the "test pyramid").
</details>

<details><summary>How does Django stop tests from touching real data or affecting each other?</summary>

The test runner creates a separate test database, runs the migrations on it, and destroys it at the end. TestCase wraps each test in a transaction and rolls it back afterwards, so every test starts from the same clean state.
</details>

<details><summary>How would you test that a user cannot see another user's data?</summary>

Arrange two users and an object owned by the second one. Log in as the first user and request that object through the client, by page and by API. Assert the status is 404 (or 403 if the object is visible but not editable), and for writes also reload the object and assert it did not change.
</details>

<details><summary>What makes a good test?</summary>

It checks one behaviour, has a name that says that behaviour, follows arrange, act, assert, is independent of other tests and of time or network, runs fast, and fails when the behaviour breaks. It tests what the code promises (status codes, visible results), not how it is written inside.
</details>

## Traps

- A test without an assert: it always passes and proves nothing.
- Tests that depend on each other's data or order: each must arrange everything it needs.
- Forgetting `content_type="application/json"` for API `patch` and `put` calls in tests (415).
- Only testing the happy path: the bugs that make the news are about strangers getting in.
