"""DSA Daily (docs/ULTIMATE.md section 5): the list, the daily problem, swap, solve, XP,
the DSA streak and its badges."""
from __future__ import annotations

from collections import Counter

import pytest
import yaml

from bloom.content import DSA_CATEGORIES, load_content, load_dsa
from conftest import DSA, ROOT, make_content


# ---- the list ------------------------------------------------------------------------


def test_real_neetcode_list():
    problems, errors = load_dsa(ROOT / "content" / "dsa" / "neetcode150.yml")
    assert errors == []
    assert len(problems) == 95  # NeetCode 150 minus Hard, Graphs and DP
    assert Counter(p.difficulty for p in problems) == {"Easy": 26, "Medium": 69}
    per = Counter(p.category for p in problems)
    assert per == {
        "Arrays & Hashing": 9, "Two Pointers": 4, "Sliding Window": 4, "Stack": 6, "Binary Search": 6,
        "Linked List": 9, "Trees": 13, "Tries": 2, "Heap / Priority Queue": 6, "Backtracking": 8,
        "Greedy": 8, "Intervals": 5, "Math & Geometry": 8, "Bit Manipulation": 7,
    }
    # categories appear in roadmap order, and order is 1..n
    seen = list(dict.fromkeys(p.category for p in problems))
    assert seen == DSA_CATEGORIES
    assert [p.order for p in problems] == list(range(1, 96))
    assert problems[0].slug == "contains-duplicate" and problems[0].url == "https://leetcode.com/problems/contains-duplicate/"
    assert "trapping-rain-water" not in {p.slug for p in problems}  # a Hard one


@pytest.mark.parametrize(
    "mutate, expected",
    [
        (lambda ps: ps[0].update(difficulty="Hard"), "difficulty must be Easy or Medium"),
        (lambda ps: ps[1].update(slug="contains-duplicate"), "slugs appear more than once"),
        (lambda ps: ps[2].update(category="Strings"), "is not a NeetCode roadmap category"),
        (lambda ps: ps[3].update(order=1), "orders appear more than once"),
        (lambda ps: ps[0].update(slug="Two Sum"), "slug must be the LeetCode slug"),
        (lambda ps: ps[0].update(statement="..."), "unknown key(s) statement"),
    ],
)
def test_dsa_list_validation(tmp_path, mutate, expected):
    data = yaml.safe_load(yaml.safe_dump(DSA))
    mutate(data["problems"])
    root = make_content(tmp_path / "c", projects=[])
    (root / "dsa" / "neetcode150.yml").write_text(yaml.safe_dump(data), encoding="utf-8")
    c = load_content(root)
    assert c.dsa == [] and expected in "\n".join(c.dsa_errors)


def test_content_check_reports_the_dsa_list(tmp_path, capsys):
    import importlib.util

    spec = importlib.util.spec_from_file_location("content_check", ROOT / "scripts" / "content_check.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    root = make_content(tmp_path / "c")
    assert mod.main(["--content", str(root)]) == 0
    assert "ok    dsa/neetcode150.yml (6 problems: 3 Easy, 3 Medium, 3 categories)" in capsys.readouterr().out
    (root / "dsa" / "neetcode150.yml").write_text("problems: [{slug: x}]\n", encoding="utf-8")
    assert mod.main(["--content", str(root)]) == 1
    assert "FAIL  dsa/neetcode150.yml" in capsys.readouterr().out


# ---- daily problem, swap, solve ----------------------------------------------------------


def test_daily_problem_swap_and_solve(client, ready, clock):
    d = client.get("/api/dsa").json()
    assert d["today"] == {"slug": "contains-duplicate", "title": "Contains Duplicate", "difficulty": "Easy",
                          "category": "Arrays & Hashing", "url": "https://leetcode.com/problems/contains-duplicate/",
                          "solved": False, "swapped": False}
    assert d["stats"] == {"solved": 0, "easy": 0, "medium": 0, "streak": {"current": 0, "best": 0}, "today_done": False}
    assert d["categories"][0] == {"name": "Arrays & Hashing", "solved": 0, "total": 2} and len(d["categories"]) == 3
    assert d["recent"] == []
    assert client.get("/api/dsa").json()["today"]["slug"] == "contains-duplicate"  # stable on refresh
    s = client.get("/api/state").json()["dsa"]
    assert s == {"today_title": "Contains Duplicate", "today_done": False, "solved": 0, "streak": {"current": 0, "best": 0}}

    # swap once a day: the next unsolved one
    t = client.post("/api/dsa/swap").json()
    assert t["slug"] == "group-anagrams" and t["swapped"] is True
    r = client.post("/api/dsa/swap")
    assert r.status_code == 409 and r.json()["error"] and r.json()["fix"]
    assert client.get("/api/dsa").json()["today"]["slug"] == "group-anagrams"

    # solve today's: 40 XP, with minutes and a one-line note
    r = client.post("/api/dsa/solve", json={"slug": "group-anagrams", "minutes": 25, "note": "Sorted\nkey   in a dict"}).json()
    assert r["xp"] == 40 and "dsa-first" in [b["key"] for b in r["badges"]]
    assert r["dsa"]["today"]["solved"] is True
    assert r["dsa"]["stats"] == {"solved": 1, "easy": 0, "medium": 1, "streak": {"current": 1, "best": 1}, "today_done": True}
    assert r["dsa"]["recent"] == [{"slug": "group-anagrams", "title": "Group Anagrams", "difficulty": "Medium",
                                   "day": "2026-03-02", "minutes": 25, "note": "Sorted key in a dict"}]
    assert set(r) >= {"xp", "total_xp", "badges", "level_up", "tier_up", "project_complete", "streak", "goal_met_now", "ultimate_unlocked"}
    # again: nothing more
    assert client.post("/api/dsa/solve", json={"slug": "group-anagrams"}).json()["xp"] == 0
    # another one from the list: 25
    assert client.post("/api/dsa/solve", json={"slug": "min-stack"}).json()["xp"] == 25
    assert client.post("/api/dsa/solve", json={"slug": "nope"}).status_code == 404
    assert client.post("/api/dsa/solve", json={"slug": "3sum", "minutes": 0}).status_code == 400
    assert client.get("/api/state").json()["dsa"]["solved"] == 2

    # next day: the first unsolved in roadmap order (the one she swapped away comes back)
    clock.advance(days=1)
    d = client.get("/api/dsa").json()
    assert d["today"]["slug"] == "contains-duplicate" and d["today"]["swapped"] is False
    assert d["stats"]["streak"] == {"current": 1, "best": 1} and d["stats"]["today_done"] is False
    s = client.get("/api/state").json()
    assert s["today"]["xp"] == 0
    r = client.post("/api/dsa/solve", json={"slug": "contains-duplicate"}).json()
    assert r["xp"] == 40 and r["streak"]["current"] == 2  # DSA XP keeps the main streak too
    assert r["dsa"]["stats"]["streak"] == {"current": 2, "best": 2}
    r = client.post("/api/dsa/swap")
    assert r.status_code == 409 and "already solved" in r.json()["error"]


def test_dsa_streak_badges_and_all_done(client, ready, clock):
    slugs = [p["slug"] for p in DSA["problems"]]
    for i, slug in enumerate(slugs):
        assert client.post("/api/dsa/solve", json={"slug": slug}).json()["xp"] in (25, 40)
        if i < len(slugs) - 1:
            clock.advance(days=1)
    clock.advance(days=1)
    d = client.get("/api/dsa").json()
    assert d["today"] is None and d["stats"]["solved"] == 6 and d["stats"]["streak"] == {"current": 6, "best": 6}
    assert all(c["solved"] == c["total"] for c in d["categories"])
    assert len(d["recent"]) == 6 and d["recent"][0]["slug"] == "min-stack"
    assert client.get("/api/state").json()["dsa"]["today_title"] is None
    assert client.post("/api/dsa/swap").status_code == 409
    earned = {b["key"] for b in client.get("/api/badges").json() if b["earned_at"]}
    assert {"dsa-first", "dsa-all"} <= earned and "dsa-streak-7" not in earned and "dsa-25" not in earned
    # missing a day (two days later) resets the current DSA streak, keeps the best
    clock.advance(days=1)
    assert client.get("/api/dsa").json()["stats"]["streak"] == {"current": 0, "best": 6}


def test_dsa_streak_and_badge_rules():
    from datetime import date, timedelta

    from bloom import rewards as R

    d = lambda n: date(2026, 3, 1) + timedelta(days=n)  # noqa: E731
    assert R.day_streak([], d(0)) == (0, 0)
    assert R.day_streak([d(0), d(1), d(2)], d(2)) == (3, 3)
    assert R.day_streak([d(0), d(1), d(2)], d(3)) == (3, 3)  # today not done yet
    assert R.day_streak([d(0), d(1), d(2)], d(4)) == (0, 3)  # no shields for the DSA streak
    assert R.day_streak([d(0), d(2), d(3)], d(3)) == (2, 2)
    cat = R.FIXED_BADGES
    facts = R.BadgeFacts(dsa_solved=50, dsa_total=95, dsa_best_streak=7)
    assert {"dsa-first", "dsa-streak-7", "dsa-25", "dsa-50"} <= R.earned_badges(facts, cat)
    assert "dsa-all" not in R.earned_badges(facts, cat)
    assert "dsa-all" in R.earned_badges(R.BadgeFacts(dsa_solved=95, dsa_total=95), cat)
    assert R.earned_badges(R.BadgeFacts(dsa_solved=24, dsa_best_streak=6), cat) == {"dsa-first"}
    assert (R.XP["dsa_today"], R.XP["dsa_other"]) == (40, 25)


def test_dsa_without_a_list(tmp_path, clock):
    from bloom.config import Config
    from bloom.server import create_app
    from fastapi.testclient import TestClient

    config = Config(content_dir=make_content(tmp_path / "c", dsa=False), data_dir=tmp_path / "d",
                    web_dist=tmp_path / "w", workspace_default=tmp_path / "s", clock=clock)
    with TestClient(create_app(config)) as c:
        d = c.get("/api/dsa").json()
        assert d == {"today": None, "stats": {"solved": 0, "easy": 0, "medium": 0, "streak": {"current": 0, "best": 0}, "today_done": False},
                     "categories": [], "recent": []}
        assert c.post("/api/dsa/swap").status_code == 409
        assert c.get("/api/state").json()["dsa"]["today_title"] is None


def test_reset_wipes_dsa(client, ready):
    client.post("/api/dsa/solve", json={"slug": "3sum"})
    client.post("/api/reset", json={"confirm": "RESET"})
    assert client.get("/api/dsa").json()["stats"]["solved"] == 0
