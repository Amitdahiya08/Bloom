## Remember

- **Observability**: understanding a running system from what it emits. Three pillars: **logs** (what happened), **metrics** (how much, how fast), **traces** (where the time went).
- **Structured logs**: one JSON object per line; constant message, changing values in fields (`extra={...}`).
- **Correlation ID**: assigned (or kept from `X-Request-ID`) by a middleware, returned in the response, attached to every log line.
- A **ContextVar** gives each request its own value; set in the middleware, `reset(token)` in `finally`.
- **Counter** (only up), **gauge** (up and down), **histogram** (distribution, p99). RED: Rate, Errors, Duration.
- Counters in a shared Redis hash add up across every web process and worker.
- In `LOGGING`, `{"()": "path.to.Formatter"}` builds your own formatter class.

## Interview questions

<details><summary>What are logs, metrics and traces, and when do you use each?</summary>

Metrics are cheap numbers over time (requests per second, error rate, p99 latency, queue length); you graph and alert on them, so they tell you that something is wrong. Logs are detailed records of individual events; you search them to find out what happened to a specific request or user. Traces follow one request across services as a tree of timed spans; they show where the time went in a distributed call. In an incident: an alert on a metric, a trace to find the slow or failing service, logs to see the exact error.
</details>

<details><summary>What is a correlation ID, and how does it reach a background worker?</summary>

A unique ID attached to a request at the edge (by a load balancer, the client or the first service) and passed along with every downstream call, so every log line about that request can be found with one search. Over HTTP it travels in a header like X-Request-ID. To a background worker, you pass it with the message: as a task argument or a Celery message header, and the worker sets it in its own context before running the task. Tracing systems such as OpenTelemetry do the same with a trace ID.
</details>

<details><summary>Give an example of a counter, a gauge and a histogram in Spotlight.</summary>

Counter: events_accepted, which only grows; you look at its rate per second. Gauge: the number of messages waiting in the Celery queue, or open WebSocket connections, which go up and down. Histogram: how long process_event takes, bucketed, so you can see the median and the p99 instead of an average that hides the slow tail.
</details>

<details><summary>Why keep counters in Redis rather than in a Python variable?</summary>

A Python variable lives inside one process. Spotlight runs several web processes and several workers, each would count only its own share, and the numbers reset on every restart. A Redis hash is shared, and HINCRBY is atomic, so every process adds to the same total. Production systems often let each process expose its own numbers and let Prometheus collect and add them up instead.
</details>

## Traps

- Putting values into the message text, so logs cannot be grouped or filtered.
- Logging secrets or personal data (passwords, tokens, full card numbers) into logs that many people can read.
- Forgetting to reset the ContextVar, so a later request on the same thread reports the previous request's ID.
- Trusting any incoming header blindly; keep request IDs short and simple, or generate your own.
