import json

from django.core.paginator import Paginator
from django.db import transaction
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from boba.models import Drink, Order, OrderItem

MAX_QUANTITY = 20
PAGE_SIZE = 10


def drink_to_dict(drink: Drink) -> dict:
    """The JSON shape of one drink. Every endpoint uses this, so they all agree."""
    return {
        "id": drink.pk,
        "name": drink.name,
        "price": drink.price,
        "is_available": drink.is_available,
    }


def order_to_dict(order: Order) -> dict:
    items = order.items.select_related("drink").order_by("pk")
    return {
        "id": order.pk,
        "customer_name": order.customer_name,
        "items": [
            {
                "drink_id": item.drink_id,
                "drink_name": item.drink.name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "line_total": item.line_total,
            }
            for item in items
        ],
        "total": order.total,
        "created_at": order.created_at.isoformat(),
    }


def error_response(message: str, details: dict | None = None, status: int = 400) -> JsonResponse:
    """Every error looks the same: {"error": "...", "details": {...}}."""
    return JsonResponse({"error": message, "details": details or {}}, status=status)


def method_not_allowed(request: HttpRequest, allowed: list[str]) -> JsonResponse:
    """405 in the same JSON shape as every other error, plus the Allow header HTTP asks for."""
    response = error_response(f"{request.method} is not allowed here.", {"allowed": allowed}, status=405)
    response["Allow"] = ", ".join(allowed)
    return response


def drink_errors(data: dict, partial: bool = False, current: Drink | None = None) -> dict[str, str]:
    """Check drink fields. partial=True (PATCH) checks only the fields that were sent."""
    errors: dict[str, str] = {}
    if not partial or "name" in data:
        name = data.get("name")
        others = Drink.objects.exclude(pk=current.pk) if current else Drink.objects.all()
        if not isinstance(name, str) or not name.strip():
            errors["name"] = "Give the drink a name."
        elif len(name.strip()) > 80:
            errors["name"] = "Keep the name to 80 characters or fewer."
        elif others.filter(name__iexact=name.strip()).exists():
            errors["name"] = "A drink with this name is already on the menu."
    if not partial or "price" in data:
        price = data.get("price")
        if isinstance(price, bool) or not isinstance(price, int) or price < 1:
            errors["price"] = "Price must be a whole number of rupees, 1 or more."
    if "is_available" in data and not isinstance(data["is_available"], bool):
        errors["is_available"] = "is_available must be true or false."
    return errors


def read_json(request: HttpRequest) -> dict | None:
    """The request body as a dict, or None when it is not a JSON object."""
    try:
        data = json.loads(request.body)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def list_drinks(request: HttpRequest) -> JsonResponse:
    """GET /api/boba/drinks/?available=true&q=taro&page=2"""
    drinks = Drink.objects.order_by("name")
    available = request.GET.get("available")
    if available is not None:
        if available not in ("true", "false"):
            return error_response("Unknown filter value.", {"available": "Use true or false."})
        drinks = drinks.filter(is_available=(available == "true"))
    search = request.GET.get("q", "").strip()
    if search:
        drinks = drinks.filter(name__icontains=search)
    paginator = Paginator(drinks, PAGE_SIZE)
    page_number = request.GET.get("page", "1")
    if not page_number.isdigit() or not 1 <= int(page_number) <= paginator.num_pages:
        return error_response(
            "That page does not exist.", {"page": f"Use a whole number from 1 to {paginator.num_pages}."}
        )
    page = paginator.page(int(page_number))
    return JsonResponse(
        {
            "drinks": [drink_to_dict(drink) for drink in page],
            "count": paginator.count,
            "page": page.number,
            "pages": paginator.num_pages,
        }
    )


def create_drink(request: HttpRequest) -> JsonResponse:
    data = read_json(request)
    if data is None:
        return error_response("The request body must be a JSON object.")
    errors = drink_errors(data)
    if errors:
        return error_response("Some fields need fixing.", errors)
    drink = Drink.objects.create(
        name=data["name"].strip(),
        price=data["price"],
        is_available=data.get("is_available", True),
    )
    return JsonResponse(drink_to_dict(drink), status=201)


def update_drink(request: HttpRequest, drink: Drink) -> JsonResponse:
    data = read_json(request)
    if data is None:
        return error_response("The request body must be a JSON object.")
    errors = drink_errors(data, partial=True, current=drink)
    if errors:
        return error_response("Some fields need fixing.", errors)
    if "name" in data:
        drink.name = data["name"].strip()
    if "price" in data:
        drink.price = data["price"]
    if "is_available" in data:
        drink.is_available = data["is_available"]
    drink.save()
    return JsonResponse(drink_to_dict(drink))


@csrf_exempt
def drink_list(request: HttpRequest) -> JsonResponse:
    if request.method == "GET":
        return list_drinks(request)
    if request.method == "POST":
        return create_drink(request)
    return method_not_allowed(request, ["GET", "POST"])


@csrf_exempt
def drink_detail(request: HttpRequest, pk: int) -> HttpResponse:
    if request.method not in ("GET", "PATCH", "DELETE"):
        return method_not_allowed(request, ["GET", "PATCH", "DELETE"])
    drink = Drink.objects.filter(pk=pk).first()
    if drink is None:
        return error_response(f"There is no drink with id {pk}.", status=404)
    if request.method == "PATCH":
        return update_drink(request, drink)
    if request.method == "DELETE":
        if drink.order_items.exists():
            return error_response("This drink is in past orders, so it stays in the database. Set is_available to false instead.", status=409)
        drink.delete()
        return HttpResponse(status=204)
    return JsonResponse(drink_to_dict(drink))


def check_item(raw: object) -> tuple[Drink, int] | str:
    """One order line: returns (drink, quantity), or a sentence saying what is wrong."""
    if not isinstance(raw, dict):
        return 'each item looks like {"drink_id": 1, "quantity": 2}.'
    drink_id, quantity = raw.get("drink_id"), raw.get("quantity")
    if isinstance(quantity, bool) or not isinstance(quantity, int) or not 1 <= quantity <= MAX_QUANTITY:
        return f"quantity must be a whole number from 1 to {MAX_QUANTITY}."
    if isinstance(drink_id, bool) or not isinstance(drink_id, int):
        return "drink_id must be the id of a drink on the menu."
    drink = Drink.objects.filter(pk=drink_id).first()
    if drink is None:
        return f"there is no drink with id {drink_id}."
    if not drink.is_available:
        return f"{drink.name} is not available right now."
    return drink, quantity


def check_order(data: dict) -> tuple[list[tuple[Drink, int]], dict[str, str]]:
    """Check a whole order. Returns (lines, errors); lines are only usable when errors is empty."""
    errors: dict[str, str] = {}
    name = data.get("customer_name")
    if not isinstance(name, str) or not name.strip():
        errors["customer_name"] = "Tell us who the order is for."
    elif len(name.strip()) > 60:
        errors["customer_name"] = "Keep the name to 60 characters or fewer."
    raw_items = data.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        errors["items"] = "An order needs a list with at least one item."
        return [], errors
    lines = []
    for number, raw in enumerate(raw_items, start=1):
        line = check_item(raw)
        if isinstance(line, str):
            errors["items"] = f"Item {number}: {line}"
            break
        lines.append(line)
    return lines, errors


def create_order(request: HttpRequest) -> JsonResponse:
    data = read_json(request)
    if data is None:
        return error_response("The request body must be a JSON object.")
    lines, errors = check_order(data)
    if errors:
        return error_response("Some fields need fixing.", errors)
    # All or nothing: the order and every line are saved together, or none of them are.
    with transaction.atomic():
        order = Order.objects.create(customer_name=data["customer_name"].strip())
        for drink, quantity in lines:
            # The price comes from OUR database, never from the request.
            OrderItem.objects.create(order=order, drink=drink, quantity=quantity, unit_price=drink.price)
        order.total = sum(drink.price * quantity for drink, quantity in lines)
        order.save(update_fields=["total"])
    return JsonResponse(order_to_dict(order), status=201)


@csrf_exempt
def order_list(request: HttpRequest) -> JsonResponse:
    if request.method == "POST":
        return create_order(request)
    return method_not_allowed(request, ["POST"])


@csrf_exempt
def order_detail(request: HttpRequest, pk: int) -> JsonResponse:
    if request.method != "GET":
        return method_not_allowed(request, ["GET"])
    order = Order.objects.filter(pk=pk).first()
    if order is None:
        return error_response(f"There is no order with id {pk}.", status=404)
    return JsonResponse(order_to_dict(order))
