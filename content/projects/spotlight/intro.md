## The story

Spotlight is the dashboard behind a creator app, the place where a creator like Mina sees what her audience is doing right now. Every view and every like on every reel turns into an event. Thousands of events a minute have to become a trending list that updates by the hour, a live counter that ticks while she watches, and a notification to every follower the moment she posts.

That is the real-time backbone of products like Instagram and YouTube, and it has a recognisable shape. Requests stay fast because slow work is queued for background workers. Hot numbers live in Redis, not in the database. Updates are pushed to open browsers instead of the browser asking again and again. And the whole system ships as containers, tested on every push.

This is the project interviewers will ask you about first. "How would you build trending?", "What happens when a celebrity with ten million followers posts?", "WebSockets or polling?" are classic system design questions. After Spotlight you answer them from code you wrote, and you can point at the exact file. ✿

## What you will build

A real-time analytics API at `/api/spotlight/`, built with Django REST Framework and the tools big systems run on:

- **Redis as a shared cache**: creator profiles cached across every server, cleared the moment they change.
- **A trending leaderboard** on Redis sorted sets, where fresh activity outranks old activity (time decay).
- **Celery background workers** that score events and fan out notifications, safe to run twice.
- **Live updates over WebSockets** with Django Channels: likes and new posts appear on open dashboards instantly.
- **Observability**: JSON logs, a request ID on every request, and a metrics endpoint.
- **Shipping**: a Dockerfile, a docker-compose file for the whole system (web, worker, Redis) and a GitHub Actions CI pipeline.

Each tool sits behind a small switch: a local version (fakeredis, eager tasks, an in-memory channel layer) for your machine and for Bloom's checks, and the real one when you set an environment variable. Nothing extra to install to get every check green; a "Run it for real" section shows how to start the real Redis, worker and server whenever you like.

## What you will be able to do

- Explain caching strategies (cache-aside, TTL, invalidation) and why a shared cache matters once you have more than one server
- Build a top-K leaderboard with Redis sorted sets, with time windows and decay
- Move slow work to a queue, and explain at-least-once delivery, idempotent consumers, fan-out on write and backpressure
- Push live updates with WebSockets, and say when WebSockets beat polling
- Make a service observable with structured logs, correlation IDs and metrics
- Package a multi-process system with Docker and compose, and run its tests on every push with CI
