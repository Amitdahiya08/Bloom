## Remember

- A **resource** is one thing the API manages. Collection URL `/drinks/`, item URL `/drinks/<id>/`.
- `GET` reads (`200`), `PATCH` changes some fields (`200`), `DELETE` removes (`204`, empty body).
- `PUT` replaces the whole resource; `PATCH` changes only what is sent.
- A missing item is `404` **as JSON**: look it up with `.filter(pk=pk).first()`, not `get_object_or_404`.
- **Idempotent**: repeating it leaves the same state. GET, PUT, DELETE are; POST is not.
- One set of checks serves both POST and PATCH, with a `partial` flag.
- The duplicate check for an update excludes the object itself.

## Interview questions

<details><summary>What does idempotent mean? Which HTTP methods are idempotent?</summary>

An operation is idempotent if doing it many times has the same effect on the server as doing it once. GET, PUT and DELETE are idempotent; POST is not, and PATCH is not guaranteed to be (a PATCH like "add 1 to stock" is not). It matters because networks fail and clients retry: retrying an idempotent call is safe, retrying a POST can create duplicates.
</details>

<details><summary>What is the difference between PUT and PATCH?</summary>

PUT replaces the whole resource with what you send, so you must send every field. PATCH applies a partial change: only the fields you send are updated. PATCH is more common for apps because they usually change one or two fields.
</details>

<details><summary>What should DELETE return? What about deleting something that is already gone?</summary>

`204 No Content` with an empty body on success (or `200` with a body if you want to return something). Deleting a missing resource usually answers `404`. The state is the same either way, which is why DELETE is still idempotent even though the response differs.
</details>

<details><summary>How did you avoid writing your validation twice for create and update?</summary>

One function checks drink fields. A `partial` flag makes it check only the fields that are present (for PATCH), and a `current` argument lets the unique-name check ignore the drink being updated.
</details>

## Traps

- `get_object_or_404` in an API returns an HTML 404 page.
- `JsonResponse(..., status=204)` sends a body; 204 must be empty, so use `HttpResponse(status=204)`.
- Forgetting to exclude the current drink from the duplicate-name check blocks harmless updates.
- Thinking idempotent means "same response": it means same **state**.
