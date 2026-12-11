## What you will build

Spotlight becomes observable. Every response carries a request ID, every Spotlight log line is a JSON object that includes it, and a metrics endpoint shows how many events were accepted and processed and how many notifications went out, across every process.

| Piece | Contract |
|---|---|
| `spotlight/observability.py` | `RequestIdMiddleware`: keeps an incoming `X-Request-ID` (letters, digits and dashes, up to 64 characters), otherwise makes a new one (`uuid.uuid4().hex`); sets it in a ContextVar for the request and puts it on the response as `X-Request-ID` |
| | `current_request_id()`: the current request's ID, `None` outside a request |
| | `JsonFormatter(logging.Formatter)`: `format()` returns one JSON object with `timestamp`, `level`, `logger`, `message`, `request_id`, plus every field passed in `extra=` |
| `studio/settings.py` | the middleware first in `MIDDLEWARE`; `LOGGING` with a formatter `{"()": "spotlight.observability.JsonFormatter"}`, a `StreamHandler` using it, and a `"spotlight"` logger on that handler (level `INFO`, `"propagate": False`) |
| `spotlight/metrics.py` | `incr(name, amount=1)` (`HINCRBY` on the hash `spotlight:metrics`) and `snapshot() -> dict[str, int]` |
| Counters | `events_accepted` (events view), `events_processed` (`process_event`), `notifications_sent` (`fan_out_new_post`, by the number of followers) |
| Logs | the events view logs `"event accepted"` with `extra={"post_id": ..., "kind": ...}` (the tasks log too, your choice of message) |
| `GET /api/spotlight/metrics` (`spotlight:metrics`, no trailing slash) | `{"counters": {"events_accepted": 2, ...}}` |

## Steps

1. **Request IDs.** In `spotlight/observability.py`, a module-level `_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)`, `current_request_id()`, and `RequestIdMiddleware` (a class with `__init__(self, get_response)` and `__call__(self, request)`, like any Django middleware). In `__call__`: choose the ID, `token = _request_id.set(...)`, call `get_response` inside `try`, `_request_id.reset(token)` in `finally`, set the header, return. Add it at the top of `MIDDLEWARE`. Run your checks: the header checks go green. ✿

2. **The formatter.** `JsonFormatter.format(record)` builds a dict with the five fields (`datetime.fromtimestamp(record.created, UTC).isoformat()` for the time, `record.getMessage()` for the message), then adds the extras. To find them, compare with the attributes every record has: `STANDARD = set(vars(logging.makeLogRecord({}))) | {"message", "asctime"}`, and copy every `k, v in vars(record).items()` whose `k` is not in it. Return `json.dumps(entry, default=str)`.

3. **Wire up logging.** Add `LOGGING` to `studio/settings.py` as in the table. In `spotlight/views.py`, `logger = logging.getLogger(__name__)` and log the accepted event with `extra=`.

4. **Counters.** `spotlight/metrics.py` with `incr` and `snapshot`. Call `metrics.incr(...)` in the events view and in both tasks.

5. **The endpoint.** A `@api_view(["GET"])` `metrics_view` answering `{"counters": metrics.snapshot()}`, at `path("metrics", views.metrics_view, name="metrics")`. Run your checks. ✿

## Done when

- Every response has an `X-Request-ID`, new for each request; an incoming one is kept.
- Inside a request `current_request_id()` returns its ID, and `None` after it.
- `JsonFormatter` writes JSON with level, logger, message, request_id and extra fields.
- The `spotlight` logger writes through the JSON formatter; accepting an event logs `post_id` as a field.
- `/api/spotlight/metrics` shows `events_accepted`, `events_processed` and `notifications_sent`.

## Try it

Run your site and post a like (curl or the browsable API). The terminal running `runserver` prints a line like:

```text
{"timestamp": "2026-12-11T09:30:02.114208+00:00", "level": "INFO", "logger": "spotlight.views", "message": "event accepted", "request_id": "6f1c...", "post_id": 1, "kind": "like"}
```

Send your own ID with `curl -i -H "X-Request-ID: my-test-1" http://127.0.0.1:8000/api/spotlight/trending/` and find it in the response headers. Then open http://127.0.0.1:8000/api/spotlight/metrics.

## If you get stuck

- **No `X-Request-ID` header**: the middleware path in `MIDDLEWARE` is misspelled, or `__call__` returns before setting the header.
- **The formatter check says `request_id` is `None`**: you read the ContextVar after `reset`, or you reset before calling `get_response`.
- **`TypeError: Object of type ... is not JSON serializable`**: pass `default=str` to `json.dumps`.
- **No log lines appear**: the logger name must be `"spotlight"` (it covers `spotlight.views` and `spotlight.tasks`), with a level of `INFO`.
