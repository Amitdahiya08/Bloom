"""Stage 3: One drink. GET, PATCH and DELETE on /api/boba/drinks/<id>/."""
import json

from django.test import Client

from bloom_test import BloomTestCase


class OneDrinkTests(BloomTestCase):
    def setUp(self):
        Drink = self.model("boba", "Drink")
        self.drink = Drink.objects.create(name="Taro Milk Tea", price=180)
        self.path = f"/api/boba/drinks/{self.drink.pk}/"

    def patch_json(self, payload, client=None):
        return (client or self.client).patch(self.path, data=json.dumps(payload), content_type="application/json")

    def test_01_url_exists(self):
        """One drink answers at /api/boba/drinks/<id>/ (URL name boba:drink-detail)"""
        url = self.url("boba:drink-detail", pk=self.drink.pk)
        self.assertEqual(
            url, self.path, f'The URL named "boba:drink-detail" is {url}, but it should be {self.path}. Use "drinks/<int:pk>/".'
        )

    def test_02_get_one(self):
        """GET returns 200 with that one drink"""
        response = self.client.get(self.path)
        self.assert_status(response, 200, f"GET {self.path}")
        body = self.json_body(response)
        self.assertEqual(
            body,
            {"id": self.drink.pk, "name": "Taro Milk Tea", "price": 180, "is_available": True},
            f"GET should return the drink in the same shape as the list. It returned {body}.",
        )

    def test_03_missing_drink_is_json_404(self):
        """A drink that does not exist gets 404 with a JSON error, not an HTML page"""
        response = self.client.get("/api/boba/drinks/999999/")
        self.assert_status(response, 404, "GET a drink that does not exist")
        if "json" not in response.get("Content-Type", ""):
            self.fail(
                "The 404 came back as an HTML page. get_object_or_404 makes HTML pages; for an API, look the "
                'drink up yourself and return JsonResponse({"error": ..., "details": {}}, status=404).'
            )
        body = self.json_body(response)
        self.assertIsInstance(body.get("error") if isinstance(body, dict) else None, str, f'The 404 body needs an "error" message. It was {body}.')

    def test_04_patch_changes_only_what_was_sent(self):
        """PATCH with only a price changes the price and keeps the name"""
        response = self.patch_json({"price": 200})
        self.assert_status(response, 200, "PATCH with a new price")
        self.drink.refresh_from_db()
        self.assertEqual(self.drink.price, 200, "After PATCH {\"price\": 200} the saved price should be 200.")
        self.assertEqual(
            self.drink.name, "Taro Milk Tea", "PATCH must leave fields it was not sent alone, but the name changed."
        )
        body = self.json_body(response)
        self.assertEqual(body.get("price") if isinstance(body, dict) else None, 200, f"PATCH should answer with the updated drink. It answered {body}.")

    def test_05_bad_patch_is_400(self):
        """PATCH with a bad price gets 400 and changes nothing"""
        response = self.patch_json({"price": -1})
        self.assert_status(response, 400, "PATCH with price -1")
        body = self.json_body(response)
        details = body.get("details") if isinstance(body, dict) else None
        self.assertTrue(isinstance(details, dict) and "price" in details, f'"details" should mention "price". The body was {body}.')
        self.drink.refresh_from_db()
        self.assertEqual(self.drink.price, 180, "A rejected PATCH must not change the saved drink.")

    def test_06_delete_then_gone(self):
        """DELETE answers 204 with no body, and a second DELETE gets 404"""
        response = self.client.delete(self.path)
        self.assert_status(response, 204, f"DELETE {self.path}")
        self.assertEqual(response.content, b"", "A 204 response has an empty body. Return HttpResponse(status=204).")
        Drink = self.model("boba", "Drink")
        self.assertFalse(Drink.objects.filter(pk=self.drink.pk).exists(), "After DELETE the drink should be gone.")
        self.assert_status(self.client.delete(self.path), 404, "deleting the same drink a second time")

    def test_07_works_without_a_csrf_token(self):
        """PATCH and DELETE work without a CSRF token (csrf_exempt)"""
        strict = Client(enforce_csrf_checks=True)
        response = self.patch_json({"is_available": False}, client=strict)
        if response.status_code == 403:
            self.fail("PATCH was refused with 403 (no CSRF token). Put @csrf_exempt above your drink detail view.")
        self.assert_status(response, 200, "PATCH without a CSRF token")
        self.assert_status(strict.delete(self.path), 204, "DELETE without a CSRF token")
