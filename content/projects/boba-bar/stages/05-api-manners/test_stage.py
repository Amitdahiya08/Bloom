"""Stage 5: API design manners. Filters, pagination and the same JSON error shape everywhere."""
from bloom_test import BloomTestCase

URL = "/api/boba/drinks/"


class ApiMannersTests(BloomTestCase):
    def setUp(self):
        Drink = self.model("boba", "Drink")
        # 12 drinks: Tea 01 .. Tea 12. Every third one is sold out (03, 06, 09, 12).
        for n in range(1, 13):
            Drink.objects.create(name=f"Tea {n:02d}", price=100 + n, is_available=(n % 3 != 0))
        Drink.objects.filter(name="Tea 05").update(name="Taro Tea 05")

    def get_json(self, query: str = "") -> dict:
        response = self.client.get(URL + query)
        self.assert_status(response, 200, f"GET {URL}{query}")
        body = self.json_body(response)
        if not isinstance(body, dict):
            self.fail(f"Expected a JSON object, got {body}.")
        return body

    def assert_json_error(self, response, status: int, what: str) -> dict:
        self.assert_status(response, status, what)
        body = self.json_body(response)
        if not isinstance(body, dict) or not isinstance(body.get("error"), str) or not isinstance(body.get("details"), dict):
            self.fail(
                f'For {what}, the error should use your usual shape {{"error": "...", "details": {{...}}}}. '
                f"It was {body}."
            )
        return body

    def test_01_first_page_has_ten(self):
        """The list is paginated: 10 drinks per page, with count, page and pages"""
        body = self.get_json()
        meta = {k: body.get(k) for k in ["count", "page", "pages"]}
        self.assertEqual(meta, {"count": 12, "page": 1, "pages": 2}, f"With 12 drinks, expected count 12, page 1, pages 2. Got {meta}.")
        self.assertEqual(len(body.get("drinks", [])), 10, f'Page 1 should hold 10 drinks. It held {len(body.get("drinks", []))}.')

    def test_02_second_page(self):
        """?page=2 returns the last 2 drinks"""
        body = self.get_json("?page=2")
        names = [d.get("name") for d in body.get("drinks", [])]
        self.assertEqual(names, ["Tea 11", "Tea 12"], f"Page 2 should be Tea 11 and Tea 12 (sorted by name). Got {names}.")

    def test_03_bad_page_is_400(self):
        """?page=abc and a page past the end get 400 with a JSON error"""
        for query in ["?page=abc", "?page=9", "?page=0"]:
            body = self.assert_json_error(self.client.get(URL + query), 400, f"GET {URL}{query}")
            self.assertIn("page", body["details"], f'For {query}, "details" should have a "page" key.')

    def test_04_filter_available(self):
        """?available=true shows only available drinks, and ?available=maybe is 400"""
        body = self.get_json("?available=true")
        flags = {d.get("is_available") for d in body.get("drinks", [])}
        self.assertEqual(
            (body.get("count"), flags), (8, {True}),
            f"8 of the 12 drinks are available. Got count {body.get('count')} with is_available values {flags}.",
        )
        self.assertEqual(self.get_json("?available=false").get("count"), 4, "?available=false should find the 4 sold-out drinks.")
        self.assert_json_error(self.client.get(URL + "?available=maybe"), 400, "?available=maybe")

    def test_05_search(self):
        """?q=taro finds drinks whose name contains "taro", any case"""
        body = self.get_json("?q=taro")
        names = [d.get("name") for d in body.get("drinks", [])]
        self.assertEqual(names, ["Taro Tea 05"], f'?q=taro should find only "Taro Tea 05". Got {names}. Try name__icontains.')

    def test_06_wrong_method_is_json_405(self):
        """A method a URL does not support gets 405 as JSON, with an Allow header"""
        Drink = self.model("boba", "Drink")
        drink_id = Drink.objects.first().pk
        order_id = self.model("boba", "Order").objects.create(customer_name="Mira").pk
        cases = [
            ("put", URL, "PUT /api/boba/drinks/"),
            ("put", f"{URL}{drink_id}/", "PUT /api/boba/drinks/<id>/"),
            ("get", "/api/boba/orders/", "GET /api/boba/orders/"),
            ("delete", f"/api/boba/orders/{order_id}/", "DELETE /api/boba/orders/<id>/"),
        ]
        for method, path, what in cases:
            response = getattr(self.client, method)(path)
            self.assert_json_error(response, 405, what)
            if not response.get("Allow"):
                self.fail(f'For {what}, a 405 must say which methods are allowed in the "Allow" header, e.g. "GET, POST".')
