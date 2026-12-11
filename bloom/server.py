"""Bloom's HTTP API (docs/SPEC.md section 7) and the web app (web/dist).

Thin layer: parse the request, call the Engine, return JSON. Errors are always
{"error": "plain sentence", "fix": "what to do"} with a 4xx/5xx status.
"""
from __future__ import annotations

import logging
import sys
from contextlib import asynccontextmanager
from typing import Any
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import __version__, system
from .config import Config
from .content import ContentError, load_content
from .engine import BloomError, Engine
from .progress import Store
from .runner import Runner
from .workspace import Workspace, WorkspaceError

log = logging.getLogger("bloom")

NO_DIST_PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Bloom</title>
<style>body{font-family:system-ui,sans-serif;background:#fff7fa;color:#3b2a33;display:grid;place-items:center;min-height:100vh;margin:0}
main{max-width:34rem;padding:2rem;border-radius:1rem;background:#fff;box-shadow:0 8px 30px #e84a8a22}code{background:#fde7f0;padding:.1rem .3rem;border-radius:.3rem}</style>
</head><body><main><h1>Bloom's web app is not built yet</h1>
<p>The server is running, but <code>web/dist</code> is missing. Build it once:</p>
<p><code>cd web</code><br><code>npm install</code><br><code>npm run build</code></p>
<p>Then reload this page. The API is up at <code>/api/health</code>.</p></main></body></html>"""


# ---------------------------------------------------------------------------- bodies


class Body(BaseModel):
    model_config = ConfigDict(extra="ignore")


class LearnerBody(Body):
    name: str = ""
    why: str = ""
    target_package: str = ""
    daily_goal_xp: int = 60


class QuizBody(Body):
    index: int
    answer: int


class HintBody(Body):
    level: str


class ChecklistBody(Body):
    items: list[bool]


class WorkspaceCreateBody(Body):
    path: str | None = None


class CommandBody(Body):
    name: str
    username: str = ""
    password: str = ""
    email: str = ""


class SettingsBody(Body):
    theme: str | None = None
    workspace_path: str | None = None
    sound: bool | None = None
    ai: str | None = None
    look: str | None = None


class DsaSolveBody(Body):
    slug: str
    minutes: int | None = None
    note: str | None = None


class PreviewBody(Body):
    on: bool


class ResetBody(Body):
    confirm: str = ""


# ---------------------------------------------------------------------------- app


def _err(status: int, error: str, fix: str = "", **extra: Any) -> JSONResponse:
    return JSONResponse({"error": error, "fix": fix, **extra}, status_code=status)


def _loopback_origin(origin: str) -> bool:
    try:
        host = urlparse(origin).hostname
    except ValueError:
        return False
    return host in ("127.0.0.1", "localhost", "::1")


def create_app(config: Config | None = None) -> FastAPI:
    config = config or Config()
    try:
        content = load_content(config.content_dir)
    except ContentError as exc:
        raise SystemExit(f"[bloom] Bloom cannot read its content:\n{exc}") from exc
    if content.dsa_errors:
        log.warning("content/dsa/neetcode150.yml has %d problem(s), so DSA Daily is empty. Details: uv run python scripts/content_check.py", len(content.dsa_errors))
    for slug, errors in content.errors.items():
        log.warning(
            "Project %s has %d content problem(s) and is left out until fixed. Details: uv run python scripts/content_check.py %s",
            slug, len(errors), slug,
        )
    store = Store(config.db_path)
    workspace = Workspace(content.starter_dir, config.sync_timeout)
    runner = Runner(config.grader, config.runs_dir, config.run_timeout)
    engine = Engine(config, content, store, workspace, runner)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        workspace.stop_site()
        if engine.preview_store is not None:
            engine.preview_store.close()
        store.close()

    app = FastAPI(title="Bloom", version=__version__, docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.engine = engine
    app.state.config = config

    # Bloom listens on loopback only, but a web page elsewhere could still try to
    # send requests to it. Refuse any browser request from a non-local origin.
    @app.middleware("http")
    async def same_machine_only(request: Request, call_next):
        origin = request.headers.get("origin")
        if origin and not _loopback_origin(origin):
            return _err(403, "Requests from other websites are not allowed.", "Open Bloom at http://127.0.0.1:4321.")
        return await call_next(request)

    @app.exception_handler(BloomError)
    async def bloom_error(_r: Request, exc: BloomError):
        return _err(exc.status, exc.error, exc.fix, **exc.extra)

    @app.exception_handler(WorkspaceError)
    async def workspace_error(_r: Request, exc: WorkspaceError):
        return _err(exc.status, exc.error, exc.fix, log=exc.log)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_r: Request, exc: RequestValidationError):
        parts = []
        for e in exc.errors():
            loc = ".".join(str(x) for x in e.get("loc", []) if x != "body")
            parts.append(f"{loc or 'body'}: {e.get('msg')}")
        return _err(400, "Bloom could not read that request (" + "; ".join(parts) + ").", "Reload the page and try again.")

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        if exc.status_code == 404:
            return _err(404, f"Nothing here: {request.url.path}", "Check the address.")
        if exc.status_code == 405:
            return _err(405, f"{request.method} is not allowed on {request.url.path}.", "Check the method.")
        return _err(exc.status_code, str(exc.detail), "")

    @app.exception_handler(Exception)
    async def crash(_r: Request, exc: Exception):
        log.exception("Unexpected error")
        return _err(500, f"Something went wrong inside Bloom: {exc}", "Try again. If it keeps happening, restart Bloom.")

    # ---- general ---------------------------------------------------------------------

    @app.get("/api/health")
    def health():
        uv = system.find_uv()
        return {
            "ok": uv is not None and not content.errors and not content.dsa_errors,
            "uv": uv,
            "version": __version__,
            "python": sys.version.split()[0],
            "content_ok": not content.errors and not content.dsa_errors,
            "workspace": engine.state()["workspace"],
        }

    @app.get("/api/state")
    def state():
        return engine.state()

    @app.post("/api/learner")
    def learner(body: LearnerBody):
        return engine.welcome(body.name, body.why, body.target_package, body.daily_goal_xp)

    @app.get("/api/journey")
    def journey():
        return engine.journey()

    @app.get("/api/meter/history")
    def meter_history():
        return engine.meter_history()

    @app.get("/api/badges")
    def badges():
        return engine.badges()

    @app.get("/api/settings")
    def get_settings():
        return engine.settings()

    @app.post("/api/settings")
    def post_settings(body: SettingsBody):
        return engine.update_settings(body.model_dump(exclude_unset=True))

    @app.post("/api/preview")
    def preview(body: PreviewBody):
        return engine.set_preview(body.on)

    @app.post("/api/reset")
    def reset(body: ResetBody):
        if body.confirm != "RESET":
            raise BloomError(400, "Progress was not reset.", 'Type RESET (in capitals) to confirm.')
        return engine.reset()

    # ---- projects and stages ---------------------------------------------------------

    @app.get("/api/projects/{slug}")
    def project(slug: str):
        return engine.project(slug)

    @app.post("/api/projects/{slug}/start")
    def start_project(slug: str):
        return engine.start_project(slug)

    base = "/api/projects/{slug}/stages/{stage}"

    @app.get(base)
    def stage(slug: str, stage: str):
        return engine.stage(slug, stage)

    @app.post(base + "/lesson-done")
    def lesson_done(slug: str, stage: str):
        return engine.lesson_done(slug, stage)

    @app.post(base + "/quiz")
    def quiz(slug: str, stage: str, body: QuizBody):
        return engine.quiz(slug, stage, body.index, body.answer)

    @app.post(base + "/hint")
    def hint(slug: str, stage: str, body: HintBody):
        return engine.hint(slug, stage, body.level)

    @app.post(base + "/run")
    def run(slug: str, stage: str):
        return engine.run(slug, stage)

    @app.post(base + "/checklist")
    def checklist(slug: str, stage: str, body: ChecklistBody):
        return engine.checklist(slug, stage, body.items)

    @app.post(base + "/recall-done")
    def recall_done(slug: str, stage: str):
        return engine.recall_done(slug, stage)

    @app.get(base + "/build-prompt")
    def build_prompt(slug: str, stage: str):
        return engine.build_prompt(slug, stage)

    # ---- DSA Daily (docs/ULTIMATE.md section 5) --------------------------------------

    @app.get("/api/dsa")
    def dsa():
        return engine.dsa()

    @app.post("/api/dsa/solve")
    def dsa_solve(body: DsaSolveBody):
        return engine.dsa_solve(body.slug, body.minutes, body.note)

    @app.post("/api/dsa/swap")
    def dsa_swap():
        return engine.dsa_swap()

    # ---- workspace and her site -----------------------------------------------------

    @app.post("/api/workspace/create")
    def workspace_create(body: WorkspaceCreateBody | None = None):
        return engine.create_workspace(body.path if body else None)

    @app.get("/api/workspace/progress")
    def workspace_progress():
        return workspace.progress.public()

    @app.post("/api/workspace/command")
    def workspace_command(body: CommandBody):
        engine._no_preview("Studio commands")
        return workspace.command(engine.workspace_path(), body.name, body.username, body.password, body.email)

    @app.post("/api/workspace/open")
    def workspace_open():
        return {"ok": True, "opened_with": workspace.open(engine.workspace_path()), "path": str(engine.workspace_path())}

    @app.get("/api/site")
    def site():
        return workspace.site_status()

    @app.post("/api/site/start")
    def site_start():
        return workspace.start_site(engine.workspace_path())

    @app.post("/api/site/stop")
    def site_stop():
        return workspace.stop_site()

    @app.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    def api_not_found(rest: str):
        raise BloomError(404, f"Bloom has no API at /api/{rest}.", "Check the address.")

    # ---- the web app (SPA) ----------------------------------------------------------

    dist = config.web_dist.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        index = dist / "index.html"
        if not index.is_file():
            return HTMLResponse(NO_DIST_PAGE, status_code=200)
        if path:
            candidate = (dist / path).resolve()
            if candidate.is_file() and candidate.is_relative_to(dist):
                headers = {"Cache-Control": "public, max-age=31536000, immutable"} if path.startswith("assets/") else None
                return FileResponse(candidate, headers=headers)
            if path.startswith("assets/"):
                return _err(404, f"Nothing here: /{path}", "Rebuild the web app (npm run build in web/).")
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

    return app


def _app_from_env() -> FastAPI:
    """For `uvicorn bloom.server:app` during development."""
    return create_app()


def __getattr__(name: str):
    if name == "app":
        return _app_from_env()
    raise AttributeError(name)
