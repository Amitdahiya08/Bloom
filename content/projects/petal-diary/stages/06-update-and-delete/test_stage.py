"""Stage 6: Update and delete. Edit an entry, and delete it only with POST."""
from bloom_test import BloomTestCase


class UpdateDeleteTests(BloomTestCase):
    def make_entry(self, title: str = "Cherry blossom walk"):
        Entry = self.model("diary", "Entry")
        return Entry.objects.create(title=title, body="Petals everywhere.", mood="happy")

    def path_for(self, name: str, entry, expected_suffix: str) -> str:
        path = self.url(f"diary:{name}", entry.pk)
        expected = f"/diary/{entry.pk}/{expected_suffix}"
        self.assertEqual(
            path,
            expected,
            f'The URL named "diary:{name}" is {path}, but it should be {expected}. Check the path() in diary/urls.py.',
        )
        return path

    def test_01_edit_form_is_filled_in(self):
        """GET /diary/<id>/edit/ shows the form already filled with the entry"""
        entry = self.make_entry()
        response = self.client.get(self.path_for("edit", entry, "edit/"))
        self.assert_status(response, 200, "the edit page")
        self.assert_contains_text(
            response,
            "Cherry blossom walk",
            "the edit form (pass instance=entry to EntryForm so it starts filled in)",
        )

    def test_02_edit_saves_changes(self):
        """Posting the edit form changes the same entry and redirects to its page"""
        Entry = self.model("diary", "Entry")
        entry = self.make_entry()
        response = self.client.post(
            self.path_for("edit", entry, "edit/"),
            {"title": "Cherry blossom picnic", "body": "Petals in my tea.", "mood": "grateful"},
        )
        self.assertEqual(Entry.objects.count(), 1, "Editing created a new entry. Pass instance=entry to EntryForm so it updates the old one.")
        entry.refresh_from_db()
        self.assertEqual(entry.title, "Cherry blossom picnic", "The title did not change. In the edit view, call form.save() when the form is valid.")
        self.assert_status(response, 302, "a valid edit (it should redirect)")
        self.assertEqual(
            response.headers.get("Location"),
            f"/diary/{entry.pk}/",
            f'After editing, redirect to the entry\'s page with redirect("diary:detail", pk=entry.pk). It went to {response.headers.get("Location")}.',
        )

    def test_03_bad_edit_changes_nothing(self):
        """An edit with an empty title changes nothing and shows the form again"""
        entry = self.make_entry()
        response = self.client.post(self.path_for("edit", entry, "edit/"), {"title": "", "body": "x", "mood": "calm"})
        entry.refresh_from_db()
        self.assertEqual(entry.title, "Cherry blossom walk", "An invalid edit was saved. Only save when form.is_valid() is True.")
        self.assert_status(response, 200, "an edit with an empty title (show the form again)")

    def test_04_get_never_deletes(self):
        """Opening /diary/<id>/delete/ with GET does not delete anything"""
        Entry = self.model("diary", "Entry")
        entry = self.make_entry()
        response = self.client.get(self.path_for("delete", entry, "delete/"))
        if not Entry.objects.filter(pk=entry.pk).exists():
            self.fail("Just opening the delete page (a GET) deleted the entry. Only delete when request.method == \"POST\".")
        if response.status_code not in (200, 405):
            self.fail(f"The delete page should show a confirmation (200), but it gave {response.status_code}.")

    def test_05_post_deletes(self):
        """POST to /diary/<id>/delete/ deletes the entry and goes back to /diary/"""
        Entry = self.model("diary", "Entry")
        entry = self.make_entry()
        response = self.client.post(self.path_for("delete", entry, "delete/"))
        self.assertFalse(Entry.objects.filter(pk=entry.pk).exists(), "The entry is still there after a POST to its delete URL. Call entry.delete().")
        self.assert_status(response, 302, "a POST to the delete URL (it should redirect)")
        self.assertEqual(
            response.headers.get("Location"),
            "/diary/",
            f'After deleting, redirect to the home page with redirect("diary:home"). It went to {response.headers.get("Location")}.',
        )

    def test_06_missing_entry_is_404(self):
        """Editing or deleting an entry that does not exist gives 404"""
        for path in ("/diary/9999/edit/", "/diary/9999/delete/"):
            self.require_path(path)
            for method in ("get", "post"):
                response = getattr(self.client, method)(path)
                if response.status_code == 500:
                    self.fail(f"{method.upper()} {path} crashed (500). Use get_object_or_404(Entry, pk=pk).")
                self.assert_status(response, 404, f"{method.upper()} {path}")

    def test_07_detail_links(self):
        """An entry's page links to its edit and delete pages"""
        entry = self.make_entry()
        body = self.client.get(f"/diary/{entry.pk}/").content.decode()
        for name, link in (("edit", f"/diary/{entry.pk}/edit/"), ("delete", f"/diary/{entry.pk}/delete/")):
            if f'href="{link}"' not in body and f"href='{link}'" not in body:
                self.fail(f"The entry's page has no link to {link}. Add one with {{% url 'diary:{name}' entry.pk %}}.")
