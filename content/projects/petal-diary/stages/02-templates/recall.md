## Remember

- A **template** is an HTML file with blanks. `render(request, "app/name.html", context)` fills the blanks and returns an `HttpResponse`.
- The **context** is a dict; each key becomes a name inside the template.
- `{{ value }}` prints; `{{ value|filter }}` reshapes (`date`, `upper`, `length`, `linebreaks`).
- `{% for %}...{% empty %}...{% endfor %}` and `{% if %}...{% else %}...{% endif %}` always need their closing tag.
- `{% extends "base.html" %}` + `{% block content %}` = one shared look; change the base once, every page follows.
- Templates live in `app/templates/app/` so names stay unique across apps.
- The browser only ever receives finished HTML. Template tags run on the server.

## Interview questions

<details><summary>What is MVT, and how is it different from MVC?</summary>

MVT is Django's name for its layers: **Model** (data and the database), **View** (the logic that handles a request) and **Template** (the presentation). In classic MVC, the "controller" handles the request and the "view" is the presentation. So Django's view is roughly MVC's controller, and Django's template is MVC's view. Django itself (its URL routing) plays part of the controller role.

</details>

<details><summary>What is template inheritance?</summary>

A base template defines the shared frame of every page (head, navigation, styles) with named blocks. Child templates `extend` it and fill only the blocks they need. It removes copy-pasted HTML, so a change to the frame is made in one place.

</details>

<details><summary>What does render() do?</summary>

It loads a template by name, fills it with the context dictionary (and the request, so things like the CSRF token work), and returns an `HttpResponse` with the finished HTML and status 200.

</details>

<details><summary>Does Django escape what you print in a template?</summary>

Yes. `{{ value }}` escapes HTML by default, so if someone types `<script>` into a diary entry, it is shown as text instead of running. This protects against cross-site scripting (XSS). You switch it off only for HTML you trust, with the `safe` filter.

</details>

## Traps

- Putting `home.html` directly in `diary/templates/` and then asking for `"diary/home.html"`: `TemplateDoesNotExist`.
- Forgetting `{% endfor %}`, `{% endif %}` or `{% endblock %}`: `TemplateSyntaxError`.
- Writing content outside `{% block content %}` in a child template: it silently disappears.
- A context key spelled differently from the template name (`"mood"` vs `{{ moods }}`): the blank is quietly empty.
