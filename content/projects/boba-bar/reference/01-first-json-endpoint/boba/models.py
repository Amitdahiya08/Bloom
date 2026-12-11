from django.db import models


class Drink(models.Model):
    """One drink on the Boba Bar menu."""

    name = models.CharField(max_length=80, unique=True)
    price = models.PositiveIntegerField(help_text="Whole rupees. Money is never a float.")
    is_available = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"{self.name} (Rs {self.price})"
