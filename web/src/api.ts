/**
 * Every type the UI expects from the Bloom server (docs/SPEC.md sections 4–7),
 * plus the one fetch helper. Keep all API shapes here so a backend deviation is
 * a one-file fix. Fields marked optional are ones the SPEC does not pin down;
 * the UI copes when they are missing.
 */

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public fix: string | null = null,
    public body: Record<string, unknown> = {},
  ) {
    super(message);
  }
}

type Init = { method?: string; body?: unknown };
type Handler = (path: string, init: Init) => Promise<unknown>;

/** Set by mock.ts in dev when the server is unreachable or VITE_MOCK=1. */
let mockHandler: Handler | null = null;
export function setMockHandler(h: Handler | null) {
  mockHandler = h;
}
export function isMock() {
  return mockHandler !== null;
}

const SERVER_DOWN_FIX =
  "Start Bloom with ./start.sh (Mac) or start.bat (Windows), keep that window open, then refresh this page.";

export async function api<T>(path: string, init: Init = {}): Promise<T> {
  if (mockHandler) return (await mockHandler(path, init)) as T;
  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      method: init.method ?? "GET",
      headers: init.body !== undefined ? { "content-type": "application/json" } : undefined,
      body: init.body !== undefined ? JSON.stringify(init.body) : undefined,
    });
  } catch {
    throw new ApiError(0, "Bloom's server is not reachable right now.", SERVER_DOWN_FIX);
  }
  const text = await res.text();
  let body: unknown = null;
  try {
    body = text ? JSON.parse(text) : null;
  } catch {
    body = null;
  }
  if (!res.ok && body === null && res.status >= 502 && res.status <= 504) {
    throw new ApiError(0, "Bloom's server is not running.", SERVER_DOWN_FIX);
  }
  if (!res.ok) {
    const b = (body ?? {}) as Record<string, unknown>;
    const detail = typeof b.detail === "string" ? b.detail : null; // FastAPI's default error shape
    throw new ApiError(res.status, (b.error as string) ?? detail ?? `Something went wrong (${res.status}).`, (b.fix as string) ?? null, b);
  }
  return body as T;
}

export const post = <T>(path: string, body: unknown = {}) => api<T>(path, { method: "POST", body });

// ---------------------------------------------------------------- rewards (SPEC 4)

export interface BadgeLite {
  key: string;
  title: string;
  description: string;
}
export interface LevelUp {
  key: string;
  title: string;
  line: string;
}
export interface TierUp {
  key: string;
  name: string;
  package: string;
  headline: string;
  unlocked_message: string;
}
export interface Streak {
  current: number;
  best: number;
  shields: number;
}
export interface Reward {
  xp: number;
  total_xp: number;
  badges: BadgeLite[];
  level_up: LevelUp | null;
  tier_up: TierUp | null;
  project_complete: { slug: string; name: string } | null;
  streak: Streak;
  goal_met_now: boolean;
  /** ULTIMATE.md 4: set on the action that reaches tier-3. The UI plays the transformation. */
  ultimate_unlocked?: UltimateUnlocked | null;
  /** ULTIMATE.md 5: POST /api/dsa/solve adds the fresh DSA overview. */
  dsa?: DsaOverview;
}

export interface UltimateUnlocked {
  name: string;
  tagline: string;
  reveal: string;
}

// ---------------------------------------------------------------- state (SPEC 7)

export type Theme = "light" | "dark" | "system";
export type AiTarget = "chatgpt" | "claude";
/** ULTIMATE.md 4: "auto" shows Midnight Bloom once unlocked; "classic" keeps the pink look. */
export type Look = "auto" | "classic";
export type Mode = "classic" | "ultimate";

export interface Settings {
  theme: Theme;
  workspace_path: string;
  sound: boolean;
  ai: AiTarget;
  /** Preview mode: the app shows a fully unlocked demo journey (data/preview.db). */
  preview?: boolean;
  look?: Look;
}

export interface Learner {
  name: string | null;
  why: string;
  target_package: string;
  daily_goal_xp: number;
  created_at?: string;
}

export type NextKind = "welcome" | "create-workspace" | "lesson" | "quiz" | "build" | "recall" | "start-project" | "celebrate";

export interface NextAction {
  kind: NextKind;
  project: string | null;
  stage: string | null;
  label: string;
}

export interface SkillPercent {
  key: string;
  label: string;
  percent: number;
}

export interface State {
  /** True while preview mode shows the demo journey instead of real progress. */
  preview?: boolean;
  learner: Learner | null;
  settings: Settings;
  workspace: { path: string; exists: boolean; ready: boolean; python_ok: boolean };
  xp: number;
  level: { key: string; title: string; line: string; next: { title: string; at: number } | null };
  meter: { percent: number; skills: SkillPercent[]; tier: { key: string; name: string; package: string; percent: number } | null };
  streak: Streak & { today_done: boolean };
  today: { xp: number; goal: number; met: boolean };
  comeback: boolean;
  next_action: NextAction;
  site: { running: boolean; url: string | null };
  /** Not in the SPEC table; shown on Me when present. */
  stats?: { stages_passed?: number; projects_complete?: number; quiz_correct?: number };
  /** Not in the SPEC table; the comeback warm-up target when present. */
  warmup?: { project: string; stage: string; name: string } | null;
  /** ULTIMATE.md 4: "ultimate" once unlocked and settings.look is "auto". Missing means classic. */
  mode?: Mode;
  /** ULTIMATE.md 4: null until tier-3 is reached. */
  ultimate?: UltimateState | null;
  /** ULTIMATE.md 5: the Home card's summary. */
  dsa?: DsaStateLite | null;
}

export interface UltimateLevel {
  key: string;
  title: string;
  line: string;
  next: { title: string; at: number } | null;
}
export interface UltimateProjectLite {
  slug: string;
  name: string;
  status: "available" | "started" | "complete" | string;
  percent: number;
  /** Not in ULTIMATE.md; used when present. */
  tagline?: string;
  icon?: string;
  color?: string;
}
export interface UltimateState {
  name: string;
  tagline: string;
  percent: number;
  level: UltimateLevel;
  projects: UltimateProjectLite[];
  complete: boolean;
  /** Not in ULTIMATE.md; the transformation text for "Replay the reveal" when present. */
  reveal?: string;
  /** Not in ULTIMATE.md; the ultimate tier's package ("15+ LPA") when present. */
  package?: string | null;
  /** Not in ULTIMATE.md; per-skill percents of the ultimate meter (infra, ai…) when present. */
  skills?: SkillPercent[];
  goal?: string;
}

export interface DsaStateLite {
  today_title: string | null;
  today_done: boolean;
  solved: number;
  streak: { current: number; best: number } | number;
}

export interface WelcomeBody {
  name: string | null;
  why: string;
  target_package: string;
  daily_goal_xp: number;
}

// ---------------------------------------------------------------- journey (SPEC 5)

export interface JourneyTier {
  key: string;
  order?: number;
  name: string;
  package: string;
  headline: string;
  percent: number;
  reached?: boolean;
  /** ULTIMATE.md 4: the secret fourth tier. */
  ultimate?: boolean;
  /** Sent only once the tier is reached (null before). */
  unlocked_message?: string | null;
  next_teaser?: string | null;
}

export interface JourneyProject {
  slug: string;
  name: string;
  icon?: string;
  color?: string;
  tagline?: string;
  /** "started" | "complete" (only those are sent; the next one comes as a teaser). */
  status: "started" | "complete" | "available";
  tier?: string;
  percent?: number;
}

export interface Teaser {
  teaser: true;
  hint: string;
  tier?: string;
}

export interface Journey {
  /** ULTIMATE.md 4: sent only after unlock; may carry the reveal text and ultimate levels. */
  ultimate?: { name: string; tagline: string; reveal?: string; levels?: { key: string; title: string; at: number; line: string }[] } | null;
  tiers: JourneyTier[];
  projects: JourneyProject[];
  /** The next project, nameless. Some servers may send it inside `projects` instead. */
  teaser: Teaser | null;
  promise: { headline: string; outcomes: string[] };
  levels?: { key: string; title: string; at: number; line: string }[];
}

// ---------------------------------------------------------------- project

export type StepStatus = "done" | "todo";
export type StepKey = "lesson" | "quiz" | "build" | "recall";

export interface ProjectStage {
  slug: string;
  name: string;
  graded?: boolean;
  /** Done/current stages carry per-step status; the single locked one does not. */
  steps?: Partial<Record<StepKey, StepStatus>>;
  status?: "done" | "current" | "locked";
  locked?: boolean;
  minutes?: number;
  build_minutes?: number;
}

export interface ProjectDetail {
  slug: string;
  name: string;
  icon?: string;
  color?: string;
  tagline?: string;
  app?: string;
  url_prefix?: string;
  outcomes?: string[];
  skills?: string[];
  intro_md: string;
  started: boolean;
  complete?: boolean;
  percent?: number;
  stages: ProjectStage[];
  /** Tier key ("ultimate" for Midnight Bloom projects) when the server sends it. */
  tier?: string;
  ultimate?: boolean;
  /** ULTIMATE.md 2: PyPI requirements Bloom installs with `uv add` when she starts. */
  dependencies?: string[];
  /** The exact install command, when the server sends it. */
  install_command?: string;
  /** Friendly infra/AI stack names ("Kafka", "Redis"…); derived from dependencies/intro when missing. */
  stack?: string[];
}

// ---------------------------------------------------------------- stage

export interface QuizQuestion {
  q: string;
  options: string[];
}
export interface QuizAnswerState {
  answer: number;
  correct: boolean;
  /** The right option index and explanation, once answered. */
  right?: number;
  why?: string;
}

export interface HintsRevealed {
  nudge?: string;
  approach?: string;
  almost?: string;
}
export type HintLevel = keyof HintsRevealed;

export interface StageRef {
  slug: string;
  name: string;
  project?: string;
  locked?: boolean;
}

export interface StageDetail {
  slug: string;
  name: string;
  graded: boolean;
  project?: { slug: string; name: string; app?: string; url_prefix?: string; color?: string; icon?: string };
  lesson: { title: string; summary: string; minutes: number; md: string };
  quiz: QuizQuestion[];
  /** Per question: null when unanswered. The SPEC leaves the exact shape open; see normaliseQuizState. */
  quiz_state: unknown;
  brief_md: string;
  done_when: string[];
  checklist?: boolean[];
  hints_revealed: HintsRevealed;
  recall_md: string;
  status: Partial<Record<StepKey, StepStatus>>;
  last_run: RunResult | null;
  prev: StageRef | null;
  next: StageRef | null;
}

/** Accepts `[{answer, correct}|null]`, `{answers: [...]}` or `{"0": {...}}` and returns one entry per question. */
export function normaliseQuizState(raw: unknown, count: number): (QuizAnswerState | null)[] {
  const out: (QuizAnswerState | null)[] = Array.from({ length: count }, () => null);
  let list: unknown = raw;
  if (raw && typeof raw === "object" && !Array.isArray(raw)) {
    const r = raw as Record<string, unknown>;
    list = Array.isArray(r.answers) ? r.answers : Array.isArray(r.questions) ? r.questions : r;
  }
  const put = (i: number, v: unknown) => {
    if (i < 0 || i >= count || v === null || v === undefined) return;
    if (typeof v === "number") out[i] = { answer: v, correct: false };
    else if (typeof v === "object") {
      const o = v as Record<string, unknown>;
      if (typeof o.answer !== "number" && typeof o.chosen !== "number") return;
      out[i] = {
        answer: (typeof o.chosen === "number" ? o.chosen : o.answer) as number,
        correct: !!o.correct,
        right: typeof o.right === "number" ? o.right : undefined,
        why: typeof o.why === "string" ? o.why : undefined,
      };
    }
  };
  if (Array.isArray(list)) list.forEach((v, i) => put(i, v));
  else if (list && typeof list === "object") for (const [k, v] of Object.entries(list)) put(Number(k), v);
  return out;
}

export interface QuizResponse {
  correct: boolean;
  /** Index of the right option. */
  answer: number;
  why: string;
  reward: Reward | null;
}

// ---------------------------------------------------------------- grading (SPEC 6)

export type RunPhase = "setup" | "check" | "migrations" | "tests" | "crash";
export interface TestResult {
  stage: string;
  id: string;
  title: string;
  status: "pass" | "fail" | "error" | "skip";
  message: string;
  details?: string;
  duration_ms?: number;
}
export interface RunResult {
  ok: boolean;
  phase: RunPhase | null;
  message: string;
  details?: string;
  tests: TestResult[];
  summary: { pass: number; fail: number; error: number; skip: number };
  duration_ms: number;
  output?: string;
  at?: string;
}
export interface RunResponse {
  result: RunResult;
  passed: boolean;
  reward: Reward | null;
}

/** The real server returns the reward fields at top level plus done/checklist; older shapes nest `reward`. */
export type ChecklistResponse = Partial<Reward> & {
  done?: boolean;
  checklist?: boolean[];
  reward?: Reward | null;
};

// ---------------------------------------------------------------- DSA Daily (ULTIMATE.md 5)

export type Difficulty = "Easy" | "Medium";

export interface DsaToday {
  slug: string;
  title: string;
  difficulty: Difficulty;
  category: string;
  url: string;
  solved: boolean;
  swapped: boolean;
}
export interface DsaStats {
  solved: number;
  easy: number;
  medium: number;
  streak: { current: number; best: number };
  today_done: boolean;
}
export interface DsaCategory {
  name: string;
  solved: number;
  total: number;
}
export interface DsaRecent {
  slug: string;
  title: string;
  difficulty: Difficulty;
  day: string;
  minutes: number | null;
  note: string | null;
}
export interface DsaOverview {
  /** Null only if every problem is solved. */
  today: DsaToday | null;
  stats: DsaStats;
  categories: DsaCategory[];
  recent: DsaRecent[];
}
export interface DsaProblem {
  slug: string;
  title: string;
  difficulty: Difficulty;
  category: string;
  order: number;
  url: string;
  solved_at: string | null;
}
export interface DsaSolveBody {
  slug: string;
  minutes?: number;
  note?: string;
}
/** POST /api/dsa/swap: the new `today`, bare or wrapped. */
export type DsaSwapResponse = DsaToday | { today: DsaToday };

export const leetcodeUrl = (slug: string) => `https://leetcode.com/problems/${slug}/`;

// ---------------------------------------------------------------- misc

export interface MeterPoint {
  day: string;
  percent: number;
}
export interface Badge extends BadgeLite {
  earned_at: string | null;
}

export type CommandName = "makemigrations" | "migrate" | "check" | "createsuperuser" | "showmigrations";
export interface CommandResponse {
  ok: boolean;
  command: string;
  output: string;
}
export interface SiteInfo {
  running: boolean;
  url: string | null;
  /** Last output lines; the server may send `output` (string or list) or `lines`. */
  output?: string | string[];
  lines?: string[];
}
export function siteLines(s: SiteInfo | undefined): string[] {
  if (!s) return [];
  if (Array.isArray(s.lines)) return s.lines;
  if (Array.isArray(s.output)) return s.output;
  return s.output ? s.output.split("\n") : [];
}

export interface WorkspaceCreateResponse {
  ok: boolean;
  log: string | string[];
  reward: Reward | null;
  error?: string;
  fix?: string;
}

/** GET /api/workspace/progress while the studio is being created. */
export interface WorkspaceProgress {
  running: boolean;
  step: string;
  ok: boolean | null;
  lines: string[];
}

export interface Health {
  ok: boolean;
  uv: boolean | string | null;
  version: string;
  python?: string;
  content_ok?: boolean;
}

/** Mutations may return `reward` at top level or nested; this finds it. */
export function rewardOf(x: unknown): Reward | null {
  if (!x || typeof x !== "object") return null;
  const o = x as Record<string, unknown>;
  if (typeof o.xp === "number" && "streak" in o) return o as unknown as Reward;
  const r = o.reward;
  return r && typeof r === "object" ? (r as Reward) : null;
}

// ---------------------------------------------------------------- routes

export const stagePath = (project: string, stage: string, step?: "learn" | "quiz" | "build" | "recall") =>
  `/projects/${project}/stages/${stage}${step ? `?step=${step}` : ""}`;

/** Where the one big Continue button goes. */
export function nextActionPath(n: NextAction | undefined): string {
  if (!n) return "/";
  switch (n.kind) {
    case "welcome":
    case "create-workspace":
      return "/welcome";
    case "lesson":
      return n.project && n.stage ? stagePath(n.project, n.stage, "learn") : "/journey";
    case "quiz":
      return n.project && n.stage ? stagePath(n.project, n.stage, "quiz") : "/journey";
    case "build":
      return n.project && n.stage ? stagePath(n.project, n.stage, "build") : "/journey";
    case "recall":
      return n.project && n.stage ? stagePath(n.project, n.stage, "recall") : "/journey";
    case "start-project":
      return n.project ? `/projects/${n.project}` : "/journey";
    case "celebrate":
      return n.project?.startsWith("tier-") ? `/celebrate/${n.project}` : n.stage?.startsWith("tier-") ? `/celebrate/${n.stage}` : "/me";
  }
}

/** "8 LPA" reads as "8 LPA ready"; a role name like "Entry-level SDE" stands on its own. */
export function isSalaryPackage(pkg: string): boolean {
  return /LPA/i.test(pkg);
}
export function readyLabel(pkg: string): string {
  return isSalaryPackage(pkg) ? `${pkg} ready` : pkg;
}

/** The whole app wears Midnight Bloom only when the server says so (ULTIMATE.md 4). */
export const isUltimateMode = (s: State | null | undefined) => s?.mode === "ultimate";

/** state.dsa.streak may arrive as a number or as {current, best}. */
export function dsaStreakOf(d: DsaStateLite | null | undefined): number {
  if (!d) return 0;
  return typeof d.streak === "number" ? d.streak : (d.streak?.current ?? 0);
}
