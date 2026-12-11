"""
Release gate: proves every stage's tests are meaningful and solvable.

For each project and each stage k (in project.yml order), in a throwaway
workspace under data/gate/<project>/:
  1. starter + project scaffold + reference overlays 01..k-1  -> stage k's tests must FAIL (at least one)
  2. + reference overlay k                                   -> stages 1..k's tests must all PASS

Usage (from the repo root):
    uv run python scripts/gate.py                     # every project
    uv run python scripts/gate.py petal-diary         # one project
    uv run python scripts/gate.py petal-diary --stage 03-models   # up to one stage

Exit code 0 only if every check holds.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
STARTER = CONTENT / "starter"
GRADER = ROOT / "bloom" / "grader" / "bloom_grader.py"
GATE_DIR = ROOT / "data" / "gate"


def uv() -> str:
    exe = shutil.which("uv")
    if not exe:
        sys.exit("uv is not on PATH")
    return exe


def copy_tree(src: Path, dst: Path, overwrite: bool = True) -> None:
    for p in src.rglob("*"):
        if "__pycache__" in p.parts or p.name == ".DS_Store":
            continue
        rel = p.relative_to(src)
        target = dst / rel
        if p.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif overwrite or not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)


def fresh_workspace(ws: Path) -> None:
    """Everything except .venv is wiped, then the starter is copied in."""
    ws.mkdir(parents=True, exist_ok=True)
    for child in ws.iterdir():
        if child.name == ".venv":
            continue
        shutil.rmtree(child) if child.is_dir() else child.unlink()
    copy_tree(STARTER, ws)


def run_grader(ws: Path, tests: list[tuple[str, Path]]) -> dict:
    out = ws.parent / f"{ws.name}-result.json"
    if out.exists():
        out.unlink()
    cmd = [uv(), "run", "--quiet", "--project", str(ws), "python", str(GRADER), "--workspace", str(ws), "--out", str(out)]
    for slug, path in tests:
        cmd += ["--test", f"{slug}={path}"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if not out.exists():
        return {"ok": False, "phase": "crash", "message": proc.stderr[-2000:], "tests": []}
    return json.loads(out.read_text(encoding="utf-8"))


def describe(res: dict) -> str:
    lines = [f"    phase={res.get('phase')} ok={res.get('ok')} {res.get('message', '')[:300]}"]
    for t in res.get("tests", []):
        if t["status"] != "pass":
            lines.append(f"      [{t['status']}] {t['stage']} :: {t['title']} -- {t['message'][:300]}")
    return "\n".join(lines)


def gate_project(slug: str, only_until: str | None) -> bool:
    pdir = CONTENT / "projects" / slug
    meta = yaml.safe_load((pdir / "project.yml").read_text(encoding="utf-8"))
    # Self-checked stages (graded: false) have no tests and no reference.
    stages = [s["slug"] for s in meta["stages"] if s.get("graded", True)]
    ws = GATE_DIR / slug / "ws"
    deps = [str(d) for d in (meta.get("dependencies") or [])]
    ok = True
    print(f"== {slug} ({len(stages)} stages)")
    for k, stage in enumerate(stages):
        fresh_workspace(ws)
        if deps:  # ultimate projects pull in extra packages (docs/ULTIMATE.md section 2)
            add = subprocess.run([uv(), "add", "--quiet", "--project", str(ws), *deps], capture_output=True, text=True, timeout=600)
            if add.returncode != 0:
                print(f"  FAIL {stage}: uv add {' '.join(deps)} failed:\n{add.stderr[-1500:]}")
                return False
        if (pdir / "scaffold").exists():
            copy_tree(pdir / "scaffold", ws)
        for prev in stages[:k]:
            copy_tree(pdir / "reference" / prev, ws)
        test_file = pdir / "stages" / stage / "test_stage.py"
        before = run_grader(ws, [(stage, test_file)])
        failing = before.get("phase") != "tests" or any(t["status"] in ("fail", "error") for t in before["tests"])
        if not failing:
            ok = False
            print(f"  FAIL {stage}: tests already pass BEFORE the stage's reference is applied")
        copy_tree(pdir / "reference" / stage, ws)
        upto = [(s, pdir / "stages" / s / "test_stage.py") for s in stages[: k + 1]]
        after = run_grader(ws, upto)
        n = after.get("summary", {}).get("pass", 0)
        if after.get("ok"):
            print(f"  ok   {stage}: fails before ({before.get('phase')}), {n} checks pass after")
        else:
            ok = False
            print(f"  FAIL {stage}: reference does not pass\n{describe(after)}")
        if only_until and stage == only_until:
            break
    return ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("projects", nargs="*")
    ap.add_argument("--stage", help="stop after this stage slug")
    args = ap.parse_args()
    journey = yaml.safe_load((CONTENT / "journey.yml").read_text(encoding="utf-8"))
    slugs = args.projects or [p for t in journey["tiers"] for p in t["projects"]]
    results = {s: gate_project(s, args.stage) for s in slugs if (CONTENT / "projects" / s / "project.yml").exists()}
    print()
    for s, r in results.items():
        print(f"{'PASS' if r else 'FAIL'}  {s}")
    return 0 if results and all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
