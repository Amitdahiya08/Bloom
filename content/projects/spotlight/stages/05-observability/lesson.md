---
title: Logs, request IDs and metrics
summary: Once work is spread across web servers, workers and sockets, print debugging is over. Structured logs, one ID per request and live counters tell you what the system is doing.
minutes: 8
---

## Why this matters

A fan reports "my like did not show up". In Spotlight that like touched a web server, a queue, a worker, Redis and a socket, any of which could be one of many copies. Text logs like `INFO liked!` scattered across ten machines will not tell you what happened to *that* like. Engineers on call answer these questions with **observability**: the ability to understand what a system is doing from the outside, from the data it emits. In Plant Pal you replaced `print` with `logging`. Now you make logs searchable, give every request an ID that follows it, and count what matters.

## The idea

Observability has three classic pillars:

| Pillar | Answers | Spotlight |
|---|---|---|
| **Logs** | what happened, in detail, one event at a time | JSON lines with a request ID |
| **Metrics** | how much, how often, how fast, as numbers over time | counters in Redis, `GET /api/spotlight/metrics` |
| **Traces** | where one request spent its time across services | the request ID is the first step |

**Structured logs.** A log line as one JSON object, `{"level": "INFO", "message": "event accepted", "post_id": 7, "request_id": "a1b2..."}`, can be filtered by any field in a log tool: "every line for post 7", "every ERROR from the worker". You write a **formatter**, the logging piece that turns a `LogRecord` into text. Extra fields come from `logger.info("event accepted", extra={"post_id": 7})`: each key becomes an attribute on the record, and your formatter copies those attributes into the JSON.

**Request IDs (correlation IDs).** A middleware gives every request a unique ID (`uuid.uuid4().hex`), or keeps the one in an incoming `X-Request-ID` header, so an ID chosen by a mobile app or a load balancer follows the request through every service. It returns the ID in the response header too, so a bug report can quote it. Every log line written during the request carries it, and that turns "find what happened to this like" into one search.

How does a formatter deep inside `logging` know the current request? A **ContextVar** (from Python's `contextvars`) is a variable whose value belongs to the current request's context: each thread or async task sees its own value. The middleware sets it, the formatter reads it, and `reset(token)` in a `finally` puts it back when the request ends.

```mermaid
sequenceDiagram
    participant C as Client
    participant M as RequestIdMiddleware
    participant V as View
    participant L as JSON log
    C->>M: POST event, X-Request-ID r42
    M->>V: request id r42 set in ContextVar
    V->>L: event accepted, request_id r42
    V-->>M: 202
    M-->>C: 202 with X-Request-ID r42
```

**Metrics.** A **counter** only goes up (events accepted, notifications sent); a **gauge** goes up and down (queue length, open sockets); a **histogram** records distributions (request durations, so you can see the slowest 1%, the p99). Spotlight's counters live in one Redis hash, `HINCRBY spotlight:metrics events_accepted 1`, so every web process and every worker adds to the same numbers. A common checklist for a service is **RED**: Rate, Errors, Duration. Comparing `events_accepted` with `events_processed` already tells you something real: if the gap grows, the workers are falling behind.

Real teams usually expose metrics in the Prometheus text format and let Prometheus collect them every few seconds (it **pulls**), then graph and alert on them in Grafana. Your JSON endpoint is the same idea in the shape you already know.

## See it in code

A boba shop's logger (not your project), with a ContextVar holding the current order:

```python
order_id: ContextVar[str | None] = ContextVar("order_id", default=None)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps({
            "level": record.levelname, "logger": record.name,
            "message": record.getMessage(), "order_id": order_id.get(),
            "drink": getattr(record, "drink", None),
        })


token = order_id.set("ord-12")
logger.info("order paid", extra={"drink": "Taro"})
order_id.reset(token)
logger.warning("fridge door open")
```

```text
{"level": "INFO", "logger": "boba", "message": "order paid", "order_id": "ord-12", "drink": "Taro"}
{"level": "WARNING", "logger": "boba", "message": "fridge door open", "order_id": null, "drink": null}
```

In `LOGGING`, a formatter that is your own class is written as `{"()": "dotted.path.JsonFormatter"}`: the `"()"` key tells Django's logging setup "call this to make the formatter".

## Clean code corner

**Log events, not sentences.** A message that glues values into text can only be grepped; a fixed message with fields can be counted and filtered.

```python
# Before
logger.info(f"Got a {kind} on post {post.id} at {now}!!")

# After
logger.info("event accepted", extra={"post_id": post.id, "kind": kind})
```

> [!CLEAN]
> Keep log messages short and constant; put the changing values in fields.

## Interview corner

> [!INTERVIEW]
> "Every request gets a correlation ID in a middleware, stored in a ContextVar and returned in X-Request-ID; logs are JSON with that ID and the business fields, and counters live in Redis so metrics are shared by every process, which is how I can trace one event through web, queue and worker."

- What are the three pillars of observability, and what does each answer?
- What is a correlation ID, and how does it cross from a web server to a background worker?
- Counter, gauge, histogram: give an example of each in Spotlight.

## Remember

- Logs say what happened, metrics say how much, traces say where the time went.
- JSON logs: constant messages, values as fields (`extra={...}`).
- A middleware assigns or keeps `X-Request-ID`; a ContextVar makes it visible to every log line in that request.
- Counters in a shared Redis hash add up across every process.
- Watch accepted vs processed: a growing gap means the workers are behind.
