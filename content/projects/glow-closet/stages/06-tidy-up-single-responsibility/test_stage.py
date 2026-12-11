"""Stage 6 (quality): Single Responsibility. Business rules live in closet/services.py, views stay thin."""
import inspect
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from unittest import mock

from bloom_test import BloomTestCase

MAX_VIEW_LINES = 15
QUERY_WORDS_NOT_FOR_VIEWS = ["icontains", "iexact", "Q(", "in_laundry", ".exclude("]


class SingleResponsibilityTests(BloomTestCase):
    def setUp(self):
        Category = self.model("closet", "Category")
        self.Item = self.model("closet", "Item")
        self.require_fields(self.Item, "added_at", "in_laundry")
        dresses = Category.objects.create(name="Dresses")
        shoes = Category.objects.create(name="Shoes")
        base = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.dress = self.make_item("Pink Satin Dress", "pink", dresses, base)
        self.flats = self.make_item("Pink Ballet Flats", "pink", shoes, base + timedelta(days=2))
        self.boots = self.make_item("Black Ankle Boots", "black", shoes, base + timedelta(days=1))
        self.slip = self.make_item("Rose Slip Dress", "pink", dresses, base, in_laundry=True)

    def make_item(self, name, color, category, added_at, in_laundry=False):
        item = self.Item.objects.create(name=name, color=color, category=category, in_laundry=in_laundry)
        self.Item.objects.filter(pk=item.pk).update(added_at=added_at)  # fixed time, not the real clock
        return item

    def names(self, items) -> list[str]:
        return [item.name for item in items]

    def spy(self, func_name: str, where: str):
        """Wrap services.<func_name> so we can see if <where> calls it, however it was imported."""
        services = self.module("closet.services")
        real = self.attr("closet.services", func_name)
        calls = []

        def wrapper(*args, **kwargs):
            bound = inspect.signature(real).bind(*args, **kwargs)
            bound.apply_defaults()
            calls.append(dict(bound.arguments))
            return real(*args, **kwargs)

        stack = ExitStack()
        stack.enter_context(mock.patch.object(services, func_name, wrapper))
        user = self.module(where)
        if getattr(user, func_name, None) is real:  # "from closet.services import ..."
            stack.enter_context(mock.patch.object(user, func_name, wrapper))
        return stack, calls

    def test_01_filter_items_filters(self):
        """services.filter_items(color=, query=) filters, searches and skips the laundry"""
        filter_items = self.attr("closet.services", "filter_items")
        result = self.names(filter_items(color="PINK"))
        self.assertEqual(
            sorted(result),
            ["Pink Ballet Flats", "Pink Satin Dress"],
            f'filter_items(color="PINK") should give the two wearable pink items, but gave {result}. '
            "Move the exclude/filter code from your item_list view into this function.",
        )
        result = self.names(filter_items(query="shoes"))
        self.assertEqual(
            sorted(result),
            ["Black Ankle Boots", "Pink Ballet Flats"],
            f'filter_items(query="shoes") should search item names and category names, but gave {result}.',
        )

    def test_02_filter_items_sorts(self):
        """services.filter_items(sort=) orders by name or newest, and ignores unknown sorts"""
        filter_items = self.attr("closet.services", "filter_items")
        by_name = self.names(filter_items())
        self.assertEqual(
            by_name,
            ["Black Ankle Boots", "Pink Ballet Flats", "Pink Satin Dress"],
            f"filter_items() with no arguments should sort A to Z, but gave {by_name}.",
        )
        newest = self.names(filter_items(sort="newest"))
        self.assertEqual(
            newest,
            ["Pink Ballet Flats", "Black Ankle Boots", "Pink Satin Dress"],
            f'filter_items(sort="newest") should put the newest first, but gave {newest}.',
        )
        self.assertEqual(
            self.names(filter_items(sort="hack")),
            by_name,
            'filter_items(sort="hack") should fall back to name order instead of crashing.',
        )

    def test_03_outfit_problems(self):
        """services.outfit_problems(items) lists every broken outfit rule, or [] when all is well"""
        outfit_problems = self.attr("closet.services", "outfit_problems")
        good = outfit_problems([self.dress, self.flats])
        self.assertEqual(good, [], f"A dress and flats make a fine outfit, so expect [], but got {good}.")
        too_small = outfit_problems([self.dress])
        if not isinstance(too_small, list) or not any("at least two items" in p for p in too_small):
            self.fail(
                'outfit_problems([one item]) should return a list with a message saying "at least two '
                f'items", but returned {too_small!r}.'
            )
        dirty = outfit_problems([self.dress, self.slip])
        if not any("Rose Slip Dress" in p and "in the laundry" in p for p in dirty):
            self.fail(
                "outfit_problems() with an item in the laundry should return a message naming it, like "
                f'"Rose Slip Dress is in the laundry.", but returned {dirty!r}.'
            )

    def test_04_item_list_view_uses_the_service(self):
        """The /closet/items/ view gets its items from services.filter_items"""
        stack, calls = self.spy("filter_items", "closet.views")
        with stack:
            response = self.client.get("/closet/items/?color=pink&q=dress&sort=newest")
        self.assert_status(response, 200, "GET /closet/items/ after the tidy-up")
        if not calls:
            self.fail(
                "The item_list view did not call services.filter_items. Replace the query code in the "
                "view with one call to it."
            )
        args = calls[-1]
        expected = {"color": "pink", "query": "dress", "sort": "newest"}
        got = {key: args.get(key) for key in expected}
        self.assertEqual(
            got, expected, f"The view should pass the query string values to filter_items: expected {expected}, got {got}."
        )
        self.assert_contains_text(response, "Pink Satin Dress", "the filtered page")

    def test_05_views_hold_no_query_rules(self):
        """closet/views.py no longer builds item queries itself"""
        source = self.source_of("closet.views")
        found = [word for word in QUERY_WORDS_NOT_FOR_VIEWS if word in source]
        if found:
            self.fail(
                f"closet/views.py still contains {', '.join(found)}. That is business logic: it belongs "
                "in services.filter_items, and the view just calls it."
            )

    def test_06_outfit_form_uses_the_service(self):
        """OutfitForm checks its items with services.outfit_problems"""
        source = self.source_of("closet.forms")
        if "in_laundry" in source:
            self.fail(
                "closet/forms.py still checks in_laundry itself. Move the outfit rules into "
                "services.outfit_problems and call it from clean_items."
            )
        stack, calls = self.spy("outfit_problems", "closet.forms")
        with stack:
            response = self.client.post("/closet/outfits/new/", {"name": "Solo", "items": [self.dress.pk]})
        if not calls:
            self.fail("OutfitForm.clean_items did not call services.outfit_problems. Call it there.")
        self.assert_contains_text(response, "at least two items", "the form error")

    def test_07_views_are_short(self):
        """Every view in closet/views.py is at most 15 lines"""
        views = self.module("closet.views")
        too_long = []
        for name, func in inspect.getmembers(views, inspect.isfunction):
            if func.__module__ != views.__name__:
                continue
            lines = [line for line in inspect.getsourcelines(func)[0] if line.strip()]
            if len(lines) > MAX_VIEW_LINES:
                too_long.append(f"{name} ({len(lines)} lines)")
        if too_long:
            self.fail(
                f"These views are longer than {MAX_VIEW_LINES} lines: {', '.join(too_long)}. "
                "A thin view reads the request, calls a service and renders. Move the rest into services.py."
            )
