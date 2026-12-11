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


def build_preview(path: Path, content: Content, now: datetime, learner: dict | None, workspace_path: str) -> Store:
    """Create a fresh preview database at `path` with the whole journey done,
    spread over the last weeks so streaks and the meter chart look lived-in."""
    for suffix in ("", "-wal", "-shm"):
        p = Path(str(path) + suffix)
        if p.exists():
            p.unlink()
    store = Store(path)

    stages = [(p, s) for p in content.ordered for s in p.stages]
    days = max(len(stages), 1)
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
    for i, (project, stage) in enumerate(stages):
        day = i + 1
        if stage.index == 0:
            store.start_project(project.slug, stamp(at(day)))
            store.add_event(at(day), "project-start", 0, project=project.slug)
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
    # A little activity today too, so the streak is alive and today's goal is met.
    store.add_event(now, "recall", goal, meta={"preview": True})
    store.record_meter(now.date(), R.meter_percent(content, passed, True))
    return store


def preview_path(data_dir: Path) -> Path:
    return data_dir / "preview.db"

