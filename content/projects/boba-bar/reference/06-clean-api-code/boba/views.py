"""Views only orchestrate: read the request, call validation and services, send JSON back."""
from django.http import HttpRequest, HttpResponse, JsonResponse

from boba import services
from boba.api import error_response, json_endpoint
from boba.models import Drink, Order
from boba.serializers import drink_page_to_dict, drink_to_dict, order_to_dict
from boba.validation import read_json, validate_drink, validate_drink_query, validate_order


@json_endpoint(["GET", "POST"])
def drink_list(request: HttpRequest) -> JsonResponse:
    if request.method == "POST":
        drink = services.create_drink(validate_drink(read_json(request)))
        return JsonResponse(drink_to_dict(drink), status=201)
    page = services.drink_page(**validate_drink_query(request.GET))
    return JsonResponse(drink_page_to_dict(page))


@json_endpoint(["GET", "PATCH", "DELETE"])
def drink_detail(request: HttpRequest, pk: int) -> HttpResponse:
    drink = Drink.objects.filter(pk=pk).first()
    if drink is None:
        return error_response(f"There is no drink with id {pk}.", status=404)
    if request.method == "DELETE":
        if not services.delete_drink(drink):
            return error_response("This drink is in past orders, so it stays in the database. Set is_available to false instead.", status=409)
        return HttpResponse(status=204)
    if request.method == "PATCH":
        fields = validate_drink(read_json(request), partial=True, current=drink)
        drink = services.update_drink(drink, fields)
    return JsonResponse(drink_to_dict(drink))


@json_endpoint(["POST"])
def order_list(request: HttpRequest) -> JsonResponse:
    cleaned = validate_order(read_json(request))
    order = services.place_order(cleaned["customer_name"], cleaned["items"])
    return JsonResponse(order_to_dict(order), status=201)


@json_endpoint(["GET"])
def order_detail(request: HttpRequest, pk: int) -> JsonResponse:
    order = Order.objects.filter(pk=pk).first()
    if order is None:
        return error_response(f"There is no order with id {pk}.", status=404)
    return JsonResponse(order_to_dict(order))
