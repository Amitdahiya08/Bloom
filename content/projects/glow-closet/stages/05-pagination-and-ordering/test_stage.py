"""Stage 5: Pagination and ordering. /closet/items/ shows 10 items per page, sorted safely."""
import re
from datetime import datetime, timedelta, timezone

from bloom_test import BloomTestCase

LOOK = re.compile(r"Look \d\d")
BASE = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)


def hours_after_base(n: int) -> int:
    """A fixed shuffle, so "newest first" is different from both name order and creation order."""
    return (n * 7) % 25


class PaginationTests(BloomTestCase):
    def setUp(self):
        Category = self.model("closet", "Category")
        Item = self.model("closet", "Item")
        self.require_fields(Item, "added_at")
        dresses = Category.objects.create(name="Dresses")
        for n in range(1, 26):
            item = Item.objects.create(
                name=f"Look {n:02d}", color="pink" if n % 2 else "blue", category=dresses
            )
            # Set added_at by hand so the test never depends on the real clock.
            Item.objects.filter(pk=item.pk).update(added_at=BASE + timedelta(hours=hours_after_base(n)))

    def page(self, query_string: str = ""):
        response = self.client.get("/closet/items/" + query_string)
        self.assert_status(response, 200, f"GET /closet/items/{query_string}")
        body = response.content.decode()
        looks = list(dict.fromkeys(LOOK.findall(body)))  # in the order they appear, no repeats
        return looks, " ".join(body.split())

    def assert_page_label(self, text: str, label: str, what: str) -> None:
        if label not in text:
            self.fail(f'{what} should say "{label}" (use page_obj.number and page_obj.paginator.num_pages).')

    def test_01_ten_per_page(self):
        """With 25 items, the first page shows 10 and says "Page 1 of 3" """
        looks, text = self.page()
        self.assertEqual(
            len(looks),
            10,
            f"Page 1 should show 10 items, but it shows {len(looks)}. Use Paginator(items, 10) and "
            "loop over page_obj in the template.",
        )
        self.assert_page_label(text, "Page 1 of 3", "The first page")

    def test_02_last_page(self):
        """?page=3 shows the last 5 items"""
        looks, text = self.page("?page=3")
        self.assertEqual(
            looks,
            [f"Look {n:02d}" for n in range(21, 26)],
            f"Page 3 (sorted by name) should show Look 21 to Look 25, but it shows {looks}.",
        )
        self.assert_page_label(text, "Page 3 of 3", "Page 3")

    def test_03_bad_page_numbers_are_safe(self):
        """?page=99 shows the last page and ?page=abc the first, never an error"""
        looks, text = self.page("?page=99")
        self.assert_page_label(text, "Page 3 of 3", "?page=99 (paginator.get_page() handles this for you)")
        looks, text = self.page("?page=abc")
        self.assert_page_label(text, "Page 1 of 3", "?page=abc (paginator.get_page() handles this for you)")

    def test_04_sorted_by_name_by_default(self):
        """Without ?sort, items come A to Z by name"""
        looks, _ = self.page()
        expected = [f"Look {n:02d}" for n in range(1, 11)]
        self.assertEqual(looks, expected, f"Page 1 should be {expected} in that order, but it is {looks}.")

    def test_05_newest_first(self):
        """?sort=newest puts the most recently added items first"""
        newest = sorted(range(1, 26), key=hours_after_base, reverse=True)
        expected = [f"Look {n:02d}" for n in newest[:10]]
        looks, _ = self.page("?sort=newest")
        self.assertEqual(
            looks,
            expected,
            f"With ?sort=newest page 1 should be {expected}, but it is {looks}. "
            'Order by "-added_at" (the minus means newest first).',
        )

    def test_06_unknown_sort_is_safe(self):
        """?sort=anything-else falls back to A to Z instead of crashing"""
        looks, _ = self.page("?sort=hack")
        self.assertEqual(
            looks[:3],
            ["Look 01", "Look 02", "Look 03"],
            "An unknown ?sort value should fall back to name order. Never pass the visitor's text "
            "straight into order_by(): check it against the sort options you allow.",
        )

    def test_07_filters_work_with_pages(self):
        """?color=pink&page=2 shows page 2 of the pink items only"""
        looks, text = self.page("?color=pink&page=2")
        expected = [f"Look {n:02d}" for n in (21, 23, 25)]
        self.assertEqual(
            looks,
            expected,
            f"13 items are pink, so page 2 should show {expected}, but it shows {looks}. "
            "Filter first, then paginate the filtered items.",
        )
        self.assert_page_label(text, "Page 2 of 2", "Page 2 of the pink items")
