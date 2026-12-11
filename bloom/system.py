"""Small cross-platform helpers: finding uv, starting and stopping child processes,
opening folders. Bloom runs on Windows and macOS, so: argument lists only (never a
shell string), utf-8 everywhere, and process groups so a child's children die too."""
from __future__ import annotations

import os
import shutil
import signal
import socket
import subprocess
import sys
from pathlib import Path

IS_WINDOWS = os.name == "nt"


def find_uv() -> str | None:
    """BLOOM_UV, then PATH, then the places the uv installers put it."""
    explicit = os.environ.get("BLOOM_UV")
    if explicit:
        return explicit
    found = shutil.which("uv")
    if found:
        return found
    exe = "uv.exe" if IS_WINDOWS else "uv"
    for candidate in (Path.home() / ".local" / "bin" / exe, Path.home() / ".cargo" / "bin" / exe):
        if candidate.is_file():
            return str(candidate)
    return None


def child_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    """Environment for every child process: utf-8 I/O, and none of Bloom's own
    virtualenv leaking into the learner's workspace commands."""
    env = dict(os.environ)
    for key in ("VIRTUAL_ENV", "DJANGO_SETTINGS_MODULE", "PYTHONHOME", "PYTHONPATH", "UV_PROJECT_ENVIRONMENT"):
        env.pop(key, None)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["NO_COLOR"] = "1"
    if extra:
        env.update(extra)
    return env


def group_kwargs() -> dict:
    """Start a child in its own process group, so it (and anything it starts) can be
    stopped as a whole, and so Ctrl+C in Bloom's terminal does not reach it first."""
    if IS_WINDOWS:
        # No CREATE_NO_WINDOW: the child shares Bloom's console, which CTRL_BREAK needs.
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def kill_tree(proc: subprocess.Popen, grace: float = 5.0) -> None:
    """terminate() then kill(), for the process and its children."""
    if proc.poll() is not None:
        return
    try:
        if IS_WINDOWS:
            # CTRL_BREAK reaches the whole group (uv and the python it started).
            try:
                proc.send_signal(signal.CTRL_BREAK_EVENT)
            except (OSError, ValueError):
                proc.terminate()
        else:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                proc.terminate()
        proc.wait(timeout=grace)
        return
    except subprocess.TimeoutExpired:
        pass
    if IS_WINDOWS:
        taskkill = shutil.which("taskkill")
        if taskkill:
            subprocess.run([taskkill, "/F", "/T", "/PID", str(proc.pid)], capture_output=True, check=False)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
    try:
        proc.kill()
    except OSError:
        pass
    try:
        proc.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        pass


def venv_python(workspace: Path) -> Path:
    if IS_WINDOWS:
        return workspace / ".venv" / "Scripts" / "python.exe"
    return workspace / ".venv" / "bin" / "python"


def port_free(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if os.name != "nt":
            # Like uvicorn: a port left in TIME_WAIT by a Bloom that just stopped is free to use.
            # (Not on Windows, where SO_REUSEADDR would let two programs share a port.)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((host, port))
        except OSError:
            return False
    return True


def open_folder(path: Path) -> str:
    """Open the folder in VS Code if `code` is on PATH, else in the OS file browser.
    Returns what it used."""
    code = shutil.which("code")
    if code:
        subprocess.Popen([code, str(path)], **_detached())
        return "vscode"
    if IS_WINDOWS:
        os.startfile(str(path))  # type: ignore[attr-defined]  # Windows only
        return "explorer"
    opener = "open" if sys.platform == "darwin" else "xdg-open"
    subprocess.Popen([opener, str(path)], **_detached())
    return "finder" if sys.platform == "darwin" else "file-browser"


def _detached() -> dict:
    kw: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    kw.update(group_kwargs())
    return kw
