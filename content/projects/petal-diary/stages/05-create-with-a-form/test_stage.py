"""Stage 5: Create with a form. /diary/new/ shows a form; a valid POST saves and redirects."""
from bloom_test import BloomTestCase
from django import forms

GOOD = {"title": "First day at the pottery class", "body": "My bowl is wobbly and I love it.", "mood": "happy"}


class CreateFormTests(BloomTestCase):
    def new_path(self) -> str:
        path = self.url("diary:create")
        self.assertEqual(
            path,
            "/diary/new/",
            f'The URL named "diary:create" is {path}, but it should be /diary/new/. '
            'Use path("new/", ..., name="create") in diary/urls.py.',
        )
        return path

    def test_01_entry_form(self):
        """diary/forms.py has EntryForm, a ModelForm for Entry with title, body and mood"""
        EntryForm = self.attr("diary.forms", "EntryForm")
        Entry = self.model("diary", "Entry")
        if not (isinstance(EntryForm, type) and issubclass(EntryForm, forms.ModelForm)):
            self.fail("EntryForm should be a class that inherits from forms.ModelForm.")
        meta = getattr(EntryForm, "Meta", None)
        if getattr(meta, "model", None) is not Entry:
            self.fail("EntryForm's inner Meta class should say model = Entry.")
        fields = set(EntryForm().fields)
        missing = {"title", "body", "mood"} - fields
        if missing:
            self.fail(f"EntryForm is missing the field(s): {', '.join(sorted(missing))}. Set fields = [\"title\", \"body\", \"mood\"] in Meta.")

    def test_02_form_page_loads(self):
        """GET /diary/new/ shows a form that posts, with a CSRF token"""
        response = self.client.get(self.new_path())
        self.assert_status(response, 200, "/diary/new/")
        body = response.content.decode().lower()
        if "<form" not in body:
            self.fail("The page at /diary/new/ has no <form> yet. Add one to your template.")
        if 'method="post"' not in body and "method='post'" not in body:
            self.fail('The form should send its data with POST: <form method="post">.')
        if "csrfmiddlewaretoken" not in body:
            self.fail("The form has no CSRF token. Put {% csrf_token %} just inside the <form> tag.")

    def test_03_valid_post_saves(self):
        """Posting a filled-in form saves one new entry"""
        Entry = self.model("diary", "Entry")
        self.client.post(self.new_path(), GOOD)
        self.assertEqual(
            Entry.objects.filter(title=GOOD["title"]).count(),
            1,
            "After posting a valid form, Bloom expected exactly one new entry. In the view, check "
            "form.is_valid() and then call form.save().",
        )

    def test_04_redirects_to_new_entry(self):
        """After saving, the page redirects to the new entry's detail page"""
        Entry = self.model("diary", "Entry")
        response = self.client.post(self.new_path(), GOOD)
        entry = Entry.objects.filter(title=GOOD["title"]).first()
        if entry is None:
            self.fail("No entry was saved, so there is nothing to redirect to. Make the previous check pass first.")
        self.assert_status(response, 302, "a valid POST to /diary/new/ (it should redirect)")
        self.assertEqual(
            response.headers.get("Location"),
            f"/diary/{entry.pk}/",
            f"After saving, redirect to /diary/{entry.pk}/ with "
            f'redirect("diary:detail", pk=entry.pk). It went to {response.headers.get("Location")}.',
        )

    def test_05_invalid_post_shows_errors(self):
        """A form with an empty title saves nothing and shows the error"""
        Entry = self.model("diary", "Entry")
        response = self.client.post(self.new_path(), {"title": "", "body": "No title here", "mood": "calm"})
        self.assertEqual(
            Entry.objects.count(),
            0,
            "An entry was saved even though the title was empty. Only call form.save() when form.is_valid() is True.",
        )
        self.assert_status(response, 200, "a POST with an empty title (show the form again, with errors)")
        self.assert_contains_text(response, "This field is required", "the form page after an empty title")

    def test_06_home_links_to_form(self):
        """The home page links to /diary/new/"""
        body = self.client.get("/diary/").content.decode()
        if 'href="/diary/new/"' not in body and "href='/diary/new/'" not in body:
            self.fail(
                "The home page has no link to /diary/new/. Add one in diary/home.html with "
                "<a href=\"{% url 'diary:create' %}\">Write a new entry</a>."
            )
