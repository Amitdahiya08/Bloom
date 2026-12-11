import json

from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from boba.models import Drink


def drink_to_dict(drink: Drink) -> dict:
    """The JSON shape of one drink. Every endpoint uses this, so they all agree."""
    return {
        "id": drink.pk,
        "name": drink.name,
        "price": drink.price,
        "is_available": drink.is_available,
    }


def error_response(message: str, details: dict | None = None, status: int = 400) -> JsonResponse:
    """Every error looks the same: {"error": "...", "details": {...}}."""
    return JsonResponse({"error": message, "details": details or {}}, status=status)


def drink_errors(data: dict) -> dict[str, str]:
    """Check a new drink. Returns {field: problem}; an empty dict means all good."""
    errors: dict[str, str] = {}
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        errors["name"] = "Give the drink a name."
    elif len(name.strip()) > 80:
        errors["name"] = "Keep the name to 80 characters or fewer."
    elif Drink.objects.filter(name__iexact=name.strip()).exists():
        errors["name"] = "A drink with this name is already on the menu."
    price = data.get("price")
    if isinstance(price, bool) or not isinstance(price, int) or price < 1:
        errors["price"] = "Price must be a whole number of rupees, 1 or more."
    if "is_available" in data and not isinstance(data["is_available"], bool):
        errors["is_available"] = "is_available must be true or false."
    return errors


def create_drink(request: HttpRequest) -> JsonResponse:
    try:
        data = json.loads(request.body)
    except ValueError:
        return error_response("The request body is not valid JSON.")
    if not isinstance(data, dict):
        return error_response('Send a JSON object, like {"name": "...", "price": 180}.')
    errors = drink_errors(data)
    if errors:
        return error_response("Some fields need fixing.", errors)
    drink = Drink.objects.create(
        name=data["name"].strip(),
        price=data["price"],
        is_available=data.get("is_available", True),
    )
    return JsonResponse(drink_to_dict(drink), status=201)


@csrf_exempt
def drink_list(request: HttpRequest) -> JsonResponse:
    if request.method == "POST":
        return create_drink(request)
    drinks = Drink.objects.order_by("name")
    return JsonResponse({"drinks": [drink_to_dict(drink) for drink in drinks]})
