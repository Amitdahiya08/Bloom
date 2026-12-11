# Bloom content guide

For anyone writing a project: lessons, quizzes, briefs, hints, recall notes, tests, scaffold and reference solutions. File formats are in `docs/SPEC.md` section 3. What to teach is in `docs/CURRICULUM.md`.

## Who she is

She knows basic Python: variables, loops, functions, lists and dicts, classes, and basic DSA from practice problems. She has **never** built a web app, used a database, run a server, used Git or called an API. She is preparing to switch into a software engineering job at a product company, so every topic ties back to "what interviewers ask" and "what you will do at work".

She is highly motivated at the start of things and loses interest when results get slow. So:
- **Fast wins.** Every stage reaches its first green check within ~10 minutes of building. Break big tasks into small steps, each one runnable.
- **Short reading.** A lesson is 600–1,100 words, 5–8 minutes. One idea per lesson. If it needs more, it is two stages.
- **Visible results.** Prefer tasks where she can open her site and *see* what she built.
- **Identity.** Talk to her as the engineer she is becoming: "This is exactly what backend engineers do every day."
- **No dead ends.** Every failure message tells her what to check next.

## Voice

Warm, clear, confident, second person, present tense. Plain words; define every new term the first time in one short phrase (and keep using the same word). Everyday analogies (a restaurant for request/response, a library card catalogue for an index, a cafe order ticket for idempotency). Never patronising and never cutesy in the technical parts; the cuteness lives in the project themes and examples (diaries, outfits, boba, plants, salons). No filler, no "in today's fast-paced world". A few ✿ / ♡ accents at most per page. No emoji in code.

## Lessons (`lesson.md`)

Headings, in order: `Why this matters`, `The idea`, `See it in code`, `Clean code corner`, `Interview corner`, `Remember`.

- **Why this matters**: 2–4 sentences: a relatable problem this idea solves, in her project's world.
- **The idea**: the mechanism, built from what she knows (Python). Use one Mermaid diagram when it shows something prose cannot (request flow, a relationship, a race as two timelines, a state machine). At most 10 nodes. No `;` inside Mermaid labels.
- **See it in code**: a small, runnable example on a *different* example than the stage task (so the lesson teaches and the stage still makes her think). Python/Django, under 30 lines per block, each block with a language tag. Show the command and its real output where it helps.
- **Clean code corner**: one small principle that fits this lesson (naming, small functions, DRY, single responsibility, explicit over implicit, fail loudly, SOLID letter of the day, separation of concerns, testability), with a short before/after. Use a `> [!CLEAN]` callout for the one-line rule.
- **Interview corner**: one `> [!INTERVIEW]` callout with the single sentence worth saying out loud, then 2–3 likely interview questions as a list (answers belong in recall notes).
- **Remember**: 3–5 bullet points.

Accuracy: Django 5.2, DRF 3.16, Python 3.13, SQLite. Everything you show must be true for those versions; run code you show. Do not invent statistics, quotes, incidents or company claims. Link only to official docs (docs.djangoproject.com, django-rest-framework.org, docs.python.org, git-scm.com, MDN) and only when sure the URL exists.

## Quiz (`quiz.yml`)

2–4 questions, 3–4 options each, one correct. Test understanding, not trivia; wrong options are believable misconceptions. `why` explains the right answer in one or two sentences.

## Briefs (`brief.md`)

Headings, in order: `What you will build`, `Steps`, `Done when`, `Try it`, `If you get stuck`.

- **What you will build**: 2–4 sentences, plus the exact contract the tests check: file names, model and field names, URL paths and URL names, template names, JSON shapes, status codes. Use a table when there is more than one item. Anything not in the contract is her choice.
- **Steps**: numbered, small, each ends with something she can see or run ("Open http://127.0.0.1:8000/diary/ — you should see…"). Name the file for every step. Show terminal commands in `sh` blocks as `uv run python manage.py …` (works on Windows and Mac). The steps guide but do not paste the full solution; small skeletons are fine in early stages and should shrink as the journey goes on.
- **Done when**: the checklist the tests verify, in plain words. For `graded: false` stages, these bullets become her checkboxes (keep them short, 3–6 items, each one checkable by her).
- **Try it**: how to see it working in her browser / with the admin / with curl or the DRF browsable API.
- **If you get stuck**: the 2–4 most likely mistakes and their fixes (missing migration, app not in INSTALLED_APPS, template path, trailing slash, CSRF token…).

## Hints (`hints.yml`)

`nudge` (a question pointing to the right file or idea), `approach` (the plan in words), `almost` (a skeleton with `___` blanks; never the full solution).

## Recall notes (`recall.md`)

Headings: `Remember` (5–8 bullets, the stage in a nutshell), `Interview questions` (3–5 questions, each followed by a model answer inside `<details><summary>Question</summary>Answer</details>` so she can test herself), `Traps` (2–4 common mistakes).

## Tests (`test_stage.py`)

Run by `bloom/grader/bloom_grader.py` with Django's test runner on a fresh SQLite test database. Use `from bloom_test import BloomTestCase` (or `BloomTransactionTestCase` when real commits matter). Read `bloom/grader/bloom_test.py` first; its helpers produce the kind failure messages.

Rules:
1. **Never import her code at the top of the file.** Use `self.model("diary", "Entry")`, `self.module("diary.services")`, `self.attr("diary.services", "create_entry")`, `self.url("diary:home")` inside tests, so a missing piece fails one check with a hint instead of crashing the file.
2. **Every test method has a one-line docstring**: the title she sees ("The diary home page loads at /diary/"). Name methods `test_01_…`, `test_02_…` so they run in a sensible order (unittest runs them alphabetically).
3. **Every assertion has a friendly message** (`self.assertEqual(a, b, "…")`, `self.fail("…")`): what was expected, what happened, what to check. `longMessage` is off, so the message you write is exactly what she sees. Prefer the helpers (`assert_status`, `assert_contains_text`, `require_fields`, `json_body`).
4. Test the **contract in the brief**, not her implementation details, except in (quality) stages, which may check structure (a function exists in `services.py`, the view calls it, a class implements an interface). Even then, check behaviour where possible.
5. 3–8 tests per stage. Each stage's tests must still pass after later stages of the same project are done (the runner re-runs earlier stages). If a later stage legitimately changes an earlier contract, design the earlier test to allow it, or avoid the change.
6. No network, no sleeps, no randomness, no dependence on wall-clock time (inject clocks in the salon project), no files outside the test database. Must run in under ~5 s per stage.
7. Templates: check visible text and status codes, not exact HTML.

## Scaffold and reference

- `scaffold/` is copied into her workspace when the project starts, without overwriting anything. For a new app it usually holds what `startapp` would create (`<app>/__init__.py`, `apps.py`, `models.py`, `views.py`, `admin.py`, `tests.py`, `migrations/__init__.py`) with short helpful comments, plus any templates folder she needs. Keep it minimal: she writes the code.
- `reference/NN-<stage>/` holds the files that complete each stage, as full files at their workspace paths (`diary/views.py`, `studio/settings.py`, `diary/migrations/0001_initial.py`…). The gate applies 01..k cumulatively on top of the starter + scaffold, so each stage's folder contains only files that changed in that stage (full file contents). Generate migrations with real `makemigrations`, never by hand. Reference code is exemplary: clean, typed signatures, small functions, the standard she is being taught.
- `studio/settings.py` and `studio/urls.py` in a reference must be the starter's files plus only this project's additions (the gate runs each project alone).

## Verify before you say done

From the repo root:
```sh
uv run python scripts/gate.py <project-slug>          # every stage: fails before its reference, passes after
uv run python scripts/content_check.py <project-slug> # structure and headings (once it exists)
```
Also read every lesson once as her: would a Python-only beginner follow it with no outside help? Is the first green check close?
