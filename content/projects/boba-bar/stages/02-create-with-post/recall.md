## Remember

- The **method** is the verb: `GET` reads and changes nothing, `POST` creates.
- `request.method` tells your view which one arrived; one URL can handle both.
- `json.loads(request.body)` reads a JSON body; bad JSON raises `ValueError`.
- Validate every field **before** saving; reject `bool` when you want an `int`.
- `201 Created` with the new object for success, `400 Bad Request` for client mistakes.
- One error shape everywhere: `{"error": "...", "details": {...}}`, built by one helper.
- `@csrf_exempt` turns off Django's CSRF check for one view: fine for an API with no login cookies.

## Interview questions

<details><summary>What is the difference between GET and POST?</summary>

GET asks for data and must not change anything on the server, so it is safe to repeat, cache and bookmark. Its inputs go in the URL. POST sends data in the body to create something or trigger an action, so repeating it can create duplicates.
</details>

<details><summary>What is the difference between a 4xx and a 5xx status code?</summary>

4xx means the client did something wrong and can fix it: bad input (400), not found (404), method not allowed (405). 5xx means the server failed, which is a bug or an outage on our side. Bad input must never cause a 500.
</details>

<details><summary>What is CSRF, and why did you use csrf_exempt?</summary>

Cross-site request forgery: a malicious site makes a logged-in user's browser send a request to another site, riding on the user's cookies. Django blocks unsafe requests without a secret token. Boba Bar's API has no login cookies and its clients (apps, curl) cannot get a form token, so the check protects nothing and blocks real clients. If the API used cookie-based sessions, I would keep CSRF protection on, or use token authentication.
</details>

<details><summary>How do you design error responses for an API?</summary>

Always the same shape so clients can handle every error with one piece of code: a human sentence plus machine-readable details per field, e.g. `{"error": "Some fields need fixing.", "details": {"price": "..."}}`, together with the right status code.
</details>

## Traps

- Posting to a URL without its trailing slash gives a 500 in development (`APPEND_SLASH` cannot redirect a POST).
- `isinstance(True, int)` is `True`: check for `bool` too.
- Relying on the database's `unique=True` alone turns a duplicate into a 500 `IntegrityError`; check first and answer 400.
- In Windows PowerShell, `curl` is not curl. Use `curl.exe`.
