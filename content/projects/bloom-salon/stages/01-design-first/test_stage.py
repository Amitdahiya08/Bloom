"""Stage 1: Design first. Models, constraints, admin and a short design doc."""
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from django.apps import apps
from django.contrib import admin
from django.db import IntegrityError, transaction

from bloom_test import BloomTestCase

IST = ZoneInfo("Asia/Kolkata")


def headings(text: str) -> dict[str, str]:
    """Map each '## Heading' (lowercased) to the text under it."""
    sections: dict[str, str] = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip().lower()
            sections[current] = ""
        elif current is not None:
            sections[current] += line.strip()
    return sections


class DesignFirstTests(BloomTestCase):
    def assert_refused(self, make, what: str) -> None:
        try:
            with transaction.atomic():
                make()
        except IntegrityError:
            return
        self.fail(
            f"The database accepted {what}. Add a constraint in the model's Meta.constraints, "
            f"then run makemigrations and migrate so the rule reaches the database."
        )

    def test_01_models_exist(self):
        """The salon app has Service, Stylist, Slot and Booking models with the agreed fields"""
        self.require_fields(self.model("salon", "Service"), "name", "duration_minutes", "price")
        self.require_fields(self.model("salon", "Stylist"), "name", "services")
        self.require_fields(self.model("salon", "Slot"), "stylist", "starts_at", "ends_at")
        self.require_fields(
            self.model("salon", "Booking"),
            "slot", "service", "customer_name", "customer_email", "status", "created_at",
        )

    def test_02_booking_status(self):
        """A booking's status is one of held, confirmed, cancelled or expired, and starts as held"""
        field = self.model("salon", "Booking")._meta.get_field("status")
        values = {str(value) for value, _label in (field.choices or [])}
        expected = {"held", "confirmed", "cancelled", "expired"}
        self.assertEqual(
            values, expected,
            f"Booking.status should have exactly the choices {sorted(expected)}, but has "
            f"{sorted(values) or 'no choices'}. Use a TextChoices class inside Booking.",
        )
        self.assertEqual(
            str(field.default), "held",
            f'A new booking should start as "held" (default=...), but the default is {field.default!r}.',
        )

    def test_03_service_rules(self):
        """The database refuses a service that lasts 0 minutes"""
        Service = self.model("salon", "Service")
        self.assert_refused(
            lambda: Service.objects.create(name="Nothing", duration_minutes=0, price=100),
            "a service with duration_minutes=0 (a CheckConstraint with duration_minutes__gt=0 stops it)",
        )

    def test_04_slot_rules(self):
        """The database refuses a slot that ends before it starts, and two slots for one stylist at the same time"""
        Stylist, Slot = self.model("salon", "Stylist"), self.model("salon", "Slot")
        asha = Stylist.objects.create(name="Asha")
        ten = datetime(2031, 3, 14, 10, 0, tzinfo=IST)
        self.assert_refused(
            lambda: Slot.objects.create(stylist=asha, starts_at=ten, ends_at=ten - timedelta(hours=1)),
            "a slot that ends before it starts (a CheckConstraint comparing ends_at with F(\"starts_at\") stops it)",
        )
        Slot.objects.create(stylist=asha, starts_at=ten, ends_at=ten + timedelta(hours=1))
        self.assert_refused(
            lambda: Slot.objects.create(stylist=asha, starts_at=ten, ends_at=ten + timedelta(hours=1)),
            "two slots for the same stylist at the same start (a UniqueConstraint on stylist and starts_at stops it)",
        )

    def test_05_admin(self):
        """All four salon models show up in the admin"""
        for name in ("Service", "Stylist", "Slot", "Booking"):
            model = self.model("salon", name)
            self.assertIn(
                model, admin.site._registry,
                f"{name} is not registered in the admin yet. In salon/admin.py add "
                f"admin.site.register({name}) or an @admin.register({name}) class.",
            )

    def test_06_design_doc(self):
        """salon/DESIGN.md exists with Domain model, Rules and Open questions sections"""
        self.require_app("salon")
        path = Path(apps.get_app_config("salon").path) / "DESIGN.md"
        if not path.exists():
            self.fail("Bloom could not find salon/DESIGN.md. Create it next to models.py (the brief has a template).")
        sections = headings(path.read_text(encoding="utf-8"))
        for wanted in ("domain model", "rules", "open questions"):
            found = [h for h in sections if wanted in h]
            if not found:
                self.fail(
                    f'salon/DESIGN.md needs a section whose heading contains "{wanted.capitalize()}" '
                    f"(a line starting with ## ). It has: {', '.join(sections) or 'no ## headings yet'}."
                )
            if not sections[found[0]]:
                self.fail(f'The "{found[0]}" section of salon/DESIGN.md is empty. Write a few lines under it.')
