"""Stage 1: Your first JSON endpoint. GET /api/boba/drinks/ lists the menu as JSON."""
from bloom_test import BloomTestCase


class FirstJsonEndpointTests(BloomTestCase):
    def make_drink(self, name: str, price: int, is_available: bool = True):
        Drink = self.model("boba", "Drink")
        return Drink.objects.create(name=name, price=price, is_available=is_available)

    def test_01_app_is_installed(self):
        """The boba app is switched on in INSTALLED_APPS"""
        self.require_app("boba")

    def test_02_drink_model(self):
        """A Drink model exists with name, price and is_available"""
        Drink = self.model("boba", "Drink")
        self.require_fields(Drink, "name", "price", "is_available")
        drink = Drink.objects.create(name="Taro Milk Tea", price=180)
        self.assertTrue(
            drink.is_available,
            "A new drink should be available unless you say otherwise. Give is_available default=True.",
        )

    def test_03_url_exists(self):
        """The drink list answers at /api/boba/drinks/"""
        url = self.url("boba:drink-list")
        self.assertEqual(
            url,
            "/api/boba/drinks/",
            f'The URL named "boba:drink-list" is {url}, but it should be /api/boba/drinks/. '
            'Check path("api/boba/", ...) in studio/urls.py and path("drinks/", ...) in boba/urls.py.',
        )

    def test_04_empty_menu_is_json(self):
        """With no drinks yet, it returns 200 and {"drinks": []}"""
        response = self.client.get("/api/boba/drinks/")
        self.assert_status(response, 200, "GET /api/boba/drinks/")
        body = self.json_body(response)
        self.assertIsInstance(
            body, dict, 'The response should be a JSON object like {"drinks": [...]}, not a bare list.'
        )
        self.assertEqual(
            body.get("drinks"),
            [],
            f'With an empty menu the body should be {{"drinks": []}}, but it was {body}.',
        )

    def test_05_drinks_have_the_right_shape(self):
        """Each drink in the list has id, name, price (a number) and is_available"""
        drink = self.make_drink("Taro Milk Tea", 180)
        body = self.json_body(self.client.get("/api/boba/drinks/"))
        drinks = body.get("drinks") if isinstance(body, dict) else None
        if not drinks:
            self.fail(f'Expected one drink inside "drinks", but the body was {body}.')
        item = drinks[0]
        expected = {"id": drink.pk, "name": "Taro Milk Tea", "price": 180, "is_available": True}
        for key, value in expected.items():
            if key not in item:
                self.fail(f'Each drink needs the key "{key}". Yours has: {", ".join(item) or "nothing"}.')
            self.assertEqual(
                item[key],
                value,
                f'Expected "{key}" to be {value!r}, but it was {item[key]!r}. '
                "Prices are whole numbers (180), not text (\"180\").",
            )

    def test_06_sorted_by_name(self):
        """Drinks come sorted by name, A to Z, like a menu"""
        for name in ["Mango Green Tea", "Brown Sugar Boba", "Lychee Jelly Tea"]:
            self.make_drink(name, 150)
        body = self.json_body(self.client.get("/api/boba/drinks/"))
        names = [d.get("name") for d in body.get("drinks", [])]
        self.assertEqual(
            names,
            ["Brown Sugar Boba", "Lychee Jelly Tea", "Mango Green Tea"],
            f"Expected the drinks sorted by name, but got {names}. Try .order_by(\"name\").",
        )
