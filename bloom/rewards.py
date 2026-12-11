"""XP, the engineer meter, levels, tiers, streaks and badges. Pure functions over
content and progress, so they are easy to test. Every number to tune lives at the top.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Iterable

from .content import Content, Journey, Level, Project, Tier

# ---------------------------------------------------------------------------- tuning

XP = {
    "welcome": 30,
    "workspace": 50,
    "lesson": 20,
    "quiz_correct": 5,
    "stage_passed": 100,
    "first_try_bonus": 30,
    "no_hints_bonus": 20,
    "self_checked": 60,
    "recall": 15,
    "project_complete": 250,
    "tier_reached": 500,
}
ENDOWED_PERCENT = 3  # creating the workspace: the bar never starts empty
SHIELD_EVERY_DAYS = 7
MAX_SHIELDS = 2
COMEBACK_GAP_DAYS = 3
DEFAULT_DAILY_GOAL = 60
NO_HINTS_BADGE_COUNT = 5
QUIZ_WHIZ_RUN = 10


# ---------------------------------------------------------------------------- meter

Passed = set[tuple[str, str]]  # (project slug, stage slug)


def project_complete(project: Project, passed: Passed) -> bool:
    return all((project.slug, s.slug) in passed for s in project.stages)


def meter_percent(content: Content, passed: Passed, workspace_created: bool) -> int:
    """0–100. Endowed 3% for the workspace, the other 97% is earned stage weight.
    Rounded down, so 100 means everything is truly done."""
    if not workspace_created:
        return 0
    total = sum(p.weight for p in content.ordered)
    if total == 0:
        return ENDOWED_PERCENT
    earned = sum(s.weight for p in content.ordered for s in p.stages if (p.slug, s.slug) in passed)
    if earned >= total:
        return 100
    return min(99, math.floor(ENDOWED_PERCENT + (100 - ENDOWED_PERCENT) * earned / total))


def skill_percents(content: Content, passed: Passed) -> list[dict]:
    out = []
    for skill in content.journey.skills:
        total = earned = 0
        for p in content.ordered:
            for s in p.stages:
                w = s.weights.get(skill.key, 0)
                total += w
                if (p.slug, s.slug) in passed:
                    earned += w
        out.append({"key": skill.key, "label": skill.label, "percent": math.floor(100 * earned / total) if total else 0})
    return out


@dataclass
class TierStatus:
    tier: Tier
    percent: int
    reached: bool


def tier_statuses(content: Content, passed: Passed) -> list[TierStatus]:
    """Per tier: passed weight within its projects / its total weight. A tier is
    reached when every project it lists exists and is complete."""
    out = []
    for tier in content.journey.tiers:
        projects = [content.projects[s] for s in tier.projects if s in content.projects]
        total = sum(p.weight for p in projects)
        earned = sum(s.weight for p in projects for s in p.stages if (p.slug, s.slug) in passed)
        reached = len(projects) == len(tier.projects) and all(project_complete(p, passed) for p in projects)
        percent = 100 if reached else (min(99, math.floor(100 * earned / total)) if total else 0)
        out.append(TierStatus(tier, percent, reached))
    return out


def current_tier(statuses: list[TierStatus]) -> TierStatus | None:
    """The first tier not yet reached (None once all are)."""
    return next((t for t in statuses if not t.reached), None)


def level_for(levels: list[Level], percent: int) -> tuple[Level, Level | None]:
    """(current level, next level or None)."""
    current = levels[0]
    nxt = None
    for i, lv in enumerate(levels):
        if lv.at <= percent:
            current = lv
            nxt = levels[i + 1] if i + 1 < len(levels) else None
    return current, nxt


# ---------------------------------------------------------------------------- streak


@dataclass
class Streak:
    current: int = 0
    best: int = 0
    shields: int = 0
    today_done: bool = False

    def public(self) -> dict:
        return {"current": self.current, "best": self.best, "shields": self.shields}


def compute_streak(active_days: Iterable[date], today: date) -> Streak:
    """Walk day by day from her first active day to today.
    An active day adds one; every 7th streak day earns a shield (max 2 held).
    A missed day (before today) uses a shield if she has one, else the streak resets.
    Today never breaks a streak: the day is not over yet."""
    days = set(active_days)
    if not days:
        return Streak()
    s = Streak()
    d = min(days)
    while d <= today:
        if d in days:
            s.current += 1
            if s.current % SHIELD_EVERY_DAYS == 0:
                s.shields = min(MAX_SHIELDS, s.shields + 1)
            s.best = max(s.best, s.current)
        elif d < today:
            if s.current > 0 and s.shields > 0:
                s.shields -= 1
            else:
                s.current = 0
        d += timedelta(days=1)
    s.today_done = today in days
    return s


def comeback(active_days: Iterable[date], today: date) -> bool:
    """Her last active day was 3+ days ago (and she has been active before)."""
    days = [d for d in active_days if d <= today]
    if not days:
        return False
    return (today - max(days)).days >= COMEBACK_GAP_DAYS


def returned_after_gap(active_days: Iterable[date], today: date) -> bool:
    """She is active today after a 3+ day gap (for the comeback-queen charm)."""
    days = set(active_days)
    if today not in days:
        return False
    before = [d for d in days if d < today]
    return bool(before) and (today - max(before)).days >= COMEBACK_GAP_DAYS


def longest_true_run(values: Iterable[bool]) -> int:
    best = run = 0
    for v in values:
        run = run + 1 if v else 0
        best = max(best, run)
    return best


# ---------------------------------------------------------------------------- badges


@dataclass
class Badge:
    key: str
    title: str
    description: str
    project: str | None = None  # project badges stay hidden until the project is visible


FIXED_BADGES = [
    Badge("first-steps", "First steps", "You said hello and set your goal."),
    Badge("studio-built", "Studio built", "You created your own Django studio."),
    Badge("first-green", "First green", "Your first stage passed every check."),
    Badge("first-try", "First try", "A stage passed on its very first run."),
    Badge("no-hints", "Hint-free five", f"{NO_HINTS_BADGE_COUNT} stages passed without a single hint."),
    Badge("quiz-whiz", "Quiz whiz", f"{QUIZ_WHIZ_RUN} quiz answers right in a row."),
    Badge("streak-3", "Three-day glow", "Learned 3 days in a row."),
    Badge("streak-7", "Week in bloom", "Learned 7 days in a row."),
    Badge("streak-30", "Month of petals", "Learned 30 days in a row."),
    Badge("night-owl", "Night owl", "Learned between 10 pm and 4 am."),
    Badge("early-bird", "Early bird", "Learned between 5 am and 8 am."),
    Badge("comeback-queen", "Comeback queen", "Came back after a few days away. That takes strength."),
    Badge("clean-coder", "Clean coder", "Passed every clean-code (quality) stage."),
]


def badge_catalog(content: Content) -> list[Badge]:
    out = list(FIXED_BADGES)
    for t in content.journey.tiers:
        out.append(Badge(t.key, f"{t.package} ready" if "LPA" in t.package else t.name, t.headline))
    for p in content.ordered:
        out.append(Badge(f"project-{p.slug}", f"{p.name} bloomed", f"You finished {p.name}.", project=p.slug))
    return out


@dataclass
class BadgeFacts:
    """Everything badge rules look at, gathered once."""

    welcomed: bool = False
    workspace_created: bool = False
    passed_count: int = 0
    first_try_count: int = 0
    no_hint_passes: int = 0
    quiz_run: int = 0
    best_streak: int = 0
    event_times: list[datetime] = field(default_factory=list)
    returned_after_gap: bool = False
    complete_projects: set[str] = field(default_factory=set)
    reached_tiers: set[str] = field(default_factory=set)
    quality_total: int = 0
    quality_passed: int = 0


def earned_badges(facts: BadgeFacts, catalog: list[Badge]) -> set[str]:
    keys: set[str] = set()
    rules = {
        "first-steps": facts.welcomed,
        "studio-built": facts.workspace_created,
        "first-green": facts.passed_count >= 1,
        "first-try": facts.first_try_count >= 1,
        "no-hints": facts.no_hint_passes >= NO_HINTS_BADGE_COUNT,
        "quiz-whiz": facts.quiz_run >= QUIZ_WHIZ_RUN,
        "streak-3": facts.best_streak >= 3,
        "streak-7": facts.best_streak >= 7,
        "streak-30": facts.best_streak >= 30,
        "night-owl": any(t.hour >= 22 or t.hour < 4 for t in facts.event_times),
        "early-bird": any(5 <= t.hour < 8 for t in facts.event_times),
        "comeback-queen": facts.returned_after_gap,
        "clean-coder": facts.quality_total > 0 and facts.quality_passed >= facts.quality_total,
    }
    for b in catalog:
        if b.key in rules:
            if rules[b.key]:
                keys.add(b.key)
        elif b.project is not None:
            if b.project in facts.complete_projects:
                keys.add(b.key)
        elif b.key in facts.reached_tiers:
            keys.add(b.key)
    return keys


# ---------------------------------------------------------------------------- reward object


@dataclass
class Snapshot:
    """What the reward compares before and after an action."""

    total_xp: int
    level_key: str
    level_index: int
    reached_tiers: set[str]
    complete_projects: set[str]
    today_xp: int
    goal: int
    badges: set[str]
    percent: int


def build_reward(
    before: Snapshot,
    after: Snapshot,
    journey: Journey,
    content: Content,
    streak: Streak,
    catalog: list[Badge],
) -> dict:
    """The object every mutating endpoint returns (docs/SPEC.md section 4)."""
    by_key = {b.key: b for b in catalog}
    new_badges = [
        {"key": k, "title": by_key[k].title, "description": by_key[k].description}
        for k in [b.key for b in catalog]
        if k in after.badges and k not in before.badges
    ]
    level_up = None
    if after.level_index > before.level_index:
        lv = journey.levels[after.level_index]
        level_up = {"key": lv.key, "title": lv.title, "line": lv.line}
    tier_up = None
    for t in journey.tiers:
        if t.key in after.reached_tiers and t.key not in before.reached_tiers:
            tier_up = {
                "key": t.key,
                "name": t.name,
                "package": t.package,
                "headline": t.headline,
                "unlocked_message": t.unlocked_message,
                "next_teaser": t.next_teaser,
            }
    project_done = None
    for slug in [p.slug for p in content.ordered]:
        if slug in after.complete_projects and slug not in before.complete_projects:
            project_done = {"slug": slug, "name": content.projects[slug].name}
    return {
        "xp": after.total_xp - before.total_xp,
        "total_xp": after.total_xp,
        "badges": new_badges,
        "level_up": level_up,
        "tier_up": tier_up,
        "project_complete": project_done,
        "streak": streak.public(),
        "goal_met_now": before.today_xp < after.goal <= after.today_xp,
        "meter_percent": after.percent,
    }
