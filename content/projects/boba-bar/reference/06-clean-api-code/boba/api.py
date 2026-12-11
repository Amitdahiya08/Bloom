"""The plumbing every endpoint shares: one error shape, 405s, and ValidationFailed turned into 400."""
from collections.abc import Callable
from functools import wraps

from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from boba.validation import ValidationFailed


def error_response(message: str, details: dict | None = None, status: int = 400) -> JsonResponse:
    """Every error looks the same: {"error": "...", "details": {...}}."""
    return JsonResponse({"error": message, "details": details or {}}, status=status)


def json_endpoint(allowed: list[str]) -> Callable:
    """Decorator for API views: csrf_exempt, a JSON 405 for other methods, ValidationFailed -> 400."""

    def decorate(view: Callable[..., HttpResponse]) -> Callable[..., HttpResponse]:
        @csrf_exempt
        @wraps(view)
        def wrapper(request: HttpRequest, *args, **kwargs) -> HttpResponse:
            if request.method not in allowed:
                response = error_response(f"{request.method} is not allowed here.", {"allowed": allowed}, 405)
                response["Allow"] = ", ".join(allowed)
                return response
            try:
                return view(request, *args, **kwargs)
            except ValidationFailed as problem:
                return error_response(problem.message, problem.details)

        return wrapper

    return decorate
