"""Stage 4: Rules your data must follow. Database constraints plus form validation for outfits."""
from decimal import Decimal

from django.db import IntegrityError, transaction

from bloom_test import BloomTestCase


class DataRulesTests(BloomTestCase):
    def setUp(self):
        self.Category = self.model("closet", "Category")
        self.Item = self.model("closet", "Item")
        self.tops = self.Category.objects.create(name="Tops")
        self.shoes = self.Category.objects.create(name="Shoes")

    def assert_database_refuses(self, make, message: str) -> None:
        with self.assertRaises(IntegrityError, msg=message):
            with transaction.atomic():
                make()

    def test_01_category_names_are_unique(self):
        """Two categories cannot share a name (unique=True)"""
        self.assert_database_refuses(
            lambda: self.Category.objects.create(name="Tops"),
            'The database saved a second category called "Tops". Add unique=True to Category.name, '
            "then run makemigrations.",
        )

    def test_02_item_names_unique_per_category(self):
        """No two items with the same name in one category, but the same name in another is fine"""
        self.Item.objects.create(name="Classic", color="white", category=self.tops)
        self.assert_database_refuses(
            lambda: self.Item.objects.create(name="Classic", color="black", category=self.tops),
            'The database saved two "Classic" items in Tops. Add a models.UniqueConstraint on '
            '["category", "name"] to Item.Meta.constraints, then run makemigrations.',
        )
        try:
            with transaction.atomic():
                self.Item.objects.create(name="Classic", color="white", category=self.shoes)
        except IntegrityError:
            self.fail(
                'A "Classic" in Shoes was refused because Tops already has one. The rule is per '
                'category: the UniqueConstraint needs both fields, ["category", "name"].'
            )

    def test_03_price_field(self):
        """Item has a price that starts at 0"""
        self.require_fields(self.Item, "price")
        item = self.Item.objects.create(name="Lilac Crop Top", color="lilac", category=self.tops)
        item.refresh_from_db()
        self.assertEqual(
            item.price,
            Decimal("0"),
            f"A new item's price should default to 0, but it is {item.price!r}. Use default=0.",
        )
        item.price = Decimal("1299.50")
        item.save()
        item.refresh_from_db()
        self.assertEqual(
            item.price,
            Decimal("1299.50"),
            "A price of 1299.50 should be stored exactly. Use a DecimalField with decimal_places=2.",
        )

    def test_04_price_never_negative(self):
        """The database refuses a negative price (CheckConstraint)"""
        self.require_fields(self.Item, "price")
        self.assert_database_refuses(
            lambda: self.Item.objects.create(
                name="Odd Socks", color="grey", category=self.shoes, price=Decimal("-10")
            ),
            "The database saved an item with price -10. Add a models.CheckConstraint with "
            "condition=models.Q(price__gte=0) to Item.Meta.constraints, then run makemigrations.",
        )

    def post_outfit(self, *items):
        Outfit = self.model("closet", "Outfit")
        response = self.client.post(
            self.url("closet:outfit_create"),
            {"name": "Rule Breaker", "items": [item.pk for item in items]},
        )
        self.assertFalse(
            Outfit.objects.filter(name="Rule Breaker").exists(),
            "This outfit breaks a rule, but it was saved anyway. Add a clean_items() method to "
            "OutfitForm that raises forms.ValidationError.",
        )
        self.assert_status(response, 200, "a POST with a broken rule (show the form again with the error)")
        return response

    def test_05_outfit_needs_two_items(self):
        """An outfit with only one item is refused with "at least two items" """
        top = self.Item.objects.create(name="Lilac Crop Top", color="lilac", category=self.tops)
        response = self.post_outfit(top)
        self.assert_contains_text(response, "at least two items", "the form error")

    def test_06_no_laundry_in_outfits(self):
        """An outfit with an item in the laundry is refused with "in the laundry" """
        top = self.Item.objects.create(name="Lilac Crop Top", color="lilac", category=self.tops)
        flats = self.Item.objects.create(
            name="Pink Ballet Flats", color="pink", category=self.shoes, in_laundry=True
        )
        response = self.post_outfit(top, flats)
        self.assert_contains_text(response, "in the laundry", "the form error")
