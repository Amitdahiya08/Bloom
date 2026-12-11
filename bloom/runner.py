"""Runs the grader (bloom/grader/bloom_grader.py) inside the learner's studio env.
One run at a time, 180 s timeout. The grader writes a JSON result; if it does not,
the run is reported as phase "crash" with the last lines of output."""
from __future__ import annotations

import json
import subprocess
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path

from . import system


class RunnerBusy(Exception):
    pass


def crash(message: str, output: str = "") -> dict:
    return {
        "ok": False,
        "phase": "crash",
        "message": message,
        "details": output[-4000:],
        "tests": [],
        "summary": {"pass": 0, "fail": 0, "error": 0, "skip": 0},
        "duration_ms": 0,
        "output": output[-4000:],
    }


class Runner:
    def __init__(self, grader: Path, runs_dir: Path, timeout: float = 180.0):
        self.grader = grader
        self.runs_dir = runs_dir
        self.timeout = timeout
        self.lock = threading.Lock()

    def new_id(self, now: datetime) -> str:
        return now.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]

    def run(self, workspace: Path, tests: list[tuple[str, Path]], run_id: str) -> dict:
        """tests: (stage slug, test file) for the current stage and every earlier graded
        stage of the project. Raises RunnerBusy if a run is already going."""
        if not self.lock.acquire(blocking=False):
            raise RunnerBusy()
        try:
            return self._run(workspace, tests, run_id)
        finally:
            self.lock.release()

    def _run(self, workspace: Path, tests: list[tuple[str, Path]], run_id: str) -> dict:
        uv = system.find_uv()
        if not uv:
            return crash("Bloom cannot find uv, so it cannot run your checks. Run the start script again; it installs uv.")
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        out = self.runs_dir / f"{run_id}.json"
        out.unlink(missing_ok=True)
        cmd = [uv, "run", "--quiet", "--project", str(workspace), "python", str(self.grader), "--workspace", str(workspace), "--out", str(out)]
        for stage, path in tests:
            cmd += ["--test", f"{stage}={path}"]
        started = time.perf_counter()
        proc = subprocess.Popen(
            cmd,
            cwd=str(workspace),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=system.child_env(),
            text=True,
            encoding="utf-8",
            errors="replace",
            **system.group_kwargs(),
        )
        try:
            output, _ = proc.communicate(timeout=self.timeout)
        except subprocess.TimeoutExpired:
            system.kill_tree(proc)
            output = ""
            try:
                output, _ = proc.communicate(timeout=5)
            except (subprocess.TimeoutExpired, ValueError):
                pass
            return crash(
                f"Your checks took longer than {int(self.timeout)} seconds, so Bloom stopped them. "
                "Look for a loop that never ends, or code that waits for input.",
                output or "",
            )
        if not out.is_file():
            tail = "\n".join((output or "").strip().splitlines()[-30:])
            return crash("The checks could not start in your studio. The technical details show what went wrong.", tail)
        try:
            result = json.loads(out.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return crash(f"Bloom could not read the check results: {exc}", output or "")
        result.setdefault("duration_ms", int((time.perf_counter() - started) * 1000))
        return result
