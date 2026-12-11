# One image for the whole studio. docker-compose.yml runs it twice: once as the web
# server, once as a Celery worker. Build it by hand with:  docker build -t spotlight .
FROM python:3.13-slim

# uv, copied from its official image. (A team pins a version here, like uv:0.x.y.)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

# Dependencies first: Docker caches this layer until pyproject.toml or uv.lock change,
# so editing your code does not reinstall every package.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen

# Then your code.
COPY . .

EXPOSE 8000
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "studio.asgi:application"]
