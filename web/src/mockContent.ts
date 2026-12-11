/** Fixture content for mock mode (dev only). Realistic enough to design and screenshot against. */

export interface MockProject {
  slug: string;
  name: string;
  icon: string;
  color: string;
  tagline: string;
  app: string;
  url_prefix: string;
  tier: string;
  outcomes: string[];
  skills: string[];
  stages: { slug: string; name: string; graded: boolean; build_minutes: number }[];
  /** Midnight Bloom projects only. */
  dependencies?: string[];
  intro?: string;
}

const s = (slug: string, name: string, graded = true, build_minutes = 20) => ({ slug, name, graded, build_minutes });

export const PROJECTS: MockProject[] = [
  {
    slug: "petal-diary",
    name: "Petal Diary",
    icon: "book-heart",
    color: "#e84a8a",
    tagline: "A private diary with moods, and your first real web app.",
    app: "diary",
    url_prefix: "/diary/",
    tier: "tier-1",
    outcomes: [
      "Build web pages with Django views, URLs and templates",
      "Save data in a database with models and migrations",
      "Create, read, update and delete entries with forms",
      "Save your work with Git like working engineers do",
    ],
    skills: ["web", "data", "tools"],
    stages: [
      s("01-hello-django", "Hello, Django"),
      s("02-templates", "Templates"),
      s("03-first-model", "Your first model"),
      s("04-list-and-detail", "Read: list and detail pages"),
      s("05-create-with-a-form", "Create with a form", true, 25),
      s("06-update-and-delete", "Update and delete", true, 25),
      s("07-save-with-git", "Save your work with Git", false, 15),
    ],
  },
  {
    slug: "glow-closet",
    name: "Glow Closet",
    icon: "shirt",
    color: "#b794f4",
    tagline: "A wardrobe and outfit planner that knows what goes with what.",
    app: "closet",
    url_prefix: "/closet/",
    tier: "tier-1",
    outcomes: [
      "Connect data with one-to-many and many-to-many relationships",
      "Filter and search with query strings and Q objects",
      "Keep bad data out with validation and constraints",
      "Write views that stay small by moving logic into services",
    ],
    skills: ["data", "web", "quality"],
    stages: [
      s("01-categories-and-items", "Categories and items"),
      s("02-filter-and-search", "Filter and search"),
      s("03-outfits", "Outfits"),
      s("04-rules-your-data-follows", "Rules your data must follow"),
      s("05-pagination", "Pagination and ordering"),
      s("06-tidy-up", "Tidy up: Single Responsibility", true, 30),
    ],
  },
  {
    slug: "boba-bar",
    name: "Boba Bar",
    icon: "cup-soda",
    color: "#ffb38a",
    tagline: "A bubble-tea shop's menu and orders, as your first JSON API.",
    app: "boba",
    url_prefix: "/api/boba/",
    tier: "tier-1",
    outcomes: ["Design and build a JSON API by hand", "Use HTTP methods and status codes correctly", "Compute totals on the server and keep orders consistent"],
    skills: ["api", "web", "quality"],
    stages: [
      s("01-first-endpoint", "Your first JSON endpoint"),
      s("02-create-with-post", "Create with POST"),
      s("03-one-drink", "One drink, update, delete"),
      s("04-orders", "Orders with line items", true, 30),
      s("05-api-manners", "API design manners"),
      s("06-clean-api-code", "Clean API code", true, 30),
    ],
  },
  {
    slug: "moodboard",
    name: "Moodboard",
    icon: "image",
    color: "#f472b6",
    tagline: "A Pinterest-style moodboard where every board is hers.",
    app: "pins",
    url_prefix: "/pins/",
    tier: "tier-2",
    outcomes: ["Add sign-up, login and permissions", "Build APIs with Django REST Framework", "Write your own tests"],
    skills: ["api", "testing", "quality"],
    stages: [s("01-sign-up", "Sign up, log in, log out"), s("02-mine-not-yours", "Mine, not yours"), s("03-drf", "Django REST Framework")],
  },
  {
    slug: "bloom-salon",
    name: "Bloom Salon",
    icon: "calendar-heart",
    color: "#e84a8a",
    tagline: "A salon booking system that never double-books.",
    app: "salon",
    url_prefix: "/api/salon/",
    tier: "tier-3",
    outcomes: ["Design a booking system end to end", "Make writes safe with transactions and idempotency keys", "Model payments as a state machine"],
    skills: ["design", "data", "testing"],
    stages: [
      s("01-services-and-stylists", "Services and stylists"),
      s("02-slots", "Open slots"),
      s("03-book-it", "Book it, once", true, 30),
      s("04-no-double-booking", "No double booking", true, 35),
      s("05-idempotency", "Retries without repeats", true, 30),
      s("06-payments", "Payments as a state machine", true, 35),
      s("07-tests", "Tests that guard the money"),
      s("08-ship-it", "Ship it"),
    ],
  },
];

/** Stages in later projects the UI never sees (the rest of Moodboard, Plant Pal); they only make the meter maths realistic. */
export const HIDDEN_STAGE_COUNT = 3 + 6;

// ------------------------------------------------------------------ Midnight Bloom (dev fixtures)

const ultIntro = (story: string, build: string, stack: string) => `## The story

${story}

## What you will build

${build}

## The stack

${stack}

Every piece has a local twin that runs with no setup, and Bloom's checks use the local one. "Run it for real" at the end of each brief swaps in the real server with one setting.
`;

export const ULT_PROJECTS: MockProject[] = [
  {
    slug: "petal-pay",
    name: "Petal Pay",
    icon: "wallet",
    color: "#ff3d9a",
    tagline: "A wallet and payments ledger that never loses a paisa.",
    app: "pay",
    url_prefix: "/api/pay/",
    tier: "ultimate",
    outcomes: ["Build a double-entry ledger that always balances", "Make transfers idempotent with a Redis cache", "Publish events to Kafka through a transactional outbox", "Sign webhooks and reconcile every night"],
    skills: ["infra", "design", "data"],
    dependencies: ["redis>=5.2,<7", "fakeredis>=2.26,<3", "kafka-python>=2.0,<3"],
    intro: ultIntro(
      "Every fintech interview eventually asks: *what happens if the request is sent twice?* Petal Pay is your answer, in code.",
      "A wallet API at `/api/pay/`: accounts, a double-entry ledger, transfers with idempotency keys, Redis rate limiting, a Kafka event stream fed by a transactional outbox, fraud rules, signed webhooks and a reconciliation job.",
      "Redis (rate limits and the idempotency cache), Kafka (the event stream), Django transactions (the outbox).",
    ),
    stages: [s("01-ledger", "A ledger that always balances", true, 40), s("02-idempotent-transfers", "Transfers, exactly once", true, 45), s("03-rate-limits", "Rate limits with Redis", true, 35), s("04-outbox-kafka", "The outbox and Kafka", true, 50), s("05-fraud-rules", "Fraud rules", true, 35), s("06-webhooks-recon", "Signed webhooks and reconciliation", true, 45)],
  },
  {
    slug: "muse-ai",
    name: "Muse",
    icon: "bot",
    color: "#a77bff",
    tagline: "Your own AI agent harness, built on LangChain.",
    app: "muse",
    url_prefix: "/api/muse/",
    tier: "ultimate",
    outcomes: ["Put any chat model behind one interface", "Write an agent loop with tool calling", "Answer from your own documents with RAG", "Measure quality with evals, tracing and cost tracking"],
    skills: ["ai", "design", "testing"],
    dependencies: ["langchain-core>=0.3,<0.4", "langchain-openai>=0.3,<0.4", "langchain-ollama>=0.3,<0.4"],
    intro: ultIntro(
      "Every product team is adding AI, and few engineers can explain what happens between the prompt and the answer. You will.",
      "An agent harness at `/api/muse/`: chat models behind one interface (OpenAI or a local OpenChat through Ollama), prompt templates, tool calling with your own agent loop, RAG with embeddings and a vector store, guardrails, evals and tracing.",
      "LangChain chat models, embeddings and a vector store; your own agent loop; evals.",
    ),
    stages: [s("01-one-interface", "Any model, one interface", true, 40), s("02-prompt-templates", "Prompt templates", true, 30), s("03-agent-loop", "Tools and the agent loop", true, 50), s("04-rag", "RAG over your notes", true, 45), s("05-guardrails-evals", "Guardrails and evals", true, 40)],
  },
  {
    slug: "spotlight",
    name: "Spotlight",
    icon: "radio-tower",
    color: "#f2c66d",
    tagline: "Real-time creator analytics, live as it happens.",
    app: "spotlight",
    url_prefix: "/api/spotlight/",
    tier: "ultimate",
    outcomes: ["Rank trending creators with a Redis sorted set", "Move slow work to Celery workers", "Push live updates over WebSockets with Django Channels", "Ship it with Docker, docker-compose and GitHub Actions CI"],
    skills: ["infra", "tools", "design"],
    dependencies: ["redis>=5.2,<7", "fakeredis>=2.26,<3", "celery>=5.4,<6", "channels>=4.2,<5", "structlog>=24,<26"],
    intro: ultIntro(
      "Live dashboards are where caching, queues and WebSockets meet. Interviewers love to ask how you would build one.",
      "A creator analytics platform at `/api/spotlight/`: a trending leaderboard, cached stats, background workers, live updates over WebSockets, a Docker setup, a CI pipeline, structured logging and a metrics endpoint.",
      "Redis, Celery, Django Channels and WebSockets, Docker and docker-compose, GitHub Actions CI.",
    ),
    stages: [s("01-trending", "Trending with sorted sets", true, 40), s("02-cache", "Cache the hot stats", true, 30), s("03-workers", "Celery workers", true, 40), s("04-live", "Live over WebSockets", true, 50), s("05-docker-ci", "Docker and CI", false, 40), s("06-observability", "Logs and metrics", true, 30)],
  },
];

export const ULT_TIER = {
  key: "ultimate",
  order: 4,
  ultimate: true,
  name: "Standout Engineer",
  package: "15+ LPA",
  headline: "Your resume now has projects that make interviewers lean in.",
  unlocked_message:
    "A fintech ledger on Kafka and Redis, an AI agent harness with LangChain, and a real-time platform with Celery, WebSockets, Docker and CI. Most candidates list frameworks. You can open the file where you used each one and explain why. Put these at the top of your resume and aim high: 15+ LPA roles are now a fair target.",
  next_teaser: "",
};

export const ULTIMATE = {
  name: "Midnight Bloom",
  tagline: "The secret level. Three projects that make your resume impossible to ignore.",
  reveal:
    "You finished Bloom. Every page, every API, a booking system that never double-books. But there was always one more level, hidden for the engineers who made it this far. Welcome to Midnight Bloom: Kafka, Redis, AI agents, real-time systems. The projects interviewers ask about first.",
  levels: [
    { key: "moonflower", title: "Moonflower", at: 0, line: "You opened the secret level. Few people ever see it." },
    { key: "starlight", title: "Starlight", at: 35, line: "Streams, caches and agents: you speak the language of senior engineers." },
    { key: "supernova", title: "Supernova", at: 70, line: "Your resume now has projects most candidates only read about." },
    { key: "midnight-bloom", title: "Midnight Bloom", at: 100, line: "Every standout project shipped. Go get the offer you deserve." },
  ],
};

export const TIERS = [
  {
    key: "tier-1",
    order: 1,
    name: "Entry-level Software Engineer",
    package: "Entry-level SDE",
    headline: "You now have the skills of an entry-level software engineer.",
    unlocked_message:
      "You can build a full Django web app with a database, forms and a JSON API, and explain how the web works. That is the foundation every software engineering role is built on, and you now have it. Keep going: the next level makes you ready for 8 LPA product-company roles.",
    next_teaser: "Next, the 8 LPA level adds user accounts, security, real testing and clean architecture.",
  },
  {
    key: "tier-2",
    order: 2,
    name: "Product-ready",
    package: "8 LPA",
    headline: "You are ready for 8 LPA product-company roles.",
    unlocked_message:
      "Logins, permissions, Django REST Framework, tests you write yourself, fast queries and SOLID design. Product companies hire for this. One final project stands between you and 12 LPA.",
    next_teaser: "The final project, a real booking system, takes you to 12 LPA readiness.",
  },
  {
    key: "tier-3",
    order: 3,
    name: "Interview-ready engineer",
    package: "12 LPA",
    headline: "You are ready for 12 LPA entry-level roles at product companies.",
    unlocked_message:
      "You designed and built a booking system that never double-books, survives retries, models payments as a state machine and is covered by tests. You can walk an interviewer through every decision. Go get that offer.",
    next_teaser: "",
  },
];

export const LEVELS = [
  { key: "seedling", title: "Seedling", at: 0, line: "Every engineer starts here. You already know Python, so you are ahead." },
  { key: "sprout", title: "Sprout", at: 15, line: "Your first pages are live. You are officially building software." },
  { key: "bud", title: "Bud", at: 35, line: "Databases, forms and APIs. This is real engineer work." },
  { key: "blossom", title: "Blossom", at: 60, line: "Clean, tested, secure code. Interviewers notice this." },
  { key: "full-bloom", title: "Full Bloom", at: 100, line: "You built a production-style booking system. You are ready." },
];

export const SKILLS = [
  { key: "web", label: "Web & HTTP" },
  { key: "data", label: "Databases & ORM" },
  { key: "api", label: "REST APIs" },
  { key: "quality", label: "Clean code & SOLID" },
  { key: "testing", label: "Testing" },
  { key: "design", label: "System design" },
  { key: "tools", label: "Git & tools" },
];

export const PROMISE = {
  headline: "By the end of Bloom you will be able to...",
  outcomes: [
    "Build complete web applications with Python and Django, from an empty folder to a working site",
    "Design databases, write queries with the ORM, and keep data correct with constraints and transactions",
    "Build REST APIs that mobile and frontend teams can use, with Django REST Framework",
    "Add sign-up, login and permissions so users only see what is theirs",
    "Write automated tests and keep your code clean with SOLID and design principles",
    "Find and fix slow database queries, cache, log and run background jobs",
    "Design and build a booking system that never double-books, the classic interview problem",
    "Use Git, the terminal and AI tools the way working engineers do",
    "Explain every one of these confidently in a software engineering interview",
  ],
};

export const BADGES = [
  ["first-steps", "First steps", "You told Bloom why you are doing this."],
  ["studio-built", "Studio built", "Your own Django studio is set up."],
  ["first-green", "First green", "Your first stage passed its checks."],
  ["first-try", "First try", "A stage passed on its very first run."],
  ["no-hints", "Hint-free", "Five stages passed without opening a hint."],
  ["quiz-whiz", "Quiz whiz", "Ten quiz answers right in a row."],
  ["streak-3", "Three-day bloom", "Three days in a row."],
  ["streak-7", "Week in bloom", "Seven days in a row."],
  ["streak-30", "Month in bloom", "Thirty days in a row."],
  ["night-owl", "Night owl", "Learning between 10 pm and 4 am."],
  ["early-bird", "Early bird", "Learning between 5 and 8 am."],
  ["comeback-queen", "Comeback queen", "You came back after a break. That is the real skill."],
  ["clean-coder", "Clean coder", "Every clean-code stage passed."],
  ["project-petal-diary", "Petal Diary bloomed", "You finished Petal Diary."],
  ["project-glow-closet", "Glow Closet bloomed", "You finished Glow Closet."],
  ["project-boba-bar", "Boba Bar bloomed", "You finished Boba Bar."],
  ["project-moodboard", "Moodboard bloomed", "You finished Moodboard."],
  ["project-bloom-salon", "Bloom Salon bloomed", "You finished Bloom Salon."],
  ["tier-1", "Entry-level Software Engineer", "You now have the skills of an entry-level software engineer."],
  ["tier-2", "Product-ready", "Ready for 8 LPA roles."],
  ["tier-3", "Interview-ready", "Ready for 12 LPA roles."],
  ["dsa-first", "First pattern", "Your first DSA Daily problem solved."],
  ["dsa-streak-7", "Seven-day solver", "A DSA problem every day for a week."],
  ["dsa-25", "Twenty-five patterns", "25 NeetCode problems solved."],
  ["dsa-50", "Fifty patterns", "50 NeetCode problems solved."],
  ["dsa-all", "The whole list", "Every Easy and Medium problem solved."],
  ["midnight", "Midnight", "You unlocked Midnight Bloom."],
  ["project-petal-pay", "Petal Pay shipped", "You shipped Petal Pay."],
  ["project-muse-ai", "Muse shipped", "You shipped Muse."],
  ["project-spotlight", "Spotlight shipped", "You shipped Spotlight."],
  ["standout", "Standout", "All three standout projects shipped."],
] as const;

export const ULT_BADGES = ["midnight", "project-petal-pay", "project-muse-ai", "project-spotlight", "standout"];

export function introMd(p: MockProject) {
  if (p.intro) return `${p.intro}
## What you will be able to do

${p.outcomes.map((o) => `- ${o}`).join("\n")}
`;
  return `## The story

Your wardrobe is full, and still you stand in front of it every morning thinking *I have nothing to wear*. ${p.name} fixes that: every piece you own, sorted, searchable, and grouped into outfits you love. You are building the app you wish you had.

## What you will build

A small web app at \`${p.url_prefix}\` inside your studio. You will add categories, items with colours, outfits that combine items, and a search box that answers *"show me everything pink"*.

## What you will be able to do

${p.outcomes.map((o) => `- ${o}`).join("\n")}
`;
}

export function lessonMd() {
  return `## Why this matters

An outfit has many items: a top, a skirt, a pair of shoes. And one pink cardigan can be in *many* outfits. Neither side "owns" the other. This shape, **many-to-many**, is everywhere: students and courses, songs and playlists, pins and boards. Interviewers love it because it shows whether you understand how tables connect.

## The idea

A ForeignKey says *"each item belongs to one category"*. That is one column on the item table. Many-to-many cannot fit in one column, so the database adds a small **join table** in the middle: each row says *"this item is in this outfit"*.

\`\`\`mermaid
erDiagram
    OUTFIT ||--o{ OUTFIT_ITEMS : has
    ITEM ||--o{ OUTFIT_ITEMS : "appears in"
    OUTFIT {
        int id
        string name
    }
    ITEM {
        int id
        string colour
    }
\`\`\`

You never write that join table yourself. Django creates it from one line: \`items = models.ManyToManyField(Item)\`.

> [!TIP]
> Think of the join table as a guest list. The party (outfit) does not change and the guests (items) do not change; only the list of who is at which party does.

## See it in code

\`\`\`python
from django.db import models

class Song(models.Model):
    title = models.CharField(max_length=100)

class Playlist(models.Model):
    name = models.CharField(max_length=100)
    songs = models.ManyToManyField(Song, related_name="playlists")
\`\`\`

\`\`\`python
road_trip = Playlist.objects.create(name="Road trip")
road_trip.songs.add(song_a, song_b)      # two rows in the join table
song_a.playlists.all()                   # every playlist song_a is on
\`\`\`

| Method | What it does |
|---|---|
| \`add(x)\` | puts \`x\` on the list |
| \`remove(x)\` | takes \`x\` off the list |
| \`set([..])\` | replaces the whole list |

> [!NOTE]
> \`add()\` saves straight away. You do not call \`save()\` after it.

> [!WARNING]
> You can only \`add()\` to an object that is already saved: it needs an \`id\` before the join table can point at it.

## Clean code corner

Name the relation after what it *means*, not what it *is*.

\`\`\`python
# Before
things = models.ManyToManyField(Item)
# After
items = models.ManyToManyField(Item, related_name="outfits")
\`\`\`

> [!CLEAN]
> A good name saves a comment. \`item.outfits.all()\` reads like English.

## Interview corner

> [!INTERVIEW]
> "A many-to-many relationship is stored as a join table with two foreign keys; Django creates it for me from a ManyToManyField."

- How is a many-to-many relationship stored in a relational database?
- When would you add extra fields to the join table with \`through=\`?

## Remember

- [x] One outfit, many items; one item, many outfits
- [x] Django builds the join table for you
- [ ] Use \`add\`, \`remove\` and \`set\` to change the list
- [ ] Save before you add

> [!WIN]
> You just learned the relationship that half of all interview schema questions are about. ✿

<script>alert("raw html must not run")</script>
`;
}

export function briefMd(name: string, prefix: string) {
  return `## What you will build

An \`Outfit\` model that groups items you own, and a page that lists each outfit with its pieces. This is "${name}".

| Piece | Exactly |
|---|---|
| Model | \`closet.Outfit\` with \`name\` (CharField, 80) and \`items\` (ManyToManyField to \`Item\`, \`related_name="outfits"\`) |
| URL | \`${prefix}outfits/\`, name \`closet:outfits\` |
| Template | \`closet/outfits.html\` |

## Steps

1. In \`closet/models.py\`, add the \`Outfit\` model.
2. Save the shape of your data:

   \`\`\`sh
   uv run python manage.py makemigrations
   uv run python manage.py migrate
   \`\`\`
3. Register \`Outfit\` in \`closet/admin.py\` and make two outfits in the admin.
4. Add the view, the URL and the template. Open http://127.0.0.1:8000${prefix}outfits/ and you should see your outfits.

## Done when

- The \`Outfit\` model exists with \`name\` and \`items\`
- An item knows its outfits through \`item.outfits\`
- \`${prefix}outfits/\` lists every outfit and its items
- The page loads in under a second with 20 outfits

## Try it

Open the admin, create *Sunday brunch* with your pink cardigan and white sneakers, then visit the outfits page.

## If you get stuck

- **"no such table: closet_outfit_items"**: you forgot \`migrate\`.
- **Page is 404**: check the trailing slash and that \`closet.urls\` is included.
`;
}

export function recallMd() {
  return `## Remember

- A many-to-many relationship lives in a join table
- \`ManyToManyField\` goes on one side only; \`related_name\` names the other side
- \`add\`, \`remove\` and \`set\` change the list and save immediately

## Interview questions

<details><summary>How is many-to-many stored in SQL?</summary>

As a third table with two foreign keys, one to each side. Each row is one link. Django creates it automatically and names it \`app_model_field\`.

</details>

<details><summary>When do you use <code>through=</code>?</summary>

When the link itself has data, for example the date an item was added to an outfit. Then you write the join model yourself and point \`through=\` at it.

</details>

## Traps

- Adding to an unsaved object raises \`ValueError\`
- Forgetting \`migrate\` after adding the field
`;
}

export const QUIZ = [
  {
    q: "Where does Django store a many-to-many relationship?",
    options: ["In a text column on one of the two tables", "In a separate join table with two foreign keys", "In a JSON file next to the database", "In the model's Meta class"],
    answer: 1,
    why: "A relational database needs a third table: each row links one outfit to one item.",
  },
  {
    q: "You call outfit.items.add(cardigan). What else do you need to save it?",
    options: ["outfit.save()", "cardigan.save()", "Nothing, add() saves the link straight away", "Run makemigrations"],
    answer: 2,
    why: "add() writes the join-table row immediately.",
  },
  {
    q: "What does related_name=\"outfits\" give you?",
    options: ["A way to go from an item to its outfits: item.outfits.all()", "A new database column called outfits", "A second join table", "A URL name for the outfits page"],
    answer: 0,
    why: "related_name names the reverse side of the relation, so you can walk from item to outfits.",
  },
];

export const HINTS = {
  nudge: "Which side of the relationship should the ManyToManyField live on, and what should the reverse side be called?",
  approach:
    "Put the field on Outfit pointing at Item with related_name=\"outfits\". Run makemigrations and migrate. Then a list view that fetches all outfits, and a template that loops over outfit.items.all.",
  almost: `class Outfit(models.Model):
    name = models.CharField(max_length=___)
    items = models.ManyToManyField(___, related_name="___")

    def __str__(self) -> str:
        return ___`,
};

export const DONE_WHEN_GIT = [
  "I ran git init in my studio folder",
  "I made my first commit with a clear message",
  "git log shows my commit",
  "I can explain what a commit is in one sentence",
];
