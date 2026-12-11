from __future__ import annotations

from datetime import date, timedelta

from bloom import rewards as R
from bloom.content import load_content


def d(n: int) -> date:
    return date(2026, 3, 1) + timedelta(days=n)


# ---- meter ---------------------------------------------------------------------------


def test_meter_endowed_and_full(content_dir):
    c = load_content(content_dir)
    assert R.meter_percent(c, set(), workspace_created=False) == 0
    assert R.meter_percent(c, set(), workspace_created=True) == R.ENDOWED_PERCENT
    every = {(p.slug, s.slug) for p in c.ordered for s in p.stages}
    assert R.meter_percent(c, every, True) == 100
    # total weight = 3+4+2 + 4+2 + 4 = 19; first stage weighs 3 -> 3 + 97*3/19 = 18.3 -> 18
    assert R.meter_percent(c, {("alpha-app", "01-hello")}, True) == 18
    # all but one: 3 + 97 * 15/19 = 79.6 -> 79 (rounded down, never 100 early)
    assert R.meter_percent(c, every - {("gamma-app", "01-only")}, True) == 79


def test_skill_percents(content_dir):
    c = load_content(content_dir)
    skills = {s["key"]: s["percent"] for s in R.skill_percents(c, {("alpha-app", "02-tidy")})}
    # quality total = 3 (alpha 02) + 2 (beta 02) = 5 -> 3/5 = 60%
    assert skills["quality"] == 60
    assert skills["tools"] == 0


def test_tiers(content_dir):
    c = load_content(content_dir)
    alpha = {("alpha-app", s.slug) for s in c.projects["alpha-app"].stages}
    st = R.tier_statuses(c, alpha)
    # tier-1 weight = 9 (alpha) + 6 (beta) = 15 -> 9/15 = 60%
    assert (st[0].percent, st[0].reached) == (60, False)
    assert R.current_tier(st).tier.key == "tier-1"
    beta = {("beta-app", s.slug) for s in c.projects["beta-app"].stages}
    st = R.tier_statuses(c, alpha | beta)
    assert st[0].reached and st[0].percent == 100
    assert R.current_tier(st).tier.key == "tier-2"
    gamma = {("gamma-app", "01-only")}
    assert R.current_tier(R.tier_statuses(c, alpha | beta | gamma)) is None


def test_tier_not_reached_when_a_project_is_missing(tmp_path):
    from conftest import make_content

    c = load_content(make_content(tmp_path / "c", projects=["alpha-app"]))
    alpha = {("alpha-app", s.slug) for s in c.projects["alpha-app"].stages}
    assert not R.tier_statuses(c, alpha)[0].reached


def test_levels(content_dir):
    levels = load_content(content_dir).journey.levels
    assert R.level_for(levels, 0)[0].key == "seedling"
    lv, nxt = R.level_for(levels, 15)
    assert lv.key == "sprout" and nxt.key == "bud"
    lv, nxt = R.level_for(levels, 100)
    assert lv.key == "full-bloom" and nxt is None


# ---- streaks -------------------------------------------------------------------------


def test_streak_basic():
    assert R.compute_streak([], d(0)) == R.Streak()
    s = R.compute_streak([d(0), d(1), d(2)], d(2))
    assert (s.current, s.best, s.shields, s.today_done) == (3, 3, 0, True)
    # today not done yet: the streak is still alive
    s = R.compute_streak([d(0), d(1), d(2)], d(3))
    assert (s.current, s.today_done) == (3, False)
    # a missed day with no shield resets it
    s = R.compute_streak([d(0), d(1), d(2)], d(4))
    assert (s.current, s.best) == (0, 3)
    s = R.compute_streak([d(0), d(1), d(3)], d(3))
    assert (s.current, s.best) == (1, 2)


def test_streak_shield_covers_one_missed_day():
    week = [d(i) for i in range(7)]
    s = R.compute_streak(week, d(6))
    assert (s.current, s.shields) == (7, 1)
    # miss day 7, come back day 8: the shield is used, the streak survives
    s = R.compute_streak(week + [d(8)], d(8))
    assert (s.current, s.shields, s.best) == (8, 0, 8)
    # miss two days with one shield: reset
    s = R.compute_streak(week + [d(9)], d(9))
    assert (s.current, s.best) == (1, 7)


def test_streak_shields_cap_at_two():
    s = R.compute_streak([d(i) for i in range(28)], d(27))
    assert (s.current, s.shields) == (28, R.MAX_SHIELDS)


def test_comeback():
    assert not R.comeback([], d(10))
    assert not R.comeback([d(0)], d(2))
    assert R.comeback([d(0)], d(3))
    assert R.returned_after_gap([d(0), d(3)], d(3))
    assert not R.returned_after_gap([d(0), d(2)], d(2))
    assert not R.returned_after_gap([d(0)], d(3))


# ---- badges --------------------------------------------------------------------------


def test_badges_rules(content_dir):
    from datetime import datetime

    c = load_content(content_dir)
    cat = R.badge_catalog(c)
    keys = {b.key for b in cat}
    assert {"tier-1", "tier-2", "project-alpha-app", "clean-coder", "quiz-whiz"} <= keys
    assert R.earned_badges(R.BadgeFacts(), cat) == set()
    facts = R.BadgeFacts(
        welcomed=True, workspace_created=True, passed_count=1, first_try_count=1, no_hint_passes=5,
        quiz_run=10, best_streak=7, event_times=[datetime(2026, 1, 1, 23, 0), datetime(2026, 1, 2, 6, 0)],
        returned_after_gap=True, complete_projects={"alpha-app"}, reached_tiers={"tier-1"},
        quality_total=2, quality_passed=2,
    )
    got = R.earned_badges(facts, cat)
    assert {"first-steps", "studio-built", "first-green", "first-try", "no-hints", "quiz-whiz", "streak-3", "streak-7",
            "night-owl", "early-bird", "comeback-queen", "project-alpha-app", "tier-1", "clean-coder"} == got
    assert R.longest_true_run([True, True, False, True]) == 2


def test_build_reward_diff(content_dir):
    c = load_content(content_dir)
    cat = R.badge_catalog(c)
    j = c.journey
    before = R.Snapshot(100, "seedling", 0, set(), set(), 50, 60, set(), 10)
    after = R.Snapshot(950, "sprout", 1, {"tier-1"}, {"beta-app"}, 900, 60, {"first-green"}, 20)
    r = R.build_reward(before, after, j, c, R.Streak(2, 3, 0, True), cat)
    assert r["xp"] == 850 and r["total_xp"] == 950
    assert r["level_up"] == {"key": "sprout", "title": "Sprout", "line": "Growing."}
    assert r["tier_up"]["key"] == "tier-1" and r["tier_up"]["package"] == "Entry-level SDE"
    assert r["project_complete"] == {"slug": "beta-app", "name": "Beta Blooms"}
    assert r["badges"] == [{"key": "first-green", "title": "First green", "description": "Your first stage passed every check."}]
    assert r["streak"] == {"current": 2, "best": 3, "shields": 0}
    assert r["goal_met_now"] is True
    same = R.build_reward(after, after, j, c, R.Streak(), cat)
    assert same["xp"] == 0 and same["goal_met_now"] is False and same["level_up"] is None and same["badges"] == []
