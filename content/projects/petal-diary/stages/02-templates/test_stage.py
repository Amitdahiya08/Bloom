"""Stage 2: Templates. The home page is drawn from diary/home.html with today's date and moods."""
import datetime

from bloom_test import BloomTestCase
from django.template import TemplateDoesNotExist
from django.template.loader import render_to_string


class TemplateTests(BloomTestCase):
    def get_home(self):
        self.require_path("/diary/")
        response = self.client.get("/diary/")
        self.assert_status(response, 200, "/diary/")
        return response

    def context_value(self, response, key):
        if response.context is None:
            self.fail(
                "The page at /diary/ was not made from a template. In diary/views.py, return "
                'render(request, "diary/home.html", context) instead of HttpResponse(...).'
            )
        if key not in response.context:
            self.fail(
                f'The template did not receive "{key}". In diary/views.py, put "{key}" in the '
                f"context dictionary you pass to render()."
            )
        return response.context[key]

    def test_01_uses_home_template(self):
        """/diary/ is drawn from the template diary/home.html"""
        response = self.get_home()
        used = [t.name for t in response.templates if t.name]
        if "diary/home.html" not in used:
            self.fail(
                "The page at /diary/ does not use the template diary/home.html. Create the file "
                "diary/templates/diary/home.html and pass \"diary/home.html\" to render() in "
                f"diary/views.py. Templates used right now: {', '.join(used) or 'none'}."
            )

    def test_02_extends_base(self):
        """diary/home.html extends base.html, so it gets the studio look"""
        response = self.get_home()
        used = [t.name for t in response.templates if t.name]
        if "base.html" not in used:
            self.fail(
                'diary/home.html does not extend base.html. Make its very first line '
                '{% extends "base.html" %} and put your page inside {% block content %} ... {% endblock %}.'
            )

    def test_03_today_is_passed(self):
        """The view passes today's date to the template, named today"""
        today = self.context_value(self.get_home(), "today")
        self.assertIsInstance(
            today,
            datetime.date,
            f'"today" should be a date (for example timezone.localdate()), but it is {type(today).__name__}.',
        )

    def test_04_moods_are_shown(self):
        """The view passes a list of at least 3 moods, and the page shows every one"""
        response = self.get_home()
        moods = list(self.context_value(response, "moods"))
        self.assertGreaterEqual(
            len(moods),
            3,
            f'"moods" should hold at least 3 moods, but it has {len(moods)}.',
        )
        body = response.content.decode(errors="replace")
        missing = [str(m) for m in moods if str(m) not in body]
        if missing:
            self.fail(
                f"The page does not show these moods yet: {', '.join(missing)}. In "
                "diary/home.html, loop over them with {% for mood in moods %}{{ mood }}{% endfor %}."
            )

    def test_05_no_moods_message(self):
        """With an empty mood list, the template says No moods yet"""
        try:
            html = render_to_string("diary/home.html", {"today": datetime.date(2026, 1, 1), "moods": []})
        except TemplateDoesNotExist:
            self.fail("Bloom could not find diary/templates/diary/home.html. Check the folder names.")
        if "No moods yet" not in html:
            self.fail(
                'When the mood list is empty, the page should say "No moods yet". Use '
                "{% if moods %} ... {% else %}No moods yet.{% endif %} (or {% empty %} inside the for loop)."
            )
