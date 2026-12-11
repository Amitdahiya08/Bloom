## What you will build

Boards and pins that belong to someone. Each signed-in user sees her own boards on `/pins/`, can create boards and add pins to them, and can look at other people's **public** boards without changing them. Other people's **private** boards do not exist as far as she can tell.

**Models** (`pins/models.py`):

| Model | Fields |
|---|---|
| `Board` | `owner` (ForeignKey to the user model, `on_delete=CASCADE`, `related_name="boards"`), `name` (CharField, max 80), `is_public` (BooleanField, default `False`), `created_at` (`auto_now_add`) |
| `Pin` | `board` (ForeignKey to `Board`, `on_delete=CASCADE`, `related_name="pins"`), `title` (CharField, max 100), `image_url` (URLField), `note` (TextField, `blank=True`), `created_at` (`auto_now_add`) |

**Pages** (every one needs login; signed-out visitors are redirected to the login page):

| URL | Name | Does |
|---|---|---|
| `/pins/` | `pins:home` | lists only *her* boards (still greets her by username) |
| `/pins/boards/new/` | `pins:board-create` | form with `name` and `is_public`; the owner is the logged-in user; redirects after POST |
| `/pins/boards/<id>/` | `pins:board-detail` | the board's name and its pins. Hers or public: 200. Someone else's private board: 404 |
| `/pins/boards/<id>/pins/new/` | `pins:pin-create` | form with `title`, `image_url`, `note`; adds a pin to *her own* board and redirects. Someone else's public board: 403. Someone else's private board: 404 |

Templates, form classes and helper functions are your choice. Use `settings.AUTH_USER_MODEL` for the ForeignKey to users (`from django.conf import settings`).

## Steps

1. **Models.** Write `Board` and `Pin` in `pins/models.py` exactly as in the table, each with a `__str__`. Then:

   ```sh
   uv run python manage.py makemigrations
   uv run python manage.py migrate
   ```

   Register both in `pins/admin.py`, open http://127.0.0.1:8000/admin/ and make a board for yourself and one for another user (create a second user on the sign-up page first). Run your checks: the first one turns green.

2. **Only my boards on the home page.** In the `home` view pass `request.user.boards.all()` to the template and list the names, each linking to its detail page. Open `/pins/`: you see your board, never the other user's.

3. **Create a board.** Create `pins/forms.py` with a `BoardForm` ModelForm whose fields are only `["name", "is_public"]`. Write `board_create`: on a valid POST, `form.save(commit=False)`, set `owner = request.user`, save, redirect to the new board's page. Add the URL and a template, and add a "New board" link on the home page.

4. **One board, if she may see it.** Write a helper in `pins/views.py`:

   ```python
   def get_visible_board(user, pk: int) -> Board:
       visible = Board.objects.filter(___)  # her own OR public: use Q
       return get_object_or_404(visible, pk=pk)
   ```

   Use it in `board_detail`, and show the board's name plus each pin's `title` and picture (`<img src="{{ pin.image_url }}">`) by looping over `board.pins.all`. Log in as the other user and open your private board's URL: 404. Tick "public" on it in the admin and try again: 200.

5. **Add pins to her own board.** Write a second helper, `get_own_board(user, pk)`, that calls `get_visible_board` and then raises `PermissionDenied` (from `django.core.exceptions`) if `board.owner != user`. Add a `PinForm` (fields `["title", "image_url", "note"]`) and a `pin_create` view that uses `get_own_board`, sets `pin.board = board`, saves and redirects to the board's page. Pin something pretty: any image URL from the web works.

6. **Lock every door.** Put `@login_required` on every view except `signup`. Run your checks.

## Done when

- `Board` and `Pin` exist with the fields and `related_name`s above, and migrations are applied
- `/pins/` lists only the logged-in user's boards
- Creating a board at `/pins/boards/new/` makes the logged-in user the owner, even if the request says otherwise
- A board's page shows its name and pins: 200 for her own or public boards, 404 for someone else's private board
- Adding a pin works on her own board, gives 403 on someone else's public board and 404 on someone else's private board
- Every board page sends signed-out visitors to the login page

## Try it

- Make two accounts (use a private browser window for the second, so both stay logged in). With account A create a private board, copy its URL, and open it with account B: "Page not found". Make it public: B can see it, but `/pins/boards/<id>/pins/new/` gives "403 Forbidden".
- Pin a few pictures to a board and admire your moodboard ♡

## If you get stuck

- **`NameError: name 'Q' is not defined`**: `from django.db.models import Q`.
- **The owner field appears on your form**: remove `"owner"` from `fields` in `BoardForm`; the view sets it.
- **`IntegrityError: NOT NULL constraint failed: pins_board.owner_id`**: you called `form.save()` without `commit=False`, so Django saved before you set the owner.
- **`no such table: pins_board`**: run `makemigrations` and then `migrate`.
