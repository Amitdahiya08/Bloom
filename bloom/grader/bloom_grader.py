"""
Bloom's grader. It runs INSIDE the learner's workspace environment (their
.venv, with their Django), never inside Bloom's own environment:

    uv run --project <workspace> python <this file> --workspace <workspace> \
        --test <stage-slug>=<path/to/test_stage.py> [--test ...] --out <result.json>

It writes one JSON document (see docs/SPEC.md, "Grader result") and always
exits 0 unless its own arguments are wrong, so the caller reads the JSON.

Phases, in order; the first that fails stops the run:
  setup      django.setup() (syntax errors, bad settings)
  check      manage.py check
  migrations models changed but makemigrations not run
  tests      the stage tests (Django test runner, fresh SQLite test database)
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import json
import os
import sys
import time
import traceback
import unittest
from pathlib import Path

GRADER_DIR = Path(__file__).resolve().parent


def friendly_exception(exc: BaseException, workspace: Path) -> str:
    """One line for a beginner: the error, and the deepest line of THEIR code that raised it."""
    tb = traceback.extract_tb(exc.__traceback__)
    where = ""
    ws = str(workspace.resolve())
    for frame in reversed(tb):
        fn = str(Path(frame.filename).resolve()) if frame.filename else ""
        if fn.startswith(ws) and ".venv" not in fn:
            rel = os.path.relpath(fn, ws).replace("\\", "/")
            where = f" (in {rel}, line {frame.lineno}: `{(frame.line or '').strip()}`)"
            break
    if isinstance(exc, SyntaxError):
        rel = exc.filename or "?"
        try:
            rel = os.path.relpath(rel, ws).replace("\\", "/")
        except ValueError:
            pass
        return f"Python cannot read your code: {exc.msg} in {rel}, line {exc.lineno}. Check brackets, colons and indentation there."
    return f"Your code raised {type(exc).__name__}: {exc}{where}"


class Collector(unittest.TestResult):
    def __init__(self, stage_of, workspace):
        super().__init__()
        self.stage_of = stage_of
        self.workspace = workspace
        self.items: list[dict] = []
        self._start = 0.0

    def _title(self, test) -> str:
        doc = test.shortDescription()
        return doc or test._testMethodName.replace("_", " ").removeprefix("test ").capitalize()

    def _add(self, test, status, message="", details=""):
        self.items.append(
            {
                "stage": self.stage_of(test),
                "id": test.id().split(".", 1)[-1],
                "title": self._title(test),
                "status": status,
                "message": message,
                "details": details,
                "duration_ms": int((time.perf_counter() - self._start) * 1000),
            }
        )

    def startTest(self, test):
        super().startTest(test)
        self._start = time.perf_counter()

    def addSuccess(self, test):
        super().addSuccess(test)
        self._add(test, "pass")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        _, value, tb = err
        msg = str(value).strip() or "This check did not pass."
        self._add(test, "fail", msg, "".join(traceback.format_exception(value)))

    def addError(self, test, err):
        super().addError(test, err)
        _, value, _ = err
        if not hasattr(test, "_testMethodName"):  # setUpClass / module import errors
            self.items.append(
                {
                    "stage": self.stage_of(test),
                    "id": str(test),
                    "title": "Preparing the tests",
                    "status": "error",
                    "message": friendly_exception(value, self.workspace),
                    "details": "".join(traceback.format_exception(value)),
                    "duration_ms": 0,
                }
            )
            return
        self._add(test, "error", friendly_exception(value, self.workspace), "".join(traceback.format_exception(value)))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._add(test, "skip", reason)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", required=True)
    ap.add_argument("--test", action="append", default=[], help="stage-slug=path/to/test_stage.py")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    workspace = Path(args.workspace).resolve()
    out = Path(args.out)
    started = time.perf_counter()
    result: dict = {"ok": False, "phase": "setup", "message": "", "details": "", "tests": []}

    def finish() -> int:
        result["duration_ms"] = int((time.perf_counter() - started) * 1000)
        result["summary"] = {
            s: sum(1 for t in result["tests"] if t["status"] == s) for s in ("pass", "fail", "error", "skip")
        }
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2), encoding="utf-8")
        return 0

    os.chdir(workspace)
    sys.path.insert(0, str(workspace))
    sys.path.insert(1, str(GRADER_DIR))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "studio.settings")

    # Phase: setup
    try:
        import django

        django.setup()
    except BaseException as exc:  # noqa: BLE001  (anything the learner's code throws)
        result["message"] = "Django could not start. " + friendly_exception(exc, workspace)
        result["details"] = traceback.format_exc()
        return finish()

    from django.core.management import call_command

    # Phase: check
    result["phase"] = "check"
    buf = io.StringIO()
    try:
        call_command("check", stdout=buf, stderr=buf)
    except BaseException as exc:  # noqa: BLE001
        text = str(exc)
        if exc.__class__.__name__ == "SystemCheckError":
            result["message"] = "Django's own check found a problem in your project:\n" + text.strip()
        else:
            result["message"] = "Django's check could not run. " + friendly_exception(exc, workspace)
        result["details"] = traceback.format_exc()
        return finish()

    # Phase: migrations
    result["phase"] = "migrations"
    buf = io.StringIO()
    try:
        call_command("makemigrations", check=True, dry_run=True, stdout=buf, stderr=buf)
    except SystemExit:
        changes = buf.getvalue().strip()
        result["message"] = (
            "Your models changed, but Django has no migration for the change yet. "
            "Run this in your studio folder, then test again:\n\n"
            "    uv run python manage.py makemigrations\n\n"
            "(Or press \"Make migrations\" in Bloom.)"
        )
        result["details"] = changes
        return finish()
    except BaseException as exc:  # noqa: BLE001
        result["message"] = "Checking migrations failed. " + friendly_exception(exc, workspace)
        result["details"] = traceback.format_exc()
        return finish()

    # Phase: tests
    result["phase"] = "tests"
    from django.test.utils import get_runner
    from django.conf import settings

    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    module_stage: dict[str, str] = {}
    for i, spec_arg in enumerate(args.test):
        stage, _, path = spec_arg.partition("=")
        modname = f"bloom_stage_{i}_{stage.replace('-', '_')}"
        module_stage[modname] = stage
        try:
            spec = importlib.util.spec_from_file_location(modname, path)
            mod = importlib.util.module_from_spec(spec)
            sys.modules[modname] = mod
            spec.loader.exec_module(mod)
            suite.addTests(loader.loadTestsFromModule(mod))
        except BaseException as exc:  # noqa: BLE001
            result["tests"].append(
                {
                    "stage": stage,
                    "id": f"{stage}:load",
                    "title": "Loading this stage's tests",
                    "status": "error",
                    "message": friendly_exception(exc, workspace),
                    "details": traceback.format_exc(),
                    "duration_ms": 0,
                }
            )

    def stage_of(test) -> str:
        mod = type(test).__module__ if hasattr(test, "_testMethodName") else str(test)
        for name, stage in module_stage.items():
            if name in mod:
                return stage
        return "?"

    TestRunner = get_runner(settings)
    runner = TestRunner(verbosity=0, interactive=False)
    collector = Collector(stage_of, workspace)
    sink = io.StringIO()
    old_stdout, old_stderr = sys.stdout, sys.stderr
    try:
        runner.setup_test_environment()
        sys.stdout = sys.stderr = sink  # learner print()s must not break our JSON
        try:
            old_config = runner.setup_databases()
        except BaseException as exc:  # noqa: BLE001
            sys.stdout, sys.stderr = old_stdout, old_stderr
            result["message"] = "Bloom could not build a test database from your migrations. " + friendly_exception(
                exc, workspace
            )
            result["details"] = traceback.format_exc()
            return finish()
        try:
            suite.run(collector)
        finally:
            runner.teardown_databases(old_config)
            runner.teardown_test_environment()
    finally:
        sys.stdout, sys.stderr = old_stdout, old_stderr

    result["tests"].extend(collector.items)
    result["output"] = sink.getvalue()[-4000:]
    bad = [t for t in result["tests"] if t["status"] in ("fail", "error")]
    result["ok"] = not bad and any(t["status"] == "pass" for t in result["tests"])
    result["message"] = (
        "Every check passed." if result["ok"] else f"{len(bad)} check(s) need a little more love."
    )
    return finish()


if __name__ == "__main__":
    sys.exit(main())
