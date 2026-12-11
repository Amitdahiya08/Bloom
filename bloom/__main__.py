"""Start Bloom: `uv run python -m bloom` (the start scripts do this for you).

Serves on http://127.0.0.1:4321 (BLOOM_PORT overrides), opens the browser once
the server answers (unless BLOOM_NO_BROWSER=1), and stops her site on exit.
"""
from __future__ import annotations

import json
import logging
import os
import sys
import threading
import time
import urllib.request
import webbrowser

import uvicorn

from . import __version__, system
from .config import Config, port as configured_port


def say(message: str) -> None:
    print(f"[bloom] {message}", flush=True)


def is_bloom(url: str) -> bool:
    try:
        with urllib.request.urlopen(url + "/api/health", timeout=1.5) as r:
            return "version" in json.loads(r.read().decode("utf-8"))
    except (OSError, ValueError):
        return False


def busy_hint(port: int) -> str:
    other = port + 1
    if system.IS_WINDOWS:
        return (
            "Close the other program, or start Bloom on another port (in PowerShell):  "
            f'$env:BLOOM_PORT="{other}"; powershell -ExecutionPolicy Bypass -File .\\start.ps1'
        )
    return f"Close the other program, or start Bloom on another port:  BLOOM_PORT={other} ./start.sh"


def open_browser_when_up(server: uvicorn.Server, url: str) -> None:
    for _ in range(300):
        if server.started:
            say(f"Opening {url} in your browser.")
            try:
                webbrowser.open(url)
            except Exception:  # noqa: BLE001  (no browser is not an error)
                say(f"Could not open a browser. Open {url} yourself.")
            return
        if server.should_exit:
            return
        time.sleep(0.1)


def main() -> int:
    port = configured_port()
    url = f"http://127.0.0.1:{port}"
    no_browser = os.environ.get("BLOOM_NO_BROWSER", "") not in ("", "0", "false", "no")

    if not system.port_free(port):
        if is_bloom(url):
            say(f"Bloom is already running at {url}")
            if not no_browser:
                webbrowser.open(url)
            return 0
        say(f"Port {port} is already in use by another program, so Bloom cannot start.")
        say(busy_hint(port))
        return 1

    logging.basicConfig(level=logging.INFO, format="[bloom] %(message)s")
    logging.getLogger("bloom").setLevel(logging.INFO)

    from .server import create_app

    config = Config()
    app = create_app(config)
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", access_log=False, lifespan="on")
    )
    say(f"Bloom {__version__} is starting at {url}")
    say(f"Your progress is saved in {config.data_dir}")
    if not no_browser:
        threading.Thread(target=open_browser_when_up, args=(server, url), daemon=True).start()
    say("Leave this window open while you learn. Press Ctrl+C here to stop Bloom.")
    try:
        server.run()
    except KeyboardInterrupt:
        pass
    finally:
        try:
            app.state.engine.workspace.stop_site()
        except Exception:  # noqa: BLE001
            pass
    say("Bloom stopped. See you soon.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
