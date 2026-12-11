"""Shared fixtures: a tiny, valid content tree written to a temp folder, a fake
clock, a fake studio folder, and an API client over temp data. Nothing here
touches the real content/, data/ or ~/bloom-studio."""
from __future__ import annotations

import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bloom import system  # noqa: E402
from bloom.config import Config  # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))

JOURNEY = {
    "app": {"name": "Bloom", "tagline": "Test journey"},
    "levels": [
        {"key": "seedling", "title": "Seedling", "at": 0, "line": "Start."},
        {"key": "sprout", "title": "Sprout", "at": 15, "line": "Growing."},
        {"key": "bud", "title": "Bud", "at": 35, "line": "Budding."},
        {"key": "blossom", "title": "Blossom", "at": 60, "line": "Blossoming."},
        {"key": "full-bloom", "title": "Full Bloom", "at": 100, "line": "Done."},
    ],
    "skills": [
        {"key": "web", "label": "Web & HTTP"},
        {"key": "data", "label": "Databases & ORM"},
        {"key": "quality", "label": "Clean code & SOLID"},
        {"key": "tools", "label": "Git & tools"},
        {"key": "infra", "label": "Infra: queues, caches & streams"},
        {"key": "ai", "label": "AI & agents"},
    ],
    "tiers": [
        {
            "key": "tier-1", "order": 1, "name": "Entry-level Software Engineer", "package": "Entry-level SDE",
            "headline": "Entry-level skills.", "unlocked_message": "Tier one unlocked.",
            "next_teaser": "Next, 8 LPA.", "projects": ["alpha-app", "beta-app"],
        },
        {
            "key": "tier-2", "order": 2, "name": "Product-ready", "package": "8 LPA",
            "headline": "Ready for 8 LPA.", "unlocked_message": "Tier two unlocked.",
            "next_teaser": "", "projects": ["gamma-app"],
        },
        {
            "key": "ultimate", "order": 3, "ultimate": True, "name": "Standout Engineer", "package": "15+ LPA",
            "headline": "Interviewers lean in.", "unlocked_message": "Secret tier reached.",
            "next_teaser": "", "projects": ["omega-pay", "sigma-ai", "zeta-live"],  # zeta-live is never written
        },
    ],
    "ultimate": {
        "name": "Midnight Bloom",
        "tagline": "The secret level.",
        "reveal": "You found the hidden level.",
        "levels": [
            {"key": "moonflower", "title": "Moonflower", "at": 0, "line": "Opened."},
            {"key": "starlight", "title": "Starlight", "at": 35, "line": "Glowing."},
            {"key": "supernova", "title": "Supernova", "at": 70, "line": "Bright."},
            {"key": "midnight-bloom", "title": "Midnight Bloom", "at": 100, "line": "All done."},
        ],
    },
    "promise": {"headline": "By the end you will be able to...", "outcomes": ["Build things", "Explain things"]},
}

# slug -> (name, app, [(stage slug, name, graded, weights)])
PROJECTS = {
    "alpha-app": ("Alpha Garden", "alpha", [
        ("01-hello", "Hello alpha", True, {"web": 2, "data": 1}),
        ("02-tidy", "Tidy alpha", True, {"web": 1, "quality": 3}),
        ("03-git", "Save with Git", False, {"tools": 2}),
    ]),
    "beta-app": ("Beta Blooms", "beta", [
        ("01-start", "Start beta", True, {"web": 2, "data": 2}),
        ("02-clean", "Clean beta", True, {"quality": 2}),
    ]),
    "gamma-app": ("Gamma Grove", "gamma", [
        ("01-only", "Only gamma", True, {"data": 3, "web": 1}),
    ]),
}
CLASSIC = list(PROJECTS)

# Midnight Bloom fixture projects (docs/ULTIMATE.md); "zeta-live" is listed in the
# journey but never written, like a project another author has not finished yet.
PROJECTS.update({
    "omega-pay": ("Omega Pay", "omega", [
        ("01-ledger", "Ledger omega", True, {"infra": 2, "data": 1}),
        ("02-outbox", "Outbox omega", True, {"infra": 3}),
        ("03-fraud", "Fraud omega", True, {"infra": 2, "quality": 1}),
    ]),
    "sigma-ai": ("Sigma Muse", "sigma", [
        ("01-chat", "Chat sigma", True, {"ai": 3}),
        ("02-rag", "Rag sigma", True, {"ai": 2, "data": 1}),
    ]),
})
ULTIMATE = ["omega-pay", "sigma-ai"]
SECRET_WORDS = ["Midnight", "Standout", "15+ LPA", "Moonflower", "Interviewers lean in", "hidden level",
                "Infra", "AI & agents", "zeta-live", "Secret tier"]
DEPENDENCIES = {"omega-pay": ["fakeredis>=2.26,<3", "redis>=5.2,<7"]}

DSA = {"problems": [
    {"slug": "contains-duplicate", "title": "Contains Duplicate", "difficulty": "Easy", "category": "Arrays & Hashing", "order": 1},
    {"slug": "group-anagrams", "title": "Group Anagrams", "difficulty": "Medium", "category": "Arrays & Hashing", "order": 2},
    {"slug": "valid-palindrome", "title": "Valid Palindrome", "difficulty": "Easy", "category": "Two Pointers", "order": 3},
    {"slug": "3sum", "title": "3Sum", "difficulty": "Medium", "category": "Two Pointers", "order": 4},
    {"slug": "valid-parentheses", "title": "Valid Parentheses", "difficulty": "Easy", "category": "Stack", "order": 5},
    {"slug": "min-stack", "title": "Min Stack", "difficulty": "Medium", "category": "Stack", "order": 6},
]}

LESSON = """---
title: {title}
summary: A short summary.
minutes: 5
---
# {title}

## Why this matters
Because.

## The idea
An idea.

```python
## not a heading: inside a code fence
x = 1
```

## See it in code
Code.

## Clean code corner
> [!CLEAN]
> Small functions.

## Interview corner
> [!INTERVIEW]
> Say this.

## Remember
- One thing.
"""

BRIEF = """## What you will build
Build the {name} piece.

## Steps
1. Do it.

## Done when
- [ ] The first thing works
- [ ] The second thing works
- [ ] The third thing works

## Try it
Open the page.

## If you get stuck
Check urls.py.
"""

RECALL = """## Remember
- A point.

## Interview questions
<details><summary>Q?</summary>A.</details>

## Traps
- A trap.
"""

INTRO = """## The story
Once upon a time there was {name}.

## What you will build
A small thing.

## What you will be able to do
- Things.
"""

QUIZ = {
    "questions": [
        {"q": "Question one?", "options": ["A", "B", "C"], "answer": 1, "why": "Because B."},
        {"q": "Question two?", "options": ["A", "B", "C", "D"], "answer": 0, "why": "Because A."},
    ]
}

HINTS = {"nudge": "Which file?", "approach": "Add a path.", "almost": "def ___(request): ..."}

TEST_FILE = '''from bloom_test import BloomTestCase


class StageTests(BloomTestCase):
    def test_01_home(self):
        """The studio welcome page loads."""
        self.assert_status(self.client.get("/"), 200, "the welcome page")
'''


def write_project(projects_dir: Path, slug: str) -> Path:
    name, app, stages = PROJECTS[slug]
    pdir = projects_dir / slug
    meta = {
        "slug": slug, "name": name, "icon": "flower", "color": "#e84a8a", "tagline": f"{name} tagline.",
        "app": app, "url_prefix": f"/{app}/", "outcomes": ["Do one", "Do two", "Do three"],
        "skills": sorted({k for *_, w in stages for k in w}),
        "stages": [{"slug": s, "name": n, "build_minutes": 20, "graded": g, "weights": w} for s, n, g, w in stages],
    }
    if slug in DEPENDENCIES:
        meta["dependencies"] = DEPENDENCIES[slug]
    pdir.mkdir(parents=True)
    (pdir / "project.yml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False), encoding="utf-8")
    (pdir / "intro.md").write_text(INTRO.format(name=name), encoding="utf-8")
    (pdir / "scaffold" / app).mkdir(parents=True)
    (pdir / "scaffold" / app / "__init__.py").write_text("", encoding="utf-8")
    (pdir / "scaffold" / app / "views.py").write_text("# your views\n", encoding="utf-8")
    for s, n, graded, _ in stages:
        sdir = pdir / "stages" / s
        sdir.mkdir(parents=True)
        (sdir / "lesson.md").write_text(LESSON.format(title=f"Lesson {n}"), encoding="utf-8")
        (sdir / "brief.md").write_text(BRIEF.format(name=n), encoding="utf-8")
        (sdir / "recall.md").write_text(RECALL, encoding="utf-8")
        (sdir / "quiz.yml").write_text(yaml.safe_dump(QUIZ), encoding="utf-8")
        (sdir / "hints.yml").write_text(yaml.safe_dump(HINTS), encoding="utf-8")
        if graded:
            (sdir / "test_stage.py").write_text(TEST_FILE, encoding="utf-8")
            ref = pdir / "reference" / s / app
            ref.mkdir(parents=True)
            (ref / "views.py").write_text("# reference\n", encoding="utf-8")
    return pdir


def make_content(root: Path, projects: list[str] | None = None, journey: dict | None = None, dsa: bool = True) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "journey.yml").write_text(yaml.safe_dump(journey or JOURNEY, allow_unicode=True, sort_keys=False), encoding="utf-8")
    if dsa:
        (root / "dsa").mkdir(exist_ok=True)
        (root / "dsa" / "neetcode150.yml").write_text(yaml.safe_dump(DSA, allow_unicode=True, sort_keys=False), encoding="utf-8")
    shutil.copytree(ROOT / "content" / "starter", root / "starter", ignore=shutil.ignore_patterns(".venv", "__pycache__", "db.sqlite3"))
    for slug in projects if projects is not None else list(PROJECTS):
        write_project(root / "projects", slug)
    return root


def make_fake_studio(path: Path) -> Path:
    """A folder that looks like a ready studio (manage.py, settings, venv python)."""
    (path / "studio").mkdir(parents=True, exist_ok=True)
    (path / "manage.py").write_text("# fake\n", encoding="utf-8")
    (path / "studio" / "settings.py").write_text("# fake\n", encoding="utf-8")
    py = system.venv_python(path)
    py.parent.mkdir(parents=True, exist_ok=True)
    py.write_text("", encoding="utf-8")
    return path


class FakeClock:
    def __init__(self, start: datetime | None = None):
        self.now = start or datetime(2026, 3, 2, 10, 0, tzinfo=IST)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **kw) -> None:
        self.now += timedelta(**kw)


@pytest.fixture
def content_dir(tmp_path: Path) -> Path:
    return make_content(tmp_path / "content")


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def config(tmp_path: Path, content_dir: Path, clock: FakeClock) -> Config:
    return Config(
        content_dir=content_dir,
        data_dir=tmp_path / "data",
        web_dist=tmp_path / "no-dist",
        workspace_default=tmp_path / "studio",
        clock=clock,
    )


@pytest.fixture
def app(config: Config):
    from bloom.server import create_app

    return create_app(config)


@pytest.fixture
def client(app):
    from fastapi.testclient import TestClient

    with TestClient(app) as c:
        yield c


@pytest.fixture
def engine(app):
    return app.state.engine


def fake_result(ok: bool, stage: str = "01-hello") -> dict:
    return {
        "ok": ok,
        "phase": "tests",
        "message": "Every check passed." if ok else "1 check(s) need a little more love.",
        "details": "",
        "tests": [{"stage": stage, "id": "t", "title": "A check", "status": "pass" if ok else "fail", "message": "", "details": "", "duration_ms": 1}],
        "summary": {"pass": 1 if ok else 0, "fail": 0 if ok else 1, "error": 0, "skip": 0},
        "duration_ms": 5,
        "output": "",
    }


@pytest.fixture
def ready(client, engine, config, monkeypatch):
    """Welcomed learner + a fake ready studio + the workspace marked created, with the
    grader replaced by a switchable fake. Returns a controller dict."""
    make_fake_studio(config.workspace_default)
    monkeypatch.setattr(engine.workspace, "create", lambda ws: "fake create log")
    ctl = {"ok": True, "calls": []}

    def fake_run(ws, tests, run_id):
        ctl["calls"].append([s for s, _ in tests])
        return fake_result(ctl["ok"], tests[-1][0] if tests else "?")

    monkeypatch.setattr(engine.runner, "run", fake_run)
    r = client.post("/api/learner", json={"name": "Asha", "why": "A better job", "target_package": "Entry-level SDE", "daily_goal_xp": 60})
    assert r.status_code == 200, r.text
    r = client.post("/api/workspace/create", json={})
    assert r.status_code == 200, r.text
    # project dependencies (uv add) are faked; tests that care replace this again
    monkeypatch.setattr(engine.workspace, "add_dependencies", lambda ws, deps: {"ok": True, "command": "uv add " + " ".join(f'"{d}"' for d in deps), "log": "fake", "skipped": False})
    return ctl


def finish_project(client, slug: str) -> dict:
    """Start a project and pass every stage over the API. Returns the last reward."""
    client.post(f"/api/projects/{slug}/start")
    reward = {}
    for stage_slug, _name, graded, _w in PROJECTS[slug][2]:
        base = f"/api/projects/{slug}/stages/{stage_slug}"
        if graded:
            r = client.post(base + "/run")
            assert r.status_code == 200, r.text
            reward = r.json()["reward"]
        else:
            r = client.post(base + "/checklist", json={"items": [True, True, True]})
            assert r.status_code == 200, r.text
            reward = r.json()
    return reward


def finish_classic(client) -> dict:
    reward = {}
    for slug in CLASSIC:
        reward = finish_project(client, slug)
    return reward
