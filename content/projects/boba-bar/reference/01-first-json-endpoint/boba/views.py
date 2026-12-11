from django.http import HttpRequest, JsonResponse

from boba.models import Drink


def drink_to_dict(drink: Drink) -> dict:
    """The JSON shape of one drink. Every endpoint uses this, so they all agree."""
    return {
        "id": drink.pk,
        "name": drink.name,
        "price": drink.price,
        "is_available": drink.is_available,
    }


def drink_list(request: HttpRequest) -> JsonResponse:
    drinks = Drink.objects.order_by("name")
    return JsonResponse({"drinks": [drink_to_dict(drink) for drink in drinks]})
