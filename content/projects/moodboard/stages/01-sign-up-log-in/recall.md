## Remember

- **Authentication** = proving who you are. Django's built-in `auth` app gives you the `User` model, login and logout views, and `UserCreationForm`.
- `path("accounts/", include("django.contrib.auth.urls"))` gives you `/accounts/login/` (name `login`) and `/accounts/logout/` (name `logout`). The login page uses `registration/login.html`.
- After login, Django keeps a **session** on the server; the browser holds only a random key in the `sessionid` **cookie**.
- `request.user` is the logged-in user, or `AnonymousUser`. `{{ user.username }}` works in every template.
- `@login_required` redirects signed-out visitors to the login page with `?next=` so they come back afterwards.
- Passwords are stored as **salted, slow hashes** (PBKDF2 by default). Create users with `create_user` or a form, never by setting `user.password` yourself.
- Logout is a POST, because a GET must never change anything.

## Interview questions

<details><summary>How should a website store user passwords?</summary>

Never as plain text and never with reversible encryption. Store a hash from a slow, salted password-hashing algorithm such as PBKDF2, bcrypt or Argon2. At login, hash what the user typed with the same salt and compare. The salt stops precomputed tables and makes equal passwords look different; the slowness makes guessing millions of passwords too expensive. Django does all of this by default.
</details>

<details><summary>Why hash passwords instead of encrypting them?</summary>

Encryption can be reversed by anyone who has the key, and the key usually lives on the same servers as the database, so a breach can expose both. A hash cannot be reversed; the site never needs the original password, only a way to check a guess.
</details>

<details><summary>What is a session, and what is inside the session cookie?</summary>

A session is server-side data tied to one visitor, such as "this is user 7". The cookie holds only a long random session key that points to that data. The browser sends the cookie with every request, and the server looks up the session. If someone steals the cookie they can act as the user, which is why cookies should be sent only over HTTPS and sessions should expire.
</details>

<details><summary>What is the difference between authentication and authorization?</summary>

Authentication answers "who are you?" (logging in). Authorization answers "what are you allowed to do?" (can this user edit this board?). You always authenticate first, then authorize. Moodboard's next stage is all about authorization.
</details>

## Traps

- Putting `login.html` in the wrong place: Django looks for `registration/login.html`, so the file is `templates/registration/login.html`.
- Logging out with a link: `LogoutView` accepts only POST since Django 5. Use a tiny form with `{% csrf_token %}`.
- Forgetting `login(request, user)` after sign-up: the account exists, but she is not signed in and gets bounced to the login page.
- Setting `user.password = "..."` directly: that stores plain text and the user can never log in. Use `set_password` or `create_user`.
