# Bloom: implementation spec

Bloom is Forge's little sister (Forge lives at `~/Desktop/forge`; read its `apps/web` for the UI we copy). Bloom is a local, single-user learning app that grows a Python beginner into an entry-level software engineer by building cute Django projects. It runs on **Windows and macOS** with one command and **no Docker and no Node** for learners.

Read with: `docs/CURRICULUM.md` (what is taught), `docs/CONTENT-GUIDE.md` (how content is written), `content/journey.yml` (tiers, levels, skills), `docs/ULTIMATE.md` (Midnight Bloom, project dependencies, DSA Daily: the details behind the short notes below).

## 1. Shape of the repo

```
bloom/
  start.sh  start.ps1  start.bat     one-command start (installs uv -> Python 3.13 -> deps, opens browser)
  pyproject.toml  uv.lock  .python-version    Bloom's own env: fastapi, uvicorn, pyyaml
  bloom/                             the app server (Python package, run as `python -m bloom`)
    __main__.py  server.py  content.py  progress.py  rewards.py  workspace.py  runner.py  build_prompt.py
    grader/bloom_grader.py           runs INSIDE the learner's workspace env (do not import from server)
    grader/bloom_test.py             base classes for stage tests
  web/                               React + Vite + TypeScript + Tailwind 4 source
    dist/                            COMMITTED production build; the server serves it
  content/
    journey.yml                      tiers, levels, skills, promise
    starter/                         the learner's "studio" Django project (copied to the workspace)
    projects/<slug>/...              one folder per project (section 3)
  scripts/gate.py                    release gate: reference solutions vs stage tests
  scripts/content_check.py           validates all content exactly as the server loads it
  data/                              gitignored: bloom.db, runs/, gate/
  docs/
```

- Bloom serves on **http://127.0.0.1:4321** (`BLOOM_PORT` overrides). The learner's own site runs on **127.0.0.1:8000**.
- All file I/O uses `encoding="utf-8"`. All paths use `pathlib`. Subprocesses get `PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`. No shell strings: always argument lists. No `sh`/`bash` from Python (Windows has neither).
- `uv` is located with `os.environ.get("BLOOM_UV") or shutil.which("uv")`, falling back to `~/.local/bin/uv(.exe)` and `~/.cargo/bin/uv(.exe)`.

## 2. The learner's workspace ("studio")

- Default path: `~/bloom-studio` (`Path.home() / "bloom-studio"`), changeable in Settings before creation.
- **Create**: copy `content/starter/` there (only if the folder is absent or empty), then `uv sync --project <ws>` (downloads Python 3.13 + Django + DRF into `<ws>/.venv`), then `uv run --project <ws> python manage.py migrate`. Stream or capture output; show progress to the learner. Optionally `git init` is NOT done (the Git stage teaches it).
- **Start a project**: copy `content/projects/<slug>/scaffold/` into the workspace, **never overwriting** an existing file. Record that the project started.
- **Commands** the UI can run for her (each shows the exact terminal command too, so she learns it): `makemigrations`, `migrate`, `check`, `createsuperuser` (non-interactive: `DJANGO_SUPERUSER_USERNAME/PASSWORD/EMAIL` env + `--noinput`, values from a small form), `showmigrations`.
- **Her site**: start `uv run --project <ws> python manage.py runserver 127.0.0.1:8000 --noreload` as a background process (Windows: `creationflags=CREATE_NEW_PROCESS_GROUP`), keep the last 300 lines of output, stop with `terminate()` then `kill()`. Stop it on Bloom shutdown. Run `migrate` before starting.
- **Open folder**: open the workspace in VS Code if `code` is on PATH, else the OS file browser (`os.startfile` on Windows, `open` on macOS, `xdg-open` on Linux).
- Bloom never writes into the workspace except: create, scaffold (no overwrite), and the commands above.

## 3. Content format

```
content/projects/<slug>/
  project.yml
  intro.md                       the story + "what you will be able to do" (shown when the project unlocks)
  scaffold/                      files copied into the workspace on project start (e.g. the app skeleton)
  stages/NN-<stage-slug>/        NN = 01, 02, ...; the folder name is the stage slug used everywhere
    lesson.md                    frontmatter: title, summary, minutes
    quiz.yml                     2–4 multiple-choice questions on the lesson
    brief.md                     the build task
    hints.yml                    nudge / approach / almost (three levels)
    recall.md                    revision notes + interview questions
    test_stage.py                the grader's tests (absent when graded: false)
  reference/NN-<stage-slug>/     files (paths relative to workspace root) that complete the stage;
                                 applied cumulatively 01..k by the gate. Includes generated migrations.
```

### project.yml
```yaml
slug: petal-diary
name: Petal Diary
icon: book-heart            # a lucide-react icon name
color: "#e84a8a"            # accent for this project's cards
tagline: A private diary with moods, and your first real web app.
app: diary                  # the Django app this project builds
url_prefix: /diary/
outcomes:                   # 3–6 "you will be able to" lines
  - Build web pages with Django views, URLs and templates
skills: [web, data, tools]  # journey.yml skill keys this project grows
dependencies: []            # optional PyPI requirements, e.g. ["redis>=5.2,<7"]: plain name[extras] + version
                            # specifiers only (no URLs, paths, markers, options); installed with `uv add` on Start
stages:
  - slug: 01-hello-django   # must equal the folder name
    name: Hello, Django
    build_minutes: 20       # estimated build time (lesson minutes come from lesson.md)
    graded: true            # false = self-checked: "Done when" items become checkboxes; no test_stage.py
    weights: { web: 3, tools: 1 }   # engineer-meter weight per skill; sum 2–6
```

### Markdown (lesson.md, brief.md, recall.md, intro.md)
Plain CommonMark + GFM (tables, task lists, strikethrough). Rendered in the browser with react-markdown. Extras the UI renders specially:
- Fenced code with a language: highlighted. ` ```mermaid ` is drawn as a diagram.
- Callouts, GitHub style, as the first line of a blockquote: `> [!TIP]`, `> [!NOTE]`, `> [!WARNING]`, `> [!INTERVIEW]` (interview gold, at most one per lesson), `> [!CLEAN]` (Clean code corner), `> [!WIN]` (a small celebration line).
- `<details><summary>…</summary>…</details>` is allowed (raw HTML is otherwise not rendered).
- Frontmatter between `---` lines (YAML) only in lesson.md: `title`, `summary`, `minutes` (3–10).

Required `##` headings, in order (the content check enforces them):
- **lesson.md**: `Why this matters`, `The idea`, `See it in code`, `Clean code corner`, `Interview corner`, `Remember`.
- **brief.md**: `What you will build`, `Steps`, `Done when`, `Try it`, `If you get stuck`.
- **recall.md**: `Remember`, `Interview questions`, `Traps`.
- **intro.md**: `The story`, `What you will build`, `What you will be able to do`.

### quiz.yml
```yaml
questions:
  - q: What does a view return in Django?
    options: [A database row, An HttpResponse, A URL, A template file]
    answer: 1               # index into options
    why: A view always returns an HttpResponse; render() builds one from a template.
```
### hints.yml
```yaml
nudge: Which file decides what code runs for /diary/? (one line, a question)
approach: In diary/urls.py add a path ... (the plan in words, no full code)
almost: |                   # near-code: a skeleton with blanks (___), never the full answer
  def home(request):
      return render(request, "___", {...})
```

### test_stage.py
Django tests run by `bloom/grader/bloom_grader.py` (section 6). Rules in `docs/CONTENT-GUIDE.md`.

## 4. Progress, XP, meter, streaks (bloom/progress.py, bloom/rewards.py)

SQLite at `data/bloom.db` (stdlib `sqlite3`, schema created/migrated at startup with a `schema_version` table).

Tables (suggested): `learner(id=1, name, why, target_package, daily_goal_xp, created_at)`, `settings(key, value)`, `events(id, at, day, kind, project, stage, xp, meta_json)`, `stage_progress(project, stage, lesson_done_at, quiz_json, hints_seen, build_passed_at, first_try, attempts, recall_done_at, checklist_json)`, `project_progress(project, started_at, completed_at)`, `runs(id, project, stage, at, ok, result_json)`, `badges(key, earned_at)`, `meter_history(day, percent)`.

**XP** (rewards.py, one place to tune): welcome done 30, workspace created 50, lesson read 20, quiz correct answer 5 (first attempt only), stage passed 100 (+30 if passed on the first run, +20 if no hints used), self-checked stage done 60, recall read 15, project complete 250, tier reached 500. `day` is the learner's local date.

**Engineer meter**: percent = earned weight / total weight of all stages in the classic tiers (ultimate projects never count, so finishing tier-3 reads 100% Full Bloom), where a stage's weight = sum of its `weights` and it counts once passed. Plus an "endowed" 3% for creating the workspace, so the bar never starts empty. Per-skill percents for the radar = earned/total for that skill. Record today's percent in `meter_history` on every change. Level = highest `journey.levels` entry with `at <= percent`. Tier progress = passed weight within the current tier's projects / that tier's total weight.

**Midnight Bloom** (docs/ULTIMATE.md section 4): the tier with `ultimate: true` (always last) and the journey's `ultimate:` block (name, tagline, reveal, levels) open when every classic tier is reached; all its projects unlock at once. Its own meter = passed weight / total ultimate weight (100 only when every listed ultimate project exists and is done), with the ultimate levels. Setting `look`: `auto` (default; `state.mode` becomes `"ultimate"` once open) or `classic`.

**DSA Daily** (docs/ULTIMATE.md section 5): `content/dsa/neetcode150.yml` (NeetCode 150, Easy and Medium only). Tables `dsa_daily(day, slug, swapped, assigned_at)` and `dsa_solved(slug, solved_at, day, minutes, note, daily)`. Today's problem = first unsolved in roadmap order, stored per local day; one swap a day. XP 40 for today's problem, 25 for another (it counts toward the daily goal and streak). DSA streak = consecutive days with a solved problem (no shields).

**Streak**: consecutive local days with at least one event that earns XP. **Streak shield**: earned at every 7-day streak (max 2 held); one missed day is covered automatically by a shield. **Daily goal**: `daily_goal_xp` (default 60: one lesson + quiz, or one stage). **Comeback**: last activity 3+ days ago → `comeback: true` in state and the UI suggests a 5-minute warm-up (the recall notes of her last passed stage); no streak-loss shaming, ever.

**Badges** (key, title, how): `first-steps` (welcome done), `studio-built` (workspace created), `first-green` (first stage passed), `first-try` (a stage passed on its first run), `no-hints` (5 stages passed without hints), `quiz-whiz` (10 correct quiz answers in a row), `streak-3`, `streak-7`, `streak-30`, `night-owl` (activity 22:00–04:00), `early-bird` (05:00–08:00), `comeback-queen` (activity after a 3+ day gap), `project-<slug>` for each project, `tier-1`, `tier-2`, `tier-3`, `clean-coder` (every classic (quality) stage passed), `dsa-first`, `dsa-streak-7`, `dsa-25`, `dsa-50`, `dsa-all`, and, hidden until Midnight Bloom opens, `midnight`, `standout` (every ultimate project done) and the ultimate `project-<slug>` charms. Badges are shown as cute "charms"; unearned ones are silhouettes with only their title.

Every mutating endpoint returns a **reward** object: `{ "xp": 25, "total_xp": 1340, "badges": [{key,title,description}], "level_up": null | {key,title,line}, "tier_up": null | {key,name,package,headline,unlocked_message}, "project_complete": null | {slug,name}, "streak": {current, best, shields}, "goal_met_now": bool, "meter_percent": int, "ultimate_unlocked": null | {name, tagline, reveal} }`. `ultimate_unlocked` is set on the action that reaches tier-3. Inside Midnight Bloom `level_up` reports a new ultimate level (same shape). The UI turns it into confetti, toasts and the big tier celebration.

## 5. Hidden length (core product rule)

The learner must feel the journey is short and always nearly done. The API therefore **never sends the full list of projects or stages**:
- `GET /api/journey` returns: every tier's `name`, `package`, `headline` and the learner's progress percent to it (no project counts); projects that are started or complete; the **next** project only as a teaser `{ "teaser": true, "hint": "A new project blooms when you finish Petal Diary" }` (no name). `promise` is sent in full (what she will be able to do, never how long).
- `GET /api/projects/<slug>` (403 if locked) returns done stages, the current stage, and **one** next stage as `{ locked: true, name }`; no total count. Never send "stage 3 of 7".
- Tier progress is shown as a percent ("78% of the way to Entry-level SDE"), never as remaining projects.
- Midnight Bloom is a secret until tier-3 is reached: no tier, project, level, skill or charm of it appears before, and the last classic project has no teaser.
- Unlock rules: project 1 is open after the workspace exists. A stage unlocks when the previous one is passed. The next project unlocks when the current project's last stage is passed.

## 5a. Preview mode

Settings → Preview mode lets anyone look around the whole app. Turning it on builds a fresh `data/preview.db` with the classic journey done (every stage passed over the last weeks, meter history, charms, tiers), Midnight Bloom open with partial progress (the first ultimate project two stages in, the second started, the rest ready; unwritten ones skipped) and ~30 DSA problems solved over recent days with today's left unsolved and the engine reads and writes that database instead of `data/bloom.db`. Real progress in `bloom.db` is never written while preview is on; turning preview off switches back and deletes `preview.db`. The on/off flag is stored in `bloom.db` settings, so it survives restarts. Actions that touch her studio (create, start project, run checks, studio commands) and reset answer 409 in preview. `state.preview` and `settings.preview` say whether it is on; the UI shows a banner with "Back to my progress".

The UI never falls back to fake data on its own: the dev-only fixture mode runs only with `VITE_MOCK=1` or `?mock`.

## 6. Grading (bloom/runner.py + bloom/grader/)

`POST .../run` → runner calls
`uv run --quiet --project <ws> python <repo>/bloom/grader/bloom_grader.py --workspace <ws> --test <stage>=<test file> ... --out data/runs/<id>.json`
with the current stage **and every earlier stage of the same project** (regressions show which stage broke), timeout 180 s, one run at a time (a lock). The grader writes:
```json
{ "ok": false, "phase": "setup|check|migrations|tests|crash", "message": "…", "details": "…",
  "tests": [{ "stage": "01-hello-django", "id": "…", "title": "…", "status": "pass|fail|error|skip", "message": "…", "details": "traceback", "duration_ms": 3 }],
  "summary": {"pass": 3, "fail": 1, "error": 0, "skip": 0}, "duration_ms": 812, "output": "…" }
```
If the result file is missing, the runner reports `phase: "crash"` with the last stderr lines. The stage passes when `ok` is true. Results are stored in `runs`. `details` is shown only behind a "Show the technical details" toggle.

## 7. HTTP API (bloom/server.py, FastAPI; JSON; all under /api)

| Method & path | Does |
|---|---|
| `GET /api/state` | `{ preview, mode:"classic"|"ultimate", ultimate:null|{name,tagline,percent,level:{key,title,line,next},projects:[{slug,name,status,percent}],complete,skills}, dsa:{today_title,today_done,solved,streak:{current,best}}, learner|null, settings, workspace:{path,exists,ready,python_ok}, xp, level:{key,title,line,next:{title,at}|null}, meter:{percent, skills:[{key,label,percent}], tier:{key,name,package,percent}|null}, streak:{current,best,shields,today_done}, today:{xp,goal,met}, comeback:bool, next_action:{kind:"welcome"|"create-workspace"|"lesson"|"quiz"|"build"|"recall"|"start-project"|"celebrate", project, stage, label} , site:{running,url} }` |
| `POST /api/learner` | `{name, why, target_package, daily_goal_xp}` (welcome) → state + reward |
| `GET /api/journey` | tiers + visible projects + teaser + promise + `levels` (section 5); once Midnight Bloom is open also the ultimate tier and `ultimate: {name,tagline,reveal,levels}` (else `null`) |
| `GET /api/projects/{slug}` | project meta, `intro_md`, visible stages with per-step status (`lesson`, `quiz`, `build`, `recall`: `"done"|"todo"`), `started` |
| `POST /api/projects/{slug}/start` | scaffold into workspace, then `uv add` its `dependencies` → reward + `copied`, `skipped`, `dependencies: null|{ok,command,log,skipped}`; a failed install is `{error, fix, log, command}` (502/504) and the project is not marked started |
| `GET /api/projects/{slug}/stages/{stage}` | `{ name, graded, lesson:{title,summary,minutes,md}, quiz:[{q,options}] (no answers), quiz_state, brief_md, done_when:[…] (for self-checked), hints_revealed:{nudge?,approach?,almost?}, recall_md, status, last_run, prev, next }` |
| `POST …/lesson-done` | reward |
| `POST …/quiz` `{index, answer}` | `{correct, answer, why, reward}` |
| `POST …/hint` `{level}` | `{text}`; reveal in order nudge→approach→almost |
| `POST …/run` | runs the grader (sync, may take ~10 s) → `{result, passed, reward}` |
| `POST …/checklist` `{items:[bool]}` | self-checked stages; all true → stage done → reward |
| `POST …/recall-done` | reward |
| `GET …/build-prompt` | `{prompt}` (section 8) |
| `GET /api/meter/history` | `[{day, percent}]` |
| `GET /api/badges` | `[{key,title,description,earned_at|null}]` |
| `POST /api/workspace/create` `{path?}` | create (section 2) → `{ok, log, reward}` |
| `POST /api/workspace/command` `{name, username?, password?, email?}` | `{ok, command, output}` |
| `POST /api/workspace/open` | open folder |
| `GET /api/site` · `POST /api/site/start` · `POST /api/site/stop` | her running site + last output lines |
| `GET/POST /api/settings` | `{theme: light|dark|system, workspace_path, sound: bool, ai: chatgpt|claude, look: auto|classic}` |
| `GET /api/dsa` | `{today:null|{slug,title,difficulty,category,url,solved,swapped}, stats:{solved,easy,medium,streak:{current,best},today_done}, categories:[{name,solved,total}], recent:[{slug,title,difficulty,day,minutes,note}]}` |
| `POST /api/dsa/solve` `{slug, minutes?, note?}` | reward + `dsa` (the GET payload); solving again earns 0 |
| `POST /api/dsa/swap` | the new `today`; 409 if already swapped today, already solved, or nothing left |
| `POST /api/preview` `{on}` | preview mode on/off (section 5a) → state |
| `POST /api/reset` `{confirm:"RESET"}` | wipe progress (not the workspace) |
| `GET /api/health` | `{ok, uv, version}` |

Errors: `{ "error": "plain sentence", "fix": "what to do" }` with 4xx/5xx. Everything else (`/`, `/projects/...`) serves `web/dist/index.html` (SPA fallback); `/assets/*` static. If `web/dist` is missing, serve a short page saying to run `npm run build` in `web/`.

## 8. Build prompt and Ask AI

Port Forge's `apps/server/src/build-prompt.ts` to `bloom/build_prompt.py`, and `apps/web/src/components/AskAI.tsx` + `askPrompt.ts` to the web app.
- **Copy build prompt** (per stage): the AI becomes a patient tutor for a beginner. It contains: the Bloom context (studio Django project, app name, URL prefix, Python 3.13, Django 5.2, DRF 3.16, SQLite, OS, run commands with `uv run python manage.py …`), the project's story, the names and briefs of the stages she already passed (short), this stage's full brief, the workspace's file list (names only, max 150), and the rules: guide step by step, she types every line herself, explain each new word, ask her to run things and paste output, review her code for SOLID/clean-code issues gently, never paste a complete solution, keep messages short and encouraging. Never includes her name.
- **Ask ChatGPT / Ask Claude**: select text anywhere in a lesson, brief or recall → floating pink button → opens `https://chatgpt.com/?q=…` or `https://claude.ai/new?q=…` in a new tab with a prompt asking for a simple explanation for a Python-knowing beginner learning Django, with an everyday analogy. Only the selected text and page title/section are sent, never her name or code. Default AI from settings.

## 9. The UI (web/)

Stack: React 19, Vite, TypeScript (strict), Tailwind 4 (+ typography), react-router, @tanstack/react-query, react-markdown + remark-gfm + rehype-highlight (or shiki), mermaid (lazy-loaded), lucide-react icons, canvas-confetti, @fontsource fonts (bundled; **no network fonts**: the app must work offline). Charts are hand-written SVG (no chart library needed).

Look and feel: Forge's layout and components, re-dressed **pink, soft and premium**, never childish:
- Palette: blush backgrounds (#fff7fa), rose/pink primary (#e84a8a, hover #d63a7a), lavender (#b794f4) and peach (#ffb38a) accents, mint (#5fd3a5) for success; deep plum text (#3b2a33). Dark mode: plum-black (#1d1419) with pink glow accents. Rounded 2xl cards, soft shadows, gentle gradients (pink→lavender), sparkle/petal micro-illustrations in inline SVG.
- Fonts: a rounded display face for headings ("Quicksand" or "Nunito") and Inter/Nunito for body; JetBrains Mono for code.
- Motion: subtle (respect `prefers-reduced-motion`). Confetti burst in pinks on stage pass; bigger celebration + full-screen card for project complete and tier reached; XP "+25" floaters; streak flame drawn as a pink heart-flame.
- Sound: optional soft chime on pass (setting, default on), generated with WebAudio (no audio files).

Screens:
1. **Welcome** (first run): name (optional), "Why do you want to become a software engineer?" (her reason, shown on Home forever as a commitment), target (Entry-level SDE / 8 / 12 LPA), daily goal (Easy 30 / Regular 60 / Serious 120 XP). Then "Create my studio" with friendly progress. Ends on a celebration ("You're already 3% engineer!").
2. **Home**: greeting by time of day; giant **Continue** button (from `next_action`, one click to exactly the next thing); engineer meter ring with level title; tier progress bar "x% to Entry-level SDE"; streak heart + daily goal ring; her "why" card; current project card; comeback banner when needed; small "today's tiny win" suggestion.
3. **Journey** (map): a winding petal path of finished projects (bloomed flowers), the current one (budding, pulsing), and one mystery bud ("a new project blooms after…"). Tier milestones are signposts with package labels and percent. No counts of what is left.
4. **Project**: intro (story, what you'll build, outcomes), stage list (done ✓, current, one locked next with name), project meter.
5. **Stage**: a 4-step stepper: **Learn** (lesson) → **Quiz** (instant feedback, explanation, XP floaters) → **Build** (brief; hint ladder; "Copy build prompt"; "Run my checks" → results grouped by stage with friendly messages and a technical-details toggle; command helpers: Make migrations, Migrate, Open my site, Open folder) → **Recall** (notes + interview questions with click-to-reveal answers). Each step completes with a small reward. After pass: "Next stage" as the primary button (momentum).
6. **Me / Growth**: engineer meter line chart over time (meter_history), radar of skills, level ladder (Seedling → Full Bloom) with her position, tier cards (reached ones glow, with the unlocked message), charm collection (badges), stats (streak, best streak, stages passed, total XP).
7. **Promise**: what she will be able to do (journey.promise) + the three tier headlines. Reachable from Home and Journey.
8. **Settings**: theme, sound, default AI, workspace path, health (uv found, workspace ok), reset progress (type RESET).
9. **Tier celebration** (modal/page): "You are now an entry-level software engineer" (tier 1; tiers 2–3: "ready for 8 / 12 LPA roles"), the unlocked message, a shareable certificate-style card (rendered in the page; a "Save as image" button using canvas), and the teaser of the next tier.

Copy voice: warm, encouraging, confident; second person; never patronising; no emoji overload (a few ✿ / ♡ accents are fine). Celebrate effort and progress. Never shame missed days.

Dev: `cd web && npm install && npm run dev` (Vite on 5173 proxying `/api` to 4321). Build: `npm run build` → `web/dist` (committed).

## 10. Start scripts

- `start.sh` (macOS/Linux): if `uv` is missing, install it with `curl -LsSf https://astral.sh/uv/install.sh | sh` (fallback `wget -qO-`), add `~/.local/bin` to PATH for this run; `uv sync` (installs Python 3.13 if needed); `exec uv run python -m bloom`. `python -m bloom` opens the browser after the server is up (unless `BLOOM_NO_BROWSER=1`).
- `start.ps1` (Windows PowerShell 5.1+): same, installing uv with `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"` and adding `$env:USERPROFILE\.local\bin` to `$env:Path`.
- `start.bat`: double-clickable; runs `powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1"` and pauses on error.
- Friendly, plain-text log lines; clear message if a port is busy (suggest `BLOOM_PORT=4322`).
- README: clone + one command for each OS, with screenshots placeholders, what Bloom is, troubleshooting (port busy, antivirus slow first install, uv not found after install → open a new terminal).
