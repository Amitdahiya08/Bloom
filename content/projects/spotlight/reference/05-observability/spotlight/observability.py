"""
Observability: being able to answer "what is happening inside?" from the outside.

* RequestIdMiddleware gives every request an ID, returns it in the X-Request-ID header
  and makes it available to every log line written while the request runs.
* JsonFormatter writes each log line as one JSON object, so a log tool can search
  and filter by field (level, request_id, post_id...) instead of grepping text.
"""
import json
import logging
import re
import uuid
from contextvars import ContextVar
from datetime import UTC, datetime

_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)
SAFE_ID = re.compile(r"[A-Za-z0-9-]{1,64}")
STANDARD_FIELDS = set(vars(logging.makeLogRecord({}))) | {"message", "asctime"}


def current_request_id() -> str | None:
    """The ID of the request being handled right now, or None outside a request."""
    return _request_id.get()


class RequestIdMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        incoming = request.headers.get("X-Request-ID", "")
        request_id = incoming if SAFE_ID.fullmatch(incoming) else uuid.uuid4().hex
        token = _request_id.set(request_id)
        try:
            response = self.get_response(request)
        finally:
            _request_id.reset(token)
        response["X-Request-ID"] = request_id
        return response


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": current_request_id(),
        }
        # Anything passed as logger.info(..., extra={...}) becomes a field of its own.
        entry.update({k: v for k, v in vars(record).items() if k not in STANDARD_FIELDS})
        return json.dumps(entry, default=str)
