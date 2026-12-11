"""API smoke test: the whole learner flow over HTTP with a fake studio and a fake grader."""
from __future__ import annotations

from pathlib import Path


def test_fresh_state_and_health(client):
    s = client.get("/api/state").json()
    assert s["learner"] is None
    assert s["next_action"] == {"kind": "welcome", "project": None, "stage": None, "label": "Say hello to Bloom"}
    assert s["xp"] == 0 and s["meter"]["percent"] == 0
    assert s["level"]["key"] == "seedling" and s["level"]["next"] == {"title": "Sprout", "at": 15}
    assert s["meter"]["tier"] == {"key": "tier-1", "name": "Entry-level Software Engineer", "package": "Entry-level SDE", "percent": 0}
    assert s["streak"] == {"current": 0, "best": 0, "shields": 0, "today_done": False}
    assert s["today"] == {"xp": 0, "goal": 60, "met": False}
    assert s["site"]["running"] is False and s["site"]["url"] == "http://127.0.0.1:8000/"
    assert set(s["workspace"]) >= {"path", "exists", "ready", "python_ok"}
    h = client.get("/api/health").json()
    assert h["version"] and "uv" in h and h["content_ok"] is True


def test_welcome_then_create_workspace(client, engine, config, monkeypatch):
    from conftest import make_fake_studio

    r = client.post("/api/learner", json={"name": "Asha", "why": "Independence", "target_package": "8 LPA", "daily_goal_xp": 60})
    body = r.json()
    assert body["reward"]["xp"] == 30
    assert [b["key"] for b in body["reward"]["badges"]] == ["first-steps"]
    assert body["state"]["learner"]["why"] == "Independence"
    assert body["state"]["next_action"]["kind"] == "create-workspace"
    # editing the learner again gives no second welcome XP
    assert client.post("/api/learner", json={"name": "A", "daily_goal_xp": 60}).json()["reward"]["xp"] == 0

    seen = {}

    def fake_create(ws: Path) -> str:
        seen["ws"] = ws
        make_fake_studio(ws)
        return "log"

    monkeypatch.setattr(engine.workspace, "create", fake_create)
    target = config.data_dir.parent / "elsewhere"
    r = client.post("/api/workspace/create", json={"path": str(target)})
    assert r.status_code == 200, r.text
    body = r.json()
    assert seen["ws"] == target and body["ok"] is True and body["log"] == "log"
    assert body["reward"]["xp"] == 50 and body["reward"]["meter_percent"] == 3
    assert body["reward"]["goal_met_now"] is True  # 30 + 50 crosses 60
    s = client.get("/api/state").json()
    assert s["settings"]["workspace_path"] == str(target)
    assert s["workspace"]["ready"] is True and s["workspace"]["created"] is True
    assert s["stats"] == {"stages_passed": 0, "projects_complete": 0, "quiz_correct": 0}
    assert s["meter"]["percent"] == 3
    assert s["next_action"] == {"kind": "start-project", "project": "alpha-app", "stage": None, "label": "Start Alpha Garden"}


def test_full_flow(client, ready, config):
    studio = config.workspace_default
    s = client.get("/api/state").json()
    assert s["xp"] == 80 and s["next_action"]["kind"] == "start-project"

    # locked and unknown projects
    for slug, code in (("beta-app", 403), ("gamma-app", 403), ("nope", 404)):
        r = client.get(f"/api/projects/{slug}")
        assert r.status_code == code and set(r.json()) >= {"error", "fix"}
    assert client.post("/api/projects/beta-app/start").status_code == 403

    # start: scaffold copied, never overwriting
    (studio / "alpha").mkdir()
    (studio / "alpha" / "views.py").write_text("# hers\n", encoding="utf-8")
    r = client.post("/api/projects/alpha-app/start").json()
    assert r["xp"] == 0 and r["copied"] == ["alpha/__init__.py"] and r["skipped"] == ["alpha/views.py"]
    assert (studio / "alpha" / "views.py").read_text(encoding="utf-8") == "# hers\n"

    base = "/api/projects/alpha-app/stages"
    assert client.get(f"{base}/02-tidy").status_code == 403
    st = client.get(f"{base}/01-hello").json()
    assert st["passed"] is False and st["graded"] is True
    assert st["status"] == {"lesson": "todo", "quiz": "todo", "build": "todo", "recall": "todo"}
    assert st["quiz"] == [{"q": "Question one?", "options": ["A", "B", "C"]}, {"q": "Question two?", "options": ["A", "B", "C", "D"]}]
    assert "answer" not in str(st["quiz"]) and st["hints_revealed"] == {}
    assert st["next"] == {"name": "Tidy alpha", "locked": True} and st["prev"] is None
    assert st["lesson"]["minutes"] == 5 and st["done_when"] == [] and st["last_run"] is None
    assert client.get("/api/state").json()["next_action"]["kind"] == "lesson"

    assert client.post(f"{base}/01-hello/lesson-done").json()["xp"] == 20
    assert client.post(f"{base}/01-hello/lesson-done").json()["xp"] == 0
    assert client.get("/api/state").json()["next_action"]["kind"] == "quiz"

    q = client.post(f"{base}/01-hello/quiz", json={"index": 0, "answer": 1}).json()
    assert q["correct"] is True and q["answer"] == 1 and q["why"] == "Because B." and q["reward"]["xp"] == 5
    assert client.post(f"{base}/01-hello/quiz", json={"index": 0, "answer": 1}).json()["reward"]["xp"] == 0
    q = client.post(f"{base}/01-hello/quiz", json={"index": 1, "answer": 2}).json()
    assert q["correct"] is False and q["answer"] == 0 and q["reward"]["xp"] == 0
    assert client.post(f"{base}/01-hello/quiz", json={"index": 9, "answer": 0}).status_code == 400
    qs = client.get(f"{base}/01-hello").json()["quiz_state"]
    assert qs["done"] is True and qs["correct"] == 1 and qs["answers"][1] == {"answer": 2, "correct": False, "right": 0, "why": "Because A."}
    assert client.get("/api/state").json()["next_action"]["kind"] == "build"

    # hints open in order
    r = client.post(f"{base}/01-hello/hint", json={"level": "approach"})
    assert r.status_code == 400 and "nudge" in r.json()["fix"]
    assert client.post(f"{base}/01-hello/hint", json={"level": "nudge"}).json()["text"] == "Which file?"
    assert client.get(f"{base}/01-hello").json()["hints_revealed"] == {"nudge": "Which file?"}

    # a failing run, then a passing one (second try, hint used: no bonuses)
    ready["ok"] = False
    r = client.post(f"{base}/01-hello/run").json()
    assert r["passed"] is False and r["reward"]["xp"] == 0 and r["result"]["phase"] == "tests"
    ready["ok"] = True
    r = client.post(f"{base}/01-hello/run").json()
    assert r["passed"] is True and r["reward"]["xp"] == 100
    assert "first-green" in [b["key"] for b in r["reward"]["badges"]]
    st = client.get(f"{base}/01-hello").json()
    assert st["passed"] is True and st["status"]["build"] == "done" and st["attempts"] == 2
    assert st["last_run"]["ok"] is True and st["last_run"]["phase"] == "tests" and st["last_run"]["at"]
    assert st["next"] == {"slug": "02-tidy", "name": "Tidy alpha", "locked": False}
    assert client.get("/api/state").json()["next_action"]["kind"] == "recall"
    assert client.post(f"{base}/01-hello/recall-done").json()["xp"] == 15

    # stage 2: first try, no hints -> 100 + 30 + 20; earlier stages re-run as regression
    nxt = client.get("/api/state").json()["next_action"]
    assert nxt == {"kind": "lesson", "project": "alpha-app", "stage": "02-tidy", "label": "Learn: Lesson Tidy alpha"}
    r = client.post(f"{base}/02-tidy/run").json()
    assert r["reward"]["xp"] == 150 and ready["calls"][-1] == ["01-hello", "02-tidy"]
    assert "first-try" in [b["key"] for b in r["reward"]["badges"]]

    # stage 3: self-checked
    assert client.post(f"{base}/03-git/run").status_code == 400
    st = client.get(f"{base}/03-git").json()
    assert st["graded"] is False and len(st["done_when"]) == 3 and st["checklist"] == [False, False, False]
    assert st["next"] is None and st["last_run"] is None
    r = client.post(f"{base}/03-git/checklist", json={"items": [True, False, True]}).json()
    assert r["xp"] == 0 and r["done"] is False
    assert client.get(f"{base}/03-git").json()["checklist"] == [True, False, True]
    assert client.post(f"{base}/03-git/checklist", json={"items": [True]}).status_code == 400
    r = client.post(f"{base}/03-git/checklist", json={"items": [True, True, True]}).json()
    assert r["xp"] == 60 + 250
    assert r["project_complete"] == {"slug": "alpha-app", "name": "Alpha Garden"}
    assert "project-alpha-app" in [b["key"] for b in r["badges"]]

    p = client.get("/api/projects/alpha-app").json()
    assert p["complete"] is True and p["percent"] == 100 and p["current_stage"] is None
    assert [x["status"] for x in p["stages"]] == ["done", "done", "done"]
    assert client.get("/api/state").json()["next_action"] == {"kind": "start-project", "project": "beta-app", "stage": None, "label": "Start Beta Blooms"}

    # finish beta -> tier 1 reached
    client.post("/api/projects/beta-app/start")
    client.post("/api/projects/beta-app/stages/01-start/run")
    r = client.post("/api/projects/beta-app/stages/02-clean/run").json()["reward"]
    assert r["tier_up"]["key"] == "tier-1" and r["tier_up"]["unlocked_message"] == "Tier one unlocked."
    assert r["project_complete"]["slug"] == "beta-app"
    assert r["xp"] == 150 + 250 + 500
    keys = [b["key"] for b in r["badges"]]
    assert "tier-1" in keys and "clean-coder" in keys
    s = client.get("/api/state").json()
    assert s["meter"]["tier"]["key"] == "tier-2"
    hist = client.get("/api/meter/history").json()
    assert hist[-1]["day"] == "2026-03-02" and hist[-1]["percent"] == s["meter"]["percent"]

    prompt = client.get("/api/projects/beta-app/stages/02-clean/build-prompt").json()["prompt"]
    assert "Clean beta" in prompt and "Start beta" in prompt and "Asha" not in prompt


def test_settings_reset_and_errors(client, ready):
    s = client.get("/api/settings").json()
    assert s["theme"] == "system" and s["sound"] is True and s["ai"] == "chatgpt"
    s = client.post("/api/settings", json={"theme": "dark", "sound": False, "ai": "claude"}).json()
    assert (s["theme"], s["sound"], s["ai"]) == ("dark", False, "claude")
    r = client.post("/api/settings", json={"theme": "neon"})
    assert r.status_code == 400 and r.json()["error"] and r.json()["fix"]
    assert client.post("/api/settings", json={"workspace_path": "relative/path"}).status_code == 400
    r = client.post("/api/projects/alpha-app/stages/01-hello/quiz", json={"index": "x"})
    assert r.status_code == 400 and "index" in r.json()["error"]
    assert client.post("/api/reset", json={"confirm": "reset"}).status_code == 400
    r = client.post("/api/reset", json={"confirm": "RESET"}).json()
    assert r["ok"] is True and r["state"]["xp"] == 0 and r["state"]["next_action"]["kind"] == "welcome"
    assert client.get("/api/settings").json()["theme"] == "dark"  # settings survive a reset
    assert client.get("/api/nope").status_code == 404


def test_cross_origin_is_refused(client):
    r = client.post("/api/reset", json={"confirm": "RESET"}, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    r = client.get("/api/state", headers={"Origin": "http://localhost:5173"})
    assert r.status_code == 200


def test_workspace_command_validation(client, ready):
    r = client.post("/api/workspace/command", json={"name": "flush"})
    assert r.status_code == 400 and "makemigrations" in r.json()["fix"]
    r = client.post("/api/workspace/command", json={"name": "createsuperuser", "username": "", "password": ""})
    assert r.status_code == 400


def test_spa_fallback(client, config):
    r = client.get("/projects/alpha-app")
    assert r.status_code == 200 and "npm run build" in r.text
    dist = config.web_dist
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>bloom app</html>", encoding="utf-8")
    (dist / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    assert client.get("/").text == "<html>bloom app</html>"
    assert client.get("/journey").text == "<html>bloom app</html>"
    assert client.get("/assets/app.js").text == "console.log(1)"
    assert client.get("/assets/missing.js").status_code == 404
    assert client.get("/../pyproject.toml").text == "<html>bloom app</html>"
