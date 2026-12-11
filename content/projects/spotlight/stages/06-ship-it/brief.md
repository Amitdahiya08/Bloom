## What you will build

The files that ship Spotlight: a health endpoint, a Dockerfile for your studio, a `docker-compose.yml` that runs the whole system (web, worker, Redis), and a GitHub Actions workflow that tests every push. Bloom reads and checks these files; it never runs Docker, so you do not need Docker installed to get every check green.

All three files go in your **studio folder**, next to `manage.py`.

| Piece | Contract |
|---|---|
| `GET /api/spotlight/health` (`spotlight:health`, no trailing slash) | `200` `{"status": "ok", "redis": "up"}` when `get_redis().ping()` works; `503` `{"status": "degraded", ...}` on `redis.RedisError` |
| `Dockerfile` | `FROM python:3.13-slim`; copies `pyproject.toml` and `uv.lock` and runs `uv sync --frozen` **before** `COPY . .`; `EXPOSE 8000`; `CMD` starts `daphne -b 0.0.0.0 -p 8000 studio.asgi:application` |
| `.dockerignore` | lists `.venv` and `db.sqlite3` (one per line) |
| `docker-compose.yml` | services `redis` (an official `redis` image), `web` (`build: .`, port 8000) and `worker` (command runs `celery -A studio worker`). `web` and `worker` set `SPOTLIGHT_REDIS_URL: redis://redis:6379/0` and `SPOTLIGHT_CELERY_EAGER: "0"`, and mount the same named volume (declared under top-level `volumes:`) |
| `studio/settings.py` | the database file comes from `DJANGO_DB_PATH` when set: `"NAME": os.environ.get("DJANGO_DB_PATH", BASE_DIR / "db.sqlite3")` |
| `.github/workflows/ci.yml` | runs `on: [push, pull_request]`; a job with `actions/checkout`, uv set up (`astral-sh/setup-uv`), `uv sync --frozen`, `manage.py check`, `manage.py makemigrations --check --dry-run` and `manage.py test` |

## Steps

1. **Health.** A `@api_view(["GET"])` `health` view and `path("health", views.health, name="health")`. Run your checks: the health check goes green. ✿

2. **Dockerfile.** Start from the lesson's weather example and adapt it: `FROM python:3.13-slim`; get uv with `COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/`; `WORKDIR /app`; set `ENV UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1` so packages install outside `/app` and `daphne`/`celery` are on the path; copy the two dependency files, `RUN uv sync --frozen`, then `COPY . .`, `EXPOSE 8000` and the `CMD` as a JSON list.

3. **`.dockerignore`.** Your Mac or Windows `.venv` must never be copied into a Linux image, and neither should your local database.

4. **The database path.** Change `DATABASES["default"]["NAME"]` in `studio/settings.py` as in the table. Nothing changes on your machine; in compose both containers point at `/data/db.sqlite3` on the shared volume.

5. **Compose.** Write `docker-compose.yml` with the three services. Give `redis` a health check (`test: ["CMD", "redis-cli", "ping"]`) and make `web` and `worker` wait for it with `depends_on: {redis: {condition: service_healthy}}`. The web command runs migrations, then Daphne: `sh -c "python manage.py migrate --noinput && daphne -b 0.0.0.0 -p 8000 studio.asgi:application"`.

6. **CI.** Create `.github/workflows/ci.yml` with a `test` job on `ubuntu-latest` and the steps from the table (`uses: astral-sh/setup-uv@v6` with `python-version: "3.13"`). A second job with `needs: test` that runs `docker build -t spotlight .` proves the image builds. Run your checks. ✿

## Done when

- `/api/spotlight/health` answers 200 with `"status": "ok"`.
- The Dockerfile uses Python 3.13, installs from `uv.lock` before copying the code, exposes 8000 and starts `studio.asgi:application`.
- `.dockerignore` keeps `.venv` and `db.sqlite3` out.
- Compose runs `redis`, `web` and a Celery `worker`, wired with `redis://redis:6379/0`, real workers on, and one shared database volume.
- The CI workflow runs on push, checks out the code, checks migrations and runs the tests.

## Try it

Open http://127.0.0.1:8000/api/spotlight/health. Then validate your YAML the way Bloom does, from your studio folder:

```sh
uv run python -c "import yaml; print(list(yaml.safe_load(open('docker-compose.yml'))['services']))"
```

You should see `['redis', 'web', 'worker']`. Run what CI will run: `uv run python manage.py makemigrations --check --dry-run` and `uv run python manage.py test`.

## If you get stuck

- **The CI check cannot find `push`**: YAML 1.1 reads a bare `on` key as `true`. Bloom handles that; check that `push` is really listed under `on:`.
- **`could not find Dockerfile`**: the file is named exactly `Dockerfile` (capital D, no extension) and sits next to `manage.py`.
- **YAML errors**: indent with spaces only, two per level; lists start with `- `.
- **The volume check fails**: both services need `volumes: ["studio-data:/data"]` (same name before the colon), and the file needs a top-level `volumes:` with `studio-data:` under it.

## Run it for real

Optional, needs Docker Desktop. From your studio folder:

```sh
docker compose up --build
```

Compose builds the image once, starts Redis, waits for it to be healthy, then starts `web` and `worker`. Open http://localhost:8000/api/spotlight/health and post events: the worker container's logs show each `process_event` as a JSON line. Try `docker compose up --scale worker=3` and watch three workers share the queue. `docker compose down` stops everything; add `-v` to delete the volume too.

To see CI run, commit your studio with Git (Petal Diary's last stage) and push it to a GitHub repository: the **Actions** tab shows every step turning green.
