# Midnight Bloom (ultimate mode) and DSA Daily

Two additions to Bloom. Read `docs/SPEC.md`, `docs/CONTENT-GUIDE.md` and `AGENTS.md` first; this file only describes what is new or different.

## 1. The idea

When she passes the last stage of Bloom Salon (tier 3, "12 LPA"), Bloom **transforms**. The soft pink app becomes **Midnight Bloom**: a dark, glowing, premium "secret level" that she did not know existed. It holds three standout projects she can put at the top of her resume:

| Project | Slug / app / prefix | Brag line for the resume |
|---|---|---|
| **Petal Pay** (fintech) | `petal-pay` / `pay` / `/api/pay/` | A wallet and payments ledger: double-entry ledger, idempotent transfers, Redis rate limiting and idempotency cache, Kafka event stream with a transactional outbox, fraud rules, signed webhooks, reconciliation |
| **Muse** (AI harness) | `muse-ai` / `muse` / `/api/muse/` | An AI agent harness with LangChain on free open-source models: chat models behind one interface (OpenChat or another open model running locally with Ollama), prompt templates, tool calling with her own agent loop, RAG with embeddings and a vector store, guardrails, evals, tracing and cost tracking |
| **Spotlight** (real-time platform) | `spotlight` / `spotlight` / `/api/spotlight/` | Real-time creator analytics: Redis sorted-set trending leaderboard and caching, Celery background workers, live WebSocket updates with Django Channels, Docker + docker-compose, a GitHub Actions CI pipeline, structured logging and a metrics endpoint |

### The design rule (secret, never told to her)

Each project uses the **real** tools a big system uses (Kafka, Redis, Celery, LangChain, WebSockets, Docker, CI), at a basic-to-medium depth: the real client libraries, the real patterns, the real vocabulary, but few features and few edge cases. The difference from a "production" project is extra lines of code, not different infrastructure. She must come out able to explain each tool in an interview and point at the exact file where she used it, so none of it is a black box.

Never say or imply the projects are simplified, "lite", "toy" or "basic". Frame them as what they are: real systems built the way real teams start them.

### Infra without setup

Bloom still needs nothing but uv. Every infra piece sits behind a small interface with two implementations:
- a **real** one (redis-py against a Redis server, kafka-python against Kafka, a LangChain chat model against OpenAI or Ollama, Celery with a Redis broker), and
- a **local** one used by default and by the tests (fakeredis, an in-memory event bus, LangChain's fake chat models and deterministic fake embeddings, `CELERY_TASK_ALWAYS_EAGER`, Channels' `InMemoryChannelLayer`).

A setting (env var) picks which one runs. That swap is itself the lesson: dependency inversion, the thing she learned in Moodboard, used for real. Each project has an optional "Run it for real" section (one `docker run` line for Redis/Kafka, or `ollama pull openchat` for Muse; Muse uses only free, open-source models). It is optional and never needed for the checks. Stage tests use only the local implementations: no network, no Docker, no API keys, no sleeps.

## 2. Content (`content/projects/<slug>/`)

Same format as every other project (SPEC section 3), plus:
- `project.yml` may list **`dependencies:`**, the PyPI requirements the project needs (for example `["redis>=5.2,<7", "fakeredis>=2.26,<3"]`). Bloom installs them into her studio with `uv add` when she starts the project, and shows her the exact command. Pin to versions that install on Python 3.13 on macOS and Windows (pure-Python wheels preferred; no C toolchain).
- `content/journey.yml` gets the ultimate tier and the new skills (section 4).
- Stage count: 5–6 per project. Lessons 700–1,200 words.
- **Digestible first.** She is a beginner who just finished a course. Each piece is named and used for real, but at a basic-to-medium depth: few moving parts per stage, short focused code (roughly 60–80 lines of her own code per stage at most), small clear contracts, minimal edge cases.

**Who she is now.** She finished the whole Bloom course: Django, the ORM, constraints and transactions, a hand-written JSON API, DRF, auth and permissions, her own tests, N+1 and indexes, caching, management commands, logging, SOLID and the Strategy pattern, and a booking system with idempotency keys and a payment state machine. Treat her as a capable junior engineer: shorter explanations of things she knows, less hand-holding in the steps (smaller skeletons or none), more "here is the contract, build it". Still define every new term, still give her a green check early in each stage, and still keep the voice warm. Every lesson keeps the same headings; the Interview corner now targets mid-level product-company interviews (system design vocabulary: "at-least-once", "exactly-once effect", "consumer group", "embedding", "context window", "fan-out", "backpressure"…).

**Hook her with the switch.** Intros and stage wins tie each project to the job she wants: "This is the project interviewers will ask you about first." End each project with a "Put it on your resume" section in the last brief or recall: 2–3 resume bullet points with action verbs and concrete numbers she can measure herself, plus a 60-second "tell me about this project" script.

## 3. Grading

Unchanged (Django tests in her studio env, `bloom_test` helpers). The grader adds nothing new. Tests import fakes (fakeredis, in-memory bus, fake LLMs) inside test methods. Anything that needs real infra is not tested; say so in the brief ("Bloom checks the code path with the local version; the real one is your bonus").

`scripts/gate.py` installs a project's `dependencies` into the gate workspace before running it.

## 4. Journey and progress

`content/journey.yml`:
- new skills `infra` ("Infra: queues, caches & streams") and `ai` ("AI & agents").
- a fourth tier, after tier-3:
  ```yaml
  - key: ultimate
    order: 4
    ultimate: true
    name: Standout Engineer
    package: "15+ LPA"
    headline: Your resume now has projects that make interviewers lean in.
    unlocked_message: ...
    next_teaser: ""
    projects: [petal-pay, muse-ai, spotlight]
  ```
- an `ultimate:` block: `name: Midnight Bloom`, `tagline`, `reveal` (the 2–3 sentence message shown in the transformation moment), and its own `levels` (`moonflower` 0, `starlight` 35, `supernova` 70, `midnight-bloom` 100) with `line`s.

Rules (backend):
- The **engineer meter, levels and tier percents of tiers 1–3 ignore ultimate projects**, so finishing Bloom Salon still reads 100% Full Bloom. Ultimate projects have their own **ultimate meter** (passed weight / total ultimate weight) with the ultimate levels.
- **Ultimate unlock**: when tier-3 is reached. Until then the API sends nothing about the ultimate tier, its projects or `ultimate` (it is a surprise). The final classic teaser stays empty.
- Inside ultimate, **all three projects are unlocked at once** (she chooses her path). Stages still open one at a time and the one-locked-next-stage rule still holds.
- `state.mode`: `"ultimate"` once unlocked and `settings.look` is `"auto"` (default), else `"classic"`. `settings.look` can be `"auto"` or `"classic"` (a "keep the classic pink look" toggle in Settings).
- `state.ultimate`: `null` before unlock; after: `{ name, tagline, percent, level:{key,title,line,next}, projects:[{slug,name,status,percent}], complete:bool }`.
- The reward object gains `ultimate_unlocked: null | { name, tagline, reveal }`, set on the action that reaches tier-3. The UI plays the transformation.
- Badges: `midnight` (ultimate unlocked), `project-<slug>` for the three, `standout` (all three done). XP as usual; `project_complete` and `tier_reached` apply.

## 5. DSA Daily (both modes)

One LeetCode problem a day from the **NeetCode 150**, Easy and Medium only. Hard problems and the advanced topics (Graphs, Advanced Graphs, 1-D and 2-D Dynamic Programming) are left out: 95 problems.

- Data: `content/dsa/neetcode150.yml`: `problems: [{slug, title, difficulty: Easy|Medium, category, order}]`, where `slug` is the LeetCode slug (URL `https://leetcode.com/problems/<slug>/`) and `category` is the NeetCode roadmap category (Arrays & Hashing, Two Pointers, Sliding Window, Stack, Binary Search, Linked List, Trees, Tries, Heap / Priority Queue, Backtracking, Greedy, Intervals, Math & Geometry, Bit Manipulation), `order` the roadmap order. Titles, slugs, difficulty and category only: no problem statements.
- Daily problem: the first unsolved problem in roadmap order, assigned once per local day and stored (`dsa_daily(day, slug)`), so it does not change on refresh. She may **swap** today's problem once a day (takes the next unsolved one).
- Solving is self-reported: "I solved it" with optional minutes and a one-line note on her approach. She may also mark any other problem solved from the list.
- XP: 40 for today's problem, 25 for any other. DSA XP counts toward the daily goal and the streak. Separate **DSA streak** (days with a solved problem).
- Badges: `dsa-first`, `dsa-streak-7`, `dsa-25`, `dsa-50`, `dsa-all` (every Easy/Medium done).
- The DSA list is a public, known list, so per-category progress ("Two Pointers 3/5") is fine to show. The hidden-length rule applies to Bloom's course only.

API:
| Method & path | Does |
|---|---|
| `GET /api/dsa` | `{ today: {slug,title,difficulty,category,url,solved:bool,swapped:bool}, stats: {solved, easy, medium, streak:{current,best}, today_done}, categories: [{name, solved, total}], recent: [{slug,title,difficulty,day,minutes,note}] }` |
| `GET /api/dsa/problems` | every problem with `{slug,title,difficulty,category,order,url,solved_at|null}` |
| `POST /api/dsa/solve` `{slug, minutes?, note?}` | reward (+ `dsa` block above) |
| `POST /api/dsa/swap` | new `today`; 409 if already swapped today or already solved |

`state` gains `dsa: { today_title, today_done, solved, streak }` for the Home card.

UI: only a **DSA Daily** card on Home (title, difficulty chip, category, a "Solve on LeetCode" button opening the problem on leetcode.com in a new tab, "I solved it" with minutes/note, Swap, the DSA streak, and an "Ask for a hint" button whose prompt asks for the pattern and a hint only, never code). Bloom has **no practice page, problem browser or code runner**: LeetCode is where she solves. `GET /api/dsa/problems` is optional.

## 6. Preview mode

Preview (SPEC 5a) now shows Midnight Bloom: the classic journey complete, ultimate unlocked, Petal Pay with its first two stages passed, the other two started or ready, ~30 DSA problems solved over recent days with a live DSA streak, and today's DSA problem unsolved. Turning preview on in classic look plays the transformation once.
