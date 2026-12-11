"""The learner's studio: create it, scaffold projects into it, run Django commands
for her, run her site, open the folder. Bloom writes into the studio ONLY here
(create, scaffold without overwriting, and the commands she asks for)."""
from __future__ import annotations

import collections
import re
import shutil
import subprocess
import threading
import time
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import system
from .config import SITE_HOST, SITE_PORT

COPY_IGNORE = {"__pycache__", ".venv", ".DS_Store", "db.sqlite3", ".pytest_cache"}
SITE_LINES = 300
DEPS_TIMEOUT = 600.0  # uv add for a project's packages: downloads can be slow
NETWORK_WORDS = ("dns error", "failed to fetch", "failed to download", "connection", "network", "timed out",
                 "could not resolve", "unreachable", "offline", "tls", "certificate", "error sending request")


class WorkspaceError(Exception):
    def __init__(self, error: str, fix: str = "", log: str = "", status: int = 409):
        super().__init__(error)
        self.error = error
        self.fix = fix
        self.log = log
        self.status = status


def looks_like_studio(path: Path) -> bool:
    return (path / "manage.py").is_file() and (path / "studio" / "settings.py").is_file()


def copy_tree(src: Path, dst: Path, overwrite: bool = False) -> tuple[list[str], list[str]]:
    """Copy src into dst. Returns (copied, skipped) as posix paths relative to dst."""
    copied: list[str] = []
    skipped: list[str] = []
    for p in sorted(src.rglob("*")):
        rel = p.relative_to(src)
        if COPY_IGNORE & set(rel.parts):
            continue
        target = dst / rel
        if p.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif overwrite or not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)
            copied.append(rel.as_posix())
        else:
            skipped.append(rel.as_posix())
    return copied, skipped


def _norm_req(req: str) -> str:
    return re.sub(r"\s+", "", req).lower().replace("_", "-")


def shown_add_command(deps: list[str]) -> str:
    """The command as she would type it in her studio folder (quoted so < and > are
    safe in PowerShell, cmd and bash alike)."""
    return "uv add " + " ".join(f'"{d}"' for d in deps)


def missing_dependencies(ws: Path, deps: list[str]) -> list[str]:
    """Requirements not yet listed in her studio's pyproject.toml (all of them if it
    cannot be read). Lets a second Start skip the install."""
    try:
        data = tomllib.loads((ws / "pyproject.toml").read_text(encoding="utf-8"))
        have = {_norm_req(d) for d in data.get("project", {}).get("dependencies", []) if isinstance(d, str)}
    except (OSError, ValueError):
        return list(deps)
    return [d for d in deps if _norm_req(d) not in have]


def workspace_status(path: Path) -> dict:
    exists = path.is_dir()
    python_ok = system.venv_python(path).is_file() if exists else False
    return {
        "path": str(path),
        "exists": exists,
        "ready": exists and looks_like_studio(path) and python_ok,
        "python_ok": python_ok,
    }


COMMANDS = {
    "makemigrations": ["makemigrations"],
    "migrate": ["migrate"],
    "check": ["check"],
    "showmigrations": ["showmigrations"],
    "createsuperuser": ["createsuperuser", "--noinput"],
}


@dataclass
class CreateProgress:
    running: bool = False
    step: str = ""
    ok: bool | None = None
    lines: collections.deque = field(default_factory=lambda: collections.deque(maxlen=400))

    def public(self) -> dict:
        return {"running": self.running, "step": self.step, "ok": self.ok, "lines": list(self.lines)}


class Workspace:
    def __init__(self, starter_dir: Path, sync_timeout: float = 900.0):
        self.starter_dir = starter_dir
        self.sync_timeout = sync_timeout
        self.busy = threading.Lock()  # create and commands: one at a time
        self.progress = CreateProgress()
        self._site: subprocess.Popen | None = None
        self._site_lines: collections.deque[str] = collections.deque(maxlen=SITE_LINES)
        self._site_lock = threading.Lock()

    # ---- running things ---------------------------------------------------------------

    def _uv(self) -> str:
        uv = system.find_uv()
        if not uv:
            raise WorkspaceError(
                "Bloom cannot find uv, the tool that installs Python and Django.",
                "Close this window, open a new terminal and run the start script again; it installs uv.",
                status=500,
            )
        return uv

    def _stream(self, cmd: list[str], cwd: Path, timeout: float, on_line: Callable[[str], None], env: dict | None = None) -> int:
        """Run cmd, feeding each output line to on_line. Returns the exit code (-1 on timeout)."""
        proc = subprocess.Popen(
            cmd,
            cwd=str(cwd),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=system.child_env(env),
            text=True,
            encoding="utf-8",
            errors="replace",
            **system.group_kwargs(),
        )
        timed_out = threading.Event()

        def on_timeout() -> None:
            timed_out.set()
            system.kill_tree(proc)

        timer = threading.Timer(timeout, on_timeout)
        timer.daemon = True
        timer.start()
        try:
            assert proc.stdout is not None
            for line in proc.stdout:
                on_line(line.rstrip("\n"))
            code = proc.wait()
        finally:
            timer.cancel()
        return -1 if timed_out.is_set() else code

    def _manage(self, ws: Path, args: list[str], timeout: float = 180.0, env: dict | None = None) -> tuple[int, str]:
        lines: list[str] = []
        cmd = [self._uv(), "run", "--quiet", "--project", str(ws), "python", "manage.py", *args]
        code = self._stream(cmd, ws, timeout, lines.append, env)
        return code, "\n".join(lines)

    # ---- create -----------------------------------------------------------------------

    def create(self, ws: Path) -> str:
        """Copy the starter, install Python + Django, migrate. Returns the log.
        Safe to repeat: an existing studio is completed, never overwritten."""
        if not self.busy.acquire(blocking=False):
            raise WorkspaceError("Bloom is already busy in your studio.", "Wait a moment and try again.")
        log: list[str] = []
        prog = self.progress = CreateProgress(running=True)

        def say(line: str) -> None:
            log.append(line)
            prog.lines.append(line)

        try:
            ws = ws.expanduser()
            if ws.exists() and not ws.is_dir():
                raise WorkspaceError(f"{ws} is a file, not a folder.", "Choose another place for your studio in Settings.")
            if ws.is_dir() and any(ws.iterdir()) and not looks_like_studio(ws):
                raise WorkspaceError(
                    f"The folder {ws} already has other files in it.",
                    "Choose an empty or new folder for your studio in Settings.",
                )
            prog.step = "copy"
            if looks_like_studio(ws):
                say(f"Your studio already exists at {ws}. Finishing its setup.")
            else:
                ws.mkdir(parents=True, exist_ok=True)
                copied, _ = copy_tree(self.starter_dir, ws)
                say(f"Copied the starter studio ({len(copied)} files) to {ws}")
            uv = self._uv()
            prog.step = "install"
            say("Installing Python 3.13, Django and Django REST Framework (the first time takes a minute or two)...")
            say(f"$ uv sync --project {ws}")
            code = self._stream([uv, "sync", "--project", str(ws)], ws, self.sync_timeout, say)
            if code != 0:
                raise WorkspaceError(
                    "Installing Python and Django did not finish.",
                    "Check your internet connection and try again. If an antivirus is scanning, give it a minute.",
                    "\n".join(log),
                    status=500,
                )
            prog.step = "migrate"
            say("Creating your database...")
            say("$ uv run python manage.py migrate")
            code = self._stream([uv, "run", "--quiet", "--project", str(ws), "python", "manage.py", "migrate"], ws, 300, say)
            if code != 0:
                raise WorkspaceError("Setting up the database did not finish.", "Try again; the log below says what went wrong.", "\n".join(log), status=500)
            prog.step = "done"
            prog.ok = True
            say("Your studio is ready.")
            return "\n".join(log)
        except WorkspaceError as exc:
            prog.ok = False
            if not exc.log:
                exc.log = "\n".join(log)
            raise
        except OSError as exc:
            prog.ok = False
            raise WorkspaceError(f"Bloom could not write to {ws}: {exc}", "Choose a folder you own in Settings.", "\n".join(log), status=500) from exc
        finally:
            prog.running = False
            self.busy.release()

    # ---- scaffold ---------------------------------------------------------------------

    def scaffold(self, ws: Path, scaffold_dir: Path) -> tuple[list[str], list[str]]:
        if not looks_like_studio(ws):
            raise WorkspaceError("Your studio folder is missing.", "Create your studio first (Home or Settings).")
        if not scaffold_dir.is_dir():
            return [], []
        return copy_tree(scaffold_dir, ws, overwrite=False)

    # ---- project dependencies (docs/ULTIMATE.md section 2) ---------------------------

    def add_dependencies(self, ws: Path, deps: list[str], timeout: float = DEPS_TIMEOUT) -> dict:
        """`uv add <deps>` in her studio. Returns {ok, command, log, skipped}; raises
        WorkspaceError (with the log) when it fails. Already-listed packages are
        skipped, so pressing Start again is cheap and safe."""
        command = shown_add_command(deps)
        if not deps:
            return {"ok": True, "command": "", "log": "", "skipped": True}
        if not looks_like_studio(ws):
            raise WorkspaceError("Your studio folder is missing.", "Create your studio first (Home or Settings).")
        todo = missing_dependencies(ws, deps)
        if not todo:
            return {"ok": True, "command": command, "log": "These packages are already in your studio: " + ", ".join(deps), "skipped": True}
        uv = self._uv()
        if not self.busy.acquire(blocking=False):
            raise WorkspaceError("Bloom is already busy in your studio.", "Wait a moment and try again.")
        lines = [f"$ {command}"]
        try:
            code = self._stream([uv, "add", "--project", str(ws), *deps], ws, timeout, lines.append)
        except OSError as exc:
            raise WorkspaceError(f"Bloom could not run uv in {ws}: {exc}", "Restart Bloom and try again.", "\n".join(lines), status=500) from exc
        finally:
            self.busy.release()
        log = "\n".join(lines)
        if code == -1:
            raise WorkspaceError(
                "Installing this project's packages took too long and was stopped.",
                f"Check your internet connection, then press Start again (or run {command} in your studio folder).",
                log + "\n(Stopped after {:.0f} minutes.)".format(timeout / 60),
                status=504,
            )
        if code != 0:
            low = log.lower()
            if any(w in low for w in NETWORK_WORDS):
                error = "Bloom could not download this project's packages. It looks like there is no internet connection."
                fix = f"Connect to the internet, then press Start again (or run {command} in your studio folder)."
            elif "not found in the package registry" in low:
                error = "A package this project needs was not found on PyPI."
                fix = "This is a problem in Bloom's project content, not your code. Tell whoever maintains Bloom; the log below names the package."
            elif "no solution found" in low or "unsatisfiable" in low:
                error = "This project's packages do not fit together with your studio's packages."
                fix = "Read the log below. If you added packages yourself, remove them from pyproject.toml and press Start again."
            else:
                error = "Installing this project's packages did not finish."
                fix = f"Read the log below, then press Start again (or run {command} in your studio folder)."
            raise WorkspaceError(error, fix, log, status=502)
        return {"ok": True, "command": command, "log": log, "skipped": False}

    # ---- commands ---------------------------------------------------------------------

    def command(self, ws: Path, name: str, username: str = "", password: str = "", email: str = "") -> dict:
        if name not in COMMANDS:
            raise WorkspaceError(f'"{name}" is not a command Bloom can run.', f"Use one of: {', '.join(COMMANDS)}.", status=400)
        if not workspace_status(ws)["ready"]:
            raise WorkspaceError("Your studio is not ready yet.", "Create your studio first (Home or Settings).")
        env = None
        shown = f"uv run python manage.py {name}"
        if name == "createsuperuser":
            if not username.strip() or not password:
                raise WorkspaceError("An admin user needs a username and a password.", "Fill in both and try again.", status=400)
            env = {
                "DJANGO_SUPERUSER_USERNAME": username.strip(),
                "DJANGO_SUPERUSER_PASSWORD": password,
                "DJANGO_SUPERUSER_EMAIL": email.strip(),
            }
            shown = "uv run python manage.py createsuperuser"
        if not self.busy.acquire(blocking=False):
            raise WorkspaceError("Bloom is already busy in your studio.", "Wait a moment and try again.")
        try:
            code, output = self._manage(ws, COMMANDS[name], env=env)
        finally:
            self.busy.release()
        if code == -1:
            output += "\n(Stopped: the command took too long.)"
        return {"ok": code == 0, "command": shown, "output": output}

    # ---- her site ---------------------------------------------------------------------

    @property
    def site_url(self) -> str:
        return f"http://{SITE_HOST}:{SITE_PORT}/"

    def site_status(self) -> dict:
        with self._site_lock:
            proc = self._site
            running = proc is not None and proc.poll() is None
            return {
                "running": running,
                "url": self.site_url,
                "command": f"uv run python manage.py runserver {SITE_HOST}:{SITE_PORT}",
                "exit_code": None if proc is None or running else proc.returncode,
                "output": list(self._site_lines),
            }

    def start_site(self, ws: Path) -> dict:
        with self._site_lock:
            if self._site is not None and self._site.poll() is None:
                pass
            else:
                self._start_site_locked(ws)
        # Give runserver a moment, so an instant crash (syntax error) shows right away.
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            st = self.site_status()
            if not st["running"] or any("Starting development server" in line or "Quit the server" in line for line in st["output"]):
                break
            time.sleep(0.2)
        return self.site_status()

    def _start_site_locked(self, ws: Path) -> None:
        if not workspace_status(ws)["ready"]:
            raise WorkspaceError("Your studio is not ready yet.", "Create your studio first (Home or Settings).")
        if not system.port_free(SITE_PORT, SITE_HOST):
            raise WorkspaceError(
                f"Something else is already using port {SITE_PORT}, so your site cannot start.",
                "Close the other program or terminal that runs a server (maybe an earlier runserver), then try again.",
            )
        self._site_lines.clear()
        self._site_lines.append("$ uv run python manage.py migrate")
        code, output = self._manage(ws, ["migrate"])
        self._site_lines.extend(output.splitlines())
        if code != 0:
            raise WorkspaceError("Your database could not be updated, so your site did not start.", "Read the output, fix the error, then try again.", output)
        py = system.venv_python(ws)
        cmd = [str(py), "manage.py", "runserver", f"{SITE_HOST}:{SITE_PORT}", "--noreload"]
        self._site_lines.append(f"$ uv run python manage.py runserver {SITE_HOST}:{SITE_PORT}")
        proc = subprocess.Popen(
            cmd,
            cwd=str(ws),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=system.child_env({"PYTHONUNBUFFERED": "1"}),
            text=True,
            encoding="utf-8",
            errors="replace",
            **system.group_kwargs(),
        )
        self._site = proc
        threading.Thread(target=self._pump, args=(proc,), daemon=True).start()

    def _pump(self, proc: subprocess.Popen) -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            self._site_lines.append(line.rstrip("\n"))

    def stop_site(self) -> dict:
        with self._site_lock:
            proc = self._site
            if proc is not None and proc.poll() is None:
                system.kill_tree(proc)
                self._site_lines.append("(Your site was stopped.)")
        return self.site_status()

    # ---- open folder ------------------------------------------------------------------

    def open(self, ws: Path) -> str:
        if not ws.is_dir():
            raise WorkspaceError("Your studio folder does not exist yet.", "Create your studio first (Home or Settings).")
        try:
            return system.open_folder(ws)
        except OSError as exc:
            raise WorkspaceError(f"Bloom could not open {ws}: {exc}", f"Open it yourself: {ws}", status=500) from exc
