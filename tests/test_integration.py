"""Slow: a real studio in a temp folder (uv sync downloads Django on a cold cache),
then the real grader on a tiny fixture stage, through the API. Skip with -m "not slow"."""
from __future__ import annotations

import pytest

from bloom import system

pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(system.find_uv() is None, reason="uv is not installed"),
]

FAILING_TEST = '''from bloom_test import BloomTestCase


class StageTests(BloomTestCase):
    def test_01_alpha_page(self):
        """The alpha page answers at /alpha/."""
        self.require_path("/alpha/")
'''


def test_create_workspace_and_grade(client, config):
    client.post("/api/learner", json={"name": "", "daily_goal_xp": 60})
    r = client.post("/api/workspace/create", json={})
    assert r.status_code == 200, r.text
    body = r.json()
    ws = config.workspace_default
    assert body["ok"] and body["workspace"]["ready"], body
    assert (ws / "manage.py").is_file() and (ws / "db.sqlite3").is_file()
    assert "Your studio is ready." in body["log"]
    assert client.get("/api/workspace/progress").json()["ok"] is True

    # creating again is safe: the studio is completed, never overwritten
    (ws / "studio" / "views.py").write_text((ws / "studio" / "views.py").read_text(encoding="utf-8") + "# mine\n", encoding="utf-8")
    assert client.post("/api/workspace/create", json={}).status_code == 200
    assert "# mine" in (ws / "studio" / "views.py").read_text(encoding="utf-8")

    r = client.post("/api/workspace/command", json={"name": "check"}).json()
    assert r["ok"] is True and r["command"] == "uv run python manage.py check", r
    assert "no issues" in r["output"]

    assert client.post("/api/projects/alpha-app/start").status_code == 200
    run = client.post("/api/projects/alpha-app/stages/01-hello/run").json()
    assert run["passed"] is True, run["result"]
    assert run["result"]["summary"]["pass"] == 1
    assert run["reward"]["xp"] == 150
    assert (config.runs_dir / f"{run['run_id']}.json").is_file()

    # stage 2 with a test that fails on the starter: friendly failure, 01 re-run as regression
    test2 = config.content_dir / "projects" / "alpha-app" / "stages" / "02-tidy" / "test_stage.py"
    test2.write_text(FAILING_TEST, encoding="utf-8")
    run = client.post("/api/projects/alpha-app/stages/02-tidy/run").json()
    assert run["passed"] is False
    by_stage = {t["stage"]: t for t in run["result"]["tests"]}
    assert by_stage["01-hello"]["status"] == "pass"
    assert by_stage["02-tidy"]["status"] == "fail" and "Nothing answers at /alpha/" in by_stage["02-tidy"]["message"]
    assert client.get("/api/projects/alpha-app/stages/02-tidy").json()["last_run"]["ok"] is False


def test_site_start_and_stop(client, config):
    if not system.port_free(8000):
        pytest.skip("port 8000 is busy on this machine")
    client.post("/api/workspace/create", json={})
    try:
        st = client.post("/api/site/start").json()
        assert st["running"] is True, st
        assert any("runserver" in line for line in st["output"])
        assert client.get("/api/state").json()["site"]["running"] is True
    finally:
        st = client.post("/api/site/stop").json()
    assert st["running"] is False
    assert system.port_free(8000)
