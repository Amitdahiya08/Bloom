"""Bloom's memory: one SQLite file (data/bloom.db), stdlib sqlite3 only.

The schema is created and migrated at startup. Each entry in MIGRATIONS runs once,
in order, and bumps schema_version; never edit an old entry, append a new one.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterator

MIGRATIONS: list[str] = [
    # 1: the first schema
    """
    CREATE TABLE learner (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        name TEXT NOT NULL DEFAULT '',
        why TEXT NOT NULL DEFAULT '',
        target_package TEXT NOT NULL DEFAULT '',
        daily_goal_xp INTEGER NOT NULL DEFAULT 60,
        created_at TEXT NOT NULL
    );
    CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
    CREATE TABLE events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        at TEXT NOT NULL,
        day TEXT NOT NULL,
        kind TEXT NOT NULL,
        project TEXT,
        stage TEXT,
        xp INTEGER NOT NULL DEFAULT 0,
        meta_json TEXT NOT NULL DEFAULT '{}'
    );
    CREATE INDEX events_day ON events(day);
    CREATE INDEX events_kind ON events(kind);
    CREATE TABLE stage_progress (
        project TEXT NOT NULL,
        stage TEXT NOT NULL,
        lesson_done_at TEXT,
        quiz_json TEXT NOT NULL DEFAULT '{}',
        hints_seen INTEGER NOT NULL DEFAULT 0,
        build_passed_at TEXT,
        first_try INTEGER NOT NULL DEFAULT 0,
        attempts INTEGER NOT NULL DEFAULT 0,
        recall_done_at TEXT,
        checklist_json TEXT NOT NULL DEFAULT '[]',
        PRIMARY KEY (project, stage)
    );
    CREATE TABLE project_progress (
        project TEXT PRIMARY KEY,
        started_at TEXT NOT NULL,
        completed_at TEXT
    );
    CREATE TABLE runs (
        id TEXT PRIMARY KEY,
        project TEXT NOT NULL,
        stage TEXT NOT NULL,
        at TEXT NOT NULL,
        ok INTEGER NOT NULL,
        result_json TEXT NOT NULL
    );
    CREATE INDEX runs_stage ON runs(project, stage, at);
    CREATE TABLE badges (key TEXT PRIMARY KEY, earned_at TEXT NOT NULL);
    CREATE TABLE meter_history (day TEXT PRIMARY KEY, percent INTEGER NOT NULL);
    """,
    # 2: DSA Daily (docs/ULTIMATE.md section 5)
    """
    CREATE TABLE dsa_daily (
        day TEXT PRIMARY KEY,
        slug TEXT NOT NULL,
        swapped INTEGER NOT NULL DEFAULT 0,
        assigned_at TEXT NOT NULL
    );
    CREATE TABLE dsa_solved (
        slug TEXT PRIMARY KEY,
        solved_at TEXT NOT NULL,
        day TEXT NOT NULL,
        minutes INTEGER,
        note TEXT NOT NULL DEFAULT '',
        daily INTEGER NOT NULL DEFAULT 0
    );
    CREATE INDEX dsa_solved_day ON dsa_solved(day);
    """,
]

PROGRESS_TABLES = ["learner", "events", "stage_progress", "project_progress", "runs", "badges", "meter_history", "dsa_daily", "dsa_solved"]


@dataclass
class StageRow:
    project: str
    stage: str
    lesson_done_at: str | None = None
    quiz: dict[str, int] | None = None  # question index (as text) -> her first answer
    hints_seen: int = 0
    build_passed_at: str | None = None
    first_try: bool = False
    attempts: int = 0
    recall_done_at: str | None = None
    checklist: list[bool] | None = None

    @property
    def passed(self) -> bool:
        return self.build_passed_at is not None


class Store:
    """Thread-safe access to bloom.db. FastAPI runs sync endpoints in a thread pool,
    so every call takes the lock; callers may also hold it across several calls."""

    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(str(path), check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.execute("PRAGMA journal_mode = WAL")
        self.migrate()

    # ---- plumbing -------------------------------------------------------------------

    def migrate(self) -> None:
        with self.lock:
            self.db.execute("CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL)")
            row = self.db.execute("SELECT version FROM schema_version").fetchone()
            current = row["version"] if row else 0
            if row is None:
                self.db.execute("INSERT INTO schema_version (version) VALUES (0)")
            if current > len(MIGRATIONS):
                raise RuntimeError(
                    f"{self.path} was written by a newer Bloom (schema {current}). Update Bloom with git pull."
                )
            for version in range(current + 1, len(MIGRATIONS) + 1):
                self.db.execute("BEGIN")
                try:
                    for statement in MIGRATIONS[version - 1].split(";"):
                        if statement.strip():
                            self.db.execute(statement)
                    self.db.execute("UPDATE schema_version SET version = ?", (version,))
                    self.db.execute("COMMIT")
                except Exception:
                    self.db.execute("ROLLBACK")
                    raise

    @property
    def schema_version(self) -> int:
        return self.db.execute("SELECT version FROM schema_version").fetchone()["version"]

    @contextmanager
    def tx(self) -> Iterator[None]:
        with self.lock:
            self.db.execute("BEGIN")
            try:
                yield
                self.db.execute("COMMIT")
            except BaseException:
                self.db.execute("ROLLBACK")
                raise

    def close(self) -> None:
        with self.lock:
            self.db.close()

    def _all(self, sql: str, args: tuple = ()) -> list[sqlite3.Row]:
        with self.lock:
            return self.db.execute(sql, args).fetchall()

    def _one(self, sql: str, args: tuple = ()) -> sqlite3.Row | None:
        with self.lock:
            return self.db.execute(sql, args).fetchone()

    def _exec(self, sql: str, args: tuple = ()) -> None:
        with self.lock:
            self.db.execute(sql, args)

    # ---- learner and settings -------------------------------------------------------

    def learner(self) -> dict | None:
        row = self._one("SELECT name, why, target_package, daily_goal_xp, created_at FROM learner WHERE id = 1")
        return dict(row) if row else None

    def save_learner(self, name: str, why: str, target_package: str, daily_goal_xp: int, at: str) -> None:
        self._exec(
            """INSERT INTO learner (id, name, why, target_package, daily_goal_xp, created_at) VALUES (1, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET name = excluded.name, why = excluded.why,
               target_package = excluded.target_package, daily_goal_xp = excluded.daily_goal_xp""",
            (name, why, target_package, daily_goal_xp, at),
        )

    def settings(self) -> dict[str, Any]:
        return {r["key"]: json.loads(r["value"]) for r in self._all("SELECT key, value FROM settings")}

    def set_setting(self, key: str, value: Any) -> None:
        self._exec(
            "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, json.dumps(value)),
        )

    # ---- events and xp --------------------------------------------------------------

    def add_event(self, at: datetime, kind: str, xp: int = 0, project: str | None = None, stage: str | None = None, meta: dict | None = None) -> None:
        self._exec(
            "INSERT INTO events (at, day, kind, project, stage, xp, meta_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (at.isoformat(timespec="seconds"), at.date().isoformat(), kind, project, stage, xp, json.dumps(meta or {})),
        )

    def has_event(self, kind: str, project: str | None = None, stage: str | None = None) -> bool:
        sql = "SELECT 1 FROM events WHERE kind = ?"
        args: list = [kind]
        if project is not None:
            sql += " AND project = ?"
            args.append(project)
        if stage is not None:
            sql += " AND stage = ?"
            args.append(stage)
        return self._one(sql + " LIMIT 1", tuple(args)) is not None

    def total_xp(self) -> int:
        return int(self._one("SELECT COALESCE(SUM(xp), 0) AS n FROM events")["n"])

    def xp_on(self, day: date) -> int:
        return int(self._one("SELECT COALESCE(SUM(xp), 0) AS n FROM events WHERE day = ?", (day.isoformat(),))["n"])

    def active_days(self) -> set[date]:
        """Local days with at least one event that earned XP (these make a streak)."""
        return {date.fromisoformat(r["day"]) for r in self._all("SELECT DISTINCT day FROM events WHERE xp > 0")}

    def quiz_results(self) -> list[bool]:
        """Her first-attempt quiz answers, oldest first: True when correct."""
        return [bool(json.loads(r["meta_json"]).get("correct")) for r in self._all("SELECT meta_json FROM events WHERE kind = 'quiz' ORDER BY id")]

    def event_times(self) -> list[datetime]:
        return [datetime.fromisoformat(r["at"]) for r in self._all("SELECT at FROM events WHERE xp > 0 ORDER BY id")]

    # ---- stage and project progress -------------------------------------------------

    def stage_rows(self, project: str) -> dict[str, StageRow]:
        return {r["stage"]: _stage_row(r) for r in self._all("SELECT * FROM stage_progress WHERE project = ?", (project,))}

    def all_stage_rows(self) -> list[StageRow]:
        return [_stage_row(r) for r in self._all("SELECT * FROM stage_progress")]

    def stage_row(self, project: str, stage: str) -> StageRow:
        r = self._one("SELECT * FROM stage_progress WHERE project = ? AND stage = ?", (project, stage))
        return _stage_row(r) if r else StageRow(project, stage, quiz={}, checklist=[])

    def update_stage(self, project: str, stage: str, **fields: Any) -> None:
        if "quiz" in fields:
            fields["quiz_json"] = json.dumps(fields.pop("quiz"))
        if "checklist" in fields:
            fields["checklist_json"] = json.dumps(fields.pop("checklist"))
        if "first_try" in fields:
            fields["first_try"] = int(bool(fields["first_try"]))
        with self.lock:
            self.db.execute("INSERT OR IGNORE INTO stage_progress (project, stage) VALUES (?, ?)", (project, stage))
            if fields:
                cols = ", ".join(f"{k} = ?" for k in fields)
                self.db.execute(f"UPDATE stage_progress SET {cols} WHERE project = ? AND stage = ?", (*fields.values(), project, stage))

    def project_rows(self) -> dict[str, dict]:
        return {r["project"]: dict(r) for r in self._all("SELECT * FROM project_progress")}

    def start_project(self, project: str, at: str) -> bool:
        """True when this is the first start."""
        with self.lock:
            cur = self.db.execute("INSERT OR IGNORE INTO project_progress (project, started_at) VALUES (?, ?)", (project, at))
            return cur.rowcount == 1

    def complete_project(self, project: str, at: str) -> None:
        with self.lock:
            self.db.execute("INSERT OR IGNORE INTO project_progress (project, started_at) VALUES (?, ?)", (project, at))
            self.db.execute("UPDATE project_progress SET completed_at = ? WHERE project = ? AND completed_at IS NULL", (at, project))

    # ---- runs -----------------------------------------------------------------------

    def add_run(self, run_id: str, project: str, stage: str, at: str, ok: bool, result: dict) -> None:
        self._exec(
            "INSERT INTO runs (id, project, stage, at, ok, result_json) VALUES (?, ?, ?, ?, ?, ?)",
            (run_id, project, stage, at, int(ok), json.dumps(result)),
        )

    def last_run(self, project: str, stage: str) -> dict | None:
        r = self._one("SELECT * FROM runs WHERE project = ? AND stage = ? ORDER BY at DESC, rowid DESC LIMIT 1", (project, stage))
        if not r:
            return None
        return {"id": r["id"], "at": r["at"], "ok": bool(r["ok"]), "result": json.loads(r["result_json"])}

    # ---- badges and meter -----------------------------------------------------------

    def badges(self) -> dict[str, str]:
        return {r["key"]: r["earned_at"] for r in self._all("SELECT key, earned_at FROM badges")}

    def award_badge(self, key: str, at: str) -> bool:
        with self.lock:
            return self.db.execute("INSERT OR IGNORE INTO badges (key, earned_at) VALUES (?, ?)", (key, at)).rowcount == 1

    def record_meter(self, day: date, percent: int) -> None:
        self._exec(
            "INSERT INTO meter_history (day, percent) VALUES (?, ?) ON CONFLICT(day) DO UPDATE SET percent = excluded.percent",
            (day.isoformat(), percent),
        )

    def meter_history(self) -> list[dict]:
        return [dict(r) for r in self._all("SELECT day, percent FROM meter_history ORDER BY day")]

    def last_activity(self, project: str) -> str | None:
        """When she last did anything in this project (latest event time)."""
        r = self._one("SELECT MAX(at) AS at FROM events WHERE project = ?", (project,))
        return r["at"] if r else None

    # ---- dsa daily ------------------------------------------------------------------

    def dsa_daily(self, day: date) -> dict | None:
        r = self._one("SELECT day, slug, swapped, assigned_at FROM dsa_daily WHERE day = ?", (day.isoformat(),))
        return {**dict(r), "swapped": bool(r["swapped"])} if r else None

    def set_dsa_daily(self, day: date, slug: str, at: str) -> None:
        self._exec("INSERT OR IGNORE INTO dsa_daily (day, slug, assigned_at) VALUES (?, ?, ?)", (day.isoformat(), slug, at))

    def move_dsa_daily(self, day: date, slug: str) -> None:
        self._exec("UPDATE dsa_daily SET slug = ? WHERE day = ?", (slug, day.isoformat()))

    def swap_dsa_daily(self, day: date, slug: str) -> None:
        self._exec("UPDATE dsa_daily SET slug = ?, swapped = 1 WHERE day = ?", (slug, day.isoformat()))

    def dsa_solved(self) -> dict[str, dict]:
        """slug -> {slug, solved_at, day, minutes, note, daily}, oldest first."""
        rows = self._all("SELECT slug, solved_at, day, minutes, note, daily FROM dsa_solved ORDER BY solved_at, rowid")
        return {r["slug"]: {**dict(r), "daily": bool(r["daily"])} for r in rows}

    def add_dsa_solved(self, slug: str, at: datetime, minutes: int | None, note: str, daily: bool) -> bool:
        """True when this is the first time she marks it solved."""
        with self.lock:
            cur = self.db.execute(
                "INSERT OR IGNORE INTO dsa_solved (slug, solved_at, day, minutes, note, daily) VALUES (?, ?, ?, ?, ?, ?)",
                (slug, at.isoformat(timespec="seconds"), at.date().isoformat(), minutes, note, int(daily)),
            )
            return cur.rowcount == 1

    # ---- reset ----------------------------------------------------------------------

    def reset_progress(self) -> None:
        """Wipe progress (not settings, never the workspace)."""
        with self.tx():
            for table in PROGRESS_TABLES:
                self.db.execute(f"DELETE FROM {table}")


def _stage_row(r: sqlite3.Row) -> StageRow:
    return StageRow(
        project=r["project"],
        stage=r["stage"],
        lesson_done_at=r["lesson_done_at"],
        quiz=json.loads(r["quiz_json"] or "{}"),
        hints_seen=r["hints_seen"],
        build_passed_at=r["build_passed_at"],
        first_try=bool(r["first_try"]),
        attempts=r["attempts"],
        recall_done_at=r["recall_done_at"],
        checklist=json.loads(r["checklist_json"] or "[]"),
    )
