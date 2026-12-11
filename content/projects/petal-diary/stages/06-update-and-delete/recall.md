## Remember

- **CRUD**: Create, Read, Update, Delete. Your diary now does all four from its own pages.
- `EntryForm(instance=entry)` shows the current values; `EntryForm(request.POST, instance=entry)` + `save()` updates that row.
- Edit is create's twin: GET shows the form, a valid POST saves and redirects, an invalid POST shows errors.
- **GET is safe**: it must never change data. Delete only on POST, through a form with `{% csrf_token %}`.
- A confirmation page (GET) with a "Yes, delete" button (POST) is the classic pattern.
- `@require_POST` / `@require_http_methods([...])` answer 405 to any other method.
- `messages.success(request, "...")` shows a one-time note on the next page.
- Reuse one form and one template for create and edit; pass in what differs.

## Interview questions

<details><summary>What is CRUD and how does it map to HTTP methods?</summary>

Create, Read, Update, Delete: the four basic operations on data. In a REST-style API they map to POST (create), GET (read), PUT or PATCH (update) and DELETE (delete). HTML forms can only send GET and POST, so server-rendered pages like your diary use GET for reading and POST for every change, with different URLs (`/edit/`, `/delete/`).

</details>

<details><summary>What do "safe" and "idempotent" mean for HTTP methods?</summary>

A **safe** method does not change anything on the server: GET and HEAD. An **idempotent** method has the same effect whether you send it once or many times: GET, PUT and DELETE are idempotent (deleting the same thing twice leaves it just as deleted), POST is not (posting twice can create two entries). This matters for retries: clients can safely repeat idempotent requests.

</details>

<details><summary>Why is deleting with a plain link dangerous?</summary>

A link sends a GET, and GET is expected to be safe. Browsers may prefetch links, chat apps fetch them for previews, and crawlers follow them, so a delete-on-GET URL can destroy data without any user decision. A GET also carries no CSRF protection. Deletes belong behind a POST form with a CSRF token.

</details>

<details><summary>What is the difference between 404 and 405?</summary>

404 Not Found: nothing exists at that URL, or the object with that id is missing. 405 Method Not Allowed: the URL exists, but it does not accept that method, for example a GET to a POST-only delete URL.

</details>

## Traps

- Forgetting `instance=entry` on the POST form: editing quietly creates a duplicate.
- Deleting on GET "just for now": it never stays "just for now".
- A delete confirmation form without `{% csrf_token %}`: 403.
- Copying the create template to make an edit template: two files to fix forever.
