---
title: Sign up, log in, log out
summary: How a website remembers who you are, and why it never keeps your real password.
minutes: 7
---

## Why this matters

A moodboard full of your dream-bedroom pins is personal. Before the site can show you *your* boards, it has to know who you are, and it has to know it on every single page, not just once. Logging in is the first thing almost every product does, and "how do you store passwords?" is one of the most common questions in backend interviews.

## The idea

**Authentication** means proving who you are. You type a username and password; the site checks them; from then on it treats you as that user.

Django already has all of this built in. The app `django.contrib.auth` (already in your `INSTALLED_APPS`) gives you:

- a **`User` model**, a table of users with `username`, `email` and `password` columns,
- ready-made **login and logout views**, which you switch on with one `include()`,
- **`UserCreationForm`**, a sign-up form that checks the two passwords match,
- **`@login_required`**, a decorator (a line starting with `@` above a function that wraps it with extra behaviour) that sends signed-out visitors to the login page.

### How the site remembers you: sessions

HTTP forgets everything between requests. So after a correct login, Django creates a **session**: a small record on the server that says "this visitor is user 7". The browser gets a **cookie** (a small value the browser sends back with every request) called `sessionid`, holding only a random key to that record.

Think of a cloakroom: you hand over your coat (log in), you get a numbered token (the cookie), and every time you come back you show the token. The token itself says nothing about you; the cloakroom keeps the real information.

```mermaid
sequenceDiagram
    participant B as Browser
    participant D as Django
    B->>D: POST /accounts/login/ username and password
    D->>D: check password, create session
    D-->>B: 302 redirect, Set-Cookie sessionid
    B->>D: GET /pins/ with cookie sessionid
    D->>D: look up session, request.user is riya
    D-->>B: 200 Hello, riya
```

Inside any view, `request.user` is the logged-in `User`, or an `AnonymousUser` when nobody is logged in. In templates you can write `{{ user.username }}`.

### Never store the real password

Databases leak: a stolen backup, a careless export, a bug. If passwords sit there as plain text, every user is exposed, and because people reuse passwords, so are their other accounts.

So Django stores a **hash**: the output of a one-way function. Going from password to hash is easy; going back is practically impossible. To check a login, Django hashes what you typed and compares the two hashes.

Two extra protections are built in:

- **Salt**: a random value mixed into each password before hashing, so two people with the same password get different hashes. Attackers cannot use a precomputed table of common passwords.
- **Slow on purpose**: Django's default, PBKDF2, repeats the hashing a million times. One login check takes a fraction of a second; guessing billions of passwords takes far too long.

## See it in code

Here is a different app, a recipe box, in the Django shell (`uv run python manage.py shell`). Two users choose the same password:

```python
>>> from django.contrib.auth.models import User
>>> u = User.objects.create_user("asha", password="mango-lassi-42")
>>> u.password
'pbkdf2_sha256$1000000$UjxlwVvzDpRpwFqeuf9SD3$V/vvLSR+XUkJ7vDiV5e24OhKP/ziIb2vMhfnF2cdsNk='
>>> u.check_password("mango-lassi-42")
True
>>> u.check_password("mango-lassi-43")
False
>>> User.objects.create_user("ben", password="mango-lassi-42").password
'pbkdf2_sha256$1000000$Agxc32cPsNVnbEu5cnvXRW$9bQbTUP1YN2HcQuqcDtmG1muu4lsgtHYGLXNTYdfiKo='
```

Read the stored value from left to right: the algorithm, the number of rounds, the salt, the hash. Same password, different salt, completely different hash.

Protecting a page takes one line:

```python
from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def my_recipes(request):
    recipes = request.user.recipes.all()
    return render(request, "recipes/mine.html", {"recipes": recipes})
```

A signed-out visitor who opens this page gets a 302 redirect to `/accounts/login/?next=/recipes/mine/`. The `next` part remembers where she was going, so after logging in she lands back there.

## Clean code corner

> [!CLEAN]
> Don't build what the framework already gives you, especially security.

Hand-written login code is where real security bugs live. Compare:

```python
# Before: home-made, and dangerous
user = User.objects.get(username=name)
if user.password == typed:  # only works if passwords are stored as plain text
    request.session["user_id"] = user.id
```

```python
# After: Django's tested pieces
from django.contrib.auth import authenticate, login

user = authenticate(request, username=name, password=typed)
if user is not None:
    login(request, user)
```

`authenticate` checks the hash, `login` creates the session safely. Even better, you will not write this at all: Django's `LoginView` does it for you.

## Interview corner

> [!INTERVIEW]
> "We never store passwords. We store a salted, slow hash, like Django's PBKDF2, and compare hashes at login."

Questions you may be asked:

- How should a website store passwords, and why not encrypt them?
- What is a session, and what does the session cookie contain?
- What is the difference between authentication and authorization?

## Remember

- Authentication = proving who you are. Django's `auth` app gives you `User`, login/logout views and `UserCreationForm`.
- After login, a session on the server plus a `sessionid` cookie in the browser keep you logged in.
- `request.user` is the logged-in user (or `AnonymousUser`); `@login_required` protects a view.
- Passwords are stored as salted, slow hashes, never as plain text. Use `create_user` or `set_password`, never `user.password = ...`.
