"""Preview mode: a complete, realistic journey in its own database (data/preview.db).

It lets someone see every project, stage, chart, charm and milestone without
touching the learner's real progress in data/bloom.db. Turning preview on
rebuilds preview.db from scratch; turning it off simply switches back to
bloom.db, which preview never writes to.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

from . import rewards as R
from .content import Content
from .progress import Store

PREVIEW_NAME = "Preview"


DSA_PREVIEW_SOLVED = 30  # problems solved in preview
DSA_PREVIEW_DAYS = 18  # over this many recent days, ending yesterday (a live streak)


def build_preview(path: Path, content: Content, now: datetime, learner: dict | None, workspace_path: str) -> Store:
    """Create a fresh preview database at `path`: the classic journey done, Midnight
    Bloom open with partial progress (docs/ULTIMATE.md section 6), and ~30 DSA Daily
    problems solved over recent days. Spread over the last weeks so streaks and the
    meter chart look lived-in. Built from whatever content is loaded: a missing
    ultimate project is simply skipped."""
    for suffix in ("", "-wal", "-shm"):
        p = Path(str(path) + suffix)
        if p.exists():
            p.unlink()
    store = Store(path)

    # Midnight Bloom plan: the first loaded ultimate project with its first two stages
    # passed, the second started (first lesson read), the rest ready to start.
    ultimate = content.ultimate if content.journey.ultimate else []
    plan: list[tuple] = []  # (project, stages to pass, started)
    for i, project in enumerate(ultimate):
        if i == 0:
            plan.append((project, project.stages[: min(2, max(len(project.stages) - 1, 0))], True))
        elif i == 1:
            plan.append((project, [], True))
        else:
            plan.append((project, [], False))

    classic = [(p, s) for p in content.classic for s in p.stages]
    ult_stages = [(p, s) for p, todo, _ in plan for s in todo]
    days = max(len(classic) + len(ult_stages) + (1 if len(plan) > 1 else 0), 1)
    start = (now - timedelta(days=days + 1)).replace(hour=19, minute=30, second=0, microsecond=0)

    def at(day_offset: int, minute: int = 0) -> datetime:
        return start + timedelta(days=day_offset, minutes=minute)

    def stamp(t: datetime) -> str:
        return t.isoformat(timespec="seconds")

    name = (learner or {}).get("name") or PREVIEW_NAME
    why = (learner or {}).get("why") or "To see the whole Bloom journey from end to end."
    goal = int((learner or {}).get("daily_goal_xp") or R.DEFAULT_DAILY_GOAL)
    store.save_learner(name, why, "12 LPA", goal, stamp(at(0)))
    store.add_event(at(0), "welcome", R.XP["welcome"])
    store.add_event(at(0, 5), "workspace", R.XP["workspace"], meta={"path": workspace_path})

    passed: set[tuple[str, str]] = set()
    reached: set[str] = set()
    store.record_meter(at(0).date(), R.meter_percent(content, passed, True))
    started: set[str] = set()

    def begin(project, day: int) -> None:
        if project.slug not in started:
            started.add(project.slug)
            store.start_project(project.slug, stamp(at(day)))
            store.add_event(at(day), "project-start", 0, project=project.slug)

    for i, (project, stage) in enumerate(classic + ult_stages):
        day = i + 1
        begin(project, day)
        store.add_event(at(day, 1), "lesson", R.XP["lesson"], project.slug, stage.slug)
        quiz = {}
        for qi, q in enumerate(stage.quiz):
            quiz[str(qi)] = q.answer
            store.add_event(at(day, 10 + qi), "quiz", R.XP["quiz_correct"], project.slug, stage.slug, {"index": qi, "correct": True})
        passed_at = at(day, 40)
        if stage.graded:
            xp = R.XP["stage_passed"] + R.XP["first_try_bonus"] + R.XP["no_hints_bonus"]
            store.add_event(passed_at, "stage-pass", xp, project.slug, stage.slug, {"first_try": True, "no_hints": True, "preview": True})
            store.update_stage(project.slug, stage.slug, attempts=1, first_try=True)
        else:
            store.add_event(passed_at, "stage-self", R.XP["self_checked"], project.slug, stage.slug)
            store.update_stage(project.slug, stage.slug, checklist=[True] * len(stage.done_when))
        store.add_event(at(day, 50), "recall", R.XP["recall"], project.slug, stage.slug)
        store.update_stage(
            project.slug,
            stage.slug,
            lesson_done_at=stamp(at(day, 1)),
            quiz=quiz,
            build_passed_at=stamp(passed_at),
            recall_done_at=stamp(at(day, 50)),
        )
        passed.add((project.slug, stage.slug))
        if R.project_complete(project, passed):
            store.add_event(at(day, 55), "project-complete", R.XP["project_complete"], project=project.slug)
            store.complete_project(project.slug, stamp(at(day, 55)))
        for t in R.tier_statuses(content, passed):
            if t.reached and t.tier.key not in reached:
                reached.add(t.tier.key)
                store.add_event(at(day, 58), "tier", R.XP["tier_reached"], project=t.tier.key)
        store.record_meter(at(day).date(), R.meter_percent(content, passed, True))

    # The other ultimate projects: one started with its first lesson read, the rest ready.
    day = len(classic) + len(ult_stages) + 1
    for project, todo, is_started in plan:
        if is_started and not todo and project.stages:
            begin(project, day)
            first = project.stages[0]
            store.add_event(at(day, 20), "lesson", R.XP["lesson"], project.slug, first.slug)
            store.update_stage(project.slug, first.slug, lesson_done_at=stamp(at(day, 20)))

    _preview_dsa(store, content, now)

    # A little activity today too, so the streak is alive and today's goal is met.
    store.add_event(now, "recall", goal, meta={"preview": True})
    store.record_meter(now.date(), R.meter_percent(content, passed, True))
    return store


def _preview_dsa(store: Store, content: Content, now: datetime) -> None:
    """~30 problems solved in roadmap order over the last days up to yesterday (a live
    DSA streak); today's problem is left unsolved."""
    problems = content.dsa[: max(min(DSA_PREVIEW_SOLVED, len(content.dsa) - 1), 0)]
    if not problems:
        return
    n_days = min(DSA_PREVIEW_DAYS, len(problems))
    per_day = [len(problems) // n_days + (1 if i < len(problems) % n_days else 0) for i in range(n_days)]
    it = iter(problems)
    notes = {
        "Arrays & Hashing": "Hash map for O(1) lookups.",
        "Two Pointers": "Two pointers moving toward each other.",
        "Sliding Window": "Grow the window, shrink when it breaks the rule.",
        "Stack": "Stack keeps the items still waiting for an answer.",
        "Binary Search": "Binary search on the answer range.",
        "Linked List": "Slow and fast pointers.",
    }
    for d, count in enumerate(per_day):
        day = (now - timedelta(days=n_days - d)).replace(hour=8, minute=15, second=0, microsecond=0)
        for k in range(count):
            p = next(it)
            t = day + timedelta(minutes=35 * k)
            daily = k == 0
            if daily:
                store.set_dsa_daily(t.date(), p.slug, t.isoformat(timespec="seconds"))
            store.add_dsa_solved(p.slug, t, 15 + (len(p.slug) % 4) * 5, notes.get(p.category, "") if k == 0 else "", daily)
            xp = R.XP["dsa_today"] if daily else R.XP["dsa_other"]
            store.add_event(t, "dsa", xp, meta={"slug": p.slug, "daily": daily, "preview": True})


def preview_path(data_dir: Path) -> Path:
    return data_dir / "preview.db"

