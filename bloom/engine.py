"""The learning engine: unlock rules, the payloads the API sends, and every action
that changes progress. server.py is a thin HTTP layer over this.

Hidden length (docs/SPEC.md section 5) is enforced HERE: payloads only ever
contain started/complete/unlocked projects, done stages, the current stage, and
ONE locked next stage by name. Never a total count, never a later project's name.
"""
from __future__ import annotations

import shutil
import threading
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from . import rewards as R
from .build_prompt import build_stage_prompt
from .config import Config
from .content import HINT_LEVELS, Content, DsaProblem, Project, Stage
from .preview import build_preview, preview_path
from .progress import StageRow, Store
from .runner import Runner, RunnerBusy
from .workspace import Workspace, WorkspaceError, shown_add_command, workspace_status

THEMES = ("light", "dark", "system")
AIS = ("chatgpt", "claude")
LOOKS = ("auto", "classic")  # auto: Midnight Bloom's look once it opens; classic: keep the pink look


class BloomError(Exception):
    """An error the learner sees: a plain sentence and what to do."""

    def __init__(self, status: int, error: str, fix: str = "", **extra: Any):
        super().__init__(error)
        self.status = status
        self.error = error
        self.fix = fix
        self.extra = extra


@dataclass
class ProjectState:
    project: Project
    unlocked: bool
    started: bool
    complete: bool
    ultimate: bool = False

    @property
    def visible(self) -> bool:
        return self.unlocked or self.started or self.complete


def _steps(stage: Stage, row: StageRow) -> dict[str, str]:
    quiz_done = len(row.quiz or {}) >= len(stage.quiz)
    return {
        "lesson": "done" if row.lesson_done_at else "todo",
        "quiz": "done" if quiz_done else "todo",
        "build": "done" if row.passed else "todo",
        "recall": "done" if row.recall_done_at else "todo",
    }


class Engine:
    def __init__(self, config: Config, content: Content, store: Store, workspace: Workspace, runner: Runner):
        self.config = config
        self.content = content
        # `home` is the learner's real progress (bloom.db). `store` is whichever
        # database the app is showing: home, or the preview database. Settings
        # always live in home, and preview mode never writes to home.
        self.home = store
        self.store = store
        self.preview_store: Store | None = None
        self.workspace = workspace
        self.runner = runner
        self.lock = threading.RLock()
        if self.home.settings().get("preview"):
            self._open_preview(rebuild=self._preview_stale())

    # ---- preview mode -----------------------------------------------------------------

    @property
    def preview(self) -> bool:
        return self.preview_store is not None and self.store is self.preview_store

    def _content_key(self) -> str:
        """Which projects and stages exist: preview.db is rebuilt when this changes (new content)."""
        return ";".join(f"{p.slug}:{','.join(s.slug for s in p.stages)}" for p in self.content.ordered)

    def _preview_stale(self) -> bool:
        path = preview_path(self.config.data_dir)
        if not path.exists():
            return True
        probe = Store(path)
        try:
            return probe.settings().get("content_key") != self._content_key()
        finally:
            probe.close()

    def _open_preview(self, rebuild: bool) -> None:
        path = preview_path(self.config.data_dir)
        if rebuild:
            self.preview_store = build_preview(path, self.content, self.now(), self.home.learner(), str(self.workspace_path()))
            self.preview_store.set_setting("content_key", self._content_key())
        else:
            self.preview_store = Store(path)
        self.store = self.preview_store
        if rebuild:
            self._settle()

    def set_preview(self, on: bool) -> dict:
        """Preview on: build a fresh, fully unlocked journey in preview.db and show it.
        Preview off: show the real progress again. Real progress is never touched."""
        with self.lock:
            if on and not self.preview:
                self._open_preview(rebuild=True)
            elif not on and self.preview_store is not None:
                self.store = self.home
                self.preview_store.close()
                self.preview_store = None
                for suffix in ("", "-wal", "-shm"):
                    p = Path(str(preview_path(self.config.data_dir)) + suffix)
                    if p.exists():
                        p.unlink()
            self.home.set_setting("preview", bool(on))
            return self.state()

    def _no_preview(self, what: str) -> None:
        if self.preview:
            raise BloomError(
                409,
                f"{what} is switched off in preview mode, so your real studio stays exactly as it is.",
                "Turn preview off in Settings to use it.",
            )

    # ---- time and settings ------------------------------------------------------------

    def now(self):
        return self.config.clock()

    def stamp(self) -> str:
        return self.now().isoformat(timespec="seconds")

    def settings(self) -> dict:
        s = self.home.settings()
        return {
            "theme": s.get("theme", "system"),
            "workspace_path": s.get("workspace_path") or str(self.config.workspace_default),
            "sound": bool(s.get("sound", True)),
            "ai": s.get("ai", "chatgpt"),
            "look": s.get("look", "auto") if s.get("look") in LOOKS else "auto",
            "preview": self.preview,
        }

    def update_settings(self, patch: dict) -> dict:
        with self.lock:
            if "theme" in patch and patch["theme"] is not None:
                if patch["theme"] not in THEMES:
                    raise BloomError(400, f'Theme must be one of {", ".join(THEMES)}.', "Pick light, dark or system.")
                self.home.set_setting("theme", patch["theme"])
            if "sound" in patch and patch["sound"] is not None:
                if not isinstance(patch["sound"], bool):
                    raise BloomError(400, "Sound must be true or false.", "Send true or false.")
                self.home.set_setting("sound", patch["sound"])
            if "ai" in patch and patch["ai"] is not None:
                if patch["ai"] not in AIS:
                    raise BloomError(400, f'The AI must be one of {", ".join(AIS)}.', "Pick ChatGPT or Claude.")
                self.home.set_setting("ai", patch["ai"])
            if "look" in patch and patch["look"] is not None:
                if patch["look"] not in LOOKS:
                    raise BloomError(400, f'The look must be one of {", ".join(LOOKS)}.', "Pick auto or classic.")
                self.home.set_setting("look", patch["look"])
            if "workspace_path" in patch and patch["workspace_path"] is not None:
                raw = str(patch["workspace_path"]).strip()
                if not raw:
                    raise BloomError(400, "The studio folder path is empty.", "Type a folder path, for example ~/bloom-studio.")
                path = Path(raw).expanduser()
                if not path.is_absolute():
                    raise BloomError(400, "The studio folder needs a full path.", f"For example {Path.home() / 'bloom-studio'}.")
                self.home.set_setting("workspace_path", str(path))
            return self.settings()

    def workspace_path(self) -> Path:
        return Path(self.settings()["workspace_path"]).expanduser()

    # ---- facts ------------------------------------------------------------------------

    def workspace_created(self) -> bool:
        return self.store.has_event("workspace")

    def passed(self) -> R.Passed:
        known = {(p.slug, s.slug) for p in self.content.ordered for s in p.stages}
        return {(r.project, r.stage) for r in self.store.all_stage_rows() if r.passed and (r.project, r.stage) in known}

    def project_states(self, passed: R.Passed | None = None) -> list[ProjectState]:
        """Classic projects open one after another. Ultimate projects all open at once
        when Midnight Bloom does (tier-3 reached)."""
        passed = self.passed() if passed is None else passed
        ws = self.workspace_created()
        rows = self.store.project_rows()
        out: list[ProjectState] = []
        prev_complete = True
        for p in self.content.classic:
            complete = R.project_complete(p, passed)
            out.append(ProjectState(p, ws and prev_complete, p.slug in rows, complete))
            prev_complete = complete
        ult_open = ws and R.ultimate_unlocked(self.content, passed)
        for p in self.content.ultimate:
            out.append(ProjectState(p, ult_open, p.slug in rows, R.project_complete(p, passed), ultimate=True))
        return out

    def current_project(self, states: list[ProjectState]) -> ProjectState | None:
        """The classic project she is on (None once the classic journey is done)."""
        return next((s for s in states if s.unlocked and not s.complete and not s.ultimate), None)

    def ultimate_open(self, passed: R.Passed | None = None) -> bool:
        return self.workspace_created() and R.ultimate_unlocked(self.content, self.passed() if passed is None else passed)

    def mode(self, unlocked: bool) -> str:
        return "ultimate" if unlocked and self.settings()["look"] == "auto" else "classic"

    def goal(self) -> int:
        learner = self.store.learner()
        return int(learner["daily_goal_xp"]) if learner else R.DEFAULT_DAILY_GOAL

    def streak(self) -> R.Streak:
        return R.compute_streak(self.store.active_days(), self.now().date())

    def snapshot(self) -> R.Snapshot:
        passed = self.passed()
        percent = R.meter_percent(self.content, passed, self.workspace_created())
        levels = self.content.journey.levels
        level, _ = R.level_for(levels, percent)
        ult = self.ultimate_open(passed)
        ult_index = -1
        if ult and self.content.journey.ultimate:
            ulevels = self.content.journey.ultimate.levels
            ult_index = ulevels.index(R.level_for(ulevels, R.ultimate_percent(self.content, passed))[0])
        return R.Snapshot(
            total_xp=self.store.total_xp(),
            level_key=level.key,
            level_index=levels.index(level),
            reached_tiers={t.tier.key for t in R.tier_statuses(self.content, passed) if t.reached},
            complete_projects={p.slug for p in self.content.ordered if R.project_complete(p, passed)},
            today_xp=self.store.xp_on(self.now().date()),
            goal=self.goal(),
            badges=set(self.store.badges()),
            percent=percent,
            ultimate_unlocked=ult,
            ultimate_level_index=ult_index,
        )

    def badge_catalog(self) -> list[R.Badge]:
        return R.badge_catalog(self.content)

    def _settle(self) -> None:
        """Award what follows from the progress so far: project and tier completions,
        the meter history point, and any newly earned badges."""
        now = self.now()
        passed = self.passed()
        for p in self.content.ordered:
            if R.project_complete(p, passed) and not self.store.has_event("project-complete", project=p.slug):
                self.store.add_event(now, "project-complete", R.XP["project_complete"], project=p.slug)
                self.store.complete_project(p.slug, self.stamp())
        statuses = R.tier_statuses(self.content, passed)
        for t in statuses:
            if t.reached and not self.store.has_event("tier", project=t.tier.key):
                self.store.add_event(now, "tier", R.XP["tier_reached"], project=t.tier.key)
        ws = self.workspace_created()
        if ws:
            self.store.record_meter(now.date(), R.meter_percent(self.content, passed, ws))
        rows = self.store.all_stage_rows()
        graded = {(p.slug, s.slug) for p in self.content.ordered for s in p.stages if s.graded}
        quality = {(p.slug, s.slug) for p in self.content.classic for s in p.stages if s.is_quality}
        days = self.store.active_days()
        dsa_solved = self._dsa_solved_in_list()
        ult_tier = self.content.journey.ultimate_tier
        facts = R.BadgeFacts(
            welcomed=self.store.learner() is not None,
            workspace_created=ws,
            passed_count=len(passed),
            first_try_count=sum(1 for r in rows if r.first_try and (r.project, r.stage) in passed),
            no_hint_passes=sum(1 for r in rows if r.passed and r.hints_seen == 0 and (r.project, r.stage) in graded),
            quiz_run=R.longest_true_run(self.store.quiz_results()),
            best_streak=R.compute_streak(days, now.date()).best,
            event_times=self.store.event_times(),
            returned_after_gap=R.returned_after_gap(days, now.date()),
            complete_projects={p.slug for p in self.content.ordered if R.project_complete(p, passed)},
            reached_tiers={t.tier.key for t in statuses if t.reached},
            quality_total=len(quality),
            quality_passed=len(quality & passed),
            ultimate_unlocked=ws and R.ultimate_unlocked(self.content, passed),
            ultimate_complete=ult_tier is not None and any(t.reached and t.tier is ult_tier for t in statuses),
            dsa_solved=len(dsa_solved),
            dsa_total=len(self.content.dsa),
            dsa_best_streak=R.day_streak((date.fromisoformat(r["day"]) for r in dsa_solved.values()), now.date())[1],
        )
        for key in R.earned_badges(facts, self.badge_catalog()):
            self.store.award_badge(key, self.stamp())

    def _reward(self, before: R.Snapshot) -> dict:
        self._settle()
        after = self.snapshot()
        return R.build_reward(before, after, self.content.journey, self.content, self.streak(), self.badge_catalog())

    # ---- lookups with the unlock rules -------------------------------------------------

    def _project(self, slug: str) -> tuple[Project, ProjectState]:
        project = self.content.projects.get(slug)
        if project is None:
            raise BloomError(404, "Bloom does not know that project.", "Go back to your journey and pick it from there.")
        state = next(s for s in self.project_states() if s.project.slug == slug)
        if not state.visible:
            raise BloomError(403, "This project is still a bud. It blooms when you finish the one before it.", "Keep going with your current project.")
        return project, state

    def _stage(self, slug: str, stage_slug: str) -> tuple[Project, ProjectState, Stage, StageRow, dict[str, StageRow]]:
        project, state = self._project(slug)
        stage = project.stage(stage_slug)
        if stage is None:
            raise BloomError(404, "Bloom does not know that stage.", "Go back to the project page and pick it from there.")
        rows = self.store.stage_rows(slug)
        if stage.index > 0:
            prev = project.stages[stage.index - 1]
            if not rows.get(prev.slug, StageRow(slug, prev.slug)).passed:
                raise BloomError(403, "This stage is still locked.", f'Pass "{prev.name}" first, then it opens.')
        row = rows.get(stage.slug) or StageRow(slug, stage.slug, quiz={}, checklist=[])
        return project, state, stage, row, rows

    # ---- next action ------------------------------------------------------------------

    def next_action(self) -> dict:
        def act(kind: str, label: str, project: str | None = None, stage: str | None = None) -> dict:
            return {"kind": kind, "project": project, "stage": stage, "label": label}

        if self.store.learner() is None:
            return act("welcome", "Say hello to Bloom")
        if not self.workspace_created():
            return act("create-workspace", "Create my studio")
        states = self.project_states()
        cur = self.current_project(states)
        if cur is None:
            ult = [s for s in states if s.ultimate and s.unlocked]
            if not ult:
                return act("celebrate", "Celebrate your journey")
            going = [s for s in ult if s.started and not s.complete]
            if going:
                latest = max(going, key=lambda s: self.store.last_activity(s.project.slug) or "")
                return self._project_action(latest.project, act)
            if any(not s.started for s in ult):
                first = not any(s.started for s in ult)
                # She chooses her own path, so no project is picked for her.
                return act("start-project", "Pick your first standout project" if first else "Pick your next standout project")
            return act("celebrate", "Celebrate Midnight Bloom")
        p = cur.project
        if not cur.started:
            return act("start-project", f"Start {p.name}", p.slug)
        return self._project_action(p, act)

    def _project_action(self, p: Project, act) -> dict:
        """The next step inside a started project."""
        rows = self.store.stage_rows(p.slug)
        k = next((i for i, s in enumerate(p.stages) if not rows.get(s.slug, StageRow(p.slug, s.slug)).passed), None)
        if k is None:  # cannot happen (project not complete), but stay safe
            return act("celebrate", f"Celebrate {p.name}", p.slug)
        if k > 0:
            prev = p.stages[k - 1]
            if not rows[prev.slug].recall_done_at:
                return act("recall", f"Recall: {prev.name}", p.slug, prev.slug)
        stage = p.stages[k]
        row = rows.get(stage.slug) or StageRow(p.slug, stage.slug, quiz={})
        steps = _steps(stage, row)
        if steps["lesson"] == "todo":
            return act("lesson", f"Learn: {stage.lesson.title}", p.slug, stage.slug)
        if steps["quiz"] == "todo":
            return act("quiz", f"Quiz: {stage.name}", p.slug, stage.slug)
        return act("build", f"Build: {stage.name}", p.slug, stage.slug)

    def warmup(self) -> dict | None:
        """For a comeback: the recall notes of her most recently passed stage."""
        best: tuple[str, Project, Stage] | None = None
        for r in self.store.all_stage_rows():
            p = self.content.projects.get(r.project)
            s = p.stage(r.stage) if p else None
            if r.passed and p and s and (best is None or r.build_passed_at > best[0]):
                best = (r.build_passed_at, p, s)
        if best is None:
            return None
        _, p, s = best
        return {"project": p.slug, "stage": s.slug, "name": s.name, "label": f"5-minute warm-up: {s.name} recall notes"}

    # ---- payloads ---------------------------------------------------------------------

    def state(self) -> dict:
        with self.lock:
            passed = self.passed()
            ws_created = self.workspace_created()
            percent = R.meter_percent(self.content, passed, ws_created)
            level, nxt = R.level_for(self.content.journey.levels, percent)
            tier = R.current_tier(R.tier_statuses(self.content, passed))
            streak = self.streak()
            today_xp = self.store.xp_on(self.now().date())
            goal = self.goal()
            comeback = R.comeback(self.store.active_days(), self.now().date())
            ult_open = ws_created and R.ultimate_unlocked(self.content, passed)
            site = self.workspace.site_status()
            ws = workspace_status(self.workspace_path())
            ws["created"] = ws_created
            return {
                "preview": self.preview,
                "mode": self.mode(ult_open),
                "learner": self.store.learner(),
                "settings": self.settings(),
                "workspace": ws,
                "xp": self.store.total_xp(),
                "level": {
                    "key": level.key,
                    "title": level.title,
                    "line": level.line,
                    "next": {"title": nxt.title, "at": nxt.at} if nxt else None,
                },
                "meter": {
                    "percent": percent,
                    "skills": R.skill_percents(self.content, passed),
                    "tier": (
                        {"key": tier.tier.key, "name": tier.tier.name, "package": tier.tier.package, "percent": tier.percent}
                        if tier
                        else None
                    ),
                },
                "streak": {"current": streak.current, "best": streak.best, "shields": streak.shields, "today_done": streak.today_done},
                "today": {"xp": today_xp, "goal": goal, "met": today_xp >= goal},
                "comeback": comeback,
                "warmup": self.warmup() if comeback else None,
                "next_action": self.next_action(),
                "stats": self._stats(passed),
                "site": {"running": site["running"], "url": site["url"]},
                "ultimate": self._ultimate_state(passed) if ult_open else None,
                "dsa": self._dsa_brief(),
            }

    def _ultimate_state(self, passed: R.Passed) -> dict | None:
        """state.ultimate (docs/ULTIMATE.md section 4). Only called once it is open."""
        u = self.content.journey.ultimate
        if u is None:
            return None
        percent = R.ultimate_percent(self.content, passed)
        level, nxt = R.level_for(u.levels, percent)
        rows = self.store.project_rows()
        projects = []
        for p in self.content.ultimate:
            complete = R.project_complete(p, passed)
            started = p.slug in rows
            projects.append({
                "slug": p.slug,
                "name": p.name,
                "status": "complete" if complete else ("started" if started else "available"),
                "percent": self._project_percent(p, passed),
                "tagline": p.tagline,
                "icon": p.icon,
                "color": p.color,
            })
        tier = self.content.journey.ultimate_tier
        complete = any(t.reached for t in R.tier_statuses(self.content, passed) if t.tier is tier)
        return {
            "name": u.name,
            "tagline": u.tagline,
            "percent": percent,
            "level": {"key": level.key, "title": level.title, "line": level.line, "next": {"title": nxt.title, "at": nxt.at} if nxt else None},
            "projects": projects,
            "complete": complete,
            "skills": R.skill_percents(self.content, passed, ultimate=True),
            "reveal": u.reveal,
            "package": tier.package if tier else None,
        }

    def _stats(self, passed: R.Passed) -> dict:
        return {
            "stages_passed": len(passed),
            "projects_complete": sum(1 for p in self.content.ordered if R.project_complete(p, passed)),
            "quiz_correct": sum(self.store.quiz_results()),
        }

    def journey(self) -> dict:
        with self.lock:
            passed = self.passed()
            states = self.project_states(passed)
            ult_open = self.ultimate_open(passed)
            tiers = []
            for t in R.tier_statuses(self.content, passed):
                if t.tier.ultimate and not ult_open:
                    continue  # the secret level: nothing about it before tier-3
                tiers.append(
                    {
                        "key": t.tier.key,
                        "order": t.tier.order,
                        "name": t.tier.name,
                        "package": t.tier.package,
                        "headline": t.tier.headline,
                        "percent": t.percent,
                        "reached": t.reached,
                        "unlocked_message": t.tier.unlocked_message if t.reached else None,
                        "next_teaser": (t.tier.next_teaser or None) if t.reached else None,
                    }
                )
            projects = []
            for s in states:
                if not s.visible:
                    continue
                tier = self.content.journey.tier_of(s.project.slug)
                projects.append(
                    {
                        "slug": s.project.slug,
                        "name": s.project.name,
                        "icon": s.project.icon,
                        "color": s.project.color,
                        "tagline": s.project.tagline,
                        "tier": tier.key if tier else None,
                        "status": "complete" if s.complete else ("started" if s.started else "available"),
                        "started": s.started,
                        "percent": self._project_percent(s.project, passed),
                    }
                )
            teaser = None
            cur = self.current_project(states)
            if not self.workspace_created():
                teaser = {"teaser": True, "hint": "Your first project blooms as soon as your studio is ready"}
            elif cur is not None:
                # Based on journey.yml, not on loaded content, so a project still being
                # written never makes the current one look like the last.
                order = self.content.journey.classic_order
                if order.index(cur.project.slug) + 1 < len(order):
                    teaser = {"teaser": True, "hint": f"A new project blooms when you finish {cur.project.name}"}
            return {
                "app": self.content.journey.app,
                "tiers": tiers,
                "projects": projects,
                "teaser": teaser,
                "promise": self.content.journey.promise,
                "levels": [{"key": lv.key, "title": lv.title, "at": lv.at, "line": lv.line} for lv in self.content.journey.levels],
                "ultimate": self._ultimate_journey() if ult_open else None,
            }

    def _ultimate_journey(self) -> dict | None:
        u = self.content.journey.ultimate
        if u is None:
            return None
        return {
            "name": u.name,
            "tagline": u.tagline,
            "reveal": u.reveal,
            "levels": [{"key": lv.key, "title": lv.title, "at": lv.at, "line": lv.line} for lv in u.levels],
        }

    def _project_percent(self, project: Project, passed: R.Passed) -> int:
        total = project.weight
        earned = sum(s.weight for s in project.stages if (project.slug, s.slug) in passed)
        return int(100 * earned / total) if total else 0

    def project(self, slug: str) -> dict:
        with self.lock:
            project, state = self._project(slug)
            passed = self.passed()
            rows = self.store.stage_rows(slug)
            stages: list[dict] = []
            current = None
            for s in project.stages:
                row = rows.get(s.slug) or StageRow(slug, s.slug, quiz={})
                if row.passed:
                    stages.append(self._stage_summary(s, row, "done"))
                    continue
                current = s.slug
                stages.append(self._stage_summary(s, row, "current"))
                if s.index + 1 < len(project.stages):
                    stages.append({"name": project.stages[s.index + 1].name, "status": "locked", "locked": True})
                break
            tier = self.content.journey.tier_of(slug)
            return {
                "slug": project.slug,
                "name": project.name,
                "icon": project.icon,
                "color": project.color,
                "tagline": project.tagline,
                "app": project.app,
                "url_prefix": project.url_prefix,
                "outcomes": project.outcomes,
                "skills": project.skills,
                "tier": {"key": tier.key, "name": tier.name, "package": tier.package} if tier else None,
                "intro_md": project.intro_md,
                "started": state.started,
                "unlocked": state.unlocked,
                "complete": state.complete,
                "percent": self._project_percent(project, passed),
                "current_stage": current,
                "stages": stages,
                "dependencies": project.dependencies,
                "install_command": shown_add_command(project.dependencies) if project.dependencies else None,
            }

    def _stage_summary(self, s: Stage, row: StageRow, status: str) -> dict:
        return {
            "slug": s.slug,
            "name": s.name,
            "status": status,
            "locked": False,
            "graded": s.graded,
            "lesson_title": s.lesson.title,
            "minutes": s.lesson.minutes,
            "build_minutes": s.build_minutes,
            "steps": _steps(s, row),
        }

    def stage(self, slug: str, stage_slug: str) -> dict:
        with self.lock:
            project, state, stage, row, rows = self._stage(slug, stage_slug)
            answers: list[dict | None] = []
            for i, q in enumerate(stage.quiz):
                given = (row.quiz or {}).get(str(i))
                answers.append(None if given is None else {"answer": given, "correct": given == q.answer, "right": q.answer, "why": q.why})
            prev = project.stages[stage.index - 1] if stage.index > 0 else None
            nxt = project.stages[stage.index + 1] if stage.index + 1 < len(project.stages) else None
            checklist = list(row.checklist or [])
            if not stage.graded:
                checklist = (checklist + [False] * len(stage.done_when))[: len(stage.done_when)]
            return {
                "project": {"slug": project.slug, "name": project.name, "color": project.color, "icon": project.icon, "app": project.app, "url_prefix": project.url_prefix, "started": state.started},
                "slug": stage.slug,
                "name": stage.name,
                "graded": stage.graded,
                "build_minutes": stage.build_minutes,
                "lesson": {"title": stage.lesson.title, "summary": stage.lesson.summary, "minutes": stage.lesson.minutes, "md": stage.lesson.md},
                "quiz": [{"q": q.q, "options": q.options} for q in stage.quiz],
                "quiz_state": {
                    "answers": answers,
                    "correct": sum(1 for a in answers if a and a["correct"]),
                    "done": all(a is not None for a in answers),
                },
                "brief_md": stage.brief_md,
                "done_when": stage.done_when if not stage.graded else [],
                "checklist": checklist if not stage.graded else [],
                "hints_revealed": {lv: stage.hints[lv] for lv in HINT_LEVELS[: row.hints_seen]},
                "recall_md": stage.recall_md,
                "status": _steps(stage, row),
                "steps": _steps(stage, row),
                "passed": row.passed,
                "attempts": row.attempts,
                "last_run": self._last_run(slug, stage),
                "prev": {"slug": prev.slug, "name": prev.name} if prev else None,
                "next": (
                    None
                    if nxt is None
                    else ({"slug": nxt.slug, "name": nxt.name, "locked": False} if row.passed else {"name": nxt.name, "locked": True})
                ),
            }

    def _last_run(self, slug: str, stage: Stage) -> dict | None:
        """The latest grader result for this stage, plus when it ran."""
        run = self.store.last_run(slug, stage.slug) if stage.graded else None
        if run is None:
            return None
        return {**run["result"], "at": run["at"], "run_id": run["id"]}

    def badges(self) -> list[dict]:
        """Every charm she can see. Project charms stay hidden until the project is
        visible (their titles would reveal later projects)."""
        with self.lock:
            earned = self.store.badges()
            visible = {s.project.slug for s in self.project_states() if s.visible}
            ult_open = self.ultimate_open()
            return [
                {"key": b.key, "title": b.title, "description": b.description, "earned_at": earned.get(b.key)}
                for b in self.badge_catalog()
                if (b.project is None or b.project in visible) and (not b.secret or ult_open)
            ]

    def meter_history(self) -> list[dict]:
        return self.store.meter_history()

    # ---- actions ----------------------------------------------------------------------

    def welcome(self, name: str, why: str, target_package: str, daily_goal_xp: int) -> dict:
        if not 10 <= daily_goal_xp <= 1000:
            raise BloomError(400, "The daily goal must be between 10 and 1000 XP.", "Pick Easy (30), Regular (60) or Serious (120).")
        with self.lock:
            before = self.snapshot()
            self.store.save_learner(name.strip()[:80], why.strip()[:2000], target_package.strip()[:40], daily_goal_xp, self.stamp())
            if not self.store.has_event("welcome"):
                self.store.add_event(self.now(), "welcome", R.XP["welcome"])
            reward = self._reward(before)
            return {"state": self.state(), "reward": reward}

    def create_workspace(self, path: str | None) -> dict:
        self._no_preview("Creating a studio")
        if path:
            self.update_settings({"workspace_path": path})
        ws = self.workspace_path()
        try:
            log = self.workspace.create(ws)
        except WorkspaceError as exc:
            raise BloomError(exc.status, exc.error, exc.fix, log=exc.log) from exc
        with self.lock:
            before = self.snapshot()
            if not self.store.has_event("workspace"):
                self.store.add_event(self.now(), "workspace", R.XP["workspace"], meta={"path": str(ws)})
            reward = self._reward(before)
            return {"ok": True, "log": log, "reward": reward, "workspace": workspace_status(ws)}

    def start_project(self, slug: str) -> dict:
        """Scaffold the project into her studio and install its `dependencies` with
        uv add (docs/ULTIMATE.md section 2). The project counts as started only once
        both worked, so pressing Start again after a failure simply retries."""
        with self.lock:
            self._no_preview("Starting a project (it copies files into your studio)")
            project, state = self._project(slug)
            if not state.unlocked and not state.started:
                raise BloomError(403, "This project is not open yet.", "Finish your current project first.")
            ws = self.workspace_path()
            if not workspace_status(ws)["ready"]:
                raise BloomError(409, "Your studio is not ready yet.", "Create your studio first (Home or Settings).")
            try:
                copied, skipped = self.workspace.scaffold(ws, project.scaffold_dir)
            except WorkspaceError as exc:
                raise BloomError(exc.status, exc.error, exc.fix) from exc
        deps = None
        if project.dependencies:
            # Outside the engine lock: a download may take minutes and the app must stay usable.
            try:
                deps = self.workspace.add_dependencies(ws, project.dependencies)
            except WorkspaceError as exc:
                raise BloomError(exc.status, exc.error, exc.fix, log=exc.log, command=shown_add_command(project.dependencies)) from exc
        with self.lock:
            before = self.snapshot()
            if self.store.start_project(slug, self.stamp()):
                self.store.add_event(self.now(), "project-start", 0, project=slug)
            reward = self._reward(before)
            reward["copied"] = copied
            reward["skipped"] = skipped
            reward["dependencies"] = deps
            return reward

    def lesson_done(self, slug: str, stage_slug: str) -> dict:
        with self.lock:
            _, _, stage, row, _ = self._stage(slug, stage_slug)
            before = self.snapshot()
            if not row.lesson_done_at:
                self.store.update_stage(slug, stage.slug, lesson_done_at=self.stamp())
                self.store.add_event(self.now(), "lesson", R.XP["lesson"], slug, stage.slug)
            return self._reward(before)

    def quiz(self, slug: str, stage_slug: str, index: int, answer: int) -> dict:
        with self.lock:
            _, _, stage, row, _ = self._stage(slug, stage_slug)
            if not 0 <= index < len(stage.quiz):
                raise BloomError(400, "That quiz question does not exist.", "Reload the page.")
            q = stage.quiz[index]
            if not 0 <= answer < len(q.options):
                raise BloomError(400, "That answer is not one of the options.", "Pick one of the options.")
            correct = answer == q.answer
            before = self.snapshot()
            quiz = dict(row.quiz or {})
            if str(index) not in quiz:  # only the first attempt counts
                quiz[str(index)] = answer
                self.store.update_stage(slug, stage.slug, quiz=quiz)
                self.store.add_event(self.now(), "quiz", R.XP["quiz_correct"] if correct else 0, slug, stage.slug, {"index": index, "correct": correct})
            return {"correct": correct, "answer": q.answer, "why": q.why, "reward": self._reward(before)}

    def hint(self, slug: str, stage_slug: str, level: str) -> dict:
        with self.lock:
            _, _, stage, row, _ = self._stage(slug, stage_slug)
            if level not in HINT_LEVELS:
                raise BloomError(400, f'"{level}" is not a hint level.', "Use nudge, approach or almost.")
            idx = HINT_LEVELS.index(level)
            if idx > row.hints_seen:
                earlier = HINT_LEVELS[row.hints_seen]
                raise BloomError(400, "Hints open in order: nudge, then approach, then almost.", f'Open the "{earlier}" hint first.')
            if idx == row.hints_seen:
                self.store.update_stage(slug, stage.slug, hints_seen=idx + 1)
                self.store.add_event(self.now(), "hint", 0, slug, stage.slug, {"level": level})
            return {"level": level, "text": stage.hints[level], "revealed": HINT_LEVELS[: max(row.hints_seen, idx + 1)]}

    def run(self, slug: str, stage_slug: str) -> dict:
        with self.lock:
            self._no_preview("Running checks")
            project, state, stage, row, rows = self._stage(slug, stage_slug)
            if not stage.graded:
                raise BloomError(400, "This stage is self-checked: there are no automatic checks to run.", "Tick the Done when items yourself.")
            ws = self.workspace_path()
            if not workspace_status(ws)["ready"]:
                raise BloomError(409, "Your studio is not ready yet.", "Create your studio first (Home or Settings).")
            if not state.started:
                raise BloomError(409, "This project has not started yet, so its files are not in your studio.", "Press Start on the project page first.")
            tests = [(s.slug, s.test_path) for s in project.stages[: stage.index + 1] if s.graded and s.test_path]
            run_id = self.runner.new_id(self.now())
        try:
            result = self.runner.run(ws, tests, run_id)
        except RunnerBusy:
            raise BloomError(409, "Your checks are already running.", "Wait for them to finish, then try again.") from None
        passed = bool(result.get("ok"))
        with self.lock:
            before = self.snapshot()
            row = self.store.stage_row(slug, stage.slug)
            attempts = row.attempts + (0 if result.get("phase") == "crash" else 1)
            self.store.update_stage(slug, stage.slug, attempts=attempts)
            self.store.add_run(run_id, slug, stage.slug, self.stamp(), passed, result)
            if passed and not row.passed:
                first_try = attempts == 1
                no_hints = row.hints_seen == 0
                xp = R.XP["stage_passed"] + (R.XP["first_try_bonus"] if first_try else 0) + (R.XP["no_hints_bonus"] if no_hints else 0)
                self.store.update_stage(slug, stage.slug, build_passed_at=self.stamp(), first_try=first_try)
                self.store.add_event(self.now(), "stage-pass", xp, slug, stage.slug, {"first_try": first_try, "no_hints": no_hints, "run": run_id})
            return {"result": result, "passed": passed, "run_id": run_id, "reward": self._reward(before)}

    def checklist(self, slug: str, stage_slug: str, items: list[bool]) -> dict:
        with self.lock:
            _, _, stage, row, _ = self._stage(slug, stage_slug)
            if stage.graded:
                raise BloomError(400, "This stage is checked automatically.", "Press Run my checks instead.")
            if len(items) != len(stage.done_when):
                raise BloomError(400, f"Expected {len(stage.done_when)} ticks, got {len(items)}.", "Reload the page.")
            before = self.snapshot()
            self.store.update_stage(slug, stage.slug, checklist=[bool(i) for i in items])
            if all(items) and not row.passed:
                self.store.update_stage(slug, stage.slug, build_passed_at=self.stamp())
                self.store.add_event(self.now(), "stage-self", R.XP["self_checked"], slug, stage.slug)
            reward = self._reward(before)
            reward["done"] = all(items) or row.passed
            reward["checklist"] = [bool(i) for i in items]
            return reward

    def recall_done(self, slug: str, stage_slug: str) -> dict:
        with self.lock:
            _, _, stage, row, _ = self._stage(slug, stage_slug)
            before = self.snapshot()
            if not row.recall_done_at:
                self.store.update_stage(slug, stage.slug, recall_done_at=self.stamp())
                self.store.add_event(self.now(), "recall", R.XP["recall"], slug, stage.slug)
            return self._reward(before)

    def build_prompt(self, slug: str, stage_slug: str) -> dict:
        with self.lock:
            project, _, stage, _, rows = self._stage(slug, stage_slug)
            passed = [s for s in project.stages[: stage.index] if rows.get(s.slug) and rows[s.slug].passed]
            return {"prompt": build_stage_prompt(project, stage, passed, self.workspace_path())}

    # ---- DSA Daily (docs/ULTIMATE.md section 5) ---------------------------------------

    def _dsa_by_slug(self) -> dict[str, DsaProblem]:
        return {p.slug: p for p in self.content.dsa}

    def _dsa_solved_in_list(self) -> dict[str, dict]:
        known = self._dsa_by_slug()
        return {k: v for k, v in self.store.dsa_solved().items() if k in known}

    def _dsa_today_row(self) -> dict | None:
        """Today's problem: assigned once per local day (the first unsolved one in
        roadmap order) and stored, so a refresh never changes it."""
        today = self.now().date()
        row = self.store.dsa_daily(today)
        if row is not None and row["slug"] in self._dsa_by_slug():
            return row
        solved = self.store.dsa_solved()
        nxt = next((p for p in self.content.dsa if p.slug not in solved), None)
        if nxt is None:
            return None
        if row is None:
            self.store.set_dsa_daily(today, nxt.slug, self.stamp())
        else:  # the stored slug left the list: move today on, keeping the swap flag
            self.store.move_dsa_daily(today, nxt.slug)
        return self.store.dsa_daily(today)

    def _dsa_streak(self, solved: dict[str, dict]) -> tuple[int, int]:
        return R.day_streak((date.fromisoformat(r["day"]) for r in solved.values()), self.now().date())

    def _dsa_brief(self) -> dict:
        """state.dsa, for the Home card."""
        row = self._dsa_today_row()
        solved = self._dsa_solved_in_list()
        today = self.now().date().isoformat()
        cur, best = self._dsa_streak(solved)
        p = self._dsa_by_slug().get(row["slug"]) if row else None
        return {
            "today_title": p.title if p else None,
            "today_done": any(r["day"] == today for r in solved.values()),
            "solved": len(solved),
            "streak": {"current": cur, "best": best},
        }

    def dsa(self) -> dict:
        """GET /api/dsa."""
        with self.lock:
            row = self._dsa_today_row()
            by_slug = self._dsa_by_slug()
            solved = self._dsa_solved_in_list()
            today_day = self.now().date().isoformat()
            today = None
            if row:
                p = by_slug[row["slug"]]
                today = {
                    "slug": p.slug, "title": p.title, "difficulty": p.difficulty, "category": p.category,
                    "url": p.url, "solved": p.slug in solved, "swapped": row["swapped"],
                }
            cur, best = self._dsa_streak(solved)
            categories: dict[str, dict] = {}
            for p in self.content.dsa:
                c = categories.setdefault(p.category, {"name": p.category, "solved": 0, "total": 0})
                c["total"] += 1
                c["solved"] += p.slug in solved
            recent = []
            for slug, r in sorted(solved.items(), key=lambda kv: kv[1]["solved_at"], reverse=True)[: R.DSA_RECENT]:
                p = by_slug[slug]
                recent.append({"slug": slug, "title": p.title, "difficulty": p.difficulty, "day": r["day"], "minutes": r["minutes"], "note": r["note"]})
            return {
                "today": today,
                "stats": {
                    "solved": len(solved),
                    "easy": sum(1 for s in solved if by_slug[s].difficulty == "Easy"),
                    "medium": sum(1 for s in solved if by_slug[s].difficulty == "Medium"),
                    "streak": {"current": cur, "best": best},
                    "today_done": any(r["day"] == today_day for r in solved.values()),
                },
                "categories": list(categories.values()),
                "recent": recent,
            }

    def dsa_solve(self, slug: str, minutes: int | None = None, note: str | None = None) -> dict:
        """Self-reported: 40 XP for today's problem, 25 for any other. Solving the
        same problem again changes nothing and earns nothing."""
        with self.lock:
            p = self._dsa_by_slug().get(slug)
            if p is None:
                raise BloomError(404, "That problem is not on Bloom's NeetCode list.", "Use the problem on your Home page.")
            if minutes is not None and not 0 < minutes <= R.DSA_MINUTES_MAX:
                raise BloomError(400, f"Minutes must be between 1 and {R.DSA_MINUTES_MAX}.", "Leave it empty if you did not time it.")
            clean_note = " ".join((note or "").split())[: R.DSA_NOTE_MAX]
            row = self._dsa_today_row()
            daily = row is not None and row["slug"] == slug
            before = self.snapshot()
            now = self.now()
            if self.store.add_dsa_solved(slug, now, minutes, clean_note, daily):
                xp = R.XP["dsa_today"] if daily else R.XP["dsa_other"]
                self.store.add_event(now, "dsa", xp, meta={"slug": slug, "daily": daily, "minutes": minutes})
            reward = self._reward(before)
            reward["dsa"] = self.dsa()
            return reward

    def dsa_swap(self) -> dict:
        """Swap today's problem for the next unsolved one, once a day. Returns the new `today`."""
        with self.lock:
            row = self._dsa_today_row()
            if row is None:
                raise BloomError(409, "There is no problem to swap: you solved the whole list.", "Enjoy it: you can revisit any of them on LeetCode.")
            if row["swapped"]:
                raise BloomError(409, "You already swapped today's problem.", "Give this one a try; tomorrow brings a new one.")
            solved = self.store.dsa_solved()
            if row["slug"] in solved:
                raise BloomError(409, "You already solved today's problem, so there is nothing to swap.", "A new one arrives tomorrow.")
            probs = self.content.dsa
            idx = next(i for i, p in enumerate(probs) if p.slug == row["slug"])
            candidates = [p for p in probs[idx + 1:] + probs[:idx] if p.slug not in solved]
            if not candidates:
                raise BloomError(409, "This is the last problem left on the list, so there is nothing to swap to.", "You can do it.")
            self.store.swap_dsa_daily(self.now().date(), candidates[0].slug)
            return self.dsa()["today"]

    def reset(self) -> dict:
        with self.lock:
            self._no_preview("Resetting progress")
            self.store.reset_progress()
            runs = self.config.runs_dir
            if runs.is_dir():
                shutil.rmtree(runs, ignore_errors=True)
            return {"ok": True, "state": self.state()}
