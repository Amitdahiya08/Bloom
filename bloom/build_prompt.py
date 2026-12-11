"""The "Copy build prompt" text (docs/SPEC.md section 8), ported from Forge's
build-prompt.ts. She pastes it into ChatGPT or Claude and gets a patient tutor
who already knows her project. It never contains her name, and never says how
many stages or projects there are (hidden length)."""
from __future__ import annotations

import os
import platform
from pathlib import Path

from .content import Project, Stage, sections

SKIP = {".venv", "venv", "__pycache__", ".git", "node_modules", ".idea", ".vscode", ".pytest_cache", ".mypy_cache", ".ruff_cache", "staticfiles"}
SKIP_FILES = {".DS_Store", "db.sqlite3", "Thumbs.db"}
MAX_FILES = 150


def workspace_files(root: Path, limit: int = MAX_FILES) -> list[str]:
    """Up to 150 file paths in her studio (names only, never contents)."""
    if not root.is_dir():
        return []
    files: list[str] = []

    def walk(d: Path) -> None:
        try:
            children = sorted(d.iterdir(), key=lambda p: p.name)
        except OSError:
            return
        for p in children:
            if len(files) >= limit:
                return
            if p.name in SKIP or p.name in SKIP_FILES or p.name.endswith(".pyc"):
                continue
            if p.is_dir():
                walk(p)
            else:
                files.append(p.relative_to(root).as_posix())

    walk(root)
    return files


def os_name() -> str:
    if os.name == "nt":
        return "Windows"
    return "macOS" if platform.system() == "Darwin" else platform.system() or "Linux"


def _demote(md: str) -> str:
    """Nest a brief's `## ` headings under the prompt's own `## ` sections."""
    out = []
    fence = False
    for line in md.strip().split("\n"):
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        if not fence and line.startswith("#"):
            line = "#" + line
        out.append(line)
    return "\n".join(out)


def build_stage_prompt(project: Project, stage: Stage, passed: list[Stage], workspace: Path) -> str:
    files = workspace_files(workspace)
    story = sections(project.intro_md).get("The story", "").strip()
    run = "uv run python manage.py"
    lines: list[str] = [
        f'You are my patient coding tutor. I am learning to become a software engineer with a learning app called Bloom. I know basic Python (variables, functions, lists, dicts, classes), but I am new to web apps, databases, the terminal and Git. Right now I am building "{project.name}", and I am on the stage "{stage.name}".',
        "",
        "I want to understand every line, so I type the code myself. Follow these rules for this whole conversation:",
        "",
        "How to help me",
        "1. Start by restating this stage's goal in two or three plain sentences, then give a short plan of 3–6 small steps. No code yet.",
        "2. Then go one step at a time. For each step: say what we are doing and why in a few sentences, show only that step's code (usually under 20 lines), then stop and wait until I say I have typed it.",
        "3. I type every line myself. Never give me a whole file or the complete solution, even if I ask. If I do ask, remind me of this rule kindly and carry on step by step.",
        "4. Explain every new word the first time it appears, in one short phrase, with an everyday example when it helps.",
        "5. Ask me to run things (the commands below, or opening a page in my browser) and to paste what I see. Help me read errors: which file, which line, what it means.",
        "6. When I paste my code, review it gently: point out bugs first, then one clean-code improvement (clear names, small functions, single responsibility, no repetition, SOLID where it fits). Let me fix it myself before you show a corrected version.",
        "7. Keep every message short and encouraging. One idea at a time.",
        "",
        "## My setup",
        f"- Operating system: {os_name()}.",
        "- One Django project called my \"studio\" holds every app I build (the Django project package is `studio`, settings in `studio/settings.py`, URLs in `studio/urls.py`). The base template is `templates/base.html`.",
        f'- This project\'s Django app is `{project.app}`, and its pages live under the URL prefix `{project.url_prefix}`.',
        "- Python 3.13, Django 5.2, Django REST Framework 3.16, SQLite. The environment is managed by uv: I never activate a virtualenv.",
        f"- Commands I run in my studio folder: `{run} runserver` (my site at http://127.0.0.1:8000/), `{run} makemigrations`, `{run} migrate`, `{run} check`, `{run} shell`.",
        "- Bloom checks my work with automated Django tests (\"Run my checks\" in the app). They test the exact contract in the brief below: file names, model and field names, URL paths and names, templates, JSON shapes and status codes. They run against a fresh test database, so migrations must exist for every model change.",
    ]
    if files:
        lines += [
            "- Files in my studio right now (names only; ask me to paste any file you need to see):",
            "```text",
            *files,
            "```",
        ]
    if story:
        lines += ["", f"## The project: {project.name}", story]
    if passed:
        lines += [
            "",
            "## What I have already built in this project",
            "All of this works and its checks run again with this stage, so it must keep working. We extend this code; we do not start again.",
        ]
        for s in passed:
            what = sections(s.brief_md).get("What you will build", "").strip()
            lines += ["", f"### {s.name}", _demote(what) if what else "(done)"]
    lines += ["", f"## This stage: {stage.name}", "", _demote(stage.brief_md)]
    lines += [
        "",
        f'In Bloom I just read a short lesson for this stage called "{stage.lesson.title}". When a step depends on an idea from it, explain the idea briefly instead of assuming I remember it.',
        "",
        "Begin with rule 1: restate the goal and give the plan.",
    ]
    return "\n".join(lines)
