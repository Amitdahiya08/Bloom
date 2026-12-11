"""Preview mode shows a fully unlocked journey from data/preview.db and never touches
the learner's real progress in data/bloom.db. Real progress survives restarts."""
from __future__ import annotations

import sqlite3

from conftest import CLASSIC, ULTIMATE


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
    assert [p["slug"] for p in j["projects"]] == CLASSIC + ULTIMATE
    assert all(p["status"] == "complete" for p in j["projects"] if p["slug"] in CLASSIC) and j["teaser"] is None
    assert all(t["reached"] for t in j["tiers"] if t["key"] != "ultimate")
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


def test_preview_shows_midnight_bloom_and_dsa(client, config, ready):
    s = client.post("/api/preview", json={"on": True}).json()
    assert s["mode"] == "ultimate" and s["meter"]["percent"] == 100 and s["level"]["key"] == "full-bloom"
    u = s["ultimate"]
    by = {p["slug"]: p for p in u["projects"]}
    assert by["omega-pay"]["status"] == "started" and by["omega-pay"]["percent"] == 66  # two stages of three
    assert by["sigma-ai"]["status"] == "started" and by["sigma-ai"]["percent"] == 0
    assert u["percent"] == 40 and u["complete"] is False  # 6 / 15
    assert s["next_action"]["kind"] in ("lesson", "recall", "quiz", "build") and s["next_action"]["project"] in ("omega-pay", "sigma-ai")
    assert client.get("/api/projects/omega-pay/stages/03-fraud").status_code == 200
    earned = {b["key"] for b in client.get("/api/badges").json() if b["earned_at"]}
    assert {"midnight", "dsa-first", "tier-2"} <= earned and "standout" not in earned
    d = client.get("/api/dsa").json()
    assert d["stats"]["solved"] == 5 and d["today"]["solved"] is False  # fixture list has 6: today's is left
    assert d["stats"]["streak"]["current"] >= 1 and d["stats"]["today_done"] is False
    # the classic look setting still applies in preview
    client.post("/api/settings", json={"look": "classic"})
    assert client.get("/api/state").json()["mode"] == "classic"


def test_preview_from_the_real_content(tmp_path, clock):
    """Preview works on the real content whatever ultimate projects exist yet."""
    from bloom.config import Config
    from bloom.server import create_app
    from fastapi.testclient import TestClient

    from conftest import ROOT

    config = Config(content_dir=ROOT / "content", data_dir=tmp_path / "data", web_dist=tmp_path / "no-dist",
                    workspace_default=tmp_path / "studio", clock=clock)
    with TestClient(create_app(config)) as c:
        s = c.post("/api/preview", json={"on": True}).json()
        assert s["preview"] is True and s["mode"] == "ultimate" and s["meter"]["percent"] == 100
        assert s["ultimate"]["name"] == "Midnight Bloom"
        engine = c.app.state.engine
        for p in s["ultimate"]["projects"]:
            assert p["slug"] in engine.content.projects
        d = c.get("/api/dsa").json()
        assert d["stats"]["solved"] == 30 and d["today"]["solved"] is False
        assert d["today"]["slug"] == engine.content.dsa[30].slug
        assert d["stats"]["streak"]["current"] >= 15 and len(d["recent"]) == 10
        assert c.post("/api/preview", json={"on": False}).json()["preview"] is False
    assert not (tmp_path / "data" / "preview.db").exists()


def test_preview_is_rebuilt_after_a_restart_when_content_changed(client, config, ready):
    """Preview left on across a content update must not keep showing the old journey."""
    from bloom.progress import Store
    from bloom.server import create_app
    from fastapi.testclient import TestClient

    client.post("/api/preview", json={"on": True})
    path = config.data_dir / "preview.db"
    probe = Store(path)
    probe.set_setting("content_key", "an older content tree")
    probe.set_setting("marker", True)
    probe.close()

    with TestClient(create_app(config)) as again:
        assert again.get("/api/state").json()["preview"] is True
    probe = Store(path)
    try:
        assert "marker" not in probe.settings()  # rebuilt from scratch
    finally:
        probe.close()

    probe = Store(path)
    probe.set_setting("marker", True)
    probe.close()
    with TestClient(create_app(config)) as third:  # unchanged content: kept as it is
        assert third.get("/api/state").json()["preview"] is True
    probe = Store(path)
    try:
        assert probe.settings().get("marker") is True
    finally:
        probe.close()
