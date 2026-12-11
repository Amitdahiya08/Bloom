# Bloom curriculum

The learner knows basic Python (variables, functions, lists, dicts, classes, basic DSA). She has never built a web app, used a database, a terminal workflow, Git or an API. Every project is a cute, real thing she would want to use. Each stage is one lesson (5–8 minutes) plus a build task (15–30 minutes) that ends in green checks. Stages are small on purpose: a win in every sitting.

All projects live in ONE Django project, the learner's "studio" (`content/starter/`). Each project adds one Django app. URL prefixes and app names below are fixed; everything inside a project (model names, URL names, JSON shapes) is chosen by that project's author and must be consistent between its briefs, tests and reference.

Design principles thread through everything: every project has at least one "Clean code corner" in a lesson, and the stages marked **(quality)** are graded partly on structure (for example: business logic lives in `services.py`, views stay thin).

Stage counts are guides (5–8). Fewer, sharper stages beat more.

---

## Tier 1: Entry-level Software Engineer

### 1. Petal Diary: `petal-diary`, app `diary`, prefix `/diary/`
A private diary with moods. First web pages, first database, full CRUD with HTML pages.
1. **Hello, Django**: how the web works (request, response, URL, view); switch the app on (INSTALLED_APPS), include its urls, a view that returns a page at `/diary/`. Explain the terminal and `uv run python manage.py runserver`.
2. **Templates**: render a template that extends `base.html`, pass context (today's date, a list of moods), template tags `{% for %}`, `{% if %}`.
3. **Your first model**: `Entry` model, fields, `makemigrations` and `migrate` explained as "saving the shape of your data", admin registration, `__str__`.
4. **Read: list and detail pages**: ORM `all()`, `order_by`, `get_object_or_404`, URL parameters `<int:pk>`.
5. **Create with a form**: ModelForm, GET vs POST, CSRF, validation errors, redirect after POST (PRG pattern).
6. **Update and delete**: full CRUD; delete only by POST (why GET must never change data).
7. **Save your work with Git** (tools): init, add, commit, why engineers use version control. This is a self-checked stage (`graded: false`, see SPEC): the learner ticks the "Done when" items herself.

### 2. Glow Closet: `glow-closet`, app `closet`, prefix `/closet/`
A wardrobe and outfit planner. Relationships, querying and the first clean-code ideas.
1. **Categories and items**: ForeignKey (one-to-many), `on_delete`, `related_name`.
2. **Filter and search**: query strings `?color=pink&q=dress`, `filter`, `icontains`, `Q` objects, `exclude`.
3. **Outfits**: ManyToMany (an outfit has many items, an item is in many outfits).
4. **Rules your data must follow**: validation in forms and models, `unique`, `UniqueConstraint`, `CheckConstraint`, `clean()`.
5. **Pagination and ordering**: `Paginator`, why you never load 10,000 rows.
6. **(quality) Tidy up: Single Responsibility**: move logic out of views into `services.py`; naming; DRY; small functions. Tests check the service functions exist and behave, and views use them.

### 3. Boba Bar: `boba-bar`, app `boba`, prefix `/api/boba/`
A bubble-tea shop's menu and orders as a JSON API. First API, HTTP methods and status codes, no DRF yet (plain `JsonResponse`, so she sees what DRF later does for her).
1. **Your first JSON endpoint**: what an API is, JSON, `JsonResponse`, GET list of drinks.
2. **Create with POST**: parse JSON body, validate, 201 vs 400, error format `{"error": ..., "details": ...}`.
3. **One drink, update, delete**: GET/PATCH/DELETE on `/api/boba/drinks/<id>/`, 404, 204, idempotency of PUT/DELETE explained simply. `csrf_exempt` explained honestly.
4. **Orders with line items**: nested JSON, totals computed on the server (never trust the client's price), `transaction.atomic` introduced gently.
5. **API design manners**: consistent errors, filtering and pagination in APIs, REST naming, status code cheat sheet.
6. **(quality) Clean API code**: validation and serialisation pulled into functions/classes, view only orchestrates. DRY. 

**Tier 1 milestone**: Entry-level Software Engineer (named for the skill, not a salary).

## Tier 2: Product-ready (8 LPA)

### 4. Moodboard: `moodboard`, app `pins`, prefix `/pins/` (pages) and `/api/pins/` (API)
A Pinterest-style moodboard where each user has her own boards and pins. Users, security, DRF and testing.
1. **Sign up, log in, log out**: Django auth, `User`, `login_required`, password hashing (why never store plain passwords).
2. **Mine, not yours**: ownership; users see and edit only their own boards (404 vs 403 discussed); authorization vs authentication.
3. **Django REST Framework**: serializers, `ModelViewSet`, routers; compare with Boba Bar's hand-written code.
4. **API permissions and tokens**: `IsAuthenticated`, a custom `IsOwner` permission, TokenAuthentication or session.
5. **Write your own tests**: `TestCase`, client, arrange-act-assert. The grader checks the learner's `pins/tests.py` has meaningful tests that pass (count ≥ N and they import/exercise the app), and runs its own tests.
6. **(quality) SOLID, part 1: Open/Closed and Dependency Inversion**: e.g. a pluggable "share pin" notifier (email vs. in-app) behind a small interface; inject the dependency, fake it in tests.

### 5. Plant Pal: `plant-pal`, app `plants`, prefix `/plants/`
Plant-care reminders and stats. Performance, background jobs and professional habits.
1. **The N+1 problem**: `select_related`, `prefetch_related`, `assertNumQueries`.
2. **Stats with aggregations**: `annotate`, `Count`, `Avg`, `Max`, grouping; indexes and `Meta.indexes`, what an index is.
3. **Jobs that run on their own**: a management command `water_reminders` (what cron is), idempotent jobs.
4. **Caching**: Django cache framework (local memory), cache keys, invalidation on write.
5. **Settings, secrets and logging**: environment variables (12-factor), `logging` instead of `print`, log levels.
6. **(quality) SOLID, part 2 and design patterns**: Liskov and Interface Segregation; Strategy pattern (watering schedules per plant type), Repository/service layering. Tests check the strategies are swappable.

**Tier 2 milestone**: 8 LPA ready.

## Tier 3: Interview-ready (12 LPA), the final project

### 6. Bloom Salon: `bloom-salon`, app `salon`, prefix `/api/salon/`
A beauty-salon booking API: services, stylists, time slots, bookings, payments. The simpler cousin of Forge's Slot; everything an entry-level engineer is asked about booking systems. DRF.
1. **Design first**: domain model (Service, Stylist, Slot, Booking), a small design doc, ER diagram; constraints that make bad data impossible.
2. **Availability**: list free slots for a date and stylist; timezones (`USE_TZ`, aware datetimes); query efficiency.
3. **Book a slot, never twice**: the double-booking race (shown as two timelines), `transaction.atomic`, a partial `UniqueConstraint` as the final guard, `IntegrityError` to 409 Conflict. Explain `select_for_update` (Postgres) for interviews, and why SQLite serialises writes.
4. **Holds that expire**: pending booking with `expires_at`; expired holds free the slot; time passed in through a clock (dependency injection) so tests control time.
5. **Safe retries: idempotency keys**: `Idempotency-Key` header; same key returns the same booking, never a second one.
6. **Payments as a state machine**: `pending → paid / failed / refunded`, allowed transitions only; a fake payment gateway behind an interface (DIP); a gateway that fails or times out.
7. **Cancel, refund and notify**: cancellation rules, refund through the gateway, email via Django's email backend (locmem in tests), `transaction.on_commit`.
8. **Ship-ready**: rate limiting a booking endpoint (DRF throttling), pagination, API versioning `/api/salon/v1/`? (author decides, keep consistent), a README/design doc in the app, final clean-architecture review. 

**Tier 3 milestone**: 12 LPA ready, Full Bloom.
