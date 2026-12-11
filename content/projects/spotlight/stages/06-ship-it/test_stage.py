"""Stage 6: Ship it with Docker and CI. Bloom reads your files; it never runs Docker."""
from pathlib import Path

from django.conf import settings

from bloom_test import BloomTestCase


class ShipItTests(BloomTestCase):
    def setUp(self):
        self.attr("spotlight.redis_client", "get_redis")().flushdb()
        self.root = Path(settings.BASE_DIR)

    def read(self, name):
        path = self.root / name
        if not path.is_file():
            self.fail(f"Bloom could not find {name} in your studio folder (next to manage.py). Create it.")
        return path.read_text(encoding="utf-8")

    def yaml_file(self, name):
        import yaml

        try:
            data = yaml.safe_load(self.read(name))
        except yaml.YAMLError as exc:
            self.fail(f"{name} is not valid YAML: {exc}. Check the indentation (spaces only, never tabs).")
        if not isinstance(data, dict):
            self.fail(f"{name} should be a YAML mapping (keys like services: or jobs: at the top level).")
        return data

    @staticmethod
    def env_of(service):
        env = service.get("environment") or {}
        if isinstance(env, list):  # the "- KEY=value" form
            env = dict(item.split("=", 1) for item in env if "=" in item)
        return {k: str(v) for k, v in env.items()}

    def test_01_health_endpoint(self):
        """GET /api/spotlight/health answers 200 with status ok when Redis answers PING"""
        response = self.client.get("/api/spotlight/health")
        self.assert_status(response, 200, "GET /api/spotlight/health (no trailing slash)")
        self.assertEqual(self.json_body(response).get("status"), "ok", 'The health JSON should include "status": "ok".')

    def test_02_dockerfile(self):
        """The Dockerfile builds on Python 3.13, installs from uv.lock before copying the code, and starts daphne"""
        lines = [ln.strip() for ln in self.read("Dockerfile").splitlines() if ln.strip() and not ln.strip().startswith("#")]
        first = next((ln for ln in lines if ln.upper().startswith("FROM ") and "uv" not in ln.split()[1]), "")
        self.assertTrue(first.lower().startswith("from python:3.13"), f"The image should start FROM python:3.13-slim. Found: {first or 'no FROM line'}.")
        text = "\n".join(lines)
        for needle, why in [
            ("uv.lock", "Copy pyproject.toml and uv.lock into the image"),
            ("uv sync", "Install the dependencies with RUN uv sync --frozen"),
            ("EXPOSE 8000", "Say which port the server listens on: EXPOSE 8000"),
            ("studio.asgi:application", "Start the ASGI app (daphne ... studio.asgi:application) in CMD"),
        ]:
            self.assertIn(needle, text, f"{why}. Bloom did not find \"{needle}\" in the Dockerfile.")
        lock_at = next(i for i, ln in enumerate(lines) if "uv.lock" in ln)
        code_at = next((i for i, ln in enumerate(lines) if ln.upper().startswith("COPY . ")), None)
        self.assertIsNotNone(code_at, "Copy your code into the image with COPY . .")
        self.assertLess(
            lock_at, code_at,
            "Copy pyproject.toml and uv.lock (and run uv sync) BEFORE COPY . . so Docker caches the "
            "installed packages and a code change does not reinstall everything.",
        )

    def test_03_dockerignore(self):
        """.dockerignore keeps your local .venv and database out of the image"""
        ignored = {ln.strip().strip("/") for ln in self.read(".dockerignore").splitlines()}
        missing = [name for name in (".venv", "db.sqlite3") if name not in ignored]
        self.assertFalse(missing, f".dockerignore should list {', '.join(missing)} (one per line).")

    def test_04_compose_services(self):
        """docker-compose.yml runs redis, web and a Celery worker, wired to Redis by service name"""
        services = self.yaml_file("docker-compose.yml").get("services") or {}
        missing = [s for s in ("redis", "web", "worker") if s not in services]
        self.assertFalse(missing, f"docker-compose.yml needs the services: {', '.join(missing)}. It has: {', '.join(services) or 'none'}.")
        self.assertTrue(str(services["redis"].get("image", "")).startswith("redis"), 'The redis service should use an official image, like image: redis:7-alpine.')
        command = services["worker"].get("command", "")
        command = " ".join(command) if isinstance(command, list) else str(command)
        self.assertTrue("celery" in command and "worker" in command, f'The worker\'s command should start a Celery worker (celery -A studio worker ...). It is: "{command}".')
        for name in ("web", "worker"):
            env = self.env_of(services[name])
            url = env.get("SPOTLIGHT_REDIS_URL", "")
            self.assertTrue(
                url.startswith("redis://redis:"),
                f"The {name} service should set SPOTLIGHT_REDIS_URL to redis://redis:6379/0 (inside compose, the "
                f"host name of a service is its name). It is {url!r}.",
            )
            self.assertEqual(env.get("SPOTLIGHT_CELERY_EAGER"), "0", f'The {name} service should set SPOTLIGHT_CELERY_EAGER: "0" so tasks go to the real worker.')

    def test_05_compose_shares_the_database(self):
        """web and worker share one database volume, so the worker sees the posts the web server saved"""
        compose = self.yaml_file("docker-compose.yml")
        services = compose.get("services") or {}

        def volume_names(service):
            return {str(v).split(":")[0] for v in (service.get("volumes") or [])}

        shared = volume_names(services.get("web", {})) & volume_names(services.get("worker", {}))
        self.assertTrue(shared, "Mount the same named volume in web and worker (for example studio-data:/data).")
        self.assertTrue(
            shared & set(compose.get("volumes") or {}),
            f"Declare the shared volume at the bottom of docker-compose.yml under volumes: ({', '.join(sorted(shared))}).",
        )

    def test_06_ci_workflow(self):
        """.github/workflows/ci.yml runs on push, checks out the code, checks migrations and runs the tests"""
        workflow = self.yaml_file(".github/workflows/ci.yml")
        triggers = workflow.get("on", workflow.get(True))  # YAML 1.1 reads a bare `on` as True
        triggers = [triggers] if isinstance(triggers, str) else list(triggers or [])
        self.assertIn("push", triggers, f"The workflow should run on push (on: [push, pull_request]). Its triggers: {triggers}.")
        jobs = workflow.get("jobs") or {}
        self.assertTrue(jobs, "The workflow needs at least one job under jobs:.")
        steps = [step for job in jobs.values() for step in (job.get("steps") or [])]
        uses = " ".join(str(s.get("uses", "")) for s in steps)
        runs = "\n".join(str(s.get("run", "")) for s in steps)
        self.assertIn("actions/checkout", uses, "The first step should be - uses: actions/checkout@v4, so the machine has your code.")
        self.assertIn("makemigrations --check", runs, "Add a step that runs: uv run python manage.py makemigrations --check --dry-run")
        self.assertIn("manage.py test", runs, "Add a step that runs your tests: uv run python manage.py test")
