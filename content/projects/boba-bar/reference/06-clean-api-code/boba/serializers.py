"""Turning our objects into plain dicts that JsonResponse can send. The one place JSON shapes live."""
from django.core.paginator import Page

from boba.models import Drink, Order, OrderItem


def drink_to_dict(drink: Drink) -> dict:
    return {
        "id": drink.pk,
        "name": drink.name,
        "price": drink.price,
        "is_available": drink.is_available,
    }


def drink_page_to_dict(page: Page) -> dict:
    return {
        "drinks": [drink_to_dict(drink) for drink in page],
        "count": page.paginator.count,
        "page": page.number,
        "pages": page.paginator.num_pages,
    }


def order_item_to_dict(item: OrderItem) -> dict:
    return {
        "drink_id": item.drink_id,
        "drink_name": item.drink.name,
        "quantity": item.quantity,
        "unit_price": item.unit_price,
        "line_total": item.line_total,
    }


def order_to_dict(order: Order) -> dict:
    items = order.items.select_related("drink").order_by("pk")
    return {
        "id": order.pk,
        "customer_name": order.customer_name,
        "items": [order_item_to_dict(item) for item in items],
        "total": order.total,
        "created_at": order.created_at.isoformat(),
    }
