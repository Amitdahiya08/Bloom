---
title: "Ship it: Docker and CI"
summary: Spotlight is three programs (web, worker, Redis). Containers package them so they run the same everywhere, and CI tests every change before it can break anything.
minutes: 9
---

## Why this matters

Spotlight now runs as a web server, a Celery worker and Redis. A new teammate would need the right Python, the right packages, Redis installed and three terminals started in the right order, and "it works on my machine" would be the first thing anyone says. Every product company solves this the same way: **containers** package each program with everything it needs, one file describes how they run together, and a **CI pipeline** runs the tests on every push, so nothing reaches the main branch untested. These are the first files a senior engineer opens in a new repository.

## The idea

**Image and container.** A **Docker image** is a frozen, read-only package: a slice of Linux, Python 3.13, your packages and your code. A **container** is a running instance of an image, a process isolated from everything else on the machine. One image, many containers: Spotlight's web server and its worker are two containers from the **same** image with different commands.

**Containers vs virtual machines.** A **VM** emulates a whole computer and boots its own operating system kernel: heavy, slow to start, gigabytes. A container shares the host's kernel and only isolates the process (its own files, network and limits), so it starts in about a second and weighs megabytes. You run many containers per machine; that is why they became the unit of deployment.

**The Dockerfile** is the recipe for the image, read top to bottom. Each instruction makes a **layer**, and Docker **caches** layers: if nothing a step depends on changed, the step is skipped on the next build. So the order matters. Copy `pyproject.toml` and `uv.lock` and install packages **first**, then copy your code. Editing a view then rebuilds in seconds, because the slow install layer comes from the cache.

**Compose** runs several containers together from one file, `docker-compose.yml`:

```mermaid
flowchart LR
    B[Browser] -->|8000| W[web: daphne]
    W --> R[(redis)]
    K[worker: celery] --> R
    W --> V[(volume: db)]
    K --> V
```

Inside compose, containers find each other **by service name**: the web container reaches Redis at `redis://redis:6379/0`. Configuration comes from **environment variables**, the same settings you have used all along (`SPOTLIGHT_REDIS_URL`, `SPOTLIGHT_CELERY_EAGER=0`): the code is identical everywhere, only the environment changes. That is a core rule of the **twelve-factor app**. A **volume** is storage that outlives containers; here web and worker share one so both see the same SQLite file. A team moving to production swaps that for a managed Postgres, and nothing else changes.

**Health checks.** `GET /api/spotlight/health` answers 200 when the process is up and can reach Redis, and 503 when not. Docker, load balancers and Kubernetes ask this endpoint to decide whether to send traffic to a container or restart it.

**CI/CD.** **Continuous integration** means every push is merged into a shared branch often and checked automatically: install from the lock file, run `manage.py check`, make sure no migration is missing, run the tests. **Continuous delivery/deployment** goes one step further and ships what passed, for example by building the image and pushing it to a registry. **GitHub Actions** runs these **workflows**, YAML files in `.github/workflows/`: triggers (`on:`), **jobs** that run on fresh virtual machines (`runs-on: ubuntu-latest`), and **steps** that either use a published action (`uses: actions/checkout@v4`) or run a command (`run:`).

**Scaling horizontally.** Look at what you built: web containers keep no state of their own (Redis and the database hold it), so you can run ten of them behind a load balancer. Workers are the same. Scaling Spotlight is "more copies", and `docker compose up --scale worker=3` shows it on one machine.

## See it in code

A small weather script (not your project), containerised:

```dockerfile
FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt       # cached until requirements.txt changes
COPY weather.py .
CMD ["python", "weather.py"]
```

```sh
docker build -t weather .      # build the image, layer by layer
docker run --rm weather        # start a container from it, remove it when it exits
```

And a tiny workflow that runs its tests on every push:

```yaml
name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python -m unittest
```

## Clean code corner

**Configuration lives in the environment, not in code.** The same image must run on your laptop, in CI and in production. Anything that differs between them is an environment variable with a safe local default.

```python
# Before: edit the code to deploy
SPOTLIGHT_REDIS_URL = "redis://prod-redis.internal:6379/0"

# After: the environment decides
SPOTLIGHT_REDIS_URL = os.environ.get("SPOTLIGHT_REDIS_URL", "")
```

> [!CLEAN]
> One build, many environments: never edit code to change where it runs.

## Interview corner

> [!INTERVIEW]
> "The system ships as one Docker image run as web and worker containers next to Redis with docker compose, configured only through environment variables, and a GitHub Actions pipeline installs from the lock file, checks migrations and runs the tests on every push before anything is merged."

- What is the difference between a container and a virtual machine?
- Why copy the lock file and install dependencies before copying the code in a Dockerfile?
- What is the difference between continuous integration, delivery and deployment?

## Remember

- Image = frozen package; container = a running instance. One image can run as web and as worker.
- Containers share the host kernel: light and fast. VMs boot their own OS.
- Dockerfile order matters: dependencies first, code last, for layer caching.
- Compose: services find each other by name; config comes from environment variables.
- CI runs install, checks, migrations check and tests on every push.
