"""Stage 4: Orders with line items. POST /api/boba/orders/ and GET /api/boba/orders/<id>/."""
import json

from django.test import Client

from bloom_test import BloomTestCase

URL = "/api/boba/orders/"


class OrdersTests(BloomTestCase):
    def setUp(self):
        Drink = self.model("boba", "Drink")
        self.taro = Drink.objects.create(name="Taro Milk Tea", price=180)
        self.mango = Drink.objects.create(name="Mango Green Tea", price=150)
        self.sold_out = Drink.objects.create(name="Winter Melon Tea", price=160, is_available=False)

    def post_order(self, payload, client=None):
        return (client or self.client).post(URL, data=json.dumps(payload), content_type="application/json")

    def good_order(self) -> dict:
        return {
            "customer_name": "Mira",
            "items": [
                {"drink_id": self.taro.pk, "quantity": 2},
                {"drink_id": self.mango.pk, "quantity": 1},
            ],
        }

    def assert_rejected(self, payload, field: str, what: str) -> None:
        response = self.post_order(payload)
        self.assert_status(response, 400, what)
        body = self.json_body(response)
        details = body.get("details") if isinstance(body, dict) else None
        if not isinstance(details, dict) or field not in details:
            self.fail(f'For {what}, expected "details" to have a "{field}" key. The body was {body}.')
        Order = self.model("boba", "Order")
        self.assertEqual(
            Order.objects.count(), 0, f"For {what}, no order should be saved, but one was. Check everything before saving."
        )

    def test_01_models(self):
        """Order and OrderItem models exist with the fields from the brief"""
        self.require_fields(self.model("boba", "Order"), "customer_name", "total", "created_at", "items")
        self.require_fields(self.model("boba", "OrderItem"), "order", "drink", "quantity", "unit_price")

    def test_02_create_order(self):
        """A good order answers 201 with its items, line totals and total"""
        self.url("boba:order-list")
        response = self.post_order(self.good_order())
        self.assert_status(response, 201, "POST a valid order")
        body = self.json_body(response)
        if not isinstance(body, dict):
            self.fail(f"The 201 body should be the order as a JSON object. It was {body}.")
        for key in ["id", "customer_name", "items", "total", "created_at"]:
            if key not in body:
                self.fail(f'The order JSON needs the key "{key}". It has: {", ".join(body)}.')
        self.assertEqual(body["customer_name"], "Mira", f'customer_name should be "Mira", not {body["customer_name"]!r}.')
        items = body["items"]
        self.assertTrue(isinstance(items, list) and len(items) == 2, f'"items" should be a list of 2 lines. It was {items}.')
        first = {k: items[0].get(k) for k in ["drink_id", "drink_name", "quantity", "unit_price", "line_total"]}
        expected = {"drink_id": self.taro.pk, "drink_name": "Taro Milk Tea", "quantity": 2, "unit_price": 180, "line_total": 360}
        self.assertEqual(first, expected, f"The first line should be {expected}, but it was {items[0]}.")
        self.assertEqual(body["total"], 510, f"2 x 180 + 1 x 150 = 510, but the total was {body['total']!r}.")

    def test_03_client_prices_are_ignored(self):
        """Prices and totals sent by the client are ignored: the server works them out"""
        payload = self.good_order()
        payload["total"] = 1
        payload["items"][0]["unit_price"] = 1
        payload["items"][0]["price"] = 1
        body = self.json_body(self.post_order(payload))
        total = body.get("total") if isinstance(body, dict) else None
        self.assertEqual(
            total, 510,
            f"The client sent total 1 and price 1, and the order total came out as {total!r}. Never trust prices from "
            "the request: use drink.price from your database.",
        )
        Order = self.model("boba", "Order")
        order = Order.objects.first()
        self.assertEqual(order.total if order else None, 510, "The saved Order.total should be 510 too.")
        self.assertEqual(order.items.count() if order else 0, 2, "The saved order should have 2 OrderItem rows.")

    def test_04_price_is_kept_at_order_time(self):
        """An order keeps the price it was sold at, even if the menu price changes later"""
        order_id = self.json_body(self.post_order(self.good_order())).get("id")
        self.taro.price = 999
        self.taro.save()
        response = self.client.get(f"{URL}{order_id}/")
        self.assert_status(response, 200, f"GET {URL}{order_id}/")
        body = self.json_body(response)
        self.assertEqual(
            body.get("total"), 510,
            "After the menu price changed, the old order's total changed too. Save unit_price on each OrderItem "
            "when the order is placed, and compute from that.",
        )

    def test_05_bad_orders_are_400_and_save_nothing(self):
        """Bad orders get 400 with details, and nothing is saved"""
        self.assert_rejected({"items": [{"drink_id": self.taro.pk, "quantity": 1}]}, "customer_name", "an order with no customer_name")
        self.assert_rejected({"customer_name": "Mira", "items": []}, "items", "an order with no items")
        good_then_bad = {"customer_name": "Mira", "items": [{"drink_id": self.taro.pk, "quantity": 1}, {"drink_id": 999999, "quantity": 1}]}
        self.assert_rejected(good_then_bad, "items", "an order whose second drink does not exist")
        self.assert_rejected({"customer_name": "Mira", "items": [{"drink_id": self.taro.pk, "quantity": 0}]}, "items", "quantity 0")
        self.assert_rejected({"customer_name": "Mira", "items": [{"drink_id": self.sold_out.pk, "quantity": 1}]}, "items", "a drink that is not available")

    def test_06_order_detail(self):
        """GET /api/boba/orders/<id>/ returns the order, and an unknown id gets a JSON 404"""
        order_id = self.json_body(self.post_order(self.good_order())).get("id")
        self.assertEqual(self.url("boba:order-detail", pk=order_id), f"{URL}{order_id}/", 'Use "orders/<int:pk>/" for boba:order-detail.')
        body = self.json_body(self.client.get(f"{URL}{order_id}/"))
        self.assertEqual(body.get("id") if isinstance(body, dict) else None, order_id, f"GET should return order {order_id}. It returned {body}.")
        missing = self.client.get(f"{URL}999999/")
        self.assert_status(missing, 404, "an order that does not exist")
        self.assertIn("error", self.json_body(missing) or {}, 'The 404 should be JSON with an "error" key.')

    def test_07_ordered_drink_cannot_be_deleted(self):
        """Deleting a drink that is in an order answers 409 Conflict and keeps the drink"""
        self.post_order(self.good_order())
        response = self.client.delete(f"/api/boba/drinks/{self.taro.pk}/")
        if response.status_code == 500:
            self.fail(
                "Deleting an ordered drink crashed with 500 (ProtectedError). Before drink.delete(), check "
                "drink.order_items.exists() and answer 409 with your JSON error instead."
            )
        self.assert_status(response, 409, "deleting a drink that is in an order")
        body = self.json_body(response)
        self.assertIsInstance(body.get("error") if isinstance(body, dict) else None, str, 'The 409 should be JSON with an "error" message.')
        Drink = self.model("boba", "Drink")
        self.assertTrue(Drink.objects.filter(pk=self.taro.pk).exists(), "The ordered drink must still exist after a refused DELETE.")

    def test_08_works_without_a_csrf_token(self):
        """Placing an order works without a CSRF token (csrf_exempt)"""
        response = self.post_order(self.good_order(), client=Client(enforce_csrf_checks=True))
        if response.status_code == 403:
            self.fail("Placing an order was refused with 403 (no CSRF token). Put @csrf_exempt above your order list view.")
        self.assert_status(response, 201, "POST an order without a CSRF token")
