# AGENTS.md: onboarding for AI coding agents

Bloom is a local, single-user learning app: a Python beginner builds cute Django projects in her own "studio" folder, and Bloom teaches, grades and rewards each stage. It must run on **Windows and macOS** with one command, no Docker, no Node for learners. Forge (`~/Desktop/forge`) is its bigger TypeScript sibling; Bloom copies its ideas, not its stack.

## Read first

1. `docs/SPEC.md`: the contract (repo shape, content format, progress and rewards, hidden length, grading, HTTP API, UI, start scripts).
2. `docs/CURRICULUM.md`: what each project teaches. `docs/CONTENT-GUIDE.md`: how content is written and tested.
3. `content/journey.yml`: tiers, levels, skills, promise, and the secret `ultimate` tier.
4. `docs/ULTIMATE.md`: Midnight Bloom (the secret level after tier-3), project dependencies, DSA Daily.

## Layout

```
bloom/                 the server (python -m bloom)
  __main__.py          starts uvicorn on 127.0.0.1:BLOOM_PORT (4321), opens the browser, stops her site on exit
  server.py            FastAPI app: every /api route (SPEC 7) + SPA fallback for web/dist
  engine.py            unlock rules, payloads, every progress action; HIDDEN LENGTH lives here
  content.py           loads + validates content (the server and content_check share it)
  progress.py          SQLite store (data/bloom.db), schema migrations
  rewards.py           XP table, meter (classic) + ultimate meter, levels, tiers, streaks/shields, DSA streak, badges, the reward object
  workspace.py         studio create (starter copy + uv sync + migrate), scaffold, commands, her runserver
  runner.py            runs the grader in her studio env (lock, 180 s timeout, stores runs)
  preview.py           preview mode: builds data/preview.db with the whole journey done (SPEC 5a)
  build_prompt.py      "Copy build prompt" text (port of Forge's build-prompt.ts)
  system.py            uv lookup, child env, process groups, kill_tree, open folder
  grader/              runs INSIDE her studio env; never import it from the server
web/                   React app (web/dist is committed and served by the server)
content/               journey.yml, starter/ (her studio), projects/<slug>/, dsa/neetcode150.yml (DSA Daily list)
scripts/gate.py        release gate: each stage fails before its reference and passes after
scripts/content_check.py   validates content exactly as the server loads it
tests/                 pytest (fixtures build a tiny content tree in a temp dir)
data/                  gitignored: bloom.db, runs/, gate/
```

## Commands

```sh
uv sync                                         # Bloom's own env (fastapi, uvicorn, pyyaml; pytest in dev)
uv run python -m bloom                          # run the app (BLOOM_NO_BROWSER=1 to skip the browser)
uv run pytest -q                                # all tests; -m "not slow" skips the real-studio tests
uv run python scripts/content_check.py [slug]   # content structure; must pass
uv run python scripts/gate.py [slug]            # reference solutions vs stage tests; must pass
cd web && npm install && npm run dev            # UI on 5173, proxies /api to 4321
cd web && npm run build                         # rebuild web/dist (commit it)
```

Environment overrides: `BLOOM_PORT`, `BLOOM_NO_BROWSER`, `BLOOM_DATA_DIR`, `BLOOM_CONTENT_DIR`, `BLOOM_WEB_DIST`, `BLOOM_WORKSPACE` (default studio path), `BLOOM_UV`.

## Rules

1. **Preview never touches real progress.** `Engine.home` is bloom.db (settings + real progress); `Engine.store` is what the app shows. Studio-changing actions call `_no_preview()`. `tests/test_preview.py` guards this.
2. **Hidden length is a product rule.** No API response may contain the full project or stage list, a later project's name, or any total count ("stage 3 of 7"). Journey: visible projects + one nameless teaser. Project: done stages + current + one `{locked: true, name}`. Project badges stay hidden until the project is visible. `tests/test_hidden_length.py` guards this; extend it when you add a payload. **Midnight Bloom is a secret**: before tier-3 is reached no payload names the ultimate tier, its projects, levels, skills (`infra`, `ai`) or charms (`state.ultimate` is `null`, `reward.ultimate_unlocked` is `null`). The classic meter, levels and tier percents never count ultimate projects (`Content.classic` vs `Content.ultimate`; `Content.ordered` is both). The DSA list is public, so `/api/dsa` may show per-category totals.
3. **Cross-platform always.** `pathlib`, `encoding="utf-8"` on every file, argument-list subprocesses (never a shell string, never `sh`/`bash`), `system.child_env()` and `system.group_kwargs()` for children, `system.kill_tree()` to stop them. `start.ps1` must stay ASCII and work on PowerShell 5.1 (no `&&`). Keep `.bat`/`.ps1` CRLF (`.gitattributes`).
4. **Never write into a real learner studio** (`~/bloom-studio`) while developing or testing. Use temp dirs (`BLOOM_WORKSPACE`, `BLOOM_DATA_DIR`). Bloom itself writes into the studio only via create, scaffold (never overwriting) and the commands she presses.
5. **The grader runs in her env.** `bloom/grader/*` must import only the stdlib and Django; do not change its JSON shape without updating `runner.py`, the UI and SPEC.
6. **Tune rewards in one place**: the constants at the top of `bloom/rewards.py`.
7. **Schema changes**: append a new entry to `MIGRATIONS` in `bloom/progress.py`; never edit an old one.
8. **Log lines are plain text** with a `[bloom]` prefix. No emoji in logs or code.
9. **Content changes**: run `content_check.py` and `gate.py` for the project. A (quality) stage is one whose largest weight is `quality` (this drives the `clean-coder` charm).
10. **Do not commit or push** unless asked. Report what you ran and its real output; say what you did not verify.

## Where to change what

- New API field: `engine.py` payload + `web/src/api.ts` type + a test in `tests/test_api.py`.
- New badge: `FIXED_BADGES` and `earned_badges()` in `rewards.py` (+ a `BadgeFacts` field filled in `Engine._settle`).
- Next-step logic (the Continue button): `Engine.next_action` (classic project first; in Midnight Bloom the most recently active started ultimate project, else "Pick your first standout project" with `project: null`).
- Project packages: `project.yml` `dependencies:`; `Workspace.add_dependencies` runs `uv add` in her studio on Start (skipped when already in her pyproject.toml); never in preview.
- DSA Daily: list in `content/dsa/neetcode150.yml` (validated by `load_dsa`), logic in the `Engine.dsa*` methods, tables `dsa_daily` / `dsa_solved` (migration 2), XP `dsa_today` / `dsa_other` in `rewards.py`.
- Content rules: `bloom/content.py` (and the matching section of `docs/SPEC.md` / `docs/CONTENT-GUIDE.md`).
