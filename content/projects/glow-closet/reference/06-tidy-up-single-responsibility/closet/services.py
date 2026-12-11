"""
The closet's business logic: the rules of YOUR app, in plain functions.

Views handle the web (read the request, render a page). Forms turn form input
into Python values. Everything that would still be true if the closet were a
phone app or an API lives here, in one place.
"""
from collections.abc import Iterable

from django.db.models import Q, QuerySet

from closet.models import Item

MIN_OUTFIT_ITEMS = 2
# What a visitor may ask for in ?sort= mapped to a real ordering. id breaks ties.
SORT_ORDERS = {
    "name": ["name", "id"],
    "newest": ["-added_at", "-id"],
}
DEFAULT_SORT = "name"


def filter_items(color: str = "", query: str = "", sort: str = DEFAULT_SORT) -> QuerySet[Item]:
    """Wearable items (not in the laundry), filtered by color and search text, in a safe order."""
    items = Item.objects.exclude(in_laundry=True)
    if color:
        items = items.filter(color__iexact=color)
    if query:
        items = items.filter(Q(name__icontains=query) | Q(category__name__icontains=query))
    return items.order_by(*SORT_ORDERS.get(sort, SORT_ORDERS[DEFAULT_SORT]))


def outfit_problems(items: Iterable[Item]) -> list[str]:
    """Every reason these items cannot make an outfit. An empty list means the outfit is fine."""
    items = list(items)
    problems = []
    if len(items) < MIN_OUTFIT_ITEMS:
        problems.append("An outfit needs at least two items.")
    problems += [f"{item.name} is in the laundry. Pick something clean." for item in items if item.in_laundry]
    return problems
