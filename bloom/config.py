"""Where Bloom keeps things. Every path can be overridden by an environment variable,
which is how the tests point Bloom at temporary folders."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PORT = 4321
SITE_HOST = "127.0.0.1"
SITE_PORT = 8000


def local_now() -> datetime:
    """The learner's local time, timezone-aware. Streaks and daily goals use her local date."""
    return datetime.now().astimezone()


def _env_path(name: str, default: Path) -> Path:
    value = os.environ.get(name)
    return Path(value).expanduser() if value else default


def default_workspace() -> Path:
    return _env_path("BLOOM_WORKSPACE", Path.home() / "bloom-studio")


@dataclass
class Config:
    root: Path = ROOT
    content_dir: Path = field(default_factory=lambda: _env_path("BLOOM_CONTENT_DIR", ROOT / "content"))
    data_dir: Path = field(default_factory=lambda: _env_path("BLOOM_DATA_DIR", ROOT / "data"))
    web_dist: Path = field(default_factory=lambda: _env_path("BLOOM_WEB_DIST", ROOT / "web" / "dist"))
    grader: Path = ROOT / "bloom" / "grader" / "bloom_grader.py"
    workspace_default: Path = field(default_factory=default_workspace)
    clock: Callable[[], datetime] = local_now
    run_timeout: float = 180.0
    sync_timeout: float = 900.0

    @property
    def db_path(self) -> Path:
        return self.data_dir / "bloom.db"

    @property
    def runs_dir(self) -> Path:
        return self.data_dir / "runs"


def port() -> int:
    raw = os.environ.get("BLOOM_PORT", "")
    try:
        return int(raw) if raw else DEFAULT_PORT
    except ValueError:
        return DEFAULT_PORT
