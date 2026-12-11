import json

from django.http import HttpRequest, HttpResponse, HttpResponseNotAllowed, JsonResponse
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
    if request.method == "POST":
        return create_drink(request)
    drinks = Drink.objects.order_by("name")
    return JsonResponse({"drinks": [drink_to_dict(drink) for drink in drinks]})


@csrf_exempt
def drink_detail(request: HttpRequest, pk: int) -> HttpResponse:
    drink = Drink.objects.filter(pk=pk).first()
    if drink is None:
        return error_response(f"There is no drink with id {pk}.", status=404)
    if request.method == "GET":
        return JsonResponse(drink_to_dict(drink))
    if request.method == "PATCH":
        return update_drink(request, drink)
    if request.method == "DELETE":
        drink.delete()
        return HttpResponse(status=204)
    return HttpResponseNotAllowed(["GET", "PATCH", "DELETE"])
