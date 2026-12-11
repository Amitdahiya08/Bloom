"""Everything that checks input from the outside world. Nothing here saves to the database."""
import json
from typing import Any, Mapping

from django.http import HttpRequest

from boba.models import Drink

MAX_QUANTITY = 20


class ValidationFailed(Exception):
    """Raised when input is wrong. The API turns it into a 400 response."""

    def __init__(self, message: str, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


def is_whole_number(value: Any) -> bool:
    """True for 3, False for "3", 3.5 and True (in Python, True is secretly the int 1)."""
    return isinstance(value, int) and not isinstance(value, bool)


def read_json(request: HttpRequest) -> dict:
    """The request body as a dict, or ValidationFailed."""
    try:
        data = json.loads(request.body)
    except ValueError:
        raise ValidationFailed("The request body is not valid JSON.") from None
    if not isinstance(data, dict):
        raise ValidationFailed("The request body must be a JSON object.")
    return data


def _check_name(name: Any, current: Drink | None) -> str | None:
    if not isinstance(name, str) or not name.strip():
        return "Give the drink a name."
    if len(name.strip()) > 80:
        return "Keep the name to 80 characters or fewer."
    others = Drink.objects.exclude(pk=current.pk) if current else Drink.objects.all()
    if others.filter(name__iexact=name.strip()).exists():
        return "A drink with this name is already on the menu."
    return None


def validate_drink(data: dict, partial: bool = False, current: Drink | None = None) -> dict:
    """Clean drink fields. partial=True (PATCH) checks and returns only the fields that were sent."""
    errors: dict[str, str] = {}
    if not partial or "name" in data:
        if problem := _check_name(data.get("name"), current):
            errors["name"] = problem
    if not partial or "price" in data:
        price = data.get("price")
        if not is_whole_number(price) or price < 1:
            errors["price"] = "Price must be a whole number of rupees, 1 or more."
    if "is_available" in data and not isinstance(data["is_available"], bool):
        errors["is_available"] = "is_available must be true or false."
    if errors:
        raise ValidationFailed("Some fields need fixing.", errors)
    cleaned = {key: data[key] for key in ("name", "price", "is_available") if key in data}
    if "name" in cleaned:
        cleaned["name"] = cleaned["name"].strip()
    return cleaned


def _check_item(raw: Any) -> dict | str:
    """One order line as {"drink": Drink, "quantity": int}, or a sentence saying what is wrong."""
    if not isinstance(raw, dict):
        return 'each item looks like {"drink_id": 1, "quantity": 2}.'
    drink_id, quantity = raw.get("drink_id"), raw.get("quantity")
    if not is_whole_number(quantity) or not 1 <= quantity <= MAX_QUANTITY:
        return f"quantity must be a whole number from 1 to {MAX_QUANTITY}."
    drink = Drink.objects.filter(pk=drink_id).first() if is_whole_number(drink_id) else None
    if drink is None:
        return f"there is no drink with id {drink_id}."
    if not drink.is_available:
        return f"{drink.name} is not available right now."
    return {"drink": drink, "quantity": quantity}


def validate_order(data: dict) -> dict:
    """Clean an order into {"customer_name": str, "items": [{"drink": Drink, "quantity": int}]}."""
    errors: dict[str, str] = {}
    name = data.get("customer_name")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 60:
        errors["customer_name"] = "Tell us who the order is for, in 60 characters or fewer."
    raw_items = data.get("items")
    items: list[dict] = []
    if not isinstance(raw_items, list) or not raw_items:
        errors["items"] = "An order needs a list with at least one item."
    else:
        for number, raw in enumerate(raw_items, start=1):
            item = _check_item(raw)
            if isinstance(item, str):
                errors["items"] = f"Item {number}: {item}"
                break
            items.append(item)
    if errors:
        raise ValidationFailed("Some fields need fixing.", errors)
    return {"customer_name": name.strip(), "items": items}


def validate_drink_query(params: Mapping[str, str]) -> dict:
    """Clean ?available=&q=&page= into {"available": bool | None, "q": str, "page": int}."""
    available = params.get("available")
    if available not in (None, "true", "false"):
        raise ValidationFailed("Unknown filter value.", {"available": "Use true or false."})
    page = params.get("page", "1")
    if not page.isdigit() or int(page) < 1:
        raise ValidationFailed("That page does not exist.", {"page": "Use a whole number, 1 or more."})
    return {
        "available": None if available is None else available == "true",
        "q": params.get("q", "").strip(),
        "page": int(page),
    }
