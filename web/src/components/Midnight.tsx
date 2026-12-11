/**
 * Midnight Bloom (docs/ULTIMATE.md): the night sky, level art, the stack badges
 * and the three standout projects as glowing stars. Everything here reads only
 * what the server sent; nothing names a project the API has not shown yet.
 */
import { useId, type CSSProperties } from "react";
import { Link } from "react-router";
import { useQueries } from "@tanstack/react-query";
import { ArrowRight, Check } from "lucide-react";
import { api, type ProjectDetail, type State, type UltimateProjectLite } from "../api.ts";
import { useAppState } from "../App.tsx";
import { ProjectIcon } from "./ui.tsx";

// ------------------------------------------------------------------ sky

/** Deterministic pseudo-random, so the stars do not jump between renders. */
function rand(seed: number) {
  let t = seed + 0x6d2b79f5;
  return () => {
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const STARS = (() => {
  const r = rand(7);
  return Array.from({ length: 110 }, (_, i) => ({ x: r() * 100, y: r() * 100, s: r() < 0.08 ? 1.6 : r() < 0.3 ? 1.05 : 0.6, d: r() * 4, tw: i % 5 === 0 }));
})();

/** The fixed night behind every page: stars, a crescent moon and a dark garden at the bottom. */
export function Starfield({ className = "" }: { className?: string }) {
  return (
    <div className={`pointer-events-none fixed inset-0 -z-10 overflow-hidden ${className}`} aria-hidden="true">
      <svg className="absolute inset-0 h-full w-full" preserveAspectRatio="none" viewBox="0 0 100 100">
        {STARS.map((st, i) => (
          <circle
            key={i}
            cx={st.x}
            cy={st.y}
            r={st.s * 0.11}
            fill={i % 9 === 0 ? "#ffc6e4" : i % 7 === 0 ? "#d9c6ff" : "#fff"}
            opacity={st.tw ? undefined : 0.35 + (st.s - 0.6) * 0.4}
            className={st.tw ? "animate-twinkle" : ""}
            style={st.tw ? ({ animationDelay: `${st.d}s`, transformOrigin: `${st.x}px ${st.y}px`, transformBox: "fill-box" } as CSSProperties) : undefined}
          />
        ))}
      </svg>
      <Moon className="absolute right-[6%] top-[9%] hidden opacity-80 md:block" size={64} />
      <NightGarden className="absolute inset-x-0 bottom-0 h-20 w-full opacity-35 sm:h-24" />
    </div>
  );
}

export function Moon({ size = 56, className = "" }: { size?: number; className?: string }) {
  const id = useId().replace(/:/g, "");
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" className={className} aria-hidden="true">
      <defs>
        <radialGradient id={`mg${id}`} cx="0.4" cy="0.4" r="0.7">
          <stop offset="0" stopColor="#fff6e0" />
          <stop offset="1" stopColor="#f2c66d" />
        </radialGradient>
        <filter id={`mf${id}`} x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="4" />
        </filter>
      </defs>
      <circle cx="32" cy="32" r="18" fill="#f2c66d" opacity="0.35" filter={`url(#mf${id})`} />
      <path d="M40 12a20 20 0 1 0 12 30A16 16 0 1 1 40 12z" fill={`url(#mg${id})`} />
    </svg>
  );
}

/** Silhouettes of stems and moonflowers along the bottom edge. */
export function NightGarden({ className = "" }: { className?: string }) {
  const id = useId().replace(/:/g, "");
  const stems = Array.from({ length: 14 }, (_, i) => 8 + i * 17.5 + ((i * 7) % 6));
  return (
    <svg className={className} viewBox="0 0 250 40" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
      <defs>
        <linearGradient id={`ng${id}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#2a1640" stopOpacity="0" />
          <stop offset="1" stopColor="#1a0d28" />
        </linearGradient>
      </defs>
      <rect x="0" y="18" width="250" height="22" fill={`url(#ng${id})`} />
      {stems.map((x, i) => {
        const h = 10 + ((i * 7) % 15);
        const bend = i % 2 ? 2.5 : -2.5;
        return (
          <g key={x}>
            <path d={`M${x} 40 Q${x + bend} ${40 - h / 2} ${x} ${40 - h}`} stroke="#3b2154" strokeWidth="0.6" fill="none" />
            {i % 3 !== 1 && (
              <g transform={`translate(${x} ${40 - h}) scale(${0.7 + (i % 3) * 0.2})`}>
                {[0, 72, 144, 216, 288].map((r) => (
                  <ellipse key={r} rx="1" ry="2" cy="-1.7" fill={i % 2 ? "#ff62b0" : "#a77bff"} opacity="0.5" transform={`rotate(${r})`} />
                ))}
                <circle r="0.7" fill="#f2c66d" opacity="0.8" />
              </g>
            )}
          </g>
        );
      })}
    </svg>
  );
}

/** Ultimate level art: Moonflower → Starlight → Supernova → Midnight Bloom. */
export function NightArt({ level, size = 56, className = "" }: { level: string; size?: number; className?: string }) {
  const id = useId().replace(/:/g, "");
  const k = ["moonflower", "starlight", "supernova", "midnight-bloom"].indexOf(level);
  const s = Math.max(0, k);
  return (
    <svg width={size} height={size} viewBox="-32 -32 64 64" className={`${className} overflow-visible`} aria-hidden="true">
      <defs>
        <radialGradient id={`na${id}`} cx="0.5" cy="0.5" r="0.6">
          <stop offset="0" stopColor="#fff" />
          <stop offset="0.45" stopColor={s >= 2 ? "#ff62b0" : "#d9c6ff"} />
          <stop offset="1" stopColor={s >= 2 ? "#8f5cff" : "#a77bff"} stopOpacity="0.9" />
        </radialGradient>
        <filter id={`nb${id}`} x="-60%" y="-60%" width="220%" height="220%">
          <feGaussianBlur stdDeviation="3.2" />
        </filter>
      </defs>
      <circle r={16 + s * 3} fill={s >= 2 ? "#ff3d9a" : "#8f5cff"} opacity="0.28" filter={`url(#nb${id})`} />
      {s === 0 && (
        <g>
          {[0, 60, 120, 180, 240, 300].map((r) => (
            <ellipse key={r} rx="6" ry="13" cy="-11" fill="#f4ecff" opacity="0.9" transform={`rotate(${r})`} />
          ))}
          <circle r="5" fill="#f2c66d" />
          <path d="M-22 -18a9 9 0 1 0 9 -9a7 7 0 1 1 -9 9z" fill="#f2c66d" opacity="0.9" />
        </g>
      )}
      {s === 1 && (
        <g>
          <path d="M0 -26 L5 -6 L26 0 L5 6 L0 26 L-5 6 L-26 0 L-5 -6z" fill={`url(#na${id})`} />
          <path d="M18 -20 L19.5 -16 L23.5 -14.5 L19.5 -13 L18 -9 L16.5 -13 L12.5 -14.5 L16.5 -16z" fill="#f2c66d" />
        </g>
      )}
      {s === 2 && (
        <g>
          {Array.from({ length: 12 }, (_, i) => (
            <path key={i} d="M0 -8 L2.2 -27 L0 -24 L-2.2 -27z" fill={i % 2 ? "#a77bff" : "#ff62b0"} transform={`rotate(${i * 30})`} />
          ))}
          <circle r="10" fill={`url(#na${id})`} />
          <circle r="4" fill="#fff" />
        </g>
      )}
      {s === 3 && (
        <g>
          {[0, 45, 90, 135, 180, 225, 270, 315].map((r, i) => (
            <ellipse key={r} rx="6.5" ry="15" cy="-12" fill={i % 2 ? "#a77bff" : "#ff3d9a"} opacity="0.92" transform={`rotate(${r})`} />
          ))}
          {[22, 112, 202, 292].map((r) => (
            <ellipse key={r} rx="4" ry="9" cy="-8" fill="#ffd6ec" opacity="0.85" transform={`rotate(${r})`} />
          ))}
          <circle r="5.5" fill="#f2c66d" />
          <circle r="2" cx="-1.5" cy="-1.5" fill="#fff" opacity="0.8" />
        </g>
      )}
    </svg>
  );
}

// ------------------------------------------------------------------ meter

export function NightRing({ percent, size = 150, stroke = 12, children, label }: { percent: number; size?: number; stroke?: number; children?: React.ReactNode; label: string }) {
  const id = useId().replace(/:/g, "");
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const p = Math.max(1.5, Math.min(100, percent || 0));
  return (
    <div className="relative inline-grid shrink-0 place-items-center" style={{ width: size, height: size }} role="img" aria-label={label}>
      <svg width={size} height={size} className="-rotate-90 overflow-visible">
        <defs>
          <linearGradient id={`nr${id}`} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#ff3d9a" />
            <stop offset="0.6" stopColor="#a77bff" />
            <stop offset="1" stopColor="#f2c66d" />
          </linearGradient>
          <filter id={`nrg${id}`} x="-30%" y="-30%" width="160%" height="160%">
            <feGaussianBlur stdDeviation="4" />
          </filter>
        </defs>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="rgba(200,171,255,0.12)" strokeWidth={stroke} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={`url(#nr${id})`} strokeWidth={stroke} strokeLinecap="round" strokeDasharray={`${(p / 100) * c} ${c}`} filter={`url(#nrg${id})`} opacity="0.7" />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={`url(#nr${id})`} strokeWidth={stroke} strokeLinecap="round" strokeDasharray={`${(p / 100) * c} ${c}`} className="transition-[stroke-dasharray] duration-1000 ease-out" />
      </svg>
      <div className="absolute inset-0 grid place-items-center text-center">{children}</div>
    </div>
  );
}

export function NightBar({ percent, className = "", label }: { percent: number; className?: string; label: string }) {
  const p = Math.max(2, Math.min(100, percent || 0));
  return (
    <div className={`h-2.5 w-full overflow-hidden rounded-full bg-white/10 ${className}`} role="progressbar" aria-valuenow={Math.round(percent)} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
      <div className="h-full rounded-full bg-gradient-to-r from-[#ff3d9a] via-[#a77bff] to-[#f2c66d] shadow-[0_0_12px_rgba(255,61,154,0.7)] transition-[width] duration-1000" style={{ width: `${p}%` }} />
    </div>
  );
}

// ------------------------------------------------------------------ stack

type StackKind = "infra" | "ai" | "pattern";
export interface StackItem {
  label: string;
  kind: StackKind;
}

const DEP_LABELS: [RegExp, string, StackKind][] = [
  [/^redis$/, "Redis", "infra"],
  [/^(kafka-python|confluent-kafka|aiokafka)$/, "Kafka", "infra"],
  [/^celery$/, "Celery", "infra"],
  [/^channels(-redis)?$/, "Django Channels", "infra"],
  [/^daphne$/, "ASGI (Daphne)", "infra"],
  [/^langchain(-core|-community)?$/, "LangChain", "ai"],
  [/^(openai|langchain-openai)$/, "OpenAI", "ai"],
  [/^(ollama|langchain-ollama)$/, "Ollama", "ai"],
  [/^(chromadb|faiss-cpu|langchain-chroma)$/, "Vector store", "ai"],
  [/^tiktoken$/, "Token counting", "ai"],
  [/^(structlog|python-json-logger)$/, "Structured logging", "pattern"],
  [/^prometheus[-_]client$/, "Prometheus metrics", "infra"],
  [/^djangorestframework$/, "Django REST Framework", "pattern"],
];

const KEYWORDS: [RegExp, string, StackKind][] = [
  [/\bkafka\b/i, "Kafka", "infra"],
  [/\bredis\b/i, "Redis", "infra"],
  [/\bcelery\b/i, "Celery", "infra"],
  [/\bwebsockets?\b/i, "WebSockets", "infra"],
  [/\bchannels\b/i, "Django Channels", "infra"],
  [/\bdocker\b/i, "Docker", "infra"],
  [/github actions/i, "GitHub Actions CI", "infra"],
  [/\blangchain\b/i, "LangChain", "ai"],
  [/\bopenai\b/i, "OpenAI", "ai"],
  [/\bollama\b/i, "Ollama", "ai"],
  [/\bembeddings?\b/i, "Embeddings", "ai"],
  [/vector store/i, "Vector store", "ai"],
  [/\bRAG\b/, "RAG", "ai"],
  [/\bguardrails?\b/i, "Guardrails", "ai"],
  [/\bevals?\b/i, "Evals", "ai"],
  [/double-entry/i, "Double-entry ledger", "pattern"],
  [/transactional outbox|\boutbox\b/i, "Transactional outbox", "pattern"],
  [/idempoten/i, "Idempotency", "pattern"],
  [/rate limit/i, "Rate limiting", "pattern"],
  [/webhooks?/i, "Signed webhooks", "pattern"],
  [/leaderboard|sorted set/i, "Sorted-set leaderboard", "pattern"],
  [/structured logging/i, "Structured logging", "pattern"],
  [/metrics endpoint|prometheus/i, "Metrics endpoint", "infra"],
];

const pkgName = (req: string) => req.trim().toLowerCase().split(/[<>=!~;\[\s]/)[0] ?? "";
const kindOf = (label: string): StackKind => KEYWORDS.find((k) => k[1] === label)?.[2] ?? DEP_LABELS.find((k) => k[1] === label)?.[2] ?? (/(ai|llm|agent|model|langchain|rag)/i.test(label) ? "ai" : "infra");

/** The infra/AI stack of a project: the server's `stack`, else its `dependencies`, else what its intro mentions. */
export function stackOf(p: Partial<ProjectDetail> | undefined, max = 10): StackItem[] {
  if (!p) return [];
  const out: StackItem[] = [];
  const add = (label: string, kind: StackKind) => {
    if (!out.some((o) => o.label.toLowerCase() === label.toLowerCase())) out.push({ label, kind });
  };
  if (p.stack?.length) for (const s of p.stack) add(s, kindOf(s));
  else {
    for (const dep of p.dependencies ?? []) {
      const n = pkgName(dep);
      if (n.startsWith("fake")) continue; // the local twins are part of the lesson, not the stack
      const hit = DEP_LABELS.find(([re]) => re.test(n));
      if (hit) add(hit[1], hit[2]);
    }
    const text = [p.tagline, p.intro_md, ...(p.outcomes ?? [])].filter(Boolean).join("\n");
    for (const [re, label, kind] of KEYWORDS) if (re.test(text)) add(label, kind);
  }
  return out.slice(0, max);
}

const KIND_CLS: Record<StackKind, string> = {
  infra: "border-[#a77bff]/40 bg-[#8f5cff]/15 text-[#d9c6ff] shadow-[0_0_14px_-4px_rgba(143,92,255,0.8)]",
  ai: "border-[#ff62b0]/40 bg-[#ff3d9a]/15 text-[#ffc6e4] shadow-[0_0_14px_-4px_rgba(255,61,154,0.8)]",
  pattern: "border-[#f2c66d]/35 bg-[#f2c66d]/10 text-[#f6dfa4] shadow-[0_0_14px_-6px_rgba(242,198,109,0.7)]",
};

/** The pink look's badges; `dark:` (which Midnight Bloom always is) switches to the neon ones. */
const KIND_DAY: Record<StackKind, string> = {
  infra: "border-lav-300 bg-lav-100 text-lav-500",
  ai: "border-rose-300 bg-blush-100 text-rose-600",
  pattern: "border-peach-200 bg-peach-100 text-peach-500",
};
/** Written out in full so Tailwind sees every class. */
const KIND_DARK: Record<StackKind, string> = {
  infra: "dark:border-[#a77bff]/40 dark:bg-[#8f5cff]/15 dark:text-[#d9c6ff] dark:shadow-[0_0_14px_-4px_rgba(143,92,255,0.8)]",
  ai: "dark:border-[#ff62b0]/40 dark:bg-[#ff3d9a]/15 dark:text-[#ffc6e4] dark:shadow-[0_0_14px_-4px_rgba(255,61,154,0.8)]",
  pattern: "dark:border-[#f2c66d]/35 dark:bg-[#f2c66d]/10 dark:text-[#f6dfa4] dark:shadow-[0_0_14px_-6px_rgba(242,198,109,0.7)]",
};

export function StackBadges({ items, small = false, night = false, className = "" }: { items: StackItem[]; small?: boolean; night?: boolean; className?: string }) {
  if (!items.length) return null;
  return (
    <ul className={`flex flex-wrap gap-1.5 ${className}`} aria-label="Stack">
      {items.map((it) => (
        <li key={it.label} className={`inline-flex items-center rounded-full border font-bold ${small ? "px-2 py-0.5 text-[11px]" : "px-3 py-1 text-xs"} ${night ? KIND_CLS[it.kind] : `${KIND_DAY[it.kind]} ${KIND_DARK[it.kind]}`}`}>
          {it.label}
        </li>
      ))}
    </ul>
  );
}

// ------------------------------------------------------------------ projects

export interface StarProject extends UltimateProjectLite {
  detail?: ProjectDetail;
  stack: StackItem[];
}

/** The three standout projects from state.ultimate, enriched with each project's detail (all three are unlocked at once). */
export function useUltimateProjects(s?: State | null): StarProject[] {
  const { data } = useAppState();
  const st = s ?? data;
  const list = st?.ultimate?.projects ?? [];
  const details = useQueries({
    queries: list.map((p) => ({ queryKey: ["project", p.slug], queryFn: () => api<ProjectDetail>(`/projects/${p.slug}`), staleTime: 30_000, retry: 0 })),
  });
  return list.map((p, i) => {
    const d = details[i]?.data;
    return { ...p, tagline: p.tagline ?? d?.tagline, icon: p.icon ?? d?.icon, color: p.color ?? d?.color, detail: d, stack: stackOf(d) };
  });
}

export function statusLabel(p: { status: string; percent: number }) {
  if (p.status === "complete") return "Shipped";
  if (p.status === "started") return `In flight · ${Math.round(p.percent)}%`;
  return "Ready to launch";
}

export function ProjectStarCard({ p, current, i = 0 }: { p: StarProject; current?: boolean; i?: number }) {
  const done = p.status === "complete";
  return (
    <Link
      to={`/projects/${p.slug}`}
      className={`night-panel group relative flex flex-col overflow-hidden p-5 transition duration-300 hover:-translate-y-1 hover:shadow-[0_0_0_1px_rgba(255,98,176,0.5),0_30px_80px_-30px_rgba(255,61,154,0.9)] ${current ? "ring-1 ring-[#ff62b0]/60" : ""}`}
      style={{ animation: `card-in .7s ${0.12 * i}s cubic-bezier(.2,.8,.2,1) both` }}
    >
      <span className="pointer-events-none absolute -right-10 -top-10 size-36 rounded-full opacity-40 blur-2xl transition group-hover:opacity-70" style={{ background: p.color ?? "#ff3d9a" }} />
      <div className="relative flex items-center gap-3">
        <ProjectIcon icon={p.icon} color={p.color ?? "#ff3d9a"} size={46} />
        <div className="min-w-0 flex-1">
          <p className={`text-[11px] font-bold uppercase tracking-[0.18em] ${done ? "text-[#5cf0bf]" : current ? "text-[#ff62b0]" : "text-[#c8abff]"}`}>
            {done && <Check size={11} strokeWidth={3} className="mr-1 inline" />}
            {statusLabel(p)}
          </p>
          <p className="font-display text-xl font-bold text-white">{p.name}</p>
        </div>
      </div>
      {p.tagline && <p className="relative mt-3 text-sm text-plum-300">{p.tagline}</p>}
      <StackBadges items={p.stack.slice(0, 5)} small night className="relative mt-3" />
      <div className="relative mt-auto pt-4">
        {p.status === "started" && <NightBar percent={p.percent} label={`${p.name} ${Math.round(p.percent)}%`} className="mb-3" />}
        <span className="inline-flex items-center gap-1.5 text-sm font-bold text-[#ffa3d2] transition group-hover:gap-2.5">
          {done ? "Revisit the mission" : p.status === "started" ? "Continue the mission" : "Choose this mission"} <ArrowRight size={15} />
        </span>
      </div>
    </Link>
  );
}

// ------------------------------------------------------------------ constellation

const DESKTOP = [
  { x: 17, y: 64 },
  { x: 50, y: 30 },
  { x: 83, y: 60 },
];
const MOBILE = [
  { x: 28, y: 18 },
  { x: 72, y: 50 },
  { x: 28, y: 82 },
];

function StarNode({ p, size }: { p: StarProject; size: number }) {
  const done = p.status === "complete";
  const started = p.status === "started";
  return (
    <span className={`relative grid place-items-center ${started ? "animate-orbit" : ""}`} style={{ width: size, height: size }}>
      <span className={`absolute inset-0 rounded-full blur-xl ${done ? "bg-[#ff3d9a]/60" : started ? "bg-[#a77bff]/55" : "bg-[#a77bff]/25"}`} />
      <svg viewBox="-20 -20 40 40" width={size} height={size} className="relative overflow-visible" aria-hidden="true">
        <circle r="17" fill="none" stroke={done ? "#ff62b0" : "#a77bff"} strokeOpacity={done ? 0.8 : 0.45} strokeDasharray={done ? undefined : "2 3"} />
        {started && <circle r="17" fill="none" stroke="#ff62b0" strokeWidth="2" strokeLinecap="round" strokeDasharray={`${(p.percent / 100) * 106.8} 106.8`} transform="rotate(-90)" />}
        <path d="M0 -11 L3 -3 L11 0 L3 3 L0 11 L-3 3 L-11 0 L-3 -3z" fill={done ? "#fff" : started ? "#ffd6ec" : "#c8abff"} opacity={done || started ? 1 : 0.75} />
        <circle r="2.2" fill={done ? "#f2c66d" : "#fff"} />
      </svg>
    </span>
  );
}

function NodeLabel({ p }: { p: StarProject }) {
  return (
    <>
      <span className={`text-[10px] font-bold uppercase tracking-[0.18em] ${p.status === "complete" ? "text-[#5cf0bf]" : p.status === "started" ? "text-[#ff62b0]" : "text-[#c8abff]"}`}>{statusLabel(p)}</span>
      <span className="block font-display text-lg font-bold text-white group-hover:text-[#ffa3d2]">{p.name}</span>
      {p.tagline && <span className="line-clamp-2 block text-xs text-plum-300">{p.tagline}</span>}
    </>
  );
}

function Lines({ pts, w, h }: { pts: { x: number; y: number }[]; w: number; h: number }) {
  const id = useId().replace(/:/g, "");
  const P = pts.map((p) => ({ x: (p.x / 100) * w, y: (p.y / 100) * h }));
  return (
    <svg className="absolute inset-0 h-full w-full" viewBox={`0 0 ${w} ${h}`} aria-hidden="true">
      <defs>
        <linearGradient id={`cl${id}`} x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#ff62b0" />
          <stop offset="0.5" stopColor="#a77bff" />
          <stop offset="1" stopColor="#f2c66d" />
        </linearGradient>
      </defs>
      {P.slice(1).map((p, i) => (
        <g key={i}>
          <line x1={P[i]!.x} y1={P[i]!.y} x2={p.x} y2={p.y} stroke={`url(#cl${id})`} strokeWidth="6" opacity="0.12" />
          <line x1={P[i]!.x} y1={P[i]!.y} x2={p.x} y2={p.y} stroke={`url(#cl${id})`} strokeWidth="1.4" strokeDasharray="3 7" strokeLinecap="round" opacity="0.9" />
        </g>
      ))}
      <line x1={P[0]!.x} y1={P[0]!.y} x2={P[P.length - 1]!.x} y2={P[P.length - 1]!.y} stroke="#a77bff" strokeWidth="1" strokeDasharray="1 9" opacity="0.4" />
    </svg>
  );
}

/** The three ultimate projects as a constellation she can pick from. */
export function Constellation({ projects }: { projects: StarProject[] }) {
  const ps = projects.slice(0, 3);
  if (ps.length === 0) return null;
  return (
    <div className="night-panel relative overflow-hidden">
      <MiniSky />
      {/* desktop: a wide constellation */}
      <div className="relative hidden h-[25rem] sm:block">
        {ps.length > 1 && <Lines pts={DESKTOP.slice(0, ps.length)} w={1000} h={400} />}
        {ps.map((p, i) => {
          const pos = DESKTOP[i]!;
          return (
            <Link key={p.slug} to={`/projects/${p.slug}`} className="group absolute flex w-56 -translate-x-1/2 flex-col items-center text-center" style={{ left: `${pos.x}%`, top: `calc(${pos.y}% - 34px)` }}>
              <StarNode p={p} size={68} />
              <span className="mt-2 rounded-2xl bg-black/30 px-3 py-1.5 backdrop-blur-sm">
                <NodeLabel p={p} />
              </span>
            </Link>
          );
        })}
      </div>
      {/* mobile: the same stars, falling down the screen */}
      <div className="relative h-[34rem] sm:hidden">
        {ps.length > 1 && <Lines pts={MOBILE.slice(0, ps.length)} w={400} h={540} />}
        {ps.map((p, i) => {
          const pos = MOBILE[i]!;
          const left = pos.x < 50;
          return (
            <Link key={p.slug} to={`/projects/${p.slug}`} className="group absolute" style={{ left: `${pos.x}%`, top: `${pos.y}%` }}>
              <span className="absolute -translate-x-1/2 -translate-y-1/2">
                <StarNode p={p} size={60} />
              </span>
              <span className={`absolute w-[9.5rem] -translate-y-1/2 rounded-2xl bg-black/30 px-2.5 py-1.5 backdrop-blur-sm ${left ? "left-10 text-left" : "right-10 text-right"}`}>
                <NodeLabel p={p} />
              </span>
            </Link>
          );
        })}
      </div>
    </div>
  );
}

/** A small, contained starfield for night panels that also show in the pink look. */
export function MiniSky({ className = "" }: { className?: string }) {
  return (
    <svg className={`pointer-events-none absolute inset-0 h-full w-full ${className}`} viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
      {STARS.slice(0, 60).map((st, i) => (
        <circle key={i} cx={st.x} cy={st.y} r={st.s * 0.16} fill="#fff" opacity={0.15 + (i % 5) * 0.1} />
      ))}
    </svg>
  );
}
