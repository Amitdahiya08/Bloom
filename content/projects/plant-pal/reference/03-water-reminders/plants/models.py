# Plant Pal's data lives here: rooms, the plants in them, and every time you water one.
from datetime import date

from django.db import models


class Room(models.Model):
    name = models.CharField(max_length=60, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Plant(models.Model):
    class Kind(models.TextChoices):
        FERN = "fern", "Fern"
        TROPICAL = "tropical", "Tropical"
        SUCCULENT = "succulent", "Succulent"

    name = models.CharField(max_length=80)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.TROPICAL)
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="plants")

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    def last_watered(self) -> date | None:
        """The newest watering date, or None. Uses .all() so prefetch_related's cache is reused."""
        return max((watering.watered_on for watering in self.waterings.all()), default=None)


class Watering(models.Model):
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, related_name="waterings")
    watered_on = models.DateField()
    amount_ml = models.PositiveIntegerField(default=250)

    class Meta:
        ordering = ["-watered_on"]
        indexes = [models.Index(fields=["watered_on"], name="watering_date_idx")]

    def __str__(self) -> str:
        return f"{self.plant} on {self.watered_on}"


class Reminder(models.Model):
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, related_name="reminders")
    due_on = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["due_on", "plant__name"]
        constraints = [
            models.UniqueConstraint(fields=["plant", "due_on"], name="one_reminder_per_plant_per_day"),
        ]

    def __str__(self) -> str:
        return f"Water {self.plant} on {self.due_on}"
