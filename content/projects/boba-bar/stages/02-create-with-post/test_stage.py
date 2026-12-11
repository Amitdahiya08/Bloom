"""Stage 2: Create with POST. POST /api/boba/drinks/ adds a drink, or explains what is wrong."""
import json

from django.test import Client

from bloom_test import BloomTestCase

URL = "/api/boba/drinks/"


class CreateWithPostTests(BloomTestCase):
    def post_json(self, payload, client=None):
        body = payload if isinstance(payload, str) else json.dumps(payload)
        return (client or self.client).post(URL, data=body, content_type="application/json")

    def assert_error_shape(self, response, what: str) -> dict:
        self.assert_status(response, 400, what)
        body = self.json_body(response)
        if not isinstance(body, dict) or not isinstance(body.get("error"), str):
            self.fail(f'A 400 response should look like {{"error": "...", "details": {{...}}}}, but it was {body}.')
        if not isinstance(body.get("details"), dict):
            self.fail(f'"details" should be a JSON object (a dict), even if empty. It was {body.get("details")!r}.')
        return body

    def test_01_create_returns_201(self):
        """A good POST creates the drink and answers 201 with the new drink"""
        response = self.post_json({"name": "Taro Milk Tea", "price": 180})
        self.assert_status(response, 201, "POST a valid drink")
        body = self.json_body(response)
        Drink = self.model("boba", "Drink")
        drink = Drink.objects.filter(name="Taro Milk Tea").first()
        if drink is None:
            self.fail("The response said 201, but no Taro Milk Tea was saved. Did you call Drink.objects.create(...)?")
        self.assertEqual(
            body,
            {"id": drink.pk, "name": "Taro Milk Tea", "price": 180, "is_available": True},
            f"The 201 body should be the new drink, in the same shape as the list. It was {body}.",
        )

    def test_02_is_available_can_be_sent(self):
        """is_available is optional: it defaults to true, and false is saved when sent"""
        self.post_json({"name": "Seasonal Peach Tea", "price": 200, "is_available": False})
        Drink = self.model("boba", "Drink")
        drink = Drink.objects.filter(name="Seasonal Peach Tea").first()
        if drink is None:
            self.fail("POSTing a drink with is_available false did not save it.")
        self.assertFalse(drink.is_available, 'Sending "is_available": false should save the drink as not available.')

    def test_03_bad_json_is_400(self):
        """A body that is not JSON gets 400 with an error, not a crash"""
        self.assert_error_shape(self.post_json("this is not json"), "a body that is not JSON")

    def test_04_missing_name_is_400(self):
        """A drink with no name gets 400 and details mention "name"""
        body = self.assert_error_shape(self.post_json({"price": 150}), "a drink with no name")
        self.assertIn("name", body["details"], f'"details" should have a "name" key. It was {body["details"]}.')

    def test_05_bad_price_is_400(self):
        """A price that is text, zero or negative gets 400 and nothing is saved"""
        for price in ["180", 0, -5]:
            body = self.assert_error_shape(
                self.post_json({"name": "Oops Tea", "price": price}), f"price {price!r}"
            )
            self.assertIn("price", body["details"], f'For price {price!r}, "details" should have a "price" key.')
        Drink = self.model("boba", "Drink")
        self.assertEqual(Drink.objects.count(), 0, "Invalid drinks must not be saved. Check before you create.")

    def test_06_duplicate_name_is_400(self):
        """A second drink with the same name gets 400, not a 500 crash"""
        self.post_json({"name": "Brown Sugar Boba", "price": 190})
        body = self.assert_error_shape(
            self.post_json({"name": "Brown Sugar Boba", "price": 190}), "a duplicate name"
        )
        self.assertIn("name", body["details"], '"details" should say what is wrong with "name".')

    def test_07_works_without_a_csrf_token(self):
        """POST works from outside a browser form (the view is csrf_exempt)"""
        strict = Client(enforce_csrf_checks=True)
        response = self.post_json({"name": "Matcha Latte", "price": 210}, client=strict)
        if response.status_code == 403:
            self.fail(
                "Django refused the POST with 403 because there was no CSRF token. An API called by curl "
                "or an app has no token: put @csrf_exempt above your drink list view."
            )
        self.assert_status(response, 201, "POST without a CSRF token")
