"""Midnight Bloom (docs/ULTIMATE.md section 4) and project dependencies (section 2)."""
from __future__ import annotations

import copy
from pathlib import Path

import pytest
import yaml

from bloom import rewards as R
from bloom.content import ContentError, load_content
from conftest import CLASSIC, JOURNEY, ULTIMATE, finish_classic, finish_project, make_content


# ---- content -------------------------------------------------------------------------


def _journey_errors(tmp_path: Path, mutate) -> str:
    j = copy.deepcopy(JOURNEY)
    mutate(j)
    root = make_content(tmp_path / "c", projects=[], journey=j)
    with pytest.raises(ContentError) as exc:
        load_content(root)
    return str(exc.value)


@pytest.mark.parametrize(
    "mutate, expected",
    [
        (lambda j: j.pop("ultimate"), 'needs an "ultimate:" block'),
        (lambda j: j["tiers"][2].pop("ultimate"), 'has an "ultimate:" block but no tier'),
        (lambda j: j["tiers"].append(j["tiers"].pop(0)), "must be the last tier"),
        (lambda j: j["tiers"][0].update(ultimate=True), "only one tier"),
        (lambda j: j["tiers"][2].update(ultimate="yes"), '"ultimate" must be true or false'),
        (lambda j: j["ultimate"].pop("reveal"), '"reveal" must be a non-empty'),
        (lambda j: j["ultimate"]["levels"][0].update(at=5), 'the first level must start "at: 0"'),
        (lambda j: j["ultimate"]["levels"].reverse(), "increasing order"),
        (lambda j: j["ultimate"].update(levels=[]), "non-empty list of levels"),
        (lambda j: j["ultimate"].update(colour="x"), "unknown key(s) colour"),
    ],
)
def test_ultimate_block_is_validated(tmp_path, mutate, expected):
    assert expected in _journey_errors(tmp_path, mutate)


@pytest.mark.parametrize(
    "deps, expected",
    [
        (["redis>=5.2,<7", "--index-url=http://x"], "is not a plain PyPI requirement"),
        (["git+https://github.com/x/y"], "is not a plain PyPI requirement"),
        (['redis; python_version > "3"'], "is not a plain PyPI requirement"),
        (["redis>=5", "Redis<7"], "a package appears twice"),
        ("redis", '"dependencies" must be a list'),
    ],
)
def test_dependencies_are_validated(tmp_path, deps, expected):
    root = make_content(tmp_path / "c")
    yml = root / "projects" / "omega-pay" / "project.yml"
    meta = yaml.safe_load(yml.read_text(encoding="utf-8"))
    meta["dependencies"] = deps
    yml.write_text(yaml.safe_dump(meta), encoding="utf-8")
    c = load_content(root)
    assert "omega-pay" not in c.projects
    assert expected in "\n".join(c.errors["omega-pay"])


# ---- meters --------------------------------------------------------------------------


def test_classic_meter_ignores_ultimate_projects(content_dir):
    c = load_content(content_dir)
    classic = {(p.slug, s.slug) for p in c.classic for s in p.stages}
    ult = {(p.slug, s.slug) for p in c.ultimate for s in p.stages}
    assert R.meter_percent(c, classic, True) == 100
    assert R.level_for(c.journey.levels, 100)[0].key == "full-bloom"
    assert R.current_tier(R.tier_statuses(c, classic)) is None
    assert R.ultimate_unlocked(c, classic) and not R.ultimate_unlocked(c, classic - {("gamma-app", "01-only")})
    # classic radar: no ultimate-only skills
    assert {s["key"] for s in R.skill_percents(c, classic)} == {"web", "data", "quality", "tools"}
    assert {s["key"] for s in R.skill_percents(c, classic, ultimate=True)} == {"infra", "data", "quality", "ai"}
    # ultimate meter: omega 3+3+3 + sigma 3+3 = 15
    assert R.ultimate_percent(c, classic) == 0
    assert R.ultimate_percent(c, classic | {("omega-pay", "01-ledger")}) == 20
    # every loaded ultimate stage passed, but zeta-live is not written: never 100
    assert R.ultimate_percent(c, classic | ult) == 99
    assert R.meter_percent(c, classic | ult, True) == 100


def test_ultimate_skills_hidden_even_when_ultimate_projects_are_missing(tmp_path):
    c = load_content(make_content(tmp_path / "c", projects=CLASSIC))
    assert {s["key"] for s in R.skill_percents(c, set())} == {"web", "data", "quality", "tools"}


# ---- the unlock, over the API ----------------------------------------------------------


def test_unlock_mode_and_state(client, ready):
    s = client.get("/api/state").json()
    assert s["mode"] == "classic" and s["ultimate"] is None and s["settings"]["look"] == "auto"
    assert client.get("/api/projects/omega-pay").status_code == 403
    assert client.post("/api/projects/omega-pay/start").status_code == 403

    reward = finish_classic(client)
    assert reward["tier_up"]["key"] == "tier-2"
    assert reward["ultimate_unlocked"] == {"name": "Midnight Bloom", "tagline": "The secret level.", "reveal": "You found the hidden level."}
    assert "midnight" in [b["key"] for b in reward["badges"]]
    assert reward["meter_percent"] == 100

    s = client.get("/api/state").json()
    assert s["mode"] == "ultimate"
    assert s["meter"]["percent"] == 100 and s["level"]["key"] == "full-bloom" and s["meter"]["tier"] is None
    u = s["ultimate"]
    assert set(u) == {"name", "tagline", "percent", "level", "projects", "complete", "skills", "reveal", "package"}
    assert u["package"] == "15+ LPA" and u["reveal"] == "You found the hidden level."
    assert u["name"] == "Midnight Bloom" and u["percent"] == 0 and u["complete"] is False
    assert u["level"] == {"key": "moonflower", "title": "Moonflower", "line": "Opened.", "next": {"title": "Starlight", "at": 35}}
    assert [{k: p[k] for k in ("slug", "name", "status", "percent")} for p in u["projects"]] == [
        {"slug": "omega-pay", "name": "Omega Pay", "status": "available", "percent": 0},
        {"slug": "sigma-ai", "name": "Sigma Muse", "status": "available", "percent": 0},
    ]
    assert u["projects"][0]["tagline"] == "Omega Pay tagline." and u["projects"][0]["color"]
    assert {sk["key"] for sk in u["skills"]} == {"infra", "ai", "data", "quality"}
    assert {sk["key"] for sk in s["meter"]["skills"]} == {"web", "data", "quality", "tools"}
    assert s["next_action"] == {"kind": "start-project", "project": None, "stage": None, "label": "Pick your first standout project"}

    # the keep-the-classic-look toggle
    assert client.post("/api/settings", json={"look": "classic"}).json()["look"] == "classic"
    s = client.get("/api/state").json()
    assert s["mode"] == "classic" and s["ultimate"]["name"] == "Midnight Bloom"
    assert client.post("/api/settings", json={"look": "neon"}).status_code == 400
    client.post("/api/settings", json={"look": "auto"})
    assert client.get("/api/state").json()["mode"] == "ultimate"

    j = client.get("/api/journey").json()
    assert [t["key"] for t in j["tiers"]] == ["tier-1", "tier-2", "ultimate"]
    assert j["tiers"][2]["reached"] is False and j["tiers"][2]["package"] == "15+ LPA"
    ult = [p for p in j["projects"] if p["tier"] == "ultimate"]
    assert [(p["slug"], p["status"]) for p in ult] == [("omega-pay", "available"), ("sigma-ai", "available")]
    assert j["teaser"] is None
    assert j["ultimate"]["name"] == "Midnight Bloom" and [lv["key"] for lv in j["ultimate"]["levels"]][0] == "moonflower"
    keys = {b["key"] for b in client.get("/api/badges").json()}
    assert {"midnight", "standout", "project-omega-pay", "project-sigma-ai"} <= keys


def test_ultimate_projects_next_action_and_completion(client, ready, clock):
    finish_classic(client)
    # all ultimate projects open at once; stages still open one at a time
    assert client.get("/api/projects/sigma-ai").status_code == 200
    p = client.get("/api/projects/omega-pay").json()
    assert [s.get("slug") for s in p["stages"]] == ["01-ledger", None] and p["tier"]["key"] == "ultimate"
    assert p["dependencies"] == ["fakeredis>=2.26,<3", "redis>=5.2,<7"]
    assert p["install_command"] == 'uv add "fakeredis>=2.26,<3" "redis>=5.2,<7"'
    assert client.get("/api/projects/sigma-ai").json()["install_command"] is None
    assert client.get("/api/projects/omega-pay/stages/02-outbox").status_code == 403

    r = client.post("/api/projects/omega-pay/start").json()
    assert r["dependencies"]["command"] == 'uv add "fakeredis>=2.26,<3" "redis>=5.2,<7"'
    assert client.get("/api/state").json()["next_action"] == {
        "kind": "lesson", "project": "omega-pay", "stage": "01-ledger", "label": "Learn: Lesson Ledger omega"}
    clock.advance(minutes=5)
    assert client.post("/api/projects/sigma-ai/start").json()["dependencies"] is None
    clock.advance(minutes=5)
    client.post("/api/projects/sigma-ai/stages/01-chat/lesson-done")
    assert client.get("/api/state").json()["next_action"]["project"] == "sigma-ai"  # the most recently active
    clock.advance(minutes=5)
    client.post("/api/projects/omega-pay/stages/01-ledger/lesson-done")
    assert client.get("/api/state").json()["next_action"]["project"] == "omega-pay"

    client.post("/api/projects/omega-pay/stages/01-ledger/run")
    r = client.post("/api/projects/omega-pay/stages/02-outbox/run").json()["reward"]
    assert r["level_up"] == {"key": "starlight", "title": "Starlight", "line": "Glowing."}  # 6/15 = 40%
    r = client.post("/api/projects/omega-pay/stages/03-fraud/run").json()["reward"]
    assert r["project_complete"] == {"slug": "omega-pay", "name": "Omega Pay"}
    assert "project-omega-pay" in [b["key"] for b in r["badges"]]
    s = client.get("/api/state").json()
    assert s["ultimate"]["percent"] == 60 and s["ultimate"]["level"]["key"] == "starlight"
    assert s["next_action"]["project"] == "sigma-ai"  # the started one that is not done
    assert s["meter"]["percent"] == 100 and s["level"]["key"] == "full-bloom"


def test_standout_when_every_ultimate_project_is_done(tmp_path, clock, monkeypatch):
    from bloom.config import Config
    from bloom.server import create_app
    from fastapi.testclient import TestClient

    from conftest import make_fake_studio

    j = copy.deepcopy(JOURNEY)
    j["tiers"][2]["projects"] = ["omega-pay", "sigma-ai"]
    config = Config(content_dir=make_content(tmp_path / "content", journey=j), data_dir=tmp_path / "data",
                    web_dist=tmp_path / "no-dist", workspace_default=tmp_path / "studio", clock=clock)
    app = create_app(config)
    engine = app.state.engine
    make_fake_studio(config.workspace_default)
    monkeypatch.setattr(engine.workspace, "create", lambda ws: "log")
    monkeypatch.setattr(engine.runner, "run", lambda ws, tests, run_id: {"ok": True, "phase": "tests", "tests": [], "summary": {}})
    monkeypatch.setattr(engine.workspace, "add_dependencies", lambda ws, deps: {"ok": True, "command": "", "log": "", "skipped": True})
    with TestClient(app) as client:
        client.post("/api/learner", json={"name": "A", "daily_goal_xp": 60})
        client.post("/api/workspace/create", json={})
        finish_classic(client)
        finish_project(client, "omega-pay")
        r = finish_project(client, "sigma-ai")
        assert r["tier_up"]["key"] == "ultimate"
        assert r["level_up"] == {"key": "midnight-bloom", "title": "Midnight Bloom", "line": "All done."}
        assert {"standout", "project-sigma-ai"} <= {b["key"] for b in r["badges"]}
        s = client.get("/api/state").json()
        assert s["ultimate"]["complete"] is True and s["ultimate"]["percent"] == 100
        assert s["next_action"]["kind"] == "celebrate"


# ---- project dependencies --------------------------------------------------------------


def _studio(path: Path, deps: list[str] | None = None) -> Path:
    from conftest import make_fake_studio

    make_fake_studio(path)
    lines = ", ".join(f'"{d}"' for d in (deps or ["django>=5.2,<6"]))
    (path / "pyproject.toml").write_text(f'[project]\nname = "studio"\ndependencies = [{lines}]\n', encoding="utf-8")
    return path


def test_add_dependencies_runs_uv_add_as_an_argument_list(tmp_path, monkeypatch):
    from bloom.workspace import Workspace

    ws = _studio(tmp_path / "studio")
    w = Workspace(tmp_path)
    monkeypatch.setattr(w, "_uv", lambda: "/bin/uv")
    seen = {}

    def fake_stream(cmd, cwd, timeout, on_line, env=None):
        seen.update(cmd=cmd, cwd=cwd, timeout=timeout)
        on_line("Resolved 9 packages")
        return 0

    monkeypatch.setattr(w, "_stream", fake_stream)
    out = w.add_dependencies(ws, ["redis>=5.2,<7", "fakeredis>=2.26,<3"])
    assert seen["cmd"] == ["/bin/uv", "add", "--project", str(ws), "redis>=5.2,<7", "fakeredis>=2.26,<3"]
    assert seen["cwd"] == ws and seen["timeout"] == 600
    assert out == {"ok": True, "command": 'uv add "redis>=5.2,<7" "fakeredis>=2.26,<3"',
                   "log": '$ uv add "redis>=5.2,<7" "fakeredis>=2.26,<3"\nResolved 9 packages', "skipped": False}

    # already in her pyproject.toml: nothing runs (pressing Start again is cheap)
    _studio(ws, ["django>=5.2,<6", "redis>=5.2,<7", "fakeredis >= 2.26, <3"])
    seen.clear()
    out = w.add_dependencies(ws, ["redis>=5.2,<7", "fakeredis>=2.26,<3"])
    assert out["skipped"] is True and seen == {}


@pytest.mark.parametrize(
    "code, output, status, words",
    [
        (2, "error: Failed to fetch: `https://pypi.org/simple/redis/`\n  Caused by: dns error", 502, "no internet connection"),
        (1, "No solution found when resolving dependencies", 502, "do not fit together"),
        (1, "something odd", 502, "did not finish"),
        (1, "Because foo was not found in the package registry and ...", 502, "not found on PyPI"),
        (-1, "", 504, "took too long"),
    ],
)
def test_add_dependencies_errors(tmp_path, monkeypatch, code, output, status, words):
    from bloom.workspace import Workspace, WorkspaceError

    ws = _studio(tmp_path / "studio")
    w = Workspace(tmp_path)
    monkeypatch.setattr(w, "_uv", lambda: "uv")

    def fake_stream(cmd, cwd, timeout, on_line, env=None):
        for line in output.splitlines():
            on_line(line)
        return code

    monkeypatch.setattr(w, "_stream", fake_stream)
    with pytest.raises(WorkspaceError) as exc:
        w.add_dependencies(ws, ["redis>=5.2,<7"])
    assert exc.value.status == status and words in exc.value.error
    assert exc.value.fix and exc.value.log.startswith('$ uv add "redis>=5.2,<7"')
    if "fit together" not in words and "PyPI" not in words:
        assert 'uv add "redis>=5.2,<7"' in exc.value.fix
    assert not w.busy.locked()


def test_start_project_with_dependencies_over_the_api(client, ready, engine, monkeypatch, config):
    from bloom.workspace import WorkspaceError

    finish_classic(client)
    calls = []

    def failing(ws, deps):
        calls.append(deps)
        raise WorkspaceError("Bloom could not download this project's packages.", "Connect and press Start again.", "$ uv add ...\ndns error", status=502)

    monkeypatch.setattr(engine.workspace, "add_dependencies", failing)
    r = client.post("/api/projects/omega-pay/start")
    assert r.status_code == 502
    body = r.json()
    assert body["error"].startswith("Bloom could not download") and body["fix"]
    assert body["log"].endswith("dns error") and body["command"] == 'uv add "fakeredis>=2.26,<3" "redis>=5.2,<7"'
    assert (config.workspace_default / "omega" / "views.py").is_file()  # scaffold copied
    assert client.get("/api/projects/omega-pay").json()["started"] is False  # but not started: Start retries

    monkeypatch.setattr(engine.workspace, "add_dependencies", lambda ws, deps: {"ok": True, "command": "uv add x", "log": "ok", "skipped": False})
    r = client.post("/api/projects/omega-pay/start").json()
    assert r["dependencies"] == {"ok": True, "command": "uv add x", "log": "ok", "skipped": False}
    assert r["skipped"] == ["omega/__init__.py", "omega/views.py"]  # never overwrites
    assert client.get("/api/projects/omega-pay").json()["started"] is True
    assert calls == [["fakeredis>=2.26,<3", "redis>=5.2,<7"]]


def test_dependencies_never_installed_in_preview(client, ready, engine, monkeypatch):
    monkeypatch.setattr(engine.workspace, "add_dependencies", lambda ws, deps: pytest.fail("installed in preview"))
    client.post("/api/preview", json={"on": True})
    r = client.post("/api/projects/omega-pay/start")
    assert r.status_code == 409 and "preview" in r.json()["error"]


def test_classic_projects_unchanged_order(client, ready):
    """Finishing a classic project never opens an ultimate one early."""
    finish_project(client, "alpha-app")
    finish_project(client, "beta-app")
    states = {p["slug"]: p["status"] for p in client.get("/api/journey").json()["projects"]}
    assert states == {"alpha-app": "complete", "beta-app": "complete", "gamma-app": "available"}
    assert set(ULTIMATE).isdisjoint(states)
