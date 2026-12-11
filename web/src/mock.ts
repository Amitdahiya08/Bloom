/**
 * Dev-only mock of the Bloom API (docs/SPEC.md section 7), so the UI can be built
 * and screenshotted without the Python server. Enabled with `npm run dev:mock`
 * (VITE_MOCK=1) or automatically in dev when /api/health does not answer.
 *
 * Scenarios: add `?mock=fresh|mid|comeback|nearly|finale|ultimate` to any URL to reset to one.
 * `finale`: one stage of Bloom Salon left; passing it reaches tier-3 and plays the Midnight Bloom reveal.
 * `ultimate`: Midnight Bloom unlocked, Petal Pay under way, ~30 DSA problems solved.
 * Run outcome: `?mockrun=auto|pass|fail|setup|check|migrations|crash`.
 */
import { ApiError, type Badge, type DsaOverview, type DsaProblem, type DsaToday, type Journey, type ProjectDetail, type Reward, type RunResult, type StageDetail, type State, type QuizAnswerState, type TestResult, type UltimateState } from "./api.ts";
import { BADGES, DONE_WHEN_GIT, HIDDEN_STAGE_COUNT, HINTS, LEVELS, PROJECTS, PROMISE, QUIZ, SKILLS, TIERS, ULTIMATE, ULT_BADGES, ULT_PROJECTS, ULT_TIER, briefMd, introMd, lessonMd, recallMd, type MockProject } from "./mockContent.ts";
import { DSA_NOTES, DSA_PROBLEMS } from "./mockDsa.ts";

const KEY = "bloom-mock-v3";
const ALL_PROJECTS = [...PROJECTS, ...ULT_PROJECTS];
const CLASSIC = new Set(PROJECTS.map((p) => p.slug));

interface DsaWorld {
  solved: Record<string, { day: string; minutes: number | null; note: string | null }>;
  today: { day: string; slug: string; swapped: boolean } | null;
  streak: { current: number; best: number };
}

interface StageProg {
  lesson: boolean;
  quiz: (QuizAnswerState | null)[];
  build: boolean;
  recall: boolean;
  hints: string[];
  attempts: number;
  checklist: boolean[];
  lastRun: RunResult | null;
}
interface World {
  scenario: string;
  learner: State["learner"];
  settings: State["settings"];
  workspace: { exists: boolean; ready: boolean };
  xp: number;
  todayXp: number;
  streak: { current: number; best: number; shields: number };
  lastActiveDaysAgo: number;
  stages: Record<string, StageProg>;
  started: string[];
  complete: string[];
  badges: Record<string, string>;
  history: { day: string; percent: number }[];
  site: boolean;
  runMode: string;
  quizRun: number;
  /** The classic stages the mock never shows (rest of Moodboard, Plant Pal) count as passed. */
  hiddenDone: boolean;
  /** Midnight Bloom unlocked. */
  ultimate: boolean;
  previewUlt?: boolean;
  dsa: DsaWorld;
}

const ALL_STAGES = PROJECTS.reduce((n, p) => n + p.stages.length, 0) + HIDDEN_STAGE_COUNT;
const day = (offset = 0) => {
  const d = new Date();
  d.setDate(d.getDate() - offset);
  return d.toISOString().slice(0, 10);
};
const blank = (): StageProg => ({ lesson: false, quiz: [null, null, null], build: false, recall: false, hints: [], attempts: 0, checklist: [false, false, false, false], lastRun: null });
const doneStage = (): StageProg => ({
  ...blank(),
  lesson: true,
  quiz: QUIZ.map((q) => ({ answer: q.answer, correct: true, right: q.answer, why: q.why })),
  build: true,
  recall: true,
  attempts: 1,
  checklist: [true, true, true, true],
});

function scenario(name: string): World {
  const w: World = {
    scenario: name,
    learner: null,
    settings: { theme: "system", workspace_path: "~/bloom-studio", sound: true, ai: "chatgpt" },
    workspace: { exists: false, ready: false },
    xp: 0,
    todayXp: 0,
    streak: { current: 0, best: 0, shields: 0 },
    lastActiveDaysAgo: 0,
    stages: {},
    started: [],
    complete: [],
    badges: {},
    history: [],
    site: false,
    runMode: "auto",
    quizRun: 0,
    hiddenDone: false,
    ultimate: false,
    dsa: { solved: {}, today: null, streak: { current: 0, best: 0 } },
  };
  if (name === "fresh") return w;
  w.learner = {
    name: "Ananya",
    why: "I want a job where I build things people use, and I want to earn enough to help my parents. I am done waiting for someone to give me permission.",
    target_package: "8 LPA",
    daily_goal_xp: 60,
    created_at: day(23),
  };
  w.workspace = { exists: true, ready: true };
  w.settings.workspace_path = "/Users/ananya/bloom-studio";
  w.badges = { "first-steps": day(23), "studio-built": day(23), "first-green": day(22), "first-try": day(20), "streak-3": day(18), "night-owl": day(9), "project-petal-diary": day(6) };
  const diary = PROJECTS[0]!;
  const closet = PROJECTS[1]!;
  for (const st of diary.stages) w.stages[`${diary.slug}/${st.slug}`] = doneStage();
  w.started = [diary.slug, closet.slug];
  w.complete = [diary.slug];
  w.stages[`${closet.slug}/${closet.stages[0]!.slug}`] = doneStage();
  w.stages[`${closet.slug}/${closet.stages[1]!.slug}`] = doneStage();
  w.stages[`${closet.slug}/${closet.stages[2]!.slug}`] = { ...blank(), lesson: true, quiz: [{ answer: 1, correct: true, right: 1, why: QUIZ[0]!.why }, null, null] };
  w.xp = 2240;
  w.todayXp = 25;
  w.streak = { current: 5, best: 9, shields: 1 };
  if (name === "comeback") {
    w.lastActiveDaysAgo = 4;
    w.todayXp = 0;
    w.streak = { current: 0, best: 9, shields: 0 };
  }
  if (name === "nearly") {
    for (const st of closet.stages) w.stages[`${closet.slug}/${st.slug}`] = doneStage();
    const boba = PROJECTS[2]!;
    for (const st of boba.stages) w.stages[`${boba.slug}/${st.slug}`] = doneStage();
    const last = boba.stages[boba.stages.length - 1]!;
    w.stages[`${boba.slug}/${last.slug}`] = { ...doneStage(), build: false, recall: false, attempts: 0 };
    w.started = [diary.slug, closet.slug, boba.slug];
    w.complete = [diary.slug, closet.slug];
    w.xp = 4810;
    w.runMode = "pass";
  }
  if (name === "finale" || name === "ultimate") {
    w.learner!.target_package = "12 LPA";
    for (const p of PROJECTS) for (const st of p.stages) w.stages[`${p.slug}/${st.slug}`] = doneStage();
    w.started = PROJECTS.map((p) => p.slug);
    w.complete = PROJECTS.map((p) => p.slug);
    w.hiddenDone = true;
    w.xp = 16_420;
    w.streak = { current: 12, best: 21, shields: 2 };
    for (const k of ["streak-7", "no-hints", "quiz-whiz", "clean-coder", "project-glow-closet", "project-boba-bar", "project-moodboard", "tier-1", "tier-2"]) w.badges[k] = day(30);
    seedDsa(w, name === "ultimate" ? 31 : 12, name === "ultimate" ? 6 : 3);
  }
  if (name === "finale") {
    const salon = PROJECTS.find((p) => p.slug === "bloom-salon")!;
    const last = salon.stages[salon.stages.length - 1]!;
    w.stages[`${salon.slug}/${last.slug}`] = { ...doneStage(), build: false, recall: false, attempts: 0 };
    w.complete = w.complete.filter((x) => x !== salon.slug);
    w.runMode = "pass";
  }
  if (name === "ultimate") {
    w.ultimate = true;
    w.xp = 19_870;
    w.badges["tier-3"] = day(9);
    w.badges["project-bloom-salon"] = day(9);
    w.badges.midnight = day(9);
    const [pay, muse] = ULT_PROJECTS;
    w.started.push(pay!.slug, muse!.slug);
    w.stages[`${pay!.slug}/${pay!.stages[0]!.slug}`] = doneStage();
    w.stages[`${pay!.slug}/${pay!.stages[1]!.slug}`] = doneStage();
    w.stages[`${pay!.slug}/${pay!.stages[2]!.slug}`] = { ...blank(), lesson: true };
    w.stages[`${muse!.slug}/${muse!.stages[0]!.slug}`] = { ...blank(), lesson: true, quiz: QUIZ.map((q) => ({ answer: q.answer, correct: true, right: q.answer, why: q.why })) };
    w.runMode = "auto";
  }
  if (name === "mid") seedDsa(w, 8, 2);
  // A believable meter history: small steps up over three weeks.
  const target = meterPercent(w);
  for (let i = 22; i >= 0; i--) {
    const p = Math.round((3 + ((target - 3) * (22 - i)) / 22 + (i % 4 === 0 ? -1 : 0)) * 10) / 10;
    if (i % 3 !== 1) w.history.push({ day: day(i), percent: Math.max(3, Math.min(target, p)) });
  }
  return w;
}

let world: World = load();
let createStartedAt = 0;

function load(): World {
  const params = new URLSearchParams(location.search);
  const wanted = params.get("mock");
  let w: World | null = null;
  if (!wanted) {
    try {
      const raw = localStorage.getItem(KEY);
      if (raw) w = JSON.parse(raw) as World;
    } catch {
      /* ignore */
    }
  }
  w ??= scenario(wanted ?? "mid");
  w.dsa ??= { solved: {}, today: null, streak: { current: 0, best: 0 } };
  w.hiddenDone ??= false;
  w.ultimate ??= false;
  const run = params.get("mockrun");
  if (run) w.runMode = run;
  return w;
}
function save() {
  try {
    localStorage.setItem(KEY, JSON.stringify(world));
  } catch {
    /* ignore */
  }
}

// ------------------------------------------------------------------ derived

const prog = (p: string, s: string) => (world.stages[`${p}/${s}`] ??= blank());
const passedCount = () => Object.values(world.stages).filter((s) => s.build).length;
/** The engineer meter ignores Midnight Bloom projects (ULTIMATE.md 4). */
function meterPercent(w: World = world) {
  if (!w.workspace.ready) return 0;
  const passed = Object.entries(w.stages).filter(([k, s]) => s.build && CLASSIC.has(k.split("/")[0]!)).length + (w.hiddenDone ? HIDDEN_STAGE_COUNT : 0);
  return Math.min(100, Math.round((3 + (passed / ALL_STAGES) * 97) * 10) / 10);
}
function tierPercent(tier: string) {
  const ps = PROJECTS.filter((p) => p.tier === tier);
  const hidden = tier === "tier-2" ? HIDDEN_STAGE_COUNT : 0;
  const total = ps.reduce((n, p) => n + p.stages.length, 0) + hidden;
  const done = ps.reduce((n, p) => n + p.stages.filter((s) => world.stages[`${p.slug}/${s.slug}`]?.build).length, 0) + (world.hiddenDone ? hidden : 0);
  return Math.round((done / total) * 100);
}
const ultProjectPct = (p: MockProject) => Math.round((p.stages.filter((s) => world.stages[`${p.slug}/${s.slug}`]?.build).length / p.stages.length) * 100);
function ultimateState(): UltimateState | null {
  if (!world.ultimate) return null;
  const total = ULT_PROJECTS.reduce((n, p) => n + p.stages.length, 0);
  const done = ULT_PROJECTS.reduce((n, p) => n + p.stages.filter((s) => world.stages[`${p.slug}/${s.slug}`]?.build).length, 0);
  const percent = Math.round((done / total) * 1000) / 10;
  const lv = [...ULTIMATE.levels].reverse().find((l) => l.at <= percent) ?? ULTIMATE.levels[0]!;
  const nx = ULTIMATE.levels.find((l) => l.at > percent) ?? null;
  return {
    name: ULTIMATE.name,
    tagline: ULTIMATE.tagline,
    percent,
    level: { key: lv.key, title: lv.title, line: lv.line, next: nx ? { title: nx.title, at: nx.at } : null },
    projects: ULT_PROJECTS.map((p) => ({ slug: p.slug, name: p.name, status: world.complete.includes(p.slug) ? "complete" : world.started.includes(p.slug) ? "started" : "available", percent: ultProjectPct(p) })),
    complete: ULT_PROJECTS.every((p) => world.complete.includes(p.slug)),
  };
}
const mode = (): "classic" | "ultimate" => (world.ultimate && (world.settings.look ?? "auto") === "auto" ? "ultimate" : "classic");
const levelFor = (pct: number) => [...LEVELS].reverse().find((l) => l.at <= pct) ?? LEVELS[0]!;
const currentTier = () => TIERS.find((t) => tierPercent(t.key) < 100) ?? TIERS[2]!;

function skills() {
  const passed = passedCount();
  const shape: Record<string, number> = { web: 2.2, data: 2.4, api: 0.6, quality: 0.8, testing: 0.3, design: 0.15, tools: 1.6 };
  return SKILLS.map((s) => ({ ...s, percent: Math.min(100, Math.round((passed / ALL_STAGES) * 100 * (shape[s.key] ?? 1))) }));
}

function nextAction(): State["next_action"] {
  if (!world.learner) return { kind: "welcome", project: null, stage: null, label: "Say hello to Bloom" };
  if (!world.workspace.ready) return { kind: "create-workspace", project: null, stage: null, label: "Create my studio" };
  for (const p of PROJECTS) {
    if (world.complete.includes(p.slug)) continue;
    if (!world.started.includes(p.slug)) return { kind: "start-project", project: p.slug, stage: null, label: `Start ${p.name}` };
    for (const st of p.stages) {
      const g = prog(p.slug, st.slug);
      if (!g.lesson) return { kind: "lesson", project: p.slug, stage: st.slug, label: `Learn: ${st.name}` };
      if (g.quiz.some((q) => !q)) return { kind: "quiz", project: p.slug, stage: st.slug, label: `Quick quiz: ${st.name}` };
      if (!g.build) return { kind: "build", project: p.slug, stage: st.slug, label: `Build: ${st.name}` };
      if (!g.recall) return { kind: "recall", project: p.slug, stage: st.slug, label: `Lock it in: ${st.name}` };
    }
  }
  if (world.ultimate) {
    const order = [...ULT_PROJECTS.filter((p) => world.started.includes(p.slug) && !world.complete.includes(p.slug)), ...ULT_PROJECTS.filter((p) => !world.started.includes(p.slug))];
    for (const p of order) {
      if (!world.started.includes(p.slug)) return { kind: "start-project", project: p.slug, stage: null, label: `Launch ${p.name}` };
      for (const st of p.stages) {
        const g = prog(p.slug, st.slug);
        if (!g.lesson) return { kind: "lesson", project: p.slug, stage: st.slug, label: `Briefing: ${st.name}` };
        if (g.quiz.some((q) => !q)) return { kind: "quiz", project: p.slug, stage: st.slug, label: `Systems check: ${st.name}` };
        if (!g.build) return { kind: "build", project: p.slug, stage: st.slug, label: `Ship: ${st.name}` };
        if (!g.recall) return { kind: "recall", project: p.slug, stage: st.slug, label: `Debrief: ${st.name}` };
      }
    }
    return { kind: "celebrate", project: "ultimate", stage: null, label: "Celebrate" };
  }
  return { kind: "celebrate", project: "tier-3", stage: null, label: "Celebrate" };
}

function state(): State {
  const pct = meterPercent();
  const lvl = levelFor(pct);
  const nextLvl = LEVELS.find((l) => l.at > pct) ?? null;
  const tier = currentTier();
  const last = (() => {
    for (const p of [...PROJECTS].reverse())
      for (const st of [...p.stages].reverse()) if (world.stages[`${p.slug}/${st.slug}`]?.build) return { project: p.slug, stage: st.slug, name: st.name };
    return null;
  })();
  return {
    learner: world.learner,
    settings: world.settings,
    workspace: { path: world.settings.workspace_path, exists: world.workspace.exists, ready: world.workspace.ready, python_ok: world.workspace.ready },
    xp: world.xp,
    level: { key: lvl.key, title: lvl.title, line: lvl.line, next: nextLvl ? { title: nextLvl.title, at: nextLvl.at } : null },
    meter: { percent: pct, skills: skills(), tier: world.workspace.ready ? { key: tier.key, name: tier.name, package: tier.package, percent: tierPercent(tier.key) } : null },
    streak: { ...world.streak, today_done: world.todayXp > 0 },
    today: { xp: world.todayXp, goal: world.learner?.daily_goal_xp ?? 60, met: world.todayXp >= (world.learner?.daily_goal_xp ?? 60) },
    comeback: world.lastActiveDaysAgo >= 3,
    next_action: nextAction(),
    site: { running: world.site, url: world.site ? "http://127.0.0.1:8000" : null },
    stats: { stages_passed: passedCount(), projects_complete: world.complete.length, quiz_correct: 41 },
    warmup: world.lastActiveDaysAgo >= 3 && last ? last : null,
    mode: mode(),
    ultimate: ultimateState(),
    dsa: world.learner ? (() => {
      const o = dsaOverview();
      return { today_title: o.today?.title ?? null, today_done: o.stats.today_done, solved: o.stats.solved, streak: o.stats.streak };
    })() : null,
  };
}

// ------------------------------------------------------------------ DSA Daily

function seedDsa(w: World, count: number, streak: number) {
  const list = DSA_PROBLEMS.slice(0, count);
  list.forEach((p, i) => {
    // The newest `streak` solves sit on consecutive days ending yesterday; older ones are spread out.
    const back = count - 1 - i;
    const off = back < streak ? back + 1 : streak + 1 + Math.floor((back - streak) * 0.8);
    w.dsa.solved[p.slug] = { day: day(off), minutes: 12 + ((i * 7) % 30), note: i % 3 === 0 ? null : DSA_NOTES[i % DSA_NOTES.length]! };
  });
  w.dsa.streak = { current: streak, best: Math.max(streak, 9) };
  w.badges["dsa-first"] = day(count);
  if (count >= 25) w.badges["dsa-25"] = day(3);
}
function dsaToday(): DsaToday | null {
  const d = world.dsa;
  if (!d.today || d.today.day !== day(0)) {
    const next = DSA_PROBLEMS.find((p) => !d.solved[p.slug]);
    d.today = next ? { day: day(0), slug: next.slug, swapped: false } : null;
  }
  if (!d.today) return null;
  const p = DSA_PROBLEMS.find((x) => x.slug === d.today!.slug)!;
  return { slug: p.slug, title: p.title, difficulty: p.difficulty, category: p.category, url: p.url, solved: !!d.solved[p.slug], swapped: d.today.swapped };
}
function dsaOverview(): DsaOverview {
  const d = world.dsa;
  const solved = DSA_PROBLEMS.filter((p) => d.solved[p.slug]);
  const cats = [...new Set(DSA_PROBLEMS.map((p) => p.category))];
  return {
    today: dsaToday(),
    stats: { solved: solved.length, easy: solved.filter((p) => p.difficulty === "Easy").length, medium: solved.filter((p) => p.difficulty === "Medium").length, streak: { ...d.streak }, today_done: Object.values(d.solved).some((x) => x.day === day(0)) },
    categories: cats.map((name) => ({ name, solved: solved.filter((p) => p.category === name).length, total: DSA_PROBLEMS.filter((p) => p.category === name).length })),
    recent: solved
      .map((p) => ({ slug: p.slug, title: p.title, difficulty: p.difficulty, ...d.solved[p.slug]! }))
      .sort((a, b) => b.day.localeCompare(a.day))
      .slice(0, 8),
  };
}
function dsaProblems(): DsaProblem[] {
  return DSA_PROBLEMS.map((p) => ({ ...p, solved_at: world.dsa.solved[p.slug]?.day ?? null }));
}
function dsaSolve(body: Record<string, unknown>) {
  const slug = String(body.slug ?? "");
  const p = DSA_PROBLEMS.find((x) => x.slug === slug);
  if (!p) throw new ApiError(404, "That problem is not on the list.", null);
  const d = world.dsa;
  if (d.solved[slug]) throw new ApiError(409, "You already marked this one solved.", null);
  const today = dsaToday();
  const firstToday = !Object.values(d.solved).some((x) => x.day === day(0));
  if (firstToday) {
    const yesterday = Object.values(d.solved).some((x) => x.day === day(1));
    d.streak.current = yesterday ? d.streak.current + 1 : 1;
    d.streak.best = Math.max(d.streak.best, d.streak.current);
  }
  const minutes = typeof body.minutes === "number" ? body.minutes : null;
  const note = typeof body.note === "string" && body.note.trim() ? body.note.trim() : null;
  d.solved[slug] = { day: day(0), minutes, note };
  const n = Object.keys(d.solved).length;
  const badges = ["dsa-first"];
  if (d.streak.current >= 7) badges.push("dsa-streak-7");
  if (n >= 25) badges.push("dsa-25");
  if (n >= 50) badges.push("dsa-50");
  if (n >= DSA_PROBLEMS.length) badges.push("dsa-all");
  const r = award(today?.slug === slug ? 40 : 25, { badges });
  return { ...r, dsa: dsaOverview() };
}
function dsaSwap() {
  const t = dsaToday();
  if (!t) throw new ApiError(409, "Every problem is solved.", null);
  if (t.swapped) throw new ApiError(409, "You already swapped today's problem.", "A fresh one comes tomorrow.");
  if (t.solved) throw new ApiError(409, "Today's problem is already solved.", null);
  const idx = DSA_PROBLEMS.findIndex((p) => p.slug === t.slug);
  const next = DSA_PROBLEMS.slice(idx + 1).find((p) => !world.dsa.solved[p.slug]) ?? DSA_PROBLEMS.find((p) => !world.dsa.solved[p.slug] && p.slug !== t.slug);
  if (!next) throw new ApiError(409, "There is no other problem to swap to.", null);
  world.dsa.today = { day: day(0), slug: next.slug, swapped: true };
  return { today: dsaToday() };
}

// ------------------------------------------------------------------ rewards

function award(xp: number, extra: Partial<Pick<Reward, "project_complete">> & { badges?: string[] } = {}): Reward {
  const beforePct = meterPercent();
  const beforeLevel = levelFor(beforePct).key;
  const goal = world.learner?.daily_goal_xp ?? 60;
  const wasMet = world.todayXp >= goal;
  if (world.todayXp === 0 && xp > 0) {
    world.streak.current += 1;
    world.streak.best = Math.max(world.streak.best, world.streak.current);
    if (world.lastActiveDaysAgo >= 3) extra.badges = [...(extra.badges ?? []), "comeback-queen"];
    world.lastActiveDaysAgo = 0;
  }
  world.xp += xp;
  world.todayXp += xp;
  if (world.streak.current >= 3) extra.badges = [...(extra.badges ?? []), "streak-3"];
  const badges = (extra.badges ?? [])
    .filter((k) => !world.badges[k] && BADGES.some((x) => x[0] === k))
    .map((k) => {
      world.badges[k] = new Date().toISOString();
      const b = BADGES.find((x) => x[0] === k)!;
      return { key: k, title: b[1], description: b[2] };
    });
  const lvl = levelFor(meterPercent());
  const pct = meterPercent();
  if (pct !== beforePct) {
    const today = day(0);
    const h = world.history.find((x) => x.day === today);
    if (h) h.percent = pct;
    else world.history.push({ day: today, percent: pct });
  }
  return {
    xp,
    total_xp: world.xp,
    badges,
    level_up: lvl.key !== beforeLevel ? { key: lvl.key, title: lvl.title, line: lvl.line } : null,
    tier_up: null,
    project_complete: extra.project_complete ?? null,
    streak: { ...world.streak },
    goal_met_now: !wasMet && world.todayXp >= goal,
  };
}

// ------------------------------------------------------------------ views

function journey(): Journey {
  const visible: MockProject[] = PROJECTS.filter((p) => world.started.includes(p.slug) || world.complete.includes(p.slug));
  if (world.ultimate) visible.push(...ULT_PROJECTS);
  const nextProj = PROJECTS.find((p) => !world.started.includes(p.slug));
  const current = visible.find((p) => !world.complete.includes(p.slug)) ?? visible[visible.length - 1];
  return {
    tiers: [
      ...TIERS.map((t) => ({ ...t, percent: tierPercent(t.key), reached: tierPercent(t.key) >= 100 })),
      ...(world.ultimate ? [{ ...ULT_TIER, percent: ultimateState()!.percent, reached: ultimateState()!.complete }] : []),
    ],
    ultimate: world.ultimate ? ULTIMATE : null,
    projects: visible.map((p) => ({
      slug: p.slug,
      name: p.name,
      icon: p.icon,
      color: p.color,
      tagline: p.tagline,
      tier: p.tier,
      status: world.complete.includes(p.slug) ? "complete" : world.started.includes(p.slug) ? "started" : "available",
      percent: Math.round((p.stages.filter((s) => world.stages[`${p.slug}/${s.slug}`]?.build).length / p.stages.length) * 100),
    })),
    teaser: nextProj && !world.ultimate ? { teaser: true, hint: current ? `A new project blooms when you finish ${current.name}` : "Your first project is waiting", tier: nextProj.tier } : null,
    promise: PROMISE,
    levels: LEVELS,
  };
}

function findProject(slug: string): MockProject {
  const p = ALL_PROJECTS.find((x) => x.slug === slug);
  if (!p) throw new ApiError(404, "That project does not exist.", "Go back to your journey.");
  const unlocked = world.started.includes(slug) || nextAction().project === slug || (world.ultimate && p.tier === "ultimate");
  if (!unlocked) throw new ApiError(403, "This project is still a bud.", "Finish your current project and it will bloom.");
  return p;
}

function project(slug: string): ProjectDetail {
  const p = findProject(slug);
  const started = world.started.includes(slug);
  const stages: ProjectDetail["stages"] = [];
  let shownLocked = false;
  for (const st of p.stages) {
    const g = world.stages[`${slug}/${st.slug}`];
    const prevPassed = stages.length === 0 || stages[stages.length - 1]!.status === "done";
    if (g?.build) stages.push({ slug: st.slug, name: st.name, graded: st.graded, status: "done", steps: steps(g), build_minutes: st.build_minutes, minutes: 6 });
    else if (prevPassed && started) stages.push({ slug: st.slug, name: st.name, graded: st.graded, status: "current", steps: steps(g ?? blank()), build_minutes: st.build_minutes, minutes: 6 });
    else if (!shownLocked) {
      stages.push({ slug: st.slug, name: st.name, status: "locked", locked: true });
      shownLocked = true;
    }
    if (shownLocked) break;
  }
  return {
    slug,
    name: p.name,
    icon: p.icon,
    color: p.color,
    tagline: p.tagline,
    app: p.app,
    url_prefix: p.url_prefix,
    outcomes: p.outcomes,
    skills: p.skills,
    intro_md: introMd(p),
    started,
    complete: world.complete.includes(slug),
    percent: Math.round((p.stages.filter((s) => world.stages[`${slug}/${s.slug}`]?.build).length / p.stages.length) * 100),
    stages,
    tier: p.tier,
    dependencies: p.dependencies,
  };
}
const steps = (g: StageProg) => ({
  lesson: g.lesson ? "done" : "todo",
  quiz: g.quiz.every(Boolean) ? "done" : "todo",
  build: g.build ? "done" : "todo",
  recall: g.recall ? "done" : "todo",
}) as const;

function stageOf(slug: string, stage: string) {
  const p = findProject(slug);
  const idx = p.stages.findIndex((s) => s.slug === stage);
  if (idx < 0) throw new ApiError(404, "That stage does not exist.", "Open the project page.");
  if (idx > 0 && !world.stages[`${slug}/${p.stages[idx - 1]!.slug}`]?.build) throw new ApiError(403, "This stage is still locked.", "Pass the stage before it first.");
  return { p, st: p.stages[idx]!, idx };
}

function stage(slug: string, stageSlug: string): StageDetail {
  const { p, st, idx } = stageOf(slug, stageSlug);
  const g = prog(slug, stageSlug);
  const prev = p.stages[idx - 1];
  const next = p.stages[idx + 1];
  return {
    slug: st.slug,
    name: st.name,
    graded: st.graded,
    project: { slug: p.slug, name: p.name, app: p.app, url_prefix: p.url_prefix, color: p.color, icon: p.icon },
    lesson: { title: st.name, summary: "One outfit, many items, and one item in many outfits: the relationship behind half of all schema questions.", minutes: 6, md: lessonMd() },
    quiz: QUIZ.map(({ q, options }) => ({ q, options })),
    quiz_state: g.quiz,
    brief_md: briefMd(st.name, p.url_prefix),
    done_when: st.graded ? [] : DONE_WHEN_GIT,
    checklist: st.graded ? undefined : g.checklist,
    hints_revealed: Object.fromEntries(g.hints.map((h) => [h, HINTS[h as keyof typeof HINTS]])),
    recall_md: recallMd(),
    status: steps(g),
    last_run: g.lastRun,
    prev: prev ? { slug: prev.slug, name: prev.name } : null,
    next: next ? { slug: next.slug, name: next.name, locked: !g.build } : null,
  };
}

function runResult(p: MockProject, idx: number, attempt: number): RunResult {
  let mode = world.runMode;
  if (mode === "auto") mode = attempt === 0 ? "fail" : "pass";
  const t0 = performance.now();
  const tests: TestResult[] = [];
  const titles = ["The page loads at the right address", "The model has the fields the brief asks for", "Each item knows its outfits", "The page lists every outfit"];
  for (let i = 0; i <= idx; i++) {
    const st = p.stages[i]!;
    const n = i === idx ? 4 : 2;
    for (let k = 0; k < n; k++) {
      const failing = mode === "fail" && i === idx && k === 2;
      tests.push({
        stage: st.slug,
        id: `test_0${k + 1}`,
        title: i === idx ? titles[k]! : `${st.name}: check ${k + 1} still works`,
        status: failing ? "fail" : "pass",
        message: failing ? "item.outfits did not work. Check that the ManyToManyField has related_name=\"outfits\", then run makemigrations and migrate." : "",
        details: failing
          ? 'Traceback (most recent call last):\n  File "closet/tests/test_stage.py", line 41, in test_03_reverse\n    item.outfits.all()\nAttributeError: \'Item\' object has no attribute \'outfits\''
          : undefined,
        duration_ms: 3 + k,
      });
    }
  }
  const phaseFail = ["setup", "check", "migrations", "crash"].includes(mode);
  const msgs: Record<string, [string, string]> = {
    setup: ["Your studio's Python environment could not start.", "uv: error: Failed to download Python 3.13 (network unreachable)"],
    check: ["Django found a problem before any check could run.", "SystemCheckError: System check identified some issues:\nERRORS:\ncloset.Outfit.items: (fields.E300) Field defines a relation with model 'Itme', which is either not installed, or is abstract."],
    migrations: ["Your models changed but the migration files did not.", "Migrations for 'closet':\n  closet/migrations/0004_outfit.py\n    - Create model Outfit"],
    crash: ["The checker stopped unexpectedly.", "Killed: 9"],
  };
  const pass = tests.filter((t) => t.status === "pass").length;
  const fail = tests.length - pass;
  return {
    ok: mode === "pass",
    phase: mode === "pass" ? null : phaseFail ? (mode as RunResult["phase"]) : "tests",
    message: mode === "pass" ? "Every check passed." : phaseFail ? msgs[mode]![0] : "One check needs a little more love.",
    details: phaseFail ? msgs[mode]![1] : undefined,
    tests: phaseFail ? [] : tests,
    summary: phaseFail ? { pass: 0, fail: 0, error: 0, skip: 0 } : { pass, fail, error: 0, skip: 0 },
    duration_ms: Math.round(812 + (performance.now() - t0)),
    output: "Found 12 test(s).\nCreating test database for alias 'default'...\nSystem check identified no issues (0 silenced).",
    at: new Date().toISOString(),
  };
}

function passStage(p: MockProject, idx: number, firstTry: boolean, noHints: boolean, base: number): Reward {
  const st = p.stages[idx]!;
  const g = prog(p.slug, st.slug);
  const tierBefore = TIERS.filter((t) => tierPercent(t.key) >= 100).length;
  g.build = true;
  const badges: string[] = ["first-green"];
  if (firstTry) badges.push("first-try");
  let xp = base + (firstTry ? 30 : 0) + (noHints ? 20 : 0);
  let project_complete: Reward["project_complete"] = null;
  if (idx === p.stages.length - 1) {
    world.complete.push(p.slug);
    project_complete = { slug: p.slug, name: p.name };
    badges.push(`project-${p.slug}`);
    xp += 250;
  }
  const ultBefore = ultimateState()?.complete ?? false;
  const r = award(xp, { project_complete, badges });
  const u = ultimateState();
  if (u?.complete && !ultBefore) {
    world.xp += 500;
    r.xp += 500;
    r.total_xp = world.xp;
    r.tier_up = { key: ULT_TIER.key, name: ULT_TIER.name, package: ULT_TIER.package, headline: ULT_TIER.headline, unlocked_message: ULT_TIER.unlocked_message };
    for (const k of ["standout", "ultimate"]) world.badges[k] = new Date().toISOString();
    r.badges.push({ key: "standout", title: "Standout", description: "All three standout projects shipped." });
  }
  const reached = TIERS.filter((t) => tierPercent(t.key) >= 100);
  if (reached.length > tierBefore) {
    const t = reached[reached.length - 1]!;
    world.xp += 500;
    r.xp += 500;
    r.total_xp = world.xp;
    r.tier_up = { key: t.key, name: t.name, package: t.package, headline: t.headline, unlocked_message: t.unlocked_message };
    world.badges[t.key] = new Date().toISOString();
    r.badges.push({ key: t.key, title: t.name, description: t.headline });
    if (t.key === "tier-3" && !world.ultimate) {
      world.ultimate = true;
      world.badges.midnight = new Date().toISOString();
      r.badges.push({ key: "midnight", title: "Midnight", description: "You unlocked Midnight Bloom." });
      r.ultimate_unlocked = { name: ULTIMATE.name, tagline: ULTIMATE.tagline, reveal: ULTIMATE.reveal };
    }
  }
  return r;
}

// ------------------------------------------------------------------ router

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

function buildPrompt(slug: string, stageSlug: string) {
  const { p, st } = stageOf(slug, stageSlug);
  return `You are a patient tutor helping a beginner who knows basic Python build her first Django apps.

Context: a Django 5.2 project called "studio" (Python 3.13, SQLite). App: ${p.app}, URL prefix ${p.url_prefix}. Run commands with \`uv run python manage.py …\`.

Project: ${p.name}. ${p.tagline}

This stage: ${st.name}
${briefMd(st.name, p.url_prefix)}

Rules: guide me one small step at a time. I type every line myself. Explain each new word. Ask me to run things and paste the output. Review my code gently for clean-code issues. Never paste a complete solution. Keep messages short and encouraging.`;
}

async function handle(path: string, init: { method?: string; body?: unknown }): Promise<unknown> {
  const method = init.method ?? "GET";
  const body = (init.body ?? {}) as Record<string, unknown>;
  await wait(method === "GET" ? 120 : 220);
  const parts = path.split("?")[0]!.split("/").filter(Boolean);
  const res = route(method, parts, body);
  const out = res instanceof Promise ? await res : res;
  save();
  return JSON.parse(JSON.stringify(out));
}

function route(method: string, parts: string[], body: Record<string, unknown>): unknown {
  const [a, b, c, d, e] = parts;
  if (method === "GET" && a === "state") return state();
  if (method === "GET" && a === "health") return { ok: true, uv: "/Users/ananya/.local/bin/uv", version: "0.1.0 (mock)" };
  if (a === "settings") {
    if (method === "POST") world.settings = { ...world.settings, ...(body as Partial<State["settings"]>) };
    return world.settings;
  }
  if (method === "POST" && a === "learner") {
    world.learner = { name: (body.name as string) || null, why: String(body.why ?? ""), target_package: String(body.target_package ?? "8 LPA"), daily_goal_xp: Number(body.daily_goal_xp ?? 60), created_at: new Date().toISOString() };
    return { state: state(), reward: award(30, { badges: ["first-steps"] }) };
  }
  if (method === "GET" && a === "journey") return journey();
  if (method === "GET" && a === "meter" && b === "history") return world.history;
  if (method === "GET" && a === "badges")
    return BADGES.filter(([key]) => world.ultimate || !ULT_BADGES.includes(key)).map(([key, title, description]): Badge => ({ key, title, description, earned_at: world.badges[key] ?? null }));
  if (method === "POST" && a === "preview") {
    // The mock has no second database: it flips the flag and, like the real preview, shows Midnight Bloom.
    const on = Boolean(body.on);
    world.settings = { ...world.settings, preview: on };
    if (on && !world.ultimate) {
      world.ultimate = true;
      world.previewUlt = true;
    } else if (!on && world.previewUlt) {
      world.ultimate = false;
      world.previewUlt = false;
    }
    return { ...state(), preview: on };
  }
  if (a === "dsa") {
    if (method === "GET" && !b) return dsaOverview();
    if (method === "GET" && b === "problems") return dsaProblems();
    if (method === "POST" && b === "solve") return dsaSolve(body);
    if (method === "POST" && b === "swap") return dsaSwap();
  }
  if (method === "POST" && a === "reset") {
    if (body.confirm !== "RESET") throw new ApiError(400, "Type RESET to confirm.", null);
    world = scenario("fresh");
    world.workspace = { exists: true, ready: false };
    return { ok: true };
  }
  if (a === "workspace") {
    if (b === "create") {
      createStartedAt = Date.now();
      return wait(3800).then(() => {
        if (body.path) world.settings.workspace_path = String(body.path);
        world.workspace = { exists: true, ready: true };
        world.history = [{ day: day(0), percent: 3 }];
        return {
          ok: true,
          log: ["Copying your studio…", "Installing Python 3.13…", "Installed 3 packages in 812ms", " + django==5.2.8", " + djangorestframework==3.16.1", "Operations to perform:", "  Apply all migrations: admin, auth, contenttypes, sessions", "  Applying contenttypes.0001_initial... OK", "  Applying auth.0001_initial... OK", "Your studio is ready."],
          reward: award(50, { badges: ["studio-built"] }),
        };
      });
    }
    if (b === "open") return { ok: true };
    if (b === "progress") {
      const t = createStartedAt ? (Date.now() - createStartedAt) / 1000 : -1;
      if (t < 0 || t > 3.8) return { running: false, step: "", ok: null, lines: [] };
      const steps = ["Copying your studio", "Installing Python 3.13 and Django", "Setting up your database"];
      return { running: true, step: steps[Math.min(2, Math.floor(t / 1.3))], ok: null, lines: ["Resolved 4 packages in 312ms", "Prepared 3 packages in 1.2s"].slice(0, Math.floor(t)) };
    }
    if (b === "command") {
      const name = String(body.name);
      const cmd = `uv run python manage.py ${name}${name === "createsuperuser" ? " --noinput" : ""}`;
      const outputs: Record<string, string> = {
        makemigrations: "Migrations for 'closet':\n  closet/migrations/0004_outfit.py\n    + Create model Outfit",
        migrate: "Operations to perform:\n  Apply all migrations: admin, auth, closet, contenttypes, diary, sessions\nRunning migrations:\n  Applying closet.0004_outfit... OK",
        createsuperuser: `Superuser created successfully. You can log in at http://127.0.0.1:8000/admin/ as ${String(body.username ?? "admin")}.`,
        check: "System check identified no issues (0 silenced).",
      };
      return wait(900).then(() => ({ ok: true, command: cmd, output: outputs[name] ?? "Done." }));
    }
  }
  if (a === "site") {
    if (method === "POST" && b === "start") world.site = true;
    if (method === "POST" && b === "stop") world.site = false;
    return {
      running: world.site,
      url: world.site ? "http://127.0.0.1:8000" : null,
      lines: world.site ? ["Watching for file changes with StatReloader", "Django version 5.2.8, using settings 'studio.settings'", "Starting development server at http://127.0.0.1:8000/", '[11/Dec/2026 14:02:11] "GET /closet/ HTTP/1.1" 200 2184'] : [],
    };
  }
  if (a === "projects" && b) {
    if (!c && method === "GET") return project(b);
    if (c === "start" && method === "POST") {
      findProject(b);
      if (!world.started.includes(b)) world.started.push(b);
      return { ok: true, reward: award(0) };
    }
    if (c === "stages" && d) {
      const { p, idx } = stageOf(b, d);
      const g = prog(b, d);
      if (!e && method === "GET") return stage(b, d);
      if (e === "build-prompt") return { prompt: buildPrompt(b, d) };
      if (e === "lesson-done") {
        if (g.lesson) return { reward: award(0) };
        g.lesson = true;
        return { reward: award(20) };
      }
      if (e === "quiz") {
        const i = Number(body.index);
        const q = QUIZ[i]!;
        const correct = Number(body.answer) === q.answer;
        const first = !g.quiz[i];
        g.quiz[i] = { answer: Number(body.answer), correct, right: q.answer, why: q.why };
        if (correct) world.quizRun += 1;
        else world.quizRun = 0;
        return { correct, answer: q.answer, why: q.why, reward: award(correct && first ? 5 : 0) };
      }
      if (e === "hint") {
        const level = String(body.level) as keyof typeof HINTS;
        if (!g.hints.includes(level)) g.hints.push(level);
        return { text: HINTS[level] };
      }
      if (e === "run") {
        return wait(2600).then(() => {
          const result = runResult(p, idx, g.attempts);
          const first = g.attempts === 0;
          g.attempts += 1;
          g.lastRun = result;
          if (!result.ok || g.build) return { result, passed: result.ok, reward: null };
          return { result, passed: true, reward: passStage(p, idx, first, g.hints.length === 0, 100) };
        });
      }
      if (e === "checklist") {
        g.checklist = (body.items as boolean[]) ?? g.checklist;
        if (g.checklist.every(Boolean) && !g.build) return { ...passStage(p, idx, false, false, 60), done: true, checklist: g.checklist };
        return { ...award(0), done: g.build, checklist: g.checklist };
      }
      if (e === "recall-done") {
        if (g.recall) return { reward: award(0) };
        g.recall = true;
        return { reward: award(15) };
      }
    }
  }
  throw new ApiError(404, `Mock has no route for ${method} /${parts.join("/")}`, null);
}

export const mockHandler = handle;
