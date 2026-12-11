"""Preview mode shows a fully unlocked journey from data/preview.db and never touches
the learner's real progress in data/bloom.db. Real progress survives restarts."""
from __future__ import annotations

import sqlite3

from conftest import PROJECTS


def _real_counts(config) -> dict:
    db = sqlite3.connect(str(config.db_path))
    try:
        return {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("events", "stage_progress", "project_progress", "badges", "learner")}
    finally:
        db.close()


def test_preview_unlocks_everything_and_leaves_real_progress_alone(client, config, ready):
    client.post("/api/projects/alpha-app/start")
    assert client.post("/api/projects/alpha-app/stages/01-hello/run").json()["passed"] is True
    real_state = client.get("/api/state").json()
    before = _real_counts(config)

    s = client.post("/api/preview", json={"on": True}).json()
    assert s["preview"] is True and s["settings"]["preview"] is True
    assert s["meter"]["percent"] == 100
    assert s["learner"]["name"] == "Asha"
    j = client.get("/api/journey").json()
    assert [p["slug"] for p in j["projects"]] == list(PROJECTS)
    assert all(p["status"] == "complete" for p in j["projects"]) and j["teaser"] is None
    assert all(t["reached"] for t in j["tiers"])
    # every stage of every project opens
    for slug, stage in [("alpha-app", "03-git"), ("beta-app", "02-clean")]:
        assert client.get(f"/api/projects/{slug}/stages/{stage}").status_code == 200
    badges = client.get("/api/badges").json()
    assert sum(1 for b in badges if b["earned_at"]) >= 5
    assert len(client.get("/api/meter/history").json()) > 3

    # browsing actions work in preview, studio-changing ones are refused
    assert client.post("/api/projects/beta-app/stages/01-start/lesson-done").status_code == 200
    for path, body in [
        ("/api/projects/beta-app/stages/01-start/run", None),
        ("/api/projects/beta-app/start", None),
        ("/api/workspace/command", {"name": "migrate"}),
        ("/api/reset", {"confirm": "RESET"}),
    ]:
        r = client.post(path, json=body or {})
        assert r.status_code == 409, (path, r.text)
        assert "preview" in r.json()["error"].lower()

    assert _real_counts(config) == before  # nothing written to bloom.db

    s = client.post("/api/preview", json={"on": False}).json()
    assert s["preview"] is False
    assert s["xp"] == real_state["xp"] and s["meter"] == real_state["meter"]
    assert not (config.data_dir / "preview.db").exists()
    assert _real_counts(config) == before


def test_progress_and_preview_flag_survive_a_restart(client, config, ready):
    from bloom.server import create_app
    from fastapi.testclient import TestClient

    client.post("/api/projects/alpha-app/start")
    client.post("/api/projects/alpha-app/stages/01-hello/run")
    xp = client.get("/api/state").json()["xp"]
    client.post("/api/preview", json={"on": True})

    with TestClient(create_app(config)) as again:  # a fresh process on the same data folder
        s = again.get("/api/state").json()
        assert s["preview"] is True and s["meter"]["percent"] == 100
        s = again.post("/api/preview", json={"on": False}).json()
        assert s["xp"] == xp and s["learner"]["name"] == "Asha"

    with TestClient(create_app(config)) as third:
        s = third.get("/api/state").json()
        assert s["preview"] is False and s["xp"] == xp
        assert s["meter"]["percent"] > 0
