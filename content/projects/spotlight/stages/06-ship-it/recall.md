## Remember

- **Image**: a frozen package of OS slice, Python, packages and code. **Container**: a running, isolated instance of it. One image runs as both web and worker.
- **Containers vs VMs**: containers share the host kernel (light, start in seconds); VMs boot a whole OS.
- **Layer caching**: dependency files and `uv sync` before `COPY . .`; `.dockerignore` keeps `.venv` and local data out.
- **Compose**: one file for the whole system; services reach each other by name (`redis://redis:6379/0`); config via environment variables; volumes outlive containers.
- **Health check**: 200 when ready, 503 when a dependency is down; orchestrators use it to route traffic and restart.
- **CI**: install from the lock file, check, migrations check, tests, on every push. **CD**: ship what passed (build and push the image, deploy).
- Stateless web and worker containers scale horizontally: more copies behind a load balancer or on the same queue.

## Interview questions

<details><summary>What is the difference between a container and a virtual machine?</summary>

A virtual machine emulates hardware and runs a full guest operating system with its own kernel, so it is strongly isolated but heavy (gigabytes, slow to boot). A container is a normal process on the host, isolated with kernel features (namespaces for its own view of files, processes and network, cgroups for CPU and memory limits). It shares the host kernel, so it starts in about a second and takes megabytes, and you can pack many per machine. VMs are still used when you need a different kernel or stronger isolation; in the cloud, containers usually run inside VMs.
</details>

<details><summary>Walk me through your Dockerfile. Why that order?</summary>

Start from a slim official Python 3.13 image. Copy in uv. Copy only pyproject.toml and uv.lock and run uv sync --frozen, so the exact locked versions are installed. Then copy the code, expose port 8000 and start Daphne with the ASGI app. Each instruction is a cached layer; dependencies change rarely and code changes often, so putting the install first means a code change rebuilds in seconds. .dockerignore keeps the local virtualenv and database out of the image.
</details>

<details><summary>CI, continuous delivery, continuous deployment: what is the difference?</summary>

Continuous integration: everyone merges small changes often, and every push or pull request is built and tested automatically, so problems are found within minutes. Continuous delivery: every change that passes is automatically packaged (for example a Docker image pushed to a registry) and ready to release with one click. Continuous deployment: changes that pass go to production automatically, with no manual step, which needs strong tests, monitoring and an easy rollback.
</details>

<details><summary>Draw the architecture of your real-time platform and explain how it scales.</summary>

Clients call a stateless Django API (behind a load balancer) and hold WebSockets to the same ASGI servers. Writes of durable data (creators, posts, follows, notifications) go to the database. Events are accepted with 202 and queued for Celery workers through Redis; workers score trending in Redis sorted sets, fan out notifications idempotently and publish live updates to groups through the Redis channel layer, which reaches whichever server holds the socket. Hot reads are cached in Redis with cache-aside. Every request has a correlation ID in JSON logs, and counters show accepted vs processed events. To scale: more web containers, more workers (watching queue length), Redis replicas or a cluster for hot keys, Postgres with read replicas instead of SQLite, and fan-out on read for very large accounts.
</details>

## Traps

- Copying the code before installing dependencies, so every code change reinstalls every package.
- Using `localhost` to reach another container; inside a container, localhost is itself.
- Baking secrets or environment-specific values into the image instead of passing environment variables.
- A CI pipeline that installs without the lock file, so CI tests different versions from the ones you run.

## Put it on your resume

Measure your own numbers before you write them: count your tests (`uv run python manage.py test spotlight` prints the number), and time a burst of events with a short loop against your running site.

- Built a real-time creator analytics backend in Django REST Framework, with a Redis sorted-set trending leaderboard (hourly buckets, 6-hour sliding window, exponential decay) and Redis cache-aside for profiles that cut cached reads to zero database queries.
- Moved event scoring and follower fan-out to Celery workers with at-least-once delivery and idempotent tasks (unique constraints), and pushed live activity and new-post alerts to dashboards over WebSockets with Django Channels and a Redis channel layer.
- Shipped it as Docker containers (web, worker, Redis) with docker compose and a GitHub Actions CI pipeline running [N] automated tests, with structured JSON logs, request-ID tracing and a metrics endpoint.

**"Tell me about this project" (60 seconds):**

"Spotlight is the real-time backbone of a creator app, like the analytics side of Instagram. Fans send views and likes as events; the API accepts them with a 202 and puts them on a Celery queue, so requests stay fast during spikes. Workers score each event in Redis sorted sets, one per hour, and trending is a weighted union of the last six hours, so new activity beats old. When a creator posts, a worker fans out a notification to every follower after the transaction commits, and because delivery is at-least-once, a unique constraint makes that fan-out idempotent. Live updates go over WebSockets with Django Channels: each dashboard joins a group, and any worker can publish to it through Redis. Every infrastructure piece sits behind an interface with a local version, so the whole test suite runs without Redis or Docker, and CI runs it on every push. It ships as one Docker image running as web and worker next to Redis, with JSON logs, request IDs and a metrics endpoint that shows whether the workers keep up. If I scaled it further, I would move to Postgres, add workers based on queue length, and switch celebrity accounts to fan-out on read."
