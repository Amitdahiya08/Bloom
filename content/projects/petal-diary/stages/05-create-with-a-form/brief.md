## What you will build

A "Write a new entry" page on your own site. It shows a form, saves a valid entry, sends you straight to the entry's page, and kindly points out mistakes when something is missing. After this stage you no longer need the admin to write in your diary.

What Bloom checks:

| Piece | Exactly this |
|---|---|
| Form | `EntryForm` in `diary/forms.py`: a `ModelForm` for `Entry` with the fields `title`, `body`, `mood` |
| URL | `/diary/new/`, URL name `diary:create` |
| GET | status `200`, a `<form method="post">` with a CSRF token |
| Valid POST | saves exactly one new entry, then redirects (`302`) to that entry's page `/diary/<id>/` |
| Invalid POST | an empty title saves nothing, answers `200` and shows `This field is required` |
| Home link | `/diary/` links to `/diary/new/` |

The template name (`diary/entry_form.html` is a good one), the button text and the page heading are your choice.

## Steps

1. **Make the form.** Create `diary/forms.py`. In it, write `EntryForm`, a `forms.ModelForm` whose `Meta` says `model = Entry` and `fields = ["title", "body", "mood"]`. Run your checks: the first one turns green.

2. **Add the URL.** In `diary/urls.py`, add `path("new/", views.entry_create, name="create")`. Put it *above* the `<int:pk>/` path to keep the list easy to read.

3. **Start the view with GET only.** In `diary/views.py`, import `EntryForm`, and write `entry_create(request)` that makes an empty `EntryForm()` and renders `diary/entry_form.html` with it as `"form"`.

4. **Write the template.** Create `diary/templates/diary/entry_form.html`: extend `base.html`, add a heading, then a `<form method="post">` holding `{% csrf_token %}`, `{{ form.as_p }}` and a submit button. Open http://127.0.0.1:8000/diary/new/: your form, with a dropdown of moods. ✿

5. **Handle POST.** Grow the view into the shape from the lesson: when `request.method == "POST"`, build the form from `request.POST`; if `form.is_valid()`, save it and `redirect("diary:detail", pk=entry.pk)`; otherwise fall through and render the form again with its errors. (`redirect` comes from `django.shortcuts`.) Write an entry and press Save: you land on its page.

6. **Try a mistake.** Leave the title empty and press Save. You should see "This field is required." and your body text still there.

7. **Link to it.** On the home page, add a link or button to `{% url 'diary:create' %}`, like "Write a new entry". The studio CSS gives `class="button"` a pink pill look. Run your checks.

## Done when

- `diary/forms.py` has `EntryForm`, a ModelForm for `Entry` with title, body and mood.
- `/diary/new/` shows a POST form with a CSRF token.
- A filled-in form saves one entry.
- After saving, you are redirected to the new entry's page.
- An empty title saves nothing and shows the error.
- The home page links to `/diary/new/`.

## Try it

- Write three entries from your own site. Watch the terminal: each save shows `"POST /diary/new/ HTTP/1.1" 302` followed by a `GET` of the new entry. That is Post/Redirect/Get, live.
- After saving, press refresh on the entry's page: no "resubmit the form?" warning and no duplicate entry.
- Delete `{% csrf_token %}` for a moment and submit: Django shows "403 Forbidden, CSRF verification failed". Put it back.

## If you get stuck

- **403 Forbidden, CSRF verification failed**: add `{% csrf_token %}` inside the `<form>` tag.
- **The page reloads but nothing is saved**: the form is probably invalid. Make sure `{{ form.as_p }}` is in the template so errors show, and that `method="post"` is on the form.
- **`ImportError: cannot import name 'EntryForm'`**: check the file is `diary/forms.py` and the class name is spelled `EntryForm`.
- **`UnboundLocalError` for `form`**: on a GET the view must also create `form = EntryForm()`. Look at the `else:` in the lesson's view.
