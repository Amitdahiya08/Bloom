## What you will build

Your own test suite for Moodboard, in `pins/tests.py`. This time Bloom does not test Moodboard: it reads *your* tests, checks they are real, and runs them.

Bloom checks that `pins/tests.py`:

| Check | What it means |
|---|---|
| has **at least 3 tests** | methods named `test_...` inside a class that inherits from `django.test.TestCase` |
| every test **asserts** something | each test calls `self.assert...(...)` (or `assert`); a test that checks nothing always passes and proves nothing |
| tests **use the app** | at least one test sends a request with `self.client.get(...)` or `self.client.post(...)`, and the file uses the pins app (imports from `pins`, `reverse("pins:...")`, or `/pins/` and `/api/pins/` paths) |
| tests **check security** | at least one test proves someone is kept out: it asserts a `302` (or uses `assertRedirects`), `401`, `403` or `404` |
| **all your tests pass** | Bloom runs them on a fresh test database |

Which behaviours you test is your choice. Good candidates are below.

## Steps

1. **Your first test (5 minutes).** Open `pins/tests.py` and write:

   ```python
   from django.test import TestCase


   class BoardPageTests(TestCase):
       def test_signed_out_visitor_is_sent_to_login(self):
           response = self.client.get("/pins/")

           self.assertRedirects(response, "/accounts/login/?next=/pins/")
   ```

   Run it:

   ```sh
   uv run python manage.py test pins
   ```

   You should see one dot and `OK`. You just wrote your first automated test ✿

2. **Watch it fail once.** Remove `@login_required` from your `home` view and run the tests again: `F`, and a report explaining what went wrong. Put the decorator back: `OK`. Now you know the test really guards something.

3. **A test with arranging.** Add a `setUp` that creates two users with `User.objects.create(username=...)` (import `User` from `django.contrib.auth.models`). Write `test_home_lists_only_my_boards`: create one board for each user, `force_login` the first, get `/pins/`, then `assertContains` her board and `assertNotContains` the other one.

4. **A stranger's private board.** Write `test_someone_elses_private_board_is_404`: create a private board for the second user, log in as the first, open its page, and assert the status is 404.

5. **The API.** Add a second class, `BoardApiTests`, with at least one test. Ideas:
   - POST to `/api/pins/boards/` with `content_type="application/json"` creates a board whose owner is the logged-in user, even if the JSON says `"owner": "meera"`.
   - A stranger's PATCH on a public board answers 403 and the name does not change (use `board.refresh_from_db()` before you check).
   - A signed-out GET on `/api/pins/boards/` answers 401.

6. **Run everything**, then press "Run my checks" in Bloom.

## Done when

- `pins/tests.py` has at least 3 tests, in `TestCase` classes
- Every test asserts something
- At least one test sends a request with `self.client`, and the tests use the pins app
- At least one test proves someone is kept out (302, 401, 403 or 404)
- `uv run python manage.py test pins` says `OK`

## Try it

- Run `uv run python manage.py test pins -v 2`: the `-v 2` (more verbose) lists every test by name with `ok` next to it.
- Break something on purpose in `pins/api.py` (remove `IsOwnerOrReadOnly`) and see which of your tests catches it. If none does, you have found your next test to write.

## If you get stuck

- **`Ran 0 tests`**: test method names must start with `test_`, and the class must inherit from `TestCase` (`from django.test import TestCase`).
- **`AssertionError: 302 != 200`**: the client is not logged in. Call `self.client.force_login(user)` before the request.
- **`IntegrityError: UNIQUE constraint failed: auth_user.username`**: two users with the same username. Each test starts from an empty database, but inside one test (or `setUp`) usernames must differ.
- **A PATCH answers 415 Unsupported Media Type**: the test client sends PATCH data as raw bytes unless you say otherwise. Add `content_type="application/json"` to `self.client.patch(...)` (and use it for `post` to the API too).
