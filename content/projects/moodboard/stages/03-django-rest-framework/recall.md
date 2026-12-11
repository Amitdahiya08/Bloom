## Remember

- **DRF** does what you hand-wrote in Boba Bar: JSON in and out, validation, methods and status codes.
- **Serializer**: converts objects to data and back, and validates. `ModelSerializer` builds fields from the model; `Meta.fields` lists what is shown.
- **ModelViewSet**: list (200), create (201), retrieve (200), update (200), destroy (204) in one class.
- **Router**: `router.register("boards", BoardViewSet, basename="board")` writes `/boards/` and `/boards/<id>/`.
- `get_queryset` scopes every action to the rows this user may touch: other rows are a 404.
- `perform_create` sets server-side values such as `owner=self.request.user`.
- Read-only fields (`ReadOnlyField`, `read_only=True`) are shown in the JSON and ignored on input.
- Logged in, open the API in your browser: the **browsable API** lets you try every action.

## Interview questions

<details><summary>What does a serializer do in DRF?</summary>

It converts complex data such as model instances into plain Python types that can become JSON, and in the other direction it validates incoming data and turns it into objects. A ModelSerializer builds its fields and validation from a model and provides create and update for you.
</details>

<details><summary>What is the difference between a ViewSet and a regular view?</summary>

A regular view handles one URL and you check the method yourself. A ViewSet groups the actions for one resource (list, create, retrieve, update, destroy) in one class, and a router turns it into URLs. It removes repetition and keeps every action consistent.
</details>

<details><summary>What is the difference between PUT and PATCH?</summary>

PUT replaces the whole resource with what you send, so all required fields must be included. PATCH changes only the fields you send. PUT is idempotent by definition (sending it twice leaves the same result); a PATCH like "set name to X" is too, but HTTP does not promise it for every PATCH. PATCH is more convenient for small edits.
</details>

<details><summary>How do you stop a user from reading another user's objects through a DRF API?</summary>

Require authentication with a permission class, and override get_queryset to return only the rows the user may see, filtered by request.user. Then retrieve, update and delete on anyone else's id answer 404. Object-level permissions add rules for actions on objects she can see.
</details>

## Traps

- Using a `queryset = Board.objects.all()` attribute and forgetting `get_queryset`: every user sees every board.
- Leaving `owner` writable in the serializer: clients can choose the owner.
- Forgetting `basename=` when the viewset has `get_queryset` but no `queryset` attribute: the router cannot name the URLs.
- Testing the API only with your own boards: always try a second user's id too.
