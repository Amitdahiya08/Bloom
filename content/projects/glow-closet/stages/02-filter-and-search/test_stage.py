"""Stage 2: Filter and search. /closet/items/ reads ?color= and ?q= from the query string."""
from bloom_test import BloomTestCase

ALL_WEARABLE = ["Pink Satin Dress", "Blue Denim Jacket", "Pink Ballet Flats", "Black Ankle Boots"]


class FilterAndSearchTests(BloomTestCase):
    def setUp(self):
        Category = self.model("closet", "Category")
        Item = self.model("closet", "Item")
        dresses = Category.objects.create(name="Dresses")
        jackets = Category.objects.create(name="Jackets")
        shoes = Category.objects.create(name="Shoes")
        Item.objects.create(name="Pink Satin Dress", color="pink", category=dresses)
        Item.objects.create(name="Blue Denim Jacket", color="blue", category=jackets)
        Item.objects.create(name="Pink Ballet Flats", color="pink", category=shoes)
        Item.objects.create(name="Black Ankle Boots", color="black", category=shoes)

    def get_items(self, query_string: str = ""):
        url = self.url("closet:item_list")
        self.assertEqual(
            url,
            "/closet/items/",
            f'The URL named "closet:item_list" is {url}, but it should be /closet/items/.',
        )
        response = self.client.get(url + query_string)
        self.assert_status(response, 200, f"GET {url}{query_string}")
        return response.content.decode()

    def assert_shows_exactly(self, body: str, expected: list[str], what: str) -> None:
        shown = [name for name in ALL_WEARABLE if name in body]
        self.assertEqual(
            shown,
            [name for name in ALL_WEARABLE if name in expected],
            f"For {what} the page should show {', '.join(expected) or 'no items'}, "
            f"but it shows {', '.join(shown) or 'no items'}.",
        )

    def test_01_item_list_shows_everything(self):
        """/closet/items/ lists every item, and empty filters change nothing"""
        self.assert_shows_exactly(self.get_items(), ALL_WEARABLE, "/closet/items/ with no filters")
        self.assert_shows_exactly(
            self.get_items("?color=&q="),
            ALL_WEARABLE,
            "?color=&q= (empty boxes mean no filter: only filter when the value is not empty)",
        )

    def test_02_filter_by_color(self):
        """?color=Pink shows only pink items, whatever the capital letters"""
        self.assert_shows_exactly(
            self.get_items("?color=Pink"),
            ["Pink Satin Dress", "Pink Ballet Flats"],
            "?color=Pink (tip: color__iexact ignores capital letters)",
        )

    def test_03_search_by_name(self):
        """?q=DRESS finds items whose name contains the text"""
        self.assert_shows_exactly(
            self.get_items("?q=DRESS"),
            ["Pink Satin Dress"],
            "?q=DRESS (tip: name__icontains)",
        )

    def test_04_search_matches_category_name(self):
        """?q=shoes also finds items in the Shoes category (a Q object with |)"""
        self.assert_shows_exactly(
            self.get_items("?q=shoes"),
            ["Pink Ballet Flats", "Black Ankle Boots"],
            "?q=shoes (match the item name OR its category's name: Q(...) | Q(category__name__icontains=...))",
        )

    def test_05_filters_combine(self):
        """?color=pink&q=flats applies both filters at once"""
        self.assert_shows_exactly(
            self.get_items("?color=pink&q=flats"),
            ["Pink Ballet Flats"],
            "?color=pink&q=flats (apply the color filter AND the search)",
        )

    def test_06_laundry_is_hidden(self):
        """Items in the laundry never show on the list"""
        Item = self.model("closet", "Item")
        self.require_fields(Item, "in_laundry")
        dress = Item.objects.get(name="Pink Satin Dress")
        dress.in_laundry = True
        dress.save()
        self.assert_shows_exactly(
            self.get_items(),
            ["Blue Denim Jacket", "Pink Ballet Flats", "Black Ankle Boots"],
            "a closet where the Pink Satin Dress is in the laundry (tip: .exclude(in_laundry=True))",
        )

    def test_07_nothing_matches(self):
        """When nothing matches, the page says "No items match" """
        body = self.get_items("?q=tiara")
        self.assertIn(
            "No items match",
            body,
            'Searching for "tiara" finds nothing, so the page should say "No items match". '
            "Try {% empty %} inside your {% for %} loop.",
        )
