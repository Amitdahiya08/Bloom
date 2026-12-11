## What you will build

Edit and delete for your diary, so it can do all four CRUD actions from your own pages. Editing reuses your `EntryForm` and its template. Deleting asks "Are you sure?" first and only happens with a POST.

What Bloom checks:

| Piece | Exactly this |
|---|---|
| Edit URL | `/diary/<id>/edit/`, URL name `diary:edit` |
| Edit GET | status `200`, the form filled in with the entry's current values |
| Edit valid POST | updates the same entry (no new one), then redirects (`302`) to `/diary/<id>/` |
| Edit invalid POST | an empty title changes nothing and answers `200` (the form again) |
| Delete URL | `/diary/<id>/delete/`, URL name `diary:delete` |
| Delete GET | does **not** delete; shows a confirmation page (`200`) |
| Delete POST | deletes the entry, then redirects (`302`) to `/diary/` |
| Missing entry | edit and delete answer `404` for an id that does not exist |
| Detail links | an entry's page links to its edit and delete URLs |

The confirmation page's name (`diary/entry_confirm_delete.html` is a good one) and wording are yours.

## Steps

1. **Add both URLs.** In `diary/urls.py` add `"<int:pk>/edit/"` (view `entry_edit`, name `edit`) and `"<int:pk>/delete/"` (view `entry_delete`, name `delete`).

2. **Write the edit view.** In `diary/views.py`, write `entry_edit(request, pk)`. Fetch the entry with `get_object_or_404`, then follow the same shape as `entry_create`, but pass `instance=entry` to `EntryForm` in both places, and redirect to the entry's page after saving. Render the same `diary/entry_form.html`.

3. **Share the form template.** Pass a `"heading"` in the context of both views ("A new entry", "Edit entry") and show `{{ heading }}` in `entry_form.html` instead of a fixed heading. Open http://127.0.0.1:8000/diary/1/edit/: your entry, ready to change. Fix something and save. Run your checks: the edit checks turn green.

4. **Write the delete view.** `entry_delete(request, pk)` fetches the entry. If `request.method == "POST"`, call `entry.delete()` and `redirect("diary:home")`. Otherwise render a confirmation template with the entry. Add `@require_http_methods(["GET", "POST"])` above it (import it from `django.views.decorators.http`).

5. **Write the confirmation page.** Create `diary/templates/diary/entry_confirm_delete.html`: a question with the entry's title, and a `<form method="post">` with `{% csrf_token %}` and a "Yes, delete it" button. Add a "No, keep it" link back to the entry.

6. **Say goodbye kindly.** In the delete view, before redirecting, add `messages.success(request, "Entry deleted.")` (import `messages` from `django.contrib`). Your `base.html` already shows it at the top of the next page.

7. **Link from the entry's page.** On `entry_detail.html`, add links to `{% url 'diary:edit' entry.pk %}` and `{% url 'diary:delete' entry.pk %}`. Click through: edit, save, delete, confirm. Run your checks. Your diary is a complete CRUD app. ♡

## Done when

- `/diary/<id>/edit/` shows the form filled in with the entry.
- Saving the edit changes the same entry and goes back to its page.
- An edit with an empty title changes nothing.
- Opening `/diary/<id>/delete/` (a GET) never deletes.
- A POST to `/diary/<id>/delete/` deletes and goes back to `/diary/`.
- Edit and delete give 404 for a missing entry.
- An entry's page links to its edit and delete pages.

## Try it

- Edit an entry's mood and check the list shows the new one.
- Click Delete, then "No, keep it": nothing happens. Click Delete again and confirm: the entry is gone and the pink note says so.
- Watch the terminal during a delete: `GET .../delete/ 200`, then `POST .../delete/ 302`, then `GET /diary/ 200`.

## If you get stuck

- **Editing creates a second entry**: pass `instance=entry` to `EntryForm(request.POST, instance=entry)` too, not only to the empty form.
- **The edit form is empty**: on GET, build `EntryForm(instance=entry)`.
- **403 when confirming the delete**: the confirmation `<form>` needs `{% csrf_token %}`.
- **The delete button sends you to the wrong page**: a form posts to its own URL unless you give it `action="..."`. On the confirmation page you need no action at all.
