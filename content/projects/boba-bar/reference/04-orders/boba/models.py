from django.db import models


class Drink(models.Model):
    """One drink on the Boba Bar menu."""

    name = models.CharField(max_length=80, unique=True)
    price = models.PositiveIntegerField(help_text="Whole rupees. Money is never a float.")
    is_available = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"{self.name} (Rs {self.price})"


class Order(models.Model):
    """One customer's order. The total is worked out by the server, never sent by the client."""

    customer_name = models.CharField(max_length=60)
    total = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"Order {self.pk} for {self.customer_name}"


class OrderItem(models.Model):
    """One line of an order: which drink, how many, and the price it was sold at."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    drink = models.ForeignKey(Drink, on_delete=models.PROTECT, related_name="order_items")
    quantity = models.PositiveIntegerField()
    unit_price = models.PositiveIntegerField(help_text="The drink's price when the order was placed.")

    @property
    def line_total(self) -> int:
        return self.unit_price * self.quantity

    def __str__(self) -> str:
        return f"{self.quantity} x {self.drink.name}"
