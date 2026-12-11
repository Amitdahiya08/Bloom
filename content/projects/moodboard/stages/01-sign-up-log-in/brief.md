## What you will build

Switch on the new `pins` app, plug in Django's ready-made login and logout pages, and write your own sign-up page. Moodboard's home page at `/pins/` is for signed-in people only and greets you by name.

Bloom checks exactly this:

| Piece | Contract |
|---|---|
| `studio/settings.py` | `"pins"` in `INSTALLED_APPS`; `LOGIN_REDIRECT_URL = "pins:home"`; `LOGOUT_REDIRECT_URL = "login"` |
| `studio/urls.py` | `path("accounts/", include("django.contrib.auth.urls"))` and `path("pins/", include("pins.urls"))` |
| `pins/urls.py` | `app_name = "pins"`; `""` named `home`; `"signup/"` named `signup` |
| `/pins/` | signed out: 302 to `/accounts/login/?next=/pins/`; signed in: 200, shows the username |
| `/pins/signup/` | GET shows `UserCreationForm`; a valid POST creates the user, logs her in and redirects to `/pins/`; mismatched passwords show the form again (200) |
| `/accounts/login/` | 200, uses the template `templates/registration/login.html` |
| `/accounts/logout/` | POST logs out |

**Where templates live:** the login page belongs to the whole studio, not just to pins, so it goes in the studio's top-level `templates/` folder, next to `base.html`: `templates/registration/login.html`. Django's login view looks for exactly that name. Moodboard's own pages live in the app: `pins/templates/pins/home.html` and `pins/templates/pins/signup.html`.

## Steps

1. **Switch the app on.** Bloom already copied a `pins/` folder into your studio. In `studio/settings.py`, add `"pins",` to `INSTALLED_APPS` below the "Your apps go below this line" comment. At the very bottom of the file add:

   ```python
   LOGIN_REDIRECT_URL = "pins:home"
   LOGOUT_REDIRECT_URL = "login"
   ```

2. **Plug in the URLs.** In `studio/urls.py`, below "Your apps go below this line", add the two `path(...)` lines from the table. The first one gives you `/accounts/login/` (named `login`) and `/accounts/logout/` (named `logout`) for free.

3. **A protected home page.** Create `pins/urls.py` with `app_name = "pins"` and a path `""` named `home`. In `pins/views.py` write a `home` view with `@login_required` on the line above it, rendering `pins/home.html`. Create that template: extend `base.html` and say hello with `{{ user.username }}`. Run your site:

   ```sh
   uv run python manage.py runserver
   ```

   Open http://127.0.0.1:8000/pins/. You should be sent to `/accounts/login/?next=/pins/`, which crashes with `TemplateDoesNotExist`. That is the next step.

4. **The login page.** Create `templates/registration/login.html` (in the studio folder, next to `base.html`):

   ```html
   {% extends "base.html" %}
   {% block content %}
     <h1>Welcome back</h1>
     <form method="post">
       {% csrf_token %}
       {{ form.as_p }}
       <button type="submit">Log in</button>
     </form>
   {% endblock %}
   ```

   Refresh: you see the login form. Your first checks can go green now.

5. **Sign up.** Add a `signup` view and the path `"signup/"` named `signup`. It works like the forms you wrote in Petal Diary, with `UserCreationForm` (from `django.contrib.auth.forms`) instead of your own ModelForm: on a valid POST, `user = form.save()`, then `login(request, user)` (from `django.contrib.auth`), then redirect to `"pins:home"`. Render `pins/signup.html` with `{{ form.as_p }}` and `{% csrf_token %}`. Sign up at http://127.0.0.1:8000/pins/signup/ and you land on your home page, greeted by name ✿

6. **Log out.** Since Django 5, logging out must be a POST (a GET must never change anything, remember?). Add this to `pins/home.html`:

   ```html
   <form method="post" action="{% url 'logout' %}">
     {% csrf_token %}
     <button type="submit">Log out</button>
   </form>
   ```

   Click it: you are back on the login page. Log in again with the account you made.

## Done when

- `pins` is in `INSTALLED_APPS` and `/pins/` is named `pins:home`
- Signed-out visitors to `/pins/` are sent to `/accounts/login/?next=/pins/`
- `/accounts/login/` shows a login form
- Signing up at `/pins/signup/` creates a user with a hashed password, logs her in and redirects to `/pins/`; mismatched passwords create nobody
- Logging in lands on `/pins/`, which shows the username
- A POST to `/accounts/logout/` logs you out

## Try it

- Sign up, log out, log in again. Then open http://127.0.0.1:8000/admin/ (log in with your superuser), click **Users**, and open your new user. The password field shows `algorithm: pbkdf2_sha256 iterations: 1000000 salt: ... hash: ...`: Django really never stored your password.
- Open your browser's developer tools (F12), **Application** (Chrome) or **Storage** (Firefox) tab, **Cookies**: find `sessionid`. Delete it and refresh `/pins/`: you are logged out.

## If you get stuck

- **`TemplateDoesNotExist: registration/login.html`**: the file must be at `templates/registration/login.html` in the studio folder (the same `templates` folder as `base.html`), not inside `pins/`.
- **`NoReverseMatch: 'pins' is not a registered namespace`**: add `app_name = "pins"` at the top of `pins/urls.py`, and check the `include("pins.urls")` line.
- **Logout gives 405 Method Not Allowed**: you used a link (`<a href>`), which is a GET. Use the small POST form from step 6.
- **"This password is too short"**: your studio requires at least 8 characters. That is the form doing its job.
