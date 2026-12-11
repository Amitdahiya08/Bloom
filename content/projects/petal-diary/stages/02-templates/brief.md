## What you will build

Your diary home page grows up: it moves into a real template, wears the studio look, shows today's date and a list of moods to pick from. It is the first page that is *drawn* from data.

What Bloom checks:

| Piece | Exactly this |
|---|---|
| Template file | `diary/templates/diary/home.html`, used for `/diary/` |
| Look | the template extends `base.html` |
| Context | `today`: a date; `moods`: a list of at least 3 moods (strings) |
| Page | every mood in `moods` appears on the page; `Petal Diary` still appears |
| Empty list | when `moods` is empty, the template shows `No moods yet` |

Which moods you list, and how the page looks, are up to you.

## Steps

1. **Make the template folders.** Inside `diary`, create a folder `templates`, and inside that a folder `diary`. Create an empty file `diary/templates/diary/home.html`.

2. **Write the template.** Start it with `{% extends "base.html" %}`, then a `{% block content %}` ... `{% endblock %}`. Inside the block put `<h1>Petal Diary</h1>` and a sentence like `Today is {{ today }}.` Save.

3. **Switch the view to render().** In `diary/views.py`, make `home` build a context dictionary and return `render(request, "diary/home.html", context)`. Put today's date in it under the key `"today"`:

   ```python
   from django.utils import timezone

   context = {"today": timezone.localdate()}
   ```

   `timezone.localdate()` gives today's date in your studio's time zone (set in `settings.py`). Open http://127.0.0.1:8000/diary/: the pink top bar appears, and the date. Run your checks: several turn green already.

4. **Add moods.** At the top of `diary/views.py`, below the imports, make a list such as `MOODS = ["Happy", "Calm", "Grateful", "Tired", "Sad"]` and add it to the context as `"moods"`.

5. **Loop over them.** In `home.html`, under a heading like `How are you feeling?`, use `{% for mood in moods %}` to show each mood in a `<li>`. The studio CSS makes `<ul class="cards">` look like soft cards. Refresh the page.

6. **Handle "no moods".** Wrap the list in `{% if moods %}` ... `{% else %}` ... `{% endif %}`, and in the else part write `No moods yet.` To see it, change `MOODS` to `[]` for a moment, refresh, then put your moods back.

7. **Make the date pretty.** Try `{{ today|date:"l, j F Y" }}`. Run your checks.

## Done when

- `/diary/` is drawn from `diary/home.html`.
- The template extends `base.html`.
- The view passes `today` (a date) and `moods` (at least 3).
- Every mood shows on the page.
- With an empty mood list, the page says "No moods yet".

## Try it

- Open http://127.0.0.1:8000/diary/: pink top bar, today's date and your moods.
- Add a sixth mood to the list in `views.py` and refresh: it appears without touching the template. That is the point of templates.
- Right-click the page and choose "View page source": you see plain HTML. The browser never sees your `{% %}` tags; Django filled them in on the server.

## If you get stuck

- **`TemplateDoesNotExist at /diary/`**: check the path is exactly `diary/templates/diary/home.html` (two `diary` folders, `templates` with an s), and that `render()` gets `"diary/home.html"`.
- **No pink bar**: the very first line of `home.html` must be `{% extends "base.html" %}`, and your content must sit inside `{% block content %}`.
- **`TemplateSyntaxError`**: every `{% for %}` needs `{% endfor %}`, every `{% if %}` needs `{% endif %}`, and every `{% block %}` needs `{% endblock %}`.
- **The date is blank**: the context key must be spelled `"today"`, the same as `{{ today }}` in the template.
