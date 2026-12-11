"""
Content check: validates content exactly as the Bloom server loads it
(bloom/content.py), so "the check passes" means "the app can show it".

Usage (from the repo root):
    uv run python scripts/content_check.py                 # every project in journey.yml that has a folder
    uv run python scripts/content_check.py petal-diary     # one or more named projects
    uv run python scripts/content_check.py --strict        # also fail on warnings

Checks: journey.yml; project.yml fields and stage list; stage folders match
project.yml; lesson frontmatter; required ## headings in order (lesson, brief,
recall, intro); quiz.yml and hints.yml schemas; test_stage.py present iff graded;
reference/<stage>/ present for graded stages; and that every test_stage.py at
least parses as Python. Exit code 0 only when there are no errors.
"""
from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bloom.content import ContentError, load_content  # noqa: E402


def python_syntax_errors(project_dir: Path) -> list[str]:
    errors = []
    for path in sorted(project_dir.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as exc:
            rel = path.relative_to(project_dir).as_posix()
            errors.append(f"{rel}: Python syntax error on line {exc.lineno}: {exc.msg}")
        except UnicodeDecodeError:
            errors.append(f"{path.relative_to(project_dir).as_posix()}: not valid UTF-8.")
    return errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate Bloom content.")
    ap.add_argument("projects", nargs="*", help="project slugs (default: every project folder listed in journey.yml)")
    ap.add_argument("--content", default=str(ROOT / "content"), help="content folder (default: content/)")
    ap.add_argument("--strict", action="store_true", help="treat warnings as errors")
    args = ap.parse_args(argv)
    root = Path(args.content)

    try:
        content = load_content(root, only=args.projects or None)
    except ContentError as exc:
        print("FAIL  journey.yml")
        for line in str(exc).splitlines():
            print(f"  - {line}")
        return 1

    journey = content.journey
    print(f"ok    journey.yml ({len(journey.tiers)} tiers, {len(journey.levels)} levels, {len(journey.skills)} skills)")
    if not (root / "starter" / "manage.py").is_file():
        print("FAIL  starter/: manage.py is missing (the learner's studio is copied from content/starter/).")
        bad_starter = True
    else:
        bad_starter = False

    slugs = args.projects or [s for s in journey.project_order if (root / "projects" / s).is_dir()]
    failed = bad_starter
    warned = False
    for slug in slugs:
        errors = list(content.errors.get(slug, []))
        warnings = list(content.warnings.get(slug, []))
        pdir = root / "projects" / slug
        if pdir.is_dir():
            errors += python_syntax_errors(pdir)
        project = content.projects.get(slug)
        if errors:
            failed = True
            print(f"FAIL  {slug} ({len(errors)} problem{'s' if len(errors) != 1 else ''})")
            for e in errors:
                print(f"  - {e}")
        else:
            graded = sum(1 for s in project.stages if s.graded) if project else 0
            n = len(project.stages) if project else 0
            print(f"ok    {slug} ({n} stages, {graded} graded, weight {project.weight if project else 0})")
        for w in warnings:
            warned = True
            print(f"  warning: {w}")

    for slug, warnings in content.warnings.items():
        if slug not in slugs:
            for w in warnings:
                warned = True
                print(f"  warning: {w}")

    not_yet = [s for s in journey.project_order if s not in slugs and not args.projects]
    if not_yet:
        print(f"note  not written yet: {', '.join(not_yet)}")
    if args.strict and warned:
        failed = True
    print()
    print("Content check FAILED." if failed else "Content check passed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
