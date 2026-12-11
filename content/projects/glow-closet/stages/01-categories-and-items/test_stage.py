"""Stage 1: Categories and items. Two models linked by a ForeignKey, and two pages."""
from django.db import IntegrityError, models, transaction

from bloom_test import BloomTestCase


class CategoriesAndItemsTests(BloomTestCase):
    def make_closet(self):
        Category = self.model("closet", "Category")
        Item = self.model("closet", "Item")
        tops = Category.objects.create(name="Tops")
        shoes = Category.objects.create(name="Shoes")
        Item.objects.create(name="Lilac Crop Top", color="lilac", category=tops)
        Item.objects.create(name="White Linen Shirt", color="white", category=tops)
        Item.objects.create(name="Pink Ballet Flats", color="pink", category=shoes)
        return tops, shoes

    def test_01_closet_home_loads(self):
        """The closet app is switched on and /closet/ answers"""
        self.require_app("closet")
        url = self.url("closet:home")
        self.assertEqual(
            url,
            "/closet/",
            f'The URL named "closet:home" is {url}, but it should be /closet/. Check '
            'path("closet/", include("closet.urls")) in studio/urls.py and path("", ...) in closet/urls.py.',
        )
        self.assert_status(self.client.get("/closet/"), 200, "GET /closet/")

    def test_02_models_have_their_fields(self):
        """Category has a name, Item has name, color, category and added_at"""
        Category = self.model("closet", "Category")
        Item = self.model("closet", "Item")
        self.require_fields(Category, "name")
        self.require_fields(Item, "name", "color", "category", "added_at")

    def test_03_item_points_to_its_category(self):
        """Item.category is a ForeignKey to Category, and category.items lists its clothes"""
        Category = self.model("closet", "Category")
        Item = self.model("closet", "Item")
        field = Item._meta.get_field("category")
        if not isinstance(field, models.ForeignKey) or field.related_model is not Category:
            self.fail(
                "Item.category should be models.ForeignKey(Category, ...), so each item belongs to one "
                f"category. Right now it is a {type(field).__name__}."
            )
        tops, shoes = self.make_closet()
        if not hasattr(tops, "items"):
            self.fail(
                'A category should reach its clothes with category.items. Add related_name="items" '
                "to the ForeignKey, then run makemigrations."
            )
        names = sorted(item.name for item in tops.items.all())
        self.assertEqual(
            names,
            ["Lilac Crop Top", "White Linen Shirt"],
            f"tops.items.all() should give exactly the two tops, but gave {names}.",
        )

    def test_04_category_with_clothes_cannot_be_deleted(self):
        """Deleting a category that still has clothes is blocked (on_delete=PROTECT)"""
        tops, _ = self.make_closet()
        try:
            with transaction.atomic():
                tops.delete()
        except (models.ProtectedError, models.RestrictedError, IntegrityError):
            return
        self.fail(
            "Deleting the Tops category also deleted (or orphaned) its clothes. Use "
            "on_delete=models.PROTECT on Item.category so Django refuses instead, then run makemigrations."
        )

    def test_05_home_shows_categories_and_their_items(self):
        """/closet/ shows every category with the items inside it"""
        self.make_closet()
        response = self.client.get("/closet/")
        self.assert_status(response, 200, "GET /closet/")
        for text in ["Tops", "Shoes", "Lilac Crop Top", "White Linen Shirt", "Pink Ballet Flats"]:
            self.assert_contains_text(response, text, "the closet home page")

    def test_06_category_page_shows_only_its_items(self):
        """/closet/categories/<id>/ shows that category's items only, and 404 for a missing one"""
        tops, shoes = self.make_closet()
        url = self.url("closet:category_detail", pk=shoes.pk)
        self.assertEqual(
            url,
            f"/closet/categories/{shoes.pk}/",
            f'The URL named "closet:category_detail" is {url}, but it should look like '
            f"/closet/categories/{shoes.pk}/. Use path(\"categories/<int:pk>/\", ...).",
        )
        response = self.client.get(url)
        self.assert_status(response, 200, f"GET {url}")
        self.assert_contains_text(response, "Pink Ballet Flats", "the Shoes page")
        body = response.content.decode()
        self.assertNotIn(
            "Lilac Crop Top",
            body,
            "The Shoes page also shows a top. Show only category.items, not every Item.",
        )
        missing = self.client.get(f"/closet/categories/{shoes.pk + 999}/")
        self.assert_status(missing, 404, "a category id that does not exist (use get_object_or_404)")
