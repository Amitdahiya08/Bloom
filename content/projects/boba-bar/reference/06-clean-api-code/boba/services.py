"""What Boba Bar does: the business rules. Takes clean data, never a request."""
from django.core.paginator import Page, Paginator
from django.db import transaction

from boba.models import Drink, Order, OrderItem
from boba.validation import ValidationFailed

PAGE_SIZE = 10


def drink_page(available: bool | None, q: str, page: int) -> Page:
    """One page of the menu, filtered and sorted by name."""
    drinks = Drink.objects.order_by("name")
    if available is not None:
        drinks = drinks.filter(is_available=available)
    if q:
        drinks = drinks.filter(name__icontains=q)
    paginator = Paginator(drinks, PAGE_SIZE)
    if page > paginator.num_pages:
        raise ValidationFailed("That page does not exist.", {"page": f"The last page is {paginator.num_pages}."})
    return paginator.page(page)


def create_drink(fields: dict) -> Drink:
    return Drink.objects.create(**fields)


def update_drink(drink: Drink, fields: dict) -> Drink:
    for name, value in fields.items():
        setattr(drink, name, value)
    drink.save()
    return drink


def delete_drink(drink: Drink) -> bool:
    """Delete a drink unless it is in past orders (receipts must keep their drinks). True if deleted."""
    if drink.order_items.exists():
        return False
    drink.delete()
    return True


@transaction.atomic
def place_order(customer_name: str, items: list[dict]) -> Order:
    """Save an order and all its lines, or nothing at all. Prices come from our database."""
    order = Order.objects.create(customer_name=customer_name)
    for item in items:
        drink, quantity = item["drink"], item["quantity"]
        OrderItem.objects.create(order=order, drink=drink, quantity=quantity, unit_price=drink.price)
    order.total = sum(item["drink"].price * item["quantity"] for item in items)
    order.save(update_fields=["total"])
    return order
