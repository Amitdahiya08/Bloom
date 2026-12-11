"""Loads content/journey.yml and content/projects/<slug>/ exactly as docs/SPEC.md
section 3 describes, and validates it. The server and scripts/content_check.py use
this same loader, so "the check passes" means "the app can show it".

A broken journey.yml is fatal (ContentError). A broken project is reported in
Content.errors and left out, so one half-written project never stops the app.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

LESSON_HEADINGS = ["Why this matters", "The idea", "See it in code", "Clean code corner", "Interview corner", "Remember"]
BRIEF_HEADINGS = ["What you will build", "Steps", "Done when", "Try it", "If you get stuck"]
RECALL_HEADINGS = ["Remember", "Interview questions", "Traps"]
INTRO_HEADINGS = ["The story", "What you will build", "What you will be able to do"]
HINT_LEVELS = ["nudge", "approach", "almost"]
STAGE_FILES = ["lesson.md", "quiz.yml", "brief.md", "hints.yml", "recall.md"]
STAGE_SLUG_RE = re.compile(r"^(\d\d)-[a-z0-9]+(?:-[a-z0-9]+)*$")
PROJECT_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
# A PyPI requirement as uv add takes it: a name, optional [extras], optional version
# specifiers. No URLs, paths, markers or options (it becomes a command argument).
REQUIREMENT_RE = re.compile(
    r"^[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?"
    r"(?:\[[A-Za-z0-9._-]+(?:,[A-Za-z0-9._-]+)*\])?"
    r"(?:\s*(?:===|==|!=|~=|>=|<=|>|<)\s*[A-Za-z0-9.*+!_-]+(?:\s*,\s*(?:===|==|!=|~=|>=|<=|>|<)\s*[A-Za-z0-9.*+!_-]+)*)?$"
)
DSA_FILE = Path("dsa") / "neetcode150.yml"
DSA_DIFFICULTIES = ("Easy", "Medium")
DSA_CATEGORIES = [
    "Arrays & Hashing", "Two Pointers", "Sliding Window", "Stack", "Binary Search", "Linked List", "Trees",
    "Tries", "Heap / Priority Queue", "Backtracking", "Greedy", "Intervals", "Math & Geometry", "Bit Manipulation",
]  # Graphs and Dynamic Programming are left out on purpose: too advanced for the daily pick
DSA_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
IGNORED_NAMES = {"__pycache__", ".DS_Store"}


class ContentError(Exception):
    """Content that cannot be loaded. The message says which file and what to fix."""


# ---------------------------------------------------------------------------- models


@dataclass
class Lesson:
    title: str
    summary: str
    minutes: int
    md: str


@dataclass
class QuizQuestion:
    q: str
    options: list[str]
    answer: int
    why: str


@dataclass
class Stage:
    slug: str
    name: str
    build_minutes: int
    graded: bool
    weights: dict[str, int]
    index: int
    dir: Path
    lesson: Lesson
    quiz: list[QuizQuestion]
    brief_md: str
    hints: dict[str, str]
    recall_md: str
    test_path: Path | None
    done_when: list[str]

    @property
    def weight(self) -> int:
        return sum(self.weights.values())

    @property
    def is_quality(self) -> bool:
        """A (quality) stage: `quality` is its largest skill weight (ties count)."""
        q = self.weights.get("quality", 0)
        return q > 0 and q >= max(self.weights.values())


@dataclass
class Project:
    slug: str
    name: str
    icon: str
    color: str
    tagline: str
    app: str
    url_prefix: str
    outcomes: list[str]
    skills: list[str]
    stages: list[Stage]
    intro_md: str
    dir: Path
    dependencies: list[str] = field(default_factory=list)  # PyPI requirements, installed with uv add on start

    @property
    def scaffold_dir(self) -> Path:
        return self.dir / "scaffold"

    @property
    def reference_dir(self) -> Path:
        return self.dir / "reference"

    @property
    def weight(self) -> int:
        return sum(s.weight for s in self.stages)

    def stage(self, slug: str) -> Stage | None:
        return next((s for s in self.stages if s.slug == slug), None)


@dataclass
class Level:
    key: str
    title: str
    at: int
    line: str


@dataclass
class Skill:
    key: str
    label: str


@dataclass
class Tier:
    key: str
    order: int
    name: str
    package: str
    headline: str
    unlocked_message: str
    next_teaser: str
    projects: list[str]
    ultimate: bool = False  # the secret level (docs/ULTIMATE.md); hidden until tier-3 is reached


@dataclass
class Ultimate:
    """journey.yml `ultimate:` block: Midnight Bloom's name, reveal copy and its own levels."""

    name: str
    tagline: str
    reveal: str
    levels: list[Level]


@dataclass
class Journey:
    app: dict[str, str]
    levels: list[Level]
    skills: list[Skill]
    tiers: list[Tier]
    promise: dict[str, Any]
    ultimate: Ultimate | None = None

    @property
    def project_order(self) -> list[str]:
        return [p for t in self.tiers for p in t.projects]

    @property
    def classic_tiers(self) -> list[Tier]:
        return [t for t in self.tiers if not t.ultimate]

    @property
    def ultimate_tier(self) -> Tier | None:
        return next((t for t in self.tiers if t.ultimate), None)

    @property
    def classic_order(self) -> list[str]:
        return [p for t in self.classic_tiers for p in t.projects]

    @property
    def ultimate_order(self) -> list[str]:
        t = self.ultimate_tier
        return list(t.projects) if t else []

    def tier_of(self, project_slug: str) -> Tier | None:
        return next((t for t in self.tiers if project_slug in t.projects), None)


@dataclass
class Content:
    root: Path
    journey: Journey
    projects: dict[str, Project] = field(default_factory=dict)
    errors: dict[str, list[str]] = field(default_factory=dict)
    warnings: dict[str, list[str]] = field(default_factory=dict)
    missing: list[str] = field(default_factory=list)
    dsa: list[DsaProblem] = field(default_factory=list)
    dsa_errors: list[str] = field(default_factory=list)
    dsa_found: bool = False

    @property
    def starter_dir(self) -> Path:
        return self.root / "starter"

    @property
    def ordered(self) -> list[Project]:
        """Loaded projects in journey order (missing or broken ones left out),
        classic and ultimate. The meter and levels use `classic`, never this."""
        return [self.projects[s] for s in self.journey.project_order if s in self.projects]

    @property
    def classic(self) -> list[Project]:
        """Loaded projects of tiers 1-3: the engineer meter, levels and tier percents."""
        return [self.projects[s] for s in self.journey.classic_order if s in self.projects]

    @property
    def ultimate(self) -> list[Project]:
        """Loaded Midnight Bloom projects (they have their own meter)."""
        return [self.projects[s] for s in self.journey.ultimate_order if s in self.projects]


@dataclass
class DsaProblem:
    slug: str
    title: str
    difficulty: str
    category: str
    order: int

    @property
    def url(self) -> str:
        return f"https://leetcode.com/problems/{self.slug}/"


# ---------------------------------------------------------------------------- markdown


def read_text(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    return text.removeprefix("﻿").replace("\r\n", "\n")


def split_frontmatter(text: str) -> tuple[dict | None, str]:
    """(frontmatter dict or None, body). Frontmatter is YAML between leading `---` lines."""
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---", 4)
    if end < 0:
        return None, text
    after = text.find("\n", end + 4)
    raw = text[4:end]
    body = text[after + 1 :] if after >= 0 else ""
    data = yaml.safe_load(raw) if raw.strip() else {}
    return (data if isinstance(data, dict) else {"__invalid__": data}), body.lstrip("\n")


def _outside_fences(md: str):
    """Yield (line_number, line) for lines not inside fenced code blocks."""
    fence: str | None = None
    for i, line in enumerate(md.split("\n"), start=1):
        stripped = line.lstrip()
        marker = stripped[:3]
        if marker in ("```", "~~~"):
            if fence is None:
                fence = marker
                continue
            if marker == fence:
                fence = None
                continue
        if fence is None:
            yield i, line


def h2_headings(md: str) -> list[str]:
    return [line[3:].strip() for _, line in _outside_fences(md) if line.startswith("## ")]


def sections(md: str) -> dict[str, str]:
    """`## Heading` -> body text (until the next `## `), ignoring headings in code fences."""
    lines = md.split("\n")
    starts: list[tuple[int, str]] = [(i - 1, line[3:].strip()) for i, line in _outside_fences(md) if line.startswith("## ")]
    out: dict[str, str] = {}
    for n, (idx, name) in enumerate(starts):
        end = starts[n + 1][0] if n + 1 < len(starts) else len(lines)
        out[name] = "\n".join(lines[idx + 1 : end]).strip()
    return out


_ITEM_RE = re.compile(r"^(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?(.*)$")


def list_items(md: str) -> list[str]:
    """Top-level list items of a markdown section (task-list boxes removed)."""
    items: list[str] = []
    for line in md.split("\n"):
        m = _ITEM_RE.match(line)
        if m:
            items.append(m.group(1).strip())
        elif items and line.startswith(("  ", "\t")) and line.strip():
            items[-1] += " " + line.strip()
    return [i for i in items if i]


def check_headings(md: str, required: list[str], where: str) -> list[str]:
    """Errors unless every required `##` heading appears, in this order. Extra headings are fine."""
    have = h2_headings(md)
    errors: list[str] = []
    missing = [h for h in required if h not in have]
    if missing:
        errors.append(
            f"{where}: missing the heading(s) " + ", ".join(f'"## {h}"' for h in missing)
            + f". Required, in order: {', '.join(required)}. Found: {', '.join(have) or 'no ## headings'}."
        )
        return errors
    positions = [have.index(h) for h in required]
    if positions != sorted(positions):
        found = [h for h in have if h in required]
        errors.append(f"{where}: headings are out of order. Required: {', '.join(required)}. Found: {', '.join(found)}.")
    return errors


# ---------------------------------------------------------------------------- yaml helpers


def load_yaml(path: Path, label: str | None = None) -> Any:
    try:
        return yaml.safe_load(read_text(path))
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        where = f" (line {mark.line + 1}, column {mark.column + 1})" if mark else ""
        problem = getattr(exc, "problem", None) or str(exc)
        hint = ""
        if "mapping values are not allowed" in problem:
            hint = ' Text that contains ": " must be quoted, e.g. q: "What does this print: x?" (or use a | block).'
        elif "\\t" in problem or "tab" in problem:
            hint = " YAML does not allow tabs for indentation; use spaces."
        raise ContentError(f"{label or path}: not valid YAML{where}: {problem}.{hint}") from exc


def _str(d: dict, key: str, where: str, errors: list[str], *, allow_empty: bool = False) -> str:
    v = d.get(key)
    if not isinstance(v, str) or (not allow_empty and not v.strip()):
        errors.append(f'{where}: "{key}" must be a non-empty text value (got {v!r}).')
        return ""
    return v


def _int(d: dict, key: str, where: str, errors: list[str], lo: int | None = None, hi: int | None = None) -> int:
    v = d.get(key)
    if isinstance(v, bool) or not isinstance(v, int):
        errors.append(f'{where}: "{key}" must be a whole number (got {v!r}).')
        return 0
    if (lo is not None and v < lo) or (hi is not None and v > hi):
        errors.append(f'{where}: "{key}" must be between {lo} and {hi} (got {v}).')
    return v


# ---------------------------------------------------------------------------- journey


def load_journey(path: Path) -> Journey:
    if not path.is_file():
        raise ContentError(f"{path}: file not found. Bloom needs content/journey.yml.")
    data = load_yaml(path, "journey.yml")
    where = path.name
    if not isinstance(data, dict):
        raise ContentError(f"{where}: must be a YAML mapping with app, levels, skills, tiers, promise.")
    errors: list[str] = []
    for key in ("app", "levels", "skills", "tiers", "promise"):
        if key not in data:
            errors.append(f'{where}: missing "{key}".')
    if errors:
        raise ContentError("\n".join(errors))

    levels = _levels(data["levels"], f"{where} levels", errors)

    skills: list[Skill] = []
    for i, sk in enumerate(data["skills"] or []):
        w = f"{where} skills[{i}]"
        if not isinstance(sk, dict):
            errors.append(f"{w}: must be a mapping with key and label.")
            continue
        skills.append(Skill(_str(sk, "key", w, errors), _str(sk, "label", w, errors)))

    tiers: list[Tier] = []
    seen_projects: set[str] = set()
    for i, t in enumerate(data["tiers"] or []):
        w = f"{where} tiers[{i}]"
        if not isinstance(t, dict):
            errors.append(f"{w}: must be a mapping.")
            continue
        projects = t.get("projects")
        if not isinstance(projects, list) or not projects or not all(isinstance(p, str) for p in projects):
            errors.append(f"{w}: \"projects\" must be a non-empty list of project slugs.")
            projects = []
        for p in projects:
            if p in seen_projects:
                errors.append(f'{w}: project "{p}" appears in more than one tier.')
            seen_projects.add(p)
        ultimate = t.get("ultimate", False)
        if not isinstance(ultimate, bool):
            errors.append(f'{w}: "ultimate" must be true or false (got {ultimate!r}).')
            ultimate = False
        tiers.append(
            Tier(
                ultimate=ultimate,
                key=_str(t, "key", w, errors),
                order=_int(t, "order", w, errors),
                name=_str(t, "name", w, errors),
                package=_str(t, "package", w, errors),
                headline=_str(t, "headline", w, errors),
                unlocked_message=_str(t, "unlocked_message", w, errors),
                next_teaser=str(t.get("next_teaser") or ""),
                projects=list(projects),
            )
        )

    ult_tiers = [t for t in tiers if t.ultimate]
    if not [t for t in tiers if not t.ultimate]:
        errors.append(f"{where}: needs at least one tier that is not ultimate.")
    if len(ult_tiers) > 1:
        errors.append(f"{where}: only one tier may have \"ultimate: true\" (found {len(ult_tiers)}).")
    if ult_tiers and tiers[-1] is not ult_tiers[0]:
        errors.append(f'{where}: the "ultimate: true" tier must be the last tier.')
    if len({t.key for t in tiers}) != len(tiers):
        errors.append(f"{where}: two tiers have the same key.")
    ultimate_block = _ultimate(data.get("ultimate"), where, errors)
    if ult_tiers and ultimate_block is None and "ultimate" not in data:
        errors.append(f'{where}: a tier has "ultimate: true", so journey.yml needs an "ultimate:" block (name, tagline, reveal, levels).')
    if ultimate_block is not None and not ult_tiers:
        errors.append(f'{where}: has an "ultimate:" block but no tier with "ultimate: true".')

    promise = data["promise"]
    if not isinstance(promise, dict) or not isinstance(promise.get("outcomes"), list):
        errors.append(f'{where}: "promise" must have "headline" and a list of "outcomes".')
        promise = {"headline": "", "outcomes": []}
    app = data["app"] if isinstance(data["app"], dict) else {}
    if errors:
        raise ContentError("\n".join(errors))
    return Journey(app=app, levels=levels, skills=skills, tiers=tiers, promise=promise, ultimate=ultimate_block)


def _levels(raw: Any, where: str, errors: list[str]) -> list[Level]:
    if not isinstance(raw, list) or not raw:
        errors.append(f"{where}: must be a non-empty list of levels (key, title, at, line).")
        return []
    levels: list[Level] = []
    for i, lv in enumerate(raw):
        w = f"{where}[{i}]"
        if not isinstance(lv, dict):
            errors.append(f"{w}: must be a mapping with key, title, at, line.")
            continue
        levels.append(Level(_str(lv, "key", w, errors), _str(lv, "title", w, errors), _int(lv, "at", w, errors, 0, 100), _str(lv, "line", w, errors)))
    if levels and levels[0].at != 0:
        errors.append(f'{where}: the first level must start "at: 0".')
    if [lv.at for lv in levels] != sorted(lv.at for lv in levels):
        errors.append(f"{where}: levels must be in increasing order of `at`.")
    if len({lv.key for lv in levels}) != len(levels):
        errors.append(f"{where}: two levels have the same key.")
    return levels


def _ultimate(raw: Any, where: str, errors: list[str]) -> Ultimate | None:
    """The `ultimate:` block (docs/ULTIMATE.md section 4), or None when absent."""
    if raw is None:
        return None
    w = f"{where} ultimate"
    if not isinstance(raw, dict):
        errors.append(f"{w}: must be a mapping with name, tagline, reveal, levels.")
        return None
    extra = set(raw) - {"name", "tagline", "reveal", "levels"}
    if extra:
        errors.append(f"{w}: unknown key(s) {', '.join(sorted(map(str, extra)))}; only name, tagline, reveal, levels.")
    return Ultimate(
        name=_str(raw, "name", w, errors),
        tagline=_str(raw, "tagline", w, errors),
        reveal=_str(raw, "reveal", w, errors).strip(),
        levels=_levels(raw.get("levels"), f"{w} levels", errors),
    )


# ---------------------------------------------------------------------------- dsa


def load_dsa(path: Path) -> tuple[list[DsaProblem], list[str]]:
    """content/dsa/neetcode150.yml -> (problems in roadmap order, errors).
    A broken list is reported, never fatal: DSA Daily is simply empty."""
    where = "dsa/neetcode150.yml"
    try:
        data = load_yaml(path, where)
    except (OSError, UnicodeDecodeError, ContentError) as exc:
        return [], [str(exc)]
    raw = data.get("problems") if isinstance(data, dict) else None
    if not isinstance(raw, list) or not raw:
        return [], [f'{where}: must have a non-empty "problems" list.']
    errors: list[str] = []
    problems: list[DsaProblem] = []
    for i, p in enumerate(raw):
        w = f"{where} problems[{i}]"
        if not isinstance(p, dict):
            errors.append(f"{w}: must be a mapping with slug, title, difficulty, category, order.")
            continue
        extra = set(p) - {"slug", "title", "difficulty", "category", "order"}
        if extra:
            errors.append(f"{w}: unknown key(s) {', '.join(sorted(map(str, extra)))} (titles and metadata only).")
        slug = str(p.get("slug") or "")
        if not DSA_SLUG_RE.match(slug):
            errors.append(f'{w}: slug must be the LeetCode slug, lowercase words with dashes (got {p.get("slug")!r}).')
        title = _str(p, "title", w, errors)
        difficulty = p.get("difficulty")
        if difficulty not in DSA_DIFFICULTIES:
            errors.append(f'{w}: difficulty must be Easy or Medium (got {difficulty!r}; Hard problems are left out).')
        category = p.get("category")
        if category not in DSA_CATEGORIES:
            errors.append(f'{w}: category {category!r} is not a NeetCode roadmap category ({", ".join(DSA_CATEGORIES)}).')
        order = _int(p, "order", w, errors, 1, 10_000)
        problems.append(DsaProblem(slug, title, str(difficulty), str(category), order))
    for label, values in (("slug", [p.slug for p in problems]), ("title", [p.title for p in problems]), ("order", [p.order for p in problems])):
        dupes = sorted({str(v) for v in values if values.count(v) > 1})
        if dupes:
            errors.append(f"{where}: these {label}s appear more than once: {', '.join(dupes)}.")
    if [p.order for p in problems] != sorted(p.order for p in problems):
        errors.append(f"{where}: problems must be listed in increasing roadmap order.")
    if errors:
        return [], errors
    return problems, []


# ---------------------------------------------------------------------------- projects


def _load_stage(pdir: Path, raw: Any, index: int, skill_keys: set[str], errors: list[str], warnings: list[str]) -> Stage | None:
    w = f"project.yml stages[{index}]"
    if not isinstance(raw, dict):
        errors.append(f"{w}: must be a mapping with slug, name, build_minutes, graded, weights.")
        return None
    slug = _str(raw, "slug", w, errors)
    if not slug:
        return None
    w = f"project.yml stage {slug}"
    m = STAGE_SLUG_RE.match(slug)
    if not m:
        errors.append(f'{w}: slug must look like "01-hello-django" (two digits, a dash, lowercase words with dashes).')
    elif int(m.group(1)) != index + 1:
        errors.append(f"{w}: is stage number {index + 1} in the list, so its slug must start with {index + 1:02d}-.")
    name = _str(raw, "name", w, errors)
    build_minutes = _int(raw, "build_minutes", w, errors, 1, 120)
    graded = raw.get("graded")
    if not isinstance(graded, bool):
        errors.append(f'{w}: "graded" must be true or false (got {graded!r}).')
        graded = True
    weights_raw = raw.get("weights")
    weights: dict[str, int] = {}
    if not isinstance(weights_raw, dict) or not weights_raw:
        errors.append(f'{w}: "weights" must be a mapping like {{ web: 3, tools: 1 }}.')
    else:
        for k, v in weights_raw.items():
            if k not in skill_keys:
                errors.append(f'{w}: weight key "{k}" is not a skill in journey.yml ({", ".join(sorted(skill_keys))}).')
            elif isinstance(v, bool) or not isinstance(v, int) or v < 1:
                errors.append(f'{w}: weight "{k}" must be a whole number of at least 1 (got {v!r}).')
            else:
                weights[k] = v
        total = sum(weights.values())
        if weights and not 2 <= total <= 6:
            errors.append(f"{w}: weights must add up to 2–6 (they add up to {total}).")

    sdir = pdir / "stages" / slug
    if not sdir.is_dir():
        errors.append(f"stages/{slug}/: folder is missing (project.yml lists this stage).")
        return None
    where = f"stages/{slug}"
    n_before = len(errors)
    for fname in STAGE_FILES:
        if not (sdir / fname).is_file():
            errors.append(f"{where}/{fname}: file is missing.")
    if len(errors) > n_before:
        return None

    # lesson.md
    fm, lesson_body = split_frontmatter(read_text(sdir / "lesson.md"))
    lw = f"{where}/lesson.md"
    if fm is None:
        errors.append(f"{lw}: needs YAML frontmatter between --- lines at the very top (title, summary, minutes).")
        fm = {}
    elif "__invalid__" in fm:
        errors.append(f"{lw}: frontmatter must be a YAML mapping (title, summary, minutes).")
        fm = {}
    lesson = Lesson(
        title=_str(fm, "title", lw + " frontmatter", errors),
        summary=_str(fm, "summary", lw + " frontmatter", errors),
        minutes=_int(fm, "minutes", lw + " frontmatter", errors, 3, 10),
        md=lesson_body,
    )
    errors.extend(check_headings(lesson_body, LESSON_HEADINGS, lw))
    if lesson_body.count("[!INTERVIEW]") > 1:
        errors.append(f"{lw}: has more than one > [!INTERVIEW] callout (at most one per lesson).")

    # quiz.yml
    qw = f"{where}/quiz.yml"
    quiz: list[QuizQuestion] = []
    try:
        qdata = load_yaml(sdir / "quiz.yml", qw)
        questions = qdata.get("questions") if isinstance(qdata, dict) else None
        if not isinstance(questions, list):
            errors.append(f'{qw}: must have a "questions" list (see docs/SPEC.md, quiz.yml).')
            questions = []
        elif not 2 <= len(questions) <= 4:
            errors.append(f"{qw}: needs 2–4 questions (has {len(questions)}).")
    except ContentError as exc:
        errors.append(str(exc))
        questions = []
    for qi, q in enumerate(questions):
        qqw = f"{qw} question {qi + 1}"
        if not isinstance(q, dict):
            errors.append(f"{qqw}: must be a mapping with q, options, answer, why.")
            continue
        text = _str(q, "q", qqw, errors)
        options = q.get("options")
        if not isinstance(options, list) or not 3 <= len(options) <= 4:
            errors.append(f'{qqw}: "options" must be a list of 3–4 answers (got {options!r}).')
            options = []
        options = [str(o) for o in options]
        if len(set(options)) != len(options):
            errors.append(f"{qqw}: two options are identical.")
        ans = q.get("answer")
        if isinstance(ans, bool) or not isinstance(ans, int) or not 0 <= ans < max(len(options), 1):
            errors.append(f'{qqw}: "answer" must be the 0-based index of the right option (0–{max(len(options) - 1, 0)}), got {ans!r}.')
            ans = 0
        why = _str(q, "why", qqw, errors)
        quiz.append(QuizQuestion(text, options, ans, why))

    # brief.md
    brief_md = read_text(sdir / "brief.md")
    bw = f"{where}/brief.md"
    errors.extend(check_headings(brief_md, BRIEF_HEADINGS, bw))
    done_when = list_items(sections(brief_md).get("Done when", ""))
    if not done_when and "Done when" in h2_headings(brief_md):
        errors.append(f'{bw}: "## Done when" needs a bulleted list (these are the checks; for self-checked stages, her checkboxes).')
    if not graded and done_when and not 3 <= len(done_when) <= 6:
        warnings.append(f"{bw}: self-checked stages read best with 3–6 \"Done when\" items (has {len(done_when)}).")

    # hints.yml
    hw = f"{where}/hints.yml"
    hints: dict[str, str] = {}
    try:
        hdata = load_yaml(sdir / "hints.yml", hw)
        if not isinstance(hdata, dict):
            errors.append(f"{hw}: must be a mapping with nudge, approach, almost.")
        else:
            for level in HINT_LEVELS:
                hints[level] = _str(hdata, level, hw, errors).strip()
            extra = set(hdata) - set(HINT_LEVELS)
            if extra:
                errors.append(f"{hw}: unknown key(s) {', '.join(sorted(map(str, extra)))}; only nudge, approach, almost.")
    except ContentError as exc:
        errors.append(str(exc))

    # recall.md
    recall_md = read_text(sdir / "recall.md")
    errors.extend(check_headings(recall_md, RECALL_HEADINGS, f"{where}/recall.md"))

    # test_stage.py iff graded
    test_path = sdir / "test_stage.py"
    if graded and not test_path.is_file():
        errors.append(f"{where}/test_stage.py: missing, but the stage is graded: true. Add the tests or set graded: false.")
    if not graded and test_path.is_file():
        errors.append(f"{where}/test_stage.py: present, but the stage is graded: false. Delete it or set graded: true.")
    if graded:
        ref = pdir / "reference" / slug
        if not ref.is_dir() or not any(p.is_file() for p in ref.rglob("*") if not IGNORED_NAMES & set(p.parts)):
            errors.append(f"reference/{slug}/: missing or empty. Graded stages need reference files (the gate applies them).")

    return Stage(
        slug=slug,
        name=name,
        build_minutes=build_minutes,
        graded=bool(graded),
        weights=weights,
        index=index,
        dir=sdir,
        lesson=lesson,
        quiz=quiz,
        brief_md=brief_md,
        hints=hints,
        recall_md=recall_md,
        test_path=test_path if graded and test_path.is_file() else None,
        done_when=done_when,
    )


def load_project(pdir: Path, journey: Journey) -> tuple[Project | None, list[str], list[str]]:
    """(project or None, errors, warnings). Every error names the file and the fix."""
    errors: list[str] = []
    warnings: list[str] = []
    slug = pdir.name
    yml = pdir / "project.yml"
    if not yml.is_file():
        return None, [f"project.yml: file is missing in {pdir}."], warnings
    try:
        data = load_yaml(yml, "project.yml")
    except ContentError as exc:
        return None, [str(exc)], warnings
    if not isinstance(data, dict):
        return None, ["project.yml: must be a YAML mapping."], warnings
    w = "project.yml"
    if data.get("slug") != slug:
        errors.append(f'{w}: slug is {data.get("slug")!r} but the folder is "{slug}"; they must be equal.')
    if not PROJECT_SLUG_RE.match(slug):
        errors.append(f'{w}: slug "{slug}" must be lowercase words joined by dashes.')
    name = _str(data, "name", w, errors)
    icon = _str(data, "icon", w, errors)
    color = _str(data, "color", w, errors)
    if color and not COLOR_RE.match(color):
        errors.append(f'{w}: color must be a hex colour like "#e84a8a" (quote it in YAML), got {color!r}.')
    tagline = _str(data, "tagline", w, errors)
    app = _str(data, "app", w, errors)
    if app and not app.isidentifier():
        errors.append(f'{w}: app "{app}" must be a valid Python package name.')
    url_prefix = _str(data, "url_prefix", w, errors)
    if url_prefix and not (url_prefix.startswith("/") and url_prefix.endswith("/")):
        errors.append(f'{w}: url_prefix must start and end with "/" (got {url_prefix!r}).')
    outcomes = data.get("outcomes")
    if not isinstance(outcomes, list) or not all(isinstance(o, str) and o.strip() for o in outcomes):
        errors.append(f'{w}: "outcomes" must be a list of 3–6 lines.')
        outcomes = []
    elif not 3 <= len(outcomes) <= 6:
        errors.append(f'{w}: "outcomes" needs 3–6 lines (has {len(outcomes)}).')
    skill_keys = {s.key for s in journey.skills}
    skills = data.get("skills")
    if not isinstance(skills, list) or not skills:
        errors.append(f'{w}: "skills" must be a list of journey.yml skill keys.')
        skills = []
    for s in skills:
        if s not in skill_keys:
            errors.append(f'{w}: skill "{s}" is not in journey.yml ({", ".join(sorted(skill_keys))}).')
    if slug not in journey.project_order:
        errors.append(f'{w}: "{slug}" is not listed under any tier in journey.yml.')
    dependencies = data.get("dependencies", [])
    if dependencies is None:
        dependencies = []
    if not isinstance(dependencies, list) or not all(isinstance(d, str) for d in dependencies):
        errors.append(f'{w}: "dependencies" must be a list of PyPI requirements like ["redis>=5.2,<7"].')
        dependencies = []
    dependencies = [d.strip() for d in dependencies]
    for d in dependencies:
        if not REQUIREMENT_RE.match(d):
            errors.append(
                f'{w}: dependency {d!r} is not a plain PyPI requirement. Use a name with optional [extras] and versions, '
                'for example "redis>=5.2,<7" (no URLs, paths, markers or options).'
            )
    dep_names = [re.split(r"[\[<>=!~\s]", d, maxsplit=1)[0].lower().replace("_", "-").replace(".", "-") for d in dependencies]
    if len(set(dep_names)) != len(dep_names):
        errors.append(f"{w}: a package appears twice in dependencies.")

    raw_stages = data.get("stages")
    stages: list[Stage] = []
    if not isinstance(raw_stages, list) or not raw_stages:
        errors.append(f'{w}: "stages" must be a non-empty list.')
        raw_stages = []
    listed = [s.get("slug") for s in raw_stages if isinstance(s, dict)]
    if len(set(listed)) != len(listed):
        errors.append(f"{w}: a stage slug appears twice.")
    stages_dir = pdir / "stages"
    if stages_dir.is_dir():
        on_disk = sorted(p.name for p in stages_dir.iterdir() if p.is_dir() and p.name not in IGNORED_NAMES)
        extra = [d for d in on_disk if d not in listed]
        if extra:
            errors.append(f"stages/: folder(s) {', '.join(extra)} are not listed in project.yml stages (or are misspelled there).")
    else:
        errors.append("stages/: folder is missing.")
    ref_dir = pdir / "reference"
    if ref_dir.is_dir():
        extra_ref = sorted(p.name for p in ref_dir.iterdir() if p.is_dir() and p.name not in listed and p.name not in IGNORED_NAMES)
        if extra_ref:
            errors.append(f"reference/: folder(s) {', '.join(extra_ref)} do not match any stage in project.yml.")

    for i, raw in enumerate(raw_stages):
        st = _load_stage(pdir, raw, i, skill_keys, errors, warnings)
        if st:
            stages.append(st)
        if st and st.weights:
            unlisted = [k for k in st.weights if k not in skills]
            if unlisted:
                warnings.append(f"project.yml stage {st.slug}: weights use {', '.join(unlisted)} but the project's skills list does not.")

    intro_path = pdir / "intro.md"
    intro_md = ""
    if not intro_path.is_file():
        errors.append("intro.md: file is missing.")
    else:
        intro_md = read_text(intro_path)
        errors.extend(check_headings(intro_md, INTRO_HEADINGS, "intro.md"))
    if not (pdir / "scaffold").is_dir():
        warnings.append("scaffold/: folder is missing (nothing will be copied when the project starts).")

    if errors:
        return None, errors, warnings
    return (
        Project(
            slug=slug,
            name=name,
            icon=icon,
            color=color,
            tagline=tagline,
            app=app,
            url_prefix=url_prefix,
            outcomes=list(outcomes),
            skills=list(skills),
            stages=stages,
            intro_md=intro_md,
            dir=pdir,
            dependencies=dependencies,
        ),
        errors,
        warnings,
    )


def load_content(root: Path, only: list[str] | None = None) -> Content:
    """Load journey.yml and every project it lists (or only the named ones).
    Raises ContentError only for a broken journey.yml."""
    journey = load_journey(root / "journey.yml")
    content = Content(root=root, journey=journey)
    slugs = only if only is not None else journey.project_order
    projects_dir = root / "projects"
    for slug in slugs:
        pdir = projects_dir / slug
        if not pdir.is_dir():
            content.missing.append(slug)
            if only is not None:
                content.errors[slug] = [f"content/projects/{slug}/: folder not found."]
            continue
        try:
            project, errs, warns = load_project(pdir, journey)
        except (OSError, UnicodeDecodeError, ContentError) as exc:
            project, errs, warns = None, [f"could not be read: {exc}"], []
        if warns:
            content.warnings[slug] = warns
        if project:
            content.projects[slug] = project
        else:
            content.errors[slug] = errs
    dsa_path = root / DSA_FILE
    if dsa_path.is_file():
        content.dsa_found = True
        content.dsa, content.dsa_errors = load_dsa(dsa_path)
    if projects_dir.is_dir() and only is None:
        for p in sorted(projects_dir.iterdir()):
            if p.is_dir() and p.name not in journey.project_order and p.name not in IGNORED_NAMES:
                content.warnings.setdefault(p.name, []).append(
                    f'content/projects/{p.name}/ is not listed in journey.yml, so Bloom ignores it.'
                )
    return content
