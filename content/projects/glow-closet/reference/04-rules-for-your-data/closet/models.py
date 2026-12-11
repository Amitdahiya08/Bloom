from django.db import models


class Category(models.Model):
    """A group of clothes, like Tops, Shoes or Dresses."""

    name = models.CharField(max_length=50, unique=True)

    class Meta:
        verbose_name_plural = "categories"

    def __str__(self) -> str:
        return self.name


class Item(models.Model):
    """One piece of clothing in the closet. It belongs to exactly one category."""

    name = models.CharField(max_length=100)
    color = models.CharField(max_length=30)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="items")
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    in_laundry = models.BooleanField(default=False)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["category", "name"],
                name="unique_item_name_per_category",
                violation_error_message="You already have an item with this name in this category.",
            ),
            models.CheckConstraint(
                condition=models.Q(price__gte=0),
                name="item_price_not_negative",
                violation_error_message="A price cannot be negative.",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.color})"


class Outfit(models.Model):
    """A look made of several items. One item can be part of many outfits."""

    name = models.CharField(max_length=100)
    items = models.ManyToManyField(Item, related_name="outfits")

    def __str__(self) -> str:
        return self.name
