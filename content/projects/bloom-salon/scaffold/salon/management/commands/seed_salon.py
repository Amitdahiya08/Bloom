"""
Fill the salon with sample data so you have something to look at.

    uv run python manage.py seed_salon

It creates a few services and stylists, and one-hour slots from 10:00 to 18:00
(salon time, Asia/Kolkata) for the next 7 days. Running it twice is safe: it
uses get_or_create, so nothing is duplicated (an idempotent job, like Plant Pal's).
It needs the models from the first stage, so run it after "Design first".
"""
from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

SERVICES = [
    ("Haircut", 45, 600),
    ("Blow-dry", 30, 400),
    ("Manicure", 45, 500),
    ("Hair colour", 60, 2200),
]
STYLISTS = {
    "Asha": ["Haircut", "Blow-dry", "Hair colour"],
    "Meera": ["Manicure", "Blow-dry"],
    "Riya": ["Haircut", "Manicure"],
}


class Command(BaseCommand):
    help = "Create sample services, stylists and a week of slots."

    def handle(self, *args, **options) -> None:
        from salon.models import Service, Slot, Stylist

        services = {
            name: Service.objects.get_or_create(
                name=name, defaults={"duration_minutes": minutes, "price": price}
            )[0]
            for name, minutes, price in SERVICES
        }
        tz = timezone.get_current_timezone()
        today = timezone.localdate()
        created = 0
        for stylist_name, offered in STYLISTS.items():
            stylist, _ = Stylist.objects.get_or_create(name=stylist_name)
            stylist.services.set(services[name] for name in offered)
            for day_offset in range(7):
                day = today + timedelta(days=day_offset)
                for hour in range(10, 18):
                    starts_at = datetime.combine(day, time(hour), tzinfo=tz)
                    _, was_created = Slot.objects.get_or_create(
                        stylist=stylist,
                        starts_at=starts_at,
                        defaults={"ends_at": starts_at + timedelta(hours=1)},
                    )
                    created += was_created
        self.stdout.write(self.style.SUCCESS(f"Salon ready: {created} new slots."))
