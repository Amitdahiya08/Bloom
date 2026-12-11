---
title: Write your own tests
summary: Arrange, act, assert, with Django's TestCase and test client, so you can change code without fear.
minutes: 7
---

## Why this matters

Every stage so far, Bloom checked your work for you. At a job, nobody does that: *you* write the checks. Every pull request at a product company comes with tests, and "how would you test this?" follows almost every interview coding question. Tests are also a gift to future you: change anything in Moodboard, run one command, and know in a second whether private boards are still private.

## The idea

An **automated test** is a small function that uses your code and checks the result. If the check fails, the test fails and tells you where.

Django tests live in `pins/tests.py`. You write a class that inherits from `django.test.TestCase`, and each method whose name starts with `test_` is one test. Django's `TestCase` gives you three superpowers:

- **A fresh database.** Tests run on a separate, empty test database, never your real `db.sqlite3`. Each test is wrapped in a transaction that is rolled back afterwards, so tests cannot affect each other.
- **`self.client`**, a pretend browser. `self.client.get("/pins/")` runs your whole stack (URLs, view, template) and gives you the response, without a server.
- **Assertions**: `assertEqual(a, b)`, `assertTrue(x)`, `assertIn(item, list)`, plus Django's `assertContains(response, "text")` and `assertRedirects(response, "/accounts/login/?next=/pins/")`.

Write every test in three parts, called **arrange, act, assert** (AAA):

1. **Arrange**: create what the test needs (users, boards, a logged-in client).
2. **Act**: do *one* thing (one request, one function call).
3. **Assert**: check the result.

```mermaid
flowchart LR
    A[Arrange: make users and boards] --> B[Act: one request]
    B --> C[Assert: check the answer]
    C --> D[Rollback: the database is clean again]
```

Two tricks keep tests short and fast:

- `self.client.force_login(user)` signs a user in without a password. Users made with `User.objects.create(username="riya")` need no password at all, which also skips the deliberately slow password hashing.
- `setUp(self)` runs before *each* test in the class: put shared arranging there.

### What to test

You cannot test everything, so test what would hurt most if it broke:

- **The rules that protect people**: signed-out visitors are redirected, strangers get 404 or 403, the owner comes from the login.
- **The happy path** of each feature: creating a board works.
- **One bad input**: an empty name is refused.

A test that never fails is useless, so do this once with every new test: break the code on purpose (comment out `@login_required`), watch the test fail, then put it back.

## See it in code

Tests for the recipe box:

```python
from django.contrib.auth.models import User
from django.test import TestCase

from recipes.models import Recipe


class RecipeTests(TestCase):
    def setUp(self):
        self.asha = User.objects.create(username="asha")
        self.ben = User.objects.create(username="ben")

    def test_signed_out_visitor_goes_to_login(self):
        response = self.client.get("/recipes/mine/")

        self.assertRedirects(response, "/accounts/login/?next=/recipes/mine/")

    def test_cannot_open_someone_elses_private_recipe(self):
        recipe = Recipe.objects.create(owner=self.ben, title="Secret chai")
        self.client.force_login(self.asha)

        response = self.client.get(f"/recipes/{recipe.pk}/")

        self.assertEqual(response.status_code, 404)
```

The blank lines separate arrange, act and assert. The test names read like sentences, so a failure already tells you what broke.

Run them from your studio folder:

```sh
uv run python manage.py test recipes
```

When everything works:

```text
Found 2 test(s).
..
----------------------------------------------------------------------
Ran 2 tests in 0.031s

OK
```

When something breaks, you get an `F` instead of a dot and a report:

```text
FAIL: test_cannot_open_someone_elses_private_recipe (recipes.tests.RecipeTests...)
    self.assertEqual(response.status_code, 404)
AssertionError: 200 != 404
```

Read it as: "this test expected 404 but the page answered 200: a stranger can see the recipe."

## Clean code corner

> [!CLEAN]
> One test, one behaviour, named as a sentence.

Before:

```python
def test_boards(self):
    ...  # 40 lines: create, list, detail, pins, delete, permissions
```

When it fails, you know only that "something about boards" broke, and everything after the first failure never runs.

After:

```python
def test_home_lists_only_my_boards(self): ...
def test_someone_elses_private_board_is_404(self): ...
def test_stranger_cannot_change_public_board(self): ...
```

Each failure names the exact rule that broke. Small tests are also easier to read, which matters, because tests are the best documentation of what your code promises.

## Interview corner

> [!INTERVIEW]
> "I structure tests as arrange, act, assert, one behaviour per test, and I always test the permission rules: what a stranger must not see."

Questions you may be asked:

- What is the difference between a unit test and an integration test?
- How does Django keep tests from touching your real data, and from affecting each other?
- How would you test that a user cannot see another user's data?

## Remember

- Tests live in `pins/tests.py`: a `TestCase` class with `test_...` methods. Run them with `uv run python manage.py test pins`.
- Each test runs on a fresh test database and is rolled back afterwards.
- `self.client` is a pretend browser; `force_login(user)` signs in without a password.
- Arrange, act, assert. One behaviour per test, named like a sentence.
- Test the rules that protect people first, and watch each new test fail once.
