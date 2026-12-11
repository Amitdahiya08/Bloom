"""Hidden length (docs/SPEC.md section 5): the API never reveals the full list of
projects or stages, never a later project's name, and never a total count."""
from __future__ import annotations

import json
import re

from conftest import PROJECTS

COUNT_KEYS = re.compile(r'"(total|count|total_stages|stage_count|project_count|remaining|of)"\s*:')


def names(slug: str) -> list[str]:
    name, _, stages = PROJECTS[slug]
    return [slug, name] + [n for _, n, _, _ in stages]


def assert_hidden(text: str, hidden_slugs: list[str]) -> None:
    for slug in hidden_slugs:
        for word in names(slug):
            assert word not in text, f"{word!r} leaked: {text[:500]}"
    assert not COUNT_KEYS.search(text), text


def all_public_text(client) -> str:
    parts = [client.get(u).text for u in ("/api/state", "/api/journey", "/api/badges", "/api/health")]
    return "\n".join(parts)


def test_before_studio_nothing_is_shown(client):
    client.post("/api/learner", json={"name": "A", "daily_goal_xp": 60})
    j = client.get("/api/journey").json()
    assert j["projects"] == []
    assert j["teaser"] == {"teaser": True, "hint": "Your first project blooms as soon as your studio is ready"}
    assert_hidden(all_public_text(client), ["alpha-app", "beta-app", "gamma-app"])
    assert client.get("/api/projects/alpha-app").status_code == 403


def test_first_project_only(client, ready):
    j = client.get("/api/journey").json()
    assert [p["slug"] for p in j["projects"]] == ["alpha-app"]
    assert j["projects"][0]["status"] == "available"
    assert j["teaser"] == {"teaser": True, "hint": "A new project blooms when you finish Alpha Garden"}
    assert [t["package"] for t in j["tiers"]] == ["Entry-level SDE", "8 LPA"]
    assert all(set(t) == {"key", "order", "name", "package", "headline", "percent", "reached", "unlocked_message", "next_teaser"} for t in j["tiers"])
    assert j["promise"]["outcomes"] == ["Build things", "Explain things"]
    assert_hidden(all_public_text(client), ["beta-app", "gamma-app"])
    for b in client.get("/api/badges").json():
        assert not b["key"].startswith("project-") or b["key"] == "project-alpha-app"


def test_project_shows_done_current_and_one_locked(client, ready):
    client.post("/api/projects/alpha-app/start")
    p = client.get("/api/projects/alpha-app").json()
    assert [s.get("slug") for s in p["stages"]] == ["01-hello", None]
    assert p["stages"][1] == {"name": "Tidy alpha", "status": "locked", "locked": True}
    text = json.dumps(p)
    assert "Save with Git" not in text and "03-git" not in text
    assert_hidden(text, ["beta-app", "gamma-app"])

    client.post("/api/projects/alpha-app/stages/01-hello/run")
    p = client.get("/api/projects/alpha-app").json()
    assert [s.get("slug") for s in p["stages"]] == ["01-hello", "02-tidy", None]
    assert p["stages"][2]["name"] == "Save with Git"
    stage_text = client.get("/api/projects/alpha-app/stages/02-tidy").text
    assert "03-git" not in stage_text  # the locked next stage has a name, never a slug
    assert_hidden(stage_text, ["beta-app", "gamma-app"])
    prompt = client.get("/api/projects/alpha-app/stages/02-tidy/build-prompt").json()["prompt"]
    assert "Save with Git" not in prompt and " of " not in prompt.split("\n")[0]
    assert_hidden(prompt, ["beta-app", "gamma-app"])


def test_second_project_reveals_only_the_next(client, ready):
    client.post("/api/projects/alpha-app/start")
    for s in ("01-hello", "02-tidy"):
        client.post(f"/api/projects/alpha-app/stages/{s}/run")
    client.post("/api/projects/alpha-app/stages/03-git/checklist", json={"items": [True, True, True]})
    j = client.get("/api/journey").json()
    assert [(p["slug"], p["status"]) for p in j["projects"]] == [("alpha-app", "complete"), ("beta-app", "available")]
    assert j["teaser"]["hint"] == "A new project blooms when you finish Beta Blooms"
    assert_hidden(all_public_text(client), ["gamma-app"])
    assert client.get("/api/projects/gamma-app").status_code == 403
