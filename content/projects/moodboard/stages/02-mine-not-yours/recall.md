## Remember

- **Authorization** = what a logged-in user may do. Authentication (who you are) always comes first.
- **Ownership**: an `owner` ForeignKey to the user model, set in the view from `request.user`, never from the form.
- `form.save(commit=False)` gives you the object unsaved, so you can set `owner` (or `board`) before saving.
- Look things up among what she may see: `get_object_or_404(Board.objects.filter(Q(owner=user) | Q(is_public=True)), pk=pk)`.
- **404** when she must not learn the thing exists (someone else's private board).
- **403** (`raise PermissionDenied`) when she can see it but may not change it (someone else's public board).
- Put each rule in one small, well-named helper (`get_visible_board`, `get_own_board`) and reuse it.

## Interview questions

<details><summary>What is the difference between authentication and authorization?</summary>

Authentication checks who you are, for example with a username and password. Authorization checks what you are allowed to do once we know who you are, for example "only the owner can edit this board". A request can be authenticated and still not authorized.
</details>

<details><summary>What is an IDOR, and how do you prevent it?</summary>

An insecure direct object reference: the app loads an object by the id in the URL without checking it belongs to the user, so changing /boards/12/ to /boards/13/ shows someone else's data. Prevent it by scoping every lookup to the current user, for example get_object_or_404(Board.objects.filter(owner=request.user), pk=pk), and by testing that a second user gets 404.
</details>

<details><summary>When do you return 404 and when 403?</summary>

Return 404 when the user should not even know the object exists, such as another user's private data, because a 403 would confirm its existence. Return 403 when the object is visible to them but the action is not allowed, such as editing someone else's public post.
</details>

<details><summary>Why should the owner of a new object never come from the request?</summary>

Everything in a request can be changed by the client. If the form or JSON accepted an owner, anyone could create objects in another user's name. The server sets the owner from the authenticated user.
</details>

## Traps

- Fetching first and checking later (`Board.objects.get(pk=pk)` then an `if`): one forgotten `if` leaks data. Filter the query instead.
- Leaving `owner` in the form's `fields`: the client can then choose the owner.
- Answering 403 for someone else's private board: that tells strangers it exists.
- Forgetting `@login_required` on one view: `request.user` is then `AnonymousUser`, and queries with it crash or leak.
