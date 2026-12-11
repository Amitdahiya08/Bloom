"""Stage 3: Your first model. Entry is saved in the database and visible in the admin."""
from bloom_test import BloomTestCase
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import models

MOODS = ["happy", "calm", "grateful", "tired", "sad"]


class FirstModelTests(BloomTestCase):
    def entry_model(self):
        Entry = self.model("diary", "Entry")
        self.require_fields(Entry, "title", "body", "mood", "created_at")
        return Entry

    def make_entry(self, **extra):
        Entry = self.entry_model()
        data = {"title": "A sunny Sunday", "body": "Bought tulips.", "mood": "happy"}
        data.update(extra)
        return Entry.objects.create(**data)

    def test_01_entry_has_fields(self):
        """The Entry model has title, body, mood and created_at"""
        self.entry_model()

    def test_02_field_types(self):
        """title is a CharField, body a TextField, created_at a DateTimeField"""
        Entry = self.entry_model()
        expected = {"title": models.CharField, "body": models.TextField, "created_at": models.DateTimeField}
        for name, kind in expected.items():
            field = Entry._meta.get_field(name)
            if not isinstance(field, kind):
                self.fail(
                    f"{name} should be models.{kind.__name__}, but it is {type(field).__name__}. "
                    "Change it in diary/models.py, then run makemigrations again."
                )

    def test_03_mood_choices(self):
        """mood offers the five moods: happy, calm, grateful, tired, sad"""
        Entry = self.entry_model()
        field = Entry._meta.get_field("mood")
        values = [value for value, _label in (field.choices or [])]
        missing = [m for m in MOODS if m not in values]
        if missing:
            self.fail(
                f"mood should have choices whose stored values are {', '.join(MOODS)}. Missing: "
                f"{', '.join(missing)}. Values found: {', '.join(map(str, values)) or 'no choices at all'}. "
                "Check the Mood class in diary/models.py and choices=Mood.choices on the field."
            )

    def test_04_created_at_is_automatic(self):
        """Saving an entry fills created_at by itself"""
        entry = self.make_entry()
        entry.refresh_from_db()
        self.assertIsNotNone(
            entry.created_at,
            "created_at stayed empty after saving. Use models.DateTimeField(auto_now_add=True).",
        )

    def test_05_str_is_title(self):
        """str(entry) is the entry's title"""
        entry = self.make_entry(title="Tea with Meera")
        self.assertEqual(
            str(entry),
            "Tea with Meera",
            f'str(entry) gave "{entry}". Add a __str__ method to Entry that returns self.title.',
        )

    def test_06_entry_in_admin(self):
        """Entry is registered in the admin, and its admin page lists entries"""
        Entry = self.entry_model()
        if not admin.site.is_registered(Entry):
            self.fail("Entry is not in the admin yet. In diary/admin.py add admin.site.register(Entry).")
        self.make_entry(title="Rainy window seat")
        boss = get_user_model().objects.create_superuser("bloom", "bloom@example.com", "petal-pass-123")
        self.client.force_login(boss)
        response = self.client.get("/admin/diary/entry/")
        self.assert_status(response, 200, "the admin page /admin/diary/entry/")
        self.assert_contains_text(response, "Rainy window seat", "the admin list of entries")
