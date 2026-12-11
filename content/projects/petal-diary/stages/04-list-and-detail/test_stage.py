"""Stage 4: Read. The home page lists entries newest first, and each entry has its own page."""
import datetime

from bloom_test import BloomTestCase
from django.utils import timezone


def moment(day: int) -> datetime.datetime:
    return timezone.make_aware(datetime.datetime(2026, 3, day, 9, 30))


class ListAndDetailTests(BloomTestCase):
    def make_entry(self, title: str, day: int, body: str = "Dear diary...", mood: str = "happy"):
        Entry = self.model("diary", "Entry")
        entry = Entry.objects.create(title=title, body=body, mood=mood)
        Entry.objects.filter(pk=entry.pk).update(created_at=moment(day))  # fixed dates, so the order is certain
        return entry

    def get_ok(self, path: str, what: str):
        self.require_path(path)
        response = self.client.get(path)
        self.assert_status(response, 200, what)
        return response

    def test_01_home_lists_entries(self):
        """The home page shows the title of every entry"""
        self.make_entry("Picnic in the park", 1)
        self.make_entry("Learning Django", 2)
        response = self.get_ok("/diary/", "/diary/")
        for title in ("Picnic in the park", "Learning Django"):
            self.assert_contains_text(response, title, "the home page /diary/ (loop over your entries)")

    def test_02_newest_first(self):
        """Entries are listed newest first"""
        self.make_entry("Older page", 1)
        self.make_entry("Newer page", 20)
        body = self.get_ok("/diary/", "/diary/").content.decode()
        if "Older page" not in body or "Newer page" not in body:
            self.fail("The home page should show every entry's title. Pass the entries to the template and loop over them.")
        if body.index("Newer page") > body.index("Older page"):
            self.fail(
                'The oldest entry comes first. Sort with Entry.objects.order_by("-created_at") '
                "(the minus sign means newest first)."
            )

    def test_03_detail_url(self):
        """Each entry has a page at /diary/<id>/ named diary:detail"""
        entry = self.make_entry("Rooftop sunset", 3)
        path = self.url("diary:detail", entry.pk)
        self.assertEqual(
            path,
            f"/diary/{entry.pk}/",
            f'The URL named "diary:detail" is {path}, but it should be /diary/{entry.pk}/. '
            'Use path("<int:pk>/", ..., name="detail") in diary/urls.py.',
        )

    def test_04_detail_shows_entry(self):
        """The detail page shows the entry's title, body and mood"""
        entry = self.make_entry("Rooftop sunset", 3, body="The sky went pink and orange.", mood="grateful")
        response = self.get_ok(f"/diary/{entry.pk}/", f"/diary/{entry.pk}/")
        self.assert_contains_text(response, "Rooftop sunset", "the detail page")
        self.assert_contains_text(response, "The sky went pink and orange.", "the detail page")
        if "grateful" not in response.content.decode().lower():
            self.fail('The detail page should show the mood (here "Grateful"). Try {{ entry.get_mood_display }}.')

    def test_05_missing_entry_is_404(self):
        """An entry that does not exist gives 404 Not Found, not an error"""
        self.require_path("/diary/9999/")
        response = self.client.get("/diary/9999/")
        if response.status_code == 500:
            self.fail("Opening a missing entry crashed (500). Use get_object_or_404(Entry, pk=pk) in the view.")
        self.assert_status(response, 404, "an entry that does not exist")

    def test_06_home_links_to_detail(self):
        """The home page links to each entry's page"""
        entry = self.make_entry("Bookshop afternoon", 4)
        body = self.get_ok("/diary/", "/diary/").content.decode()
        link = f"/diary/{entry.pk}/"
        if f'href="{link}"' not in body and f"href='{link}'" not in body:
            self.fail(
                f"The home page has no link to {link}. Wrap each title in a link: "
                "<a href=\"{% url 'diary:detail' entry.pk %}\">{{ entry.title }}</a>"
            )
