## Remember

- **GET** asks for something and must not change data; **POST** sends data to be saved.
- `request.method` says which arrived; `request.POST` holds the submitted values.
- A **ModelForm** builds fields and validation from a model. `is_valid()` checks, `errors` explains, `save()` creates the row.
- An invalid form is rendered again: errors appear next to the fields and her input is kept.
- `{% csrf_token %}` goes inside every POST form; without it Django answers 403.
- **Post/Redirect/Get**: after a successful POST, `redirect(...)` (status 302) to a page, so refresh never saves twice.
- Never trust the browser. The server validates every time.

## Interview questions

<details><summary>What is the difference between GET and POST?</summary>

GET retrieves a resource. Its parameters travel in the URL, it can be bookmarked and cached, and it must be safe: it must not change anything on the server. POST submits data for the server to process, usually creating something. Its data travels in the request body, it is not cached, and browsers warn before repeating it. Rule of thumb: reading uses GET, changing uses POST (or PUT, PATCH and DELETE in APIs).

</details>

<details><summary>What is CSRF and how does Django prevent it?</summary>

Cross-site request forgery: a malicious site makes the victim's browser send a request to your site, and the browser includes the victim's cookies, so it looks legitimate. Django's `CsrfViewMiddleware` requires every unsafe request (POST and friends) to carry a secret token that matches the one in the user's CSRF cookie. Your own pages include it with `{% csrf_token %}`; another site cannot read it, so its forged requests get 403.

</details>

<details><summary>What is the Post/Redirect/Get pattern?</summary>

After handling a successful POST, the server answers with a redirect (302 or 303) to a GET page, such as the new item's detail page. The browser's history then ends with a GET, so refresh and back are harmless and the form is not submitted twice.

</details>

<details><summary>Why validate on the server if the browser already validates?</summary>

Browser validation is only a convenience. Anyone can skip your page and send any request with tools like curl, or edit the HTML. The server is the only place you control, so all rules must be enforced there.

</details>

## Traps

- Forgetting `{% csrf_token %}`: 403 on submit.
- `<form>` without `method="post"`: the browser sends a GET with your data in the URL, and nothing is saved.
- Rendering a "success" page after the POST instead of redirecting: refresh creates a duplicate.
- Only creating `form` inside the `if`: a GET crashes with `UnboundLocalError`.
