## What you will build

Switch on the `boba` app (Bloom already created its skeleton in your studio), give it a `Drink` model, and build your first API endpoint: `GET /api/boba/drinks/` returns the menu as JSON. You will add drinks in the admin and watch them appear as data in your browser.

| Piece | Exactly |
|---|---|
| App | `"boba"` in `INSTALLED_APPS` |
| Model | `Drink` in `boba/models.py` with `name` (text, max 80, unique), `price` (whole rupees, `PositiveIntegerField`), `is_available` (`BooleanField`, default `True`) |
| URL | `/api/boba/drinks/`, URL name `boba:drink-list` (`app_name = "boba"`, `name="drink-list"`) |
| Response | status `200`, body `{"drinks": [...]}`, drinks sorted by name A to Z |
| One drink | `{"id": 1, "name": "Taro Milk Tea", "price": 180, "is_available": true}` |

Prices are whole rupees stored as integers. Money is never a `float`: `0.1 + 0.2` is `0.30000000000000004` in Python, and nobody wants a bill like that.

## Steps

1. **Switch the app on.** In `studio/settings.py`, add `"boba",` below the line `# Your apps go below this line`. Then run your checks in Bloom: the first one turns green already. ✿
2. **The model.** In `boba/models.py`, write the `Drink` model from the table, with a `__str__` that returns something readable like `"Taro Milk Tea (Rs 180)"`. Save the shape of your data:
   ```sh
   uv run python manage.py makemigrations
   uv run python manage.py migrate
   ```
   You should see `Create model Drink`.
3. **The admin.** In `boba/admin.py`, register `Drink` (you did this for `Entry` in Petal Diary). Start your site, open http://127.0.0.1:8000/admin/ (log in with the admin user from Petal Diary, or make one with Bloom's "Create superuser" button) and add three drinks, for example Taro Milk Tea 180, Brown Sugar Boba 200, Mango Green Tea 150.
4. **The URL.** Create `boba/urls.py` with `app_name = "boba"` and one `path("drinks/", ..., name="drink-list")`. In `studio/urls.py`, below `# Your apps go below this line.`, add `path("api/boba/", include("boba.urls")),`.
5. **The view.** In `boba/views.py`, write a small `drink_to_dict(drink)` that returns the dict for one drink, then a `drink_list(request)` view that gets the drinks ordered by name and returns `JsonResponse({"drinks": [...]})`.
6. **See it.** Open http://127.0.0.1:8000/api/boba/drinks/. Your three drinks appear as JSON, Brown Sugar Boba first. Run your checks.

## Done when

- `boba` is in `INSTALLED_APPS`
- `Drink` has `name`, `price` and `is_available` (default available), with a migration
- `/api/boba/drinks/` (named `boba:drink-list`) answers `200` with `{"drinks": [...]}`
- Each drink has `id`, `name`, `price` (a number, not text) and `is_available`
- Drinks are sorted by name

## Try it

- **Browser:** http://127.0.0.1:8000/api/boba/drinks/. A browser can only send GET requests from its address bar, which is exactly what this endpoint needs.
- **Terminal, Mac:** open a second terminal (keep the server running in the first) and run:
  ```sh
  curl http://127.0.0.1:8000/api/boba/drinks/
  ```
  `curl` is a small program that sends HTTP requests from the terminal; it comes built in with macOS and with Windows 10 (from 2018 on) and Windows 11.
- **Terminal, Windows PowerShell:** type `curl.exe`, not `curl`:
  ```sh
  curl.exe http://127.0.0.1:8000/api/boba/drinks/
  ```
  In Windows PowerShell, plain `curl` is a nickname (an "alias") for a different command, `Invoke-WebRequest`, which prints a big table instead of the body. `curl.exe` always means the real curl.
- **Admin:** untick "Is available" on one drink, refresh the JSON, and watch `true` become `false`.

## If you get stuck

- **`No module named 'boba.urls'`**: create the file `boba/urls.py` (Django does not make it for you).
- **`no such table: boba_drink`**: you skipped `migrate`, or ran it before `makemigrations`. Run both again.
- **Page not found at `/api/boba/drinks/`**: check the `include()` line in `studio/urls.py` uses `"api/boba/"` (no slash at the start) and `boba/urls.py` uses `"drinks/"`.
- **The price shows as `"180"` in quotes**: the field is a `CharField`. Make it a `PositiveIntegerField`, then `makemigrations` and `migrate`.
