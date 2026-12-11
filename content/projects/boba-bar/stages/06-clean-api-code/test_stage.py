"""Stage 6 (quality): Clean API code. Validation, serialisation and saving live in their own files."""
import inspect

from bloom_test import BloomTestCase


class CleanApiCodeTests(BloomTestCase):
    def setUp(self):
        Drink = self.model("boba", "Drink")
        self.taro = Drink.objects.create(name="Taro Milk Tea", price=180)
        self.mango = Drink.objects.create(name="Mango Green Tea", price=150)

    def expect_validation_failed(self, func, *args, field: str, what: str, **kwargs) -> None:
        ValidationFailed = self.attr("boba.validation", "ValidationFailed")
        try:
            func(*args, **kwargs)
        except ValidationFailed as problem:
            details = getattr(problem, "details", None)
            if not isinstance(details, dict) or field not in details:
                self.fail(f'For {what}, ValidationFailed.details should be a dict with a "{field}" key. It was {details!r}.')
            if not isinstance(getattr(problem, "message", None), str):
                self.fail("ValidationFailed needs a .message (a short sentence) as well as .details.")
            return
        self.fail(f"For {what}, {func.__name__} should raise ValidationFailed, but it did not.")

    def test_01_serializers(self):
        """boba/serializers.py has drink_to_dict and order_to_dict"""
        drink_to_dict = self.attr("boba.serializers", "drink_to_dict")
        self.attr("boba.serializers", "order_to_dict")
        expected = {"id": self.taro.pk, "name": "Taro Milk Tea", "price": 180, "is_available": True}
        self.assertEqual(drink_to_dict(self.taro), expected, f"drink_to_dict(drink) should return {expected}.")

    def test_02_validate_drink(self):
        """validate_drink returns clean fields, or raises ValidationFailed with details"""
        validate_drink = self.attr("boba.validation", "validate_drink")
        cleaned = validate_drink({"name": "  Lychee Tea ", "price": 170})
        if not isinstance(cleaned, dict) or cleaned.get("price") != 170 or cleaned.get("name") != "Lychee Tea":
            self.fail(f'validate_drink({{"name": "  Lychee Tea ", "price": 170}}) should return the clean fields (name stripped). It returned {cleaned!r}.')
        self.expect_validation_failed(validate_drink, {"name": "Lychee Tea", "price": "170"}, field="price", what='price "170" (text)')
        self.expect_validation_failed(validate_drink, {"price": 170}, field="name", what="a drink with no name")
        partial = validate_drink({"price": 200}, partial=True)
        self.assertEqual(
            partial.get("price") if isinstance(partial, dict) else None, 200,
            "validate_drink(data, partial=True) is for PATCH: only the fields that were sent are checked and returned.",
        )

    def test_03_validate_order(self):
        """validate_order returns customer_name and items with real Drink objects"""
        validate_order = self.attr("boba.validation", "validate_order")
        cleaned = validate_order({"customer_name": "Mira", "items": [{"drink_id": self.taro.pk, "quantity": 2, "unit_price": 1}]})
        items = cleaned.get("items") if isinstance(cleaned, dict) else None
        if cleaned.get("customer_name") != "Mira" or not items:
            self.fail(f'validate_order should return {{"customer_name": "Mira", "items": [...]}}. It returned {cleaned!r}.')
        self.assertEqual(
            (items[0].get("drink"), items[0].get("quantity")), (self.taro, 2),
            f'Each cleaned item should be {{"drink": <the Drink>, "quantity": 2}}. The first was {items[0]!r}.',
        )
        self.expect_validation_failed(validate_order, {"customer_name": "Mira", "items": [{"drink_id": 999999, "quantity": 1}]}, field="items", what="an unknown drink id")

    def test_04_place_order(self):
        """services.place_order saves the order with the server's prices"""
        place_order = self.attr("boba.services", "place_order")
        order = place_order("Mira", [{"drink": self.taro, "quantity": 2}, {"drink": self.mango, "quantity": 1}])
        Order = self.model("boba", "Order")
        saved = Order.objects.filter(pk=getattr(order, "pk", None)).first()
        if saved is None:
            self.fail("place_order(customer_name, items) should save and return the Order.")
        self.assertEqual(saved.total, 510, f"2 x 180 + 1 x 150 = 510, but the saved total was {saved.total}.")
        self.assertEqual(saved.items.count(), 2, "place_order should save one OrderItem per item.")

    def test_05_place_order_is_all_or_nothing(self):
        """If saving one line fails, place_order saves nothing (transaction.atomic)"""
        place_order = self.attr("boba.services", "place_order")
        Drink, Order = self.model("boba", "Drink"), self.model("boba", "Order")
        never_saved = Drink(name="Ghost Tea", price=100)  # not in the database, so its line cannot be saved
        try:
            place_order("Mira", [{"drink": self.taro, "quantity": 1}, {"drink": never_saved, "quantity": 1}])
        except Exception:  # noqa: BLE001  (we only care what was left in the database)
            pass
        self.assertEqual(
            Order.objects.count(), 0,
            "The second line failed, but an Order was left in the database. Wrap place_order in transaction.atomic "
            "(as a decorator or a with block) so the order and its lines are saved together or not at all.",
        )

    def test_06_views_only_orchestrate(self):
        """views.py only orchestrates: no JSON parsing, type checks or saving in it"""
        source = self.source_of("boba.views")
        rules = [
            ("json.loads", "Reading the body belongs in boba/validation.py (read_json)."),
            ("isinstance(", "Type checks belong in boba/validation.py."),
            (".objects.create(", "Saving belongs in boba/services.py."),
            ("transaction", "transaction.atomic belongs in boba/services.py (place_order)."),
        ]
        for text, where in rules:
            if text in source:
                self.fail(f'boba/views.py still contains "{text}". {where} Then call it from the view.')
        for name in ["validate_drink", "validate_order", "drink_to_dict", "order_to_dict", "place_order"]:
            if name not in source:
                self.fail(f"boba/views.py never mentions {name}. The views should call it instead of doing that work themselves.")

    def test_07_views_are_short(self):
        """Every function in views.py is 15 lines or fewer"""
        views = self.module("boba.views")
        for name, func in inspect.getmembers(views, inspect.isfunction):
            func = inspect.unwrap(func)
            if func.__module__ != views.__name__:
                continue
            length = len(inspect.getsource(func).strip().splitlines())
            if length > 15:
                self.fail(
                    f"{name} in boba/views.py is {length} lines long (counting decorators). A view that only "
                    "orchestrates fits in 15: move checks to validation.py, dict-building to serializers.py, "
                    "saving to services.py."
                )
