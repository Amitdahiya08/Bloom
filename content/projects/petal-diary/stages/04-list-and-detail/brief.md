## What you will build

Your diary home page now lists your entries, newest first, and each entry gets its own page at `/diary/<id>/`. For the first time your site shows data that you wrote and saved.

What Bloom checks:

| Piece | Exactly this |
|---|---|
| Home `/diary/` | shows every entry's title, newest first (by `created_at`) |
| Home links | each title links to that entry's page, like `href="/diary/3/"` |
| Detail URL | `/diary/<id>/`, URL name `diary:detail` (it takes the entry's `pk`) |
| Detail page | shows the entry's title, body and mood |
| Missing entry | `/diary/9999/` answers `404`, not a crash |

Keep everything from before (Petal Diary, the date, the moods). The detail template's name and design are your choice; `diary/entry_detail.html` is a good name.

## Steps

1. **Pass the entries to the home page.** In `diary/views.py`, add `"entries": Entry.objects.order_by("-created_at")` to the home view's context. The minus sign means newest first.

2. **Show them.** In `diary/templates/diary/home.html`, below the moods, add a heading `My entries` and loop over `entries`, showing each `{{ entry.title }}`. Use `{% empty %}` to say something kind when there are none yet. Open http://127.0.0.1:8000/diary/: the entries you wrote in the admin appear. Run your checks: the first two turn green.

3. **Add the detail URL.** In `diary/urls.py`, add a path `"<int:pk>/"` that points to a new view `views.entry_detail`, with `name="detail"`.

4. **Write the detail view.** In `diary/views.py`, write `entry_detail(request, pk)`. Fetch the entry with `get_object_or_404(Entry, pk=pk)` (import it from `django.shortcuts`) and render a template with it in the context as `"entry"`.

5. **Write the detail template.** Create `diary/templates/diary/entry_detail.html` that extends `base.html` and shows the title, the mood and the body. Two handy tricks:
   - `{{ entry.get_mood_display }}` shows the mood's label ("Grateful") instead of its stored value ("grateful"). Django adds this method for every field with choices.
   - `{{ entry.body|linebreaks }}` keeps your paragraphs.

   Open http://127.0.0.1:8000/diary/1/ to see your first entry.

6. **Link them up.** On the home page, wrap each title in a link built with `{% url 'diary:detail' entry.pk %}`. On the detail page, add a link back with `{% url 'diary:home' %}`. Click around your diary. Run your checks.

## Done when

- The home page shows every entry's title.
- Entries are listed newest first.
- Each entry has a page at `/diary/<id>/`, named `diary:detail`.
- The detail page shows the title, body and mood.
- A missing entry gives 404.
- The home page links to each entry's page.

## Try it

- Click from the list to an entry and back again.
- Add an entry in the admin, then refresh `/diary/`: it appears at the top.
- Open http://127.0.0.1:8000/diary/9999/: Django's "Page not found" page, a 404, not a crash.
- Bonus: show the date on each card with `{{ entry.created_at|date:"j M Y" }}`.

## If you get stuck

- **`NoReverseMatch`**: the name in `{% url %}` must match `name=` in `urls.py`, with the app's prefix: `'diary:detail'`. A detail URL also needs the pk: `{% url 'diary:detail' entry.pk %}`.
- **`TypeError: entry_detail() got an unexpected keyword argument 'pk'`**: the view's parameter must be called `pk`, the same as `<int:pk>` in the path.
- **Oldest entry first**: use `order_by("-created_at")`, with the minus sign.
- **Server error for a missing entry**: use `get_object_or_404(Entry, pk=pk)` instead of `Entry.objects.get(pk=pk)`.
