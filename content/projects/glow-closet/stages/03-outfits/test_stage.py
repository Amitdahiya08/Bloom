"""Stage 3: Outfits. A ManyToManyField links outfits and items, plus list, detail and create pages."""
from django.db import models

from bloom_test import BloomTestCase


class OutfitTests(BloomTestCase):
    def setUp(self):
        Category = self.model("closet", "Category")
        Item = self.model("closet", "Item")
        tops = Category.objects.create(name="Tops")
        bottoms = Category.objects.create(name="Bottoms")
        shoes = Category.objects.create(name="Shoes")
        self.top = Item.objects.create(name="Lilac Crop Top", color="lilac", category=tops)
        self.skirt = Item.objects.create(name="Pleated Midi Skirt", color="cream", category=bottoms)
        self.sneakers = Item.objects.create(name="White Sneakers", color="white", category=shoes)

    def make_outfit(self, name: str, *items):
        Outfit = self.model("closet", "Outfit")
        outfit = Outfit.objects.create(name=name)
        outfit.items.add(*items)
        return outfit

    def test_01_outfit_model(self):
        """Outfit has a name and items, a ManyToManyField to Item"""
        Outfit = self.model("closet", "Outfit")
        Item = self.model("closet", "Item")
        self.require_fields(Outfit, "name", "items")
        field = Outfit._meta.get_field("items")
        if not isinstance(field, models.ManyToManyField) or field.related_model is not Item:
            self.fail(
                "Outfit.items should be models.ManyToManyField(Item, ...), because an outfit has many "
                f"items and an item can be in many outfits. Right now it is a {type(field).__name__}."
            )

    def test_02_one_item_many_outfits(self):
        """One item can be in many outfits, and item.outfits lists them"""
        self.make_outfit("Brunch Date", self.top, self.skirt)
        self.make_outfit("Errand Run", self.top, self.sneakers)
        if not hasattr(self.top, "outfits"):
            self.fail(
                'An item should reach its outfits with item.outfits. Add related_name="outfits" to '
                "the ManyToManyField, then run makemigrations."
            )
        names = sorted(o.name for o in self.top.outfits.all())
        self.assertEqual(
            names,
            ["Brunch Date", "Errand Run"],
            f"The crop top is in two outfits, so top.outfits.all() should give both, but gave {names}.",
        )

    def test_03_outfit_list_page(self):
        """/closet/outfits/ shows each outfit with the items in it"""
        self.make_outfit("Brunch Date", self.top, self.skirt)
        url = self.url("closet:outfit_list")
        self.assertEqual(url, "/closet/outfits/", f'The URL named "closet:outfit_list" is {url}, not /closet/outfits/.')
        response = self.client.get(url)
        self.assert_status(response, 200, "GET /closet/outfits/")
        for text in ["Brunch Date", "Lilac Crop Top", "Pleated Midi Skirt"]:
            self.assert_contains_text(response, text, "the outfit list (show each outfit's items too)")

    def test_04_outfit_detail_page(self):
        """/closet/outfits/<id>/ shows one outfit's items, and 404 for a missing one"""
        outfit = self.make_outfit("Brunch Date", self.top, self.skirt)
        url = self.url("closet:outfit_detail", pk=outfit.pk)
        self.assertEqual(
            url, f"/closet/outfits/{outfit.pk}/", f'The URL named "closet:outfit_detail" is {url}.'
        )
        response = self.client.get(url)
        self.assert_status(response, 200, f"GET {url}")
        self.assert_contains_text(response, "Brunch Date", "the outfit page")
        self.assert_contains_text(response, "Pleated Midi Skirt", "the outfit page")
        self.assertNotIn(
            "White Sneakers",
            response.content.decode(),
            "The outfit page shows sneakers that are not in this outfit. Loop over outfit.items.all.",
        )
        self.assert_status(
            self.client.get(f"/closet/outfits/{outfit.pk + 999}/"), 404, "an outfit id that does not exist"
        )

    def test_05_new_outfit_form_loads(self):
        """/closet/outfits/new/ shows a form listing your items"""
        url = self.url("closet:outfit_create")
        self.assertEqual(url, "/closet/outfits/new/", f'The URL named "closet:outfit_create" is {url}.')
        response = self.client.get(url)
        self.assert_status(response, 200, "GET /closet/outfits/new/")
        self.assert_contains_text(response, "<form", "the new outfit page (a <form> tag)")
        self.assert_contains_text(response, "White Sneakers", "the outfit form (every item is a choice)")

    def test_06_create_an_outfit(self):
        """Posting the form saves the outfit with its items and redirects to its page"""
        Outfit = self.model("closet", "Outfit")
        response = self.client.post(
            self.url("closet:outfit_create"),
            {"name": "Gallery Day", "items": [self.top.pk, self.skirt.pk]},
        )
        outfit = Outfit.objects.filter(name="Gallery Day").first()
        if outfit is None:
            self.fail(
                "Posting a name and two items did not save an outfit. Check form.is_valid() and "
                f"form.save(). The page answered with status {response.status_code}."
            )
        picked = sorted(item.name for item in outfit.items.all())
        self.assertEqual(
            picked,
            ["Lilac Crop Top", "Pleated Midi Skirt"],
            f"The outfit was saved with items {picked}. If it has none, you may have used "
            "save(commit=False) without form.save_m2m().",
        )
        self.assert_status(response, 302, "a successful POST (redirect after saving)")
        self.assertEqual(
            response["Location"],
            f"/closet/outfits/{outfit.pk}/",
            f"After saving, redirect to the new outfit's page, not {response['Location']}.",
        )
