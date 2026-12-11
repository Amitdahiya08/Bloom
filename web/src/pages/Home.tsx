import { Link } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, BookOpen, Check, Coffee, Hammer, HeartHandshake, NotebookPen, PartyPopper, Play, Rocket, Sparkles, Sprout } from "lucide-react";
import { api, nextActionPath, readyLabel, stagePath, type Journey, type NextAction, type NextKind, type State } from "../api.ts";
import { useAppState, useNight } from "../App.tsx";
import { DsaCard } from "../components/Dsa.tsx";
import { NightArt, NightRing, ProjectStarCard, useUltimateProjects } from "../components/Midnight.tsx";
import { Bar, Ring, fmtPct } from "../components/Charts.tsx";
import { HeartFlame, LevelArt, Shield, SparkleField, Sparkle } from "../components/Art.tsx";
import { ProjectIcon, firstName, timeOfDayGreeting } from "../components/ui.tsx";

const KIND: Record<NextKind, { icon: typeof Play; eyebrow: string; mins?: string }> = {
  welcome: { icon: Sparkles, eyebrow: "Let's begin" },
  "create-workspace": { icon: Hammer, eyebrow: "One more setup step" },
  lesson: { icon: BookOpen, eyebrow: "Next: a short lesson", mins: "about 6 minutes" },
  quiz: { icon: Sparkles, eyebrow: "Next: a quick quiz", mins: "about 2 minutes" },
  build: { icon: Hammer, eyebrow: "Next: build it", mins: "about 20 minutes" },
  recall: { icon: NotebookPen, eyebrow: "Next: lock it in", mins: "about 3 minutes" },
  "start-project": { icon: Sprout, eyebrow: "A new project is ready" },
  celebrate: { icon: PartyPopper, eyebrow: "Something to celebrate" },
};

function tinyWin(s: State): string {
  const left = Math.max(0, s.today.goal - s.today.xp);
  if (s.today.met) return "Goal met. One recall note (+15 XP) keeps the knowledge fresh for interviews.";
  if (left <= 20) return `Just ${left} XP to today's goal: a lesson read gets you there.`;
  switch (s.next_action.kind) {
    case "lesson":
      return "Read the next lesson with a cup of chai. That alone is a win today.";
    case "quiz":
      return "Answer one quiz question. Two minutes, real XP.";
    case "build":
      return "Open your studio and do just the first step of the brief. Starting is the hard part.";
    case "recall":
      return "Read one recall note out loud as if to an interviewer.";
    default:
      return "Open Bloom every day, even for five minutes. That is how engineers are made.";
  }
}

/** Mission copy for the Continue button once she is in Midnight Bloom. */
const KIND_NIGHT: Partial<Record<NextKind, { icon: typeof Play; eyebrow: string; mins?: string }>> = {
  lesson: { icon: BookOpen, eyebrow: "Next: mission briefing", mins: "about 8 minutes" },
  quiz: { icon: Sparkles, eyebrow: "Next: a quick systems check", mins: "about 2 minutes" },
  build: { icon: Rocket, eyebrow: "Next: ship it", mins: "about 40 minutes" },
  recall: { icon: NotebookPen, eyebrow: "Next: debrief, interview style", mins: "about 4 minutes" },
  "start-project": { icon: Rocket, eyebrow: "Pick your first mission" },
};

function ContinueButton({ n, sub, night }: { n: NextAction; sub: string; night: boolean }) {
  const k = (night ? KIND_NIGHT[n.kind] : undefined) ?? KIND[n.kind] ?? KIND.lesson;
  return (
    <Link
      to={nextActionPath(n)}
      className="group relative block overflow-hidden rounded-[2rem] bg-gradient-to-br from-rose-500 via-rose-400 to-lav-400 p-6 text-white shadow-[0_20px_50px_-20px_rgba(232,74,138,0.8)] transition hover:shadow-[0_24px_60px_-18px_rgba(232,74,138,0.9)] focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-rose-300 sm:p-8 ult:from-[#ff3d9a] ult:via-[#b23cff] ult:to-[#5b2dd6] ult:shadow-[0_0_0_1px_rgba(255,255,255,0.12)_inset,0_0_60px_-12px_rgba(255,61,154,0.9),0_30px_80px_-30px_rgba(143,92,255,0.9)]"
    >
      <SparkleField className="opacity-80 [&_svg]:!text-white" />
      <div className="relative flex items-center gap-5">
        <div className="min-w-0 flex-1">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-white/85">{k.eyebrow}</p>
          <p className="mt-1 font-display text-2xl font-bold leading-tight sm:text-4xl">{n.label}</p>
          <p className="mt-2 text-sm text-white/85">
            {sub}
            {k.mins ?? "one click away"}
          </p>
        </div>
        <span className="grid size-16 shrink-0 place-items-center rounded-full bg-white text-rose-500 shadow-lg transition group-hover:scale-105 sm:size-20 ult:text-[#b23cff] ult:shadow-[0_0_30px_rgba(255,255,255,0.45)]">
          <ArrowRight size={34} strokeWidth={2.6} />
        </span>
      </div>
      <span className="relative mt-5 inline-flex items-center gap-2 rounded-full bg-white/20 px-4 py-1.5 font-bold backdrop-blur">Continue</span>
    </Link>
  );
}

function StreakGoal({ s }: { s: State }) {
  const goalPct = s.today.goal ? (s.today.xp / s.today.goal) * 100 : 0;
  return (
    <div className="card flex items-center justify-around gap-4 p-5">
      <div className="text-center">
        <div className={s.streak.today_done ? "animate-bud" : ""}>
          <HeartFlame size={62} lit={s.streak.today_done} />
        </div>
        <p className="mt-1 font-display text-2xl font-bold">{s.streak.current}</p>
        <p className="muted text-xs font-bold">{s.streak.current === 1 ? "day" : "days"} in a row</p>
        <div className="mt-1.5 flex justify-center gap-0.5" title={`${s.streak.shields} streak shield${s.streak.shields === 1 ? "" : "s"}: a missed day is covered automatically`}>
          {[0, 1].map((i) => (
            <Shield key={i} size={16} filled={i < s.streak.shields} />
          ))}
        </div>
      </div>
      <div className="text-center">
        <Ring percent={goalPct} size={112} stroke={11} from="#ffb38a" to="#e84a8a" label={`Daily goal ${s.today.xp} of ${s.today.goal} XP`}>
          <div>
            <p className="font-display text-xl font-bold">{s.today.xp}</p>
            <p className="muted text-[10px] font-bold">/ {s.today.goal} XP</p>
          </div>
        </Ring>
        <p className="mt-1 text-xs font-bold">{s.today.met ? "Goal met ♡" : "Today's goal"}</p>
      </div>
    </div>
  );
}

function WhyCard({ s }: { s: State }) {
  if (!s.learner?.why) return null;
  return (
    <div className="card relative overflow-hidden p-5">
      <HeartHandshake className="absolute -bottom-4 -right-4 text-blush-100 dark:text-plum-800/70" size={110} />
      <p className="eyebrow relative">My why</p>
      <blockquote className="relative mt-2 font-display text-lg font-semibold leading-snug">“{s.learner.why}”</blockquote>
      <p className="muted relative mt-2 text-xs">Aiming for {s.learner.target_package}</p>
    </div>
  );
}

/** Home in Midnight Bloom: the ultimate meter, the goal, three missions to choose from. */
function NightHome({ s, journey }: { s: State; journey?: Journey }) {
  const u = s.ultimate!;
  const projects = useUltimateProjects(s);
  const name = firstName(s.learner?.name);
  const tier = journey?.tiers.find((t) => t.ultimate || t.key === "ultimate");
  const goalName = tier?.name ?? "Standout Engineer";
  const goalPkg = u.package || tier?.package || "15+ LPA";
  const n = s.next_action;
  const currentSlug = n.project && projects.some((p) => p.slug === n.project) ? n.project : null;
  const currentName = projects.find((p) => p.slug === currentSlug)?.name;

  return (
    <div className="space-y-6">
      <div>
        <p className="muted text-sm font-bold">{new Date().toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}</p>
        <h1 className="mt-0.5 text-3xl font-bold sm:text-4xl">
          {s.comeback ? `Welcome back${name ? `, ${name}` : ""}` : `${timeOfDayGreeting()}${name ? `, ${name}` : ""}`}
          <Sparkle size={18} className="ml-2 inline text-[#f2c66d]" />
        </h1>
      </div>

      <section className="night-panel relative overflow-hidden p-6 sm:p-8">
        <span className="pointer-events-none absolute -left-16 -top-24 size-72 rounded-full bg-[#ff3d9a]/20 blur-3xl" />
        <span className="pointer-events-none absolute -bottom-24 right-0 size-72 rounded-full bg-[#8f5cff]/25 blur-3xl" />
        <div className="relative flex flex-col items-center gap-6 sm:flex-row">
          <div className="min-w-0 flex-1 text-center sm:text-left">
            <p className="text-xs font-bold uppercase tracking-[0.3em] text-[#f2c66d]">{u.name} · your goal</p>
            <h2 className="mt-2 font-display text-3xl font-bold leading-tight text-white sm:text-[2.6rem]">
              {goalName} <span className="glow-text">· {goalPkg}</span>
            </h2>
            <p className="mt-2 text-plum-300">{u.tagline}</p>
          </div>
          <Link to="/me" className="flex shrink-0 items-center gap-4 rounded-3xl bg-black/25 p-4 pr-5 backdrop-blur transition hover:bg-black/35">
            <NightRing percent={u.percent} size={132} stroke={11} label={`Midnight Bloom meter ${Math.round(u.percent)}%`}>
              <div>
                <p className="font-display text-3xl font-bold text-white">{Math.round(u.percent)}%</p>
                <p className="text-[10px] font-bold uppercase tracking-wider text-plum-300">standout</p>
              </div>
            </NightRing>
            <div className="w-36 sm:w-40">
              <NightArt level={u.level.key} size={46} className="animate-glow" />
              <p className="mt-1 font-display text-xl font-bold text-white">{u.level.title}</p>
              <p className="text-xs leading-snug text-plum-300">{u.level.line}</p>
              {u.level.next && <p className="mt-1 text-[11px] font-bold text-[#ffa3d2]">{u.level.next.title} at {u.level.next.at}%</p>}
            </div>
          </Link>
        </div>
      </section>

      <ContinueButton n={n} night sub={currentName ? `${currentName} · ` : ""} />

      <section>
        <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
          <div>
            <p className="eyebrow">{u.complete ? "Every mission shipped" : "Choose your mission"}</p>
            <h2 className="text-xl font-bold">Three projects that make interviewers lean in</h2>
          </div>
          <Link to="/journey" className="text-sm font-bold text-rose-500 hover:underline dark:text-rose-300">
            See the constellation →
          </Link>
        </div>
        <div className="grid gap-4 md:grid-cols-3">
          {projects.map((p, i) => (
            <ProjectStarCard key={p.slug} p={p} current={p.slug === currentSlug} i={i} />
          ))}
        </div>
      </section>

      <div className="grid gap-5 md:grid-cols-[1.25fr_1fr] [&>*]:min-w-0">
        <DsaCard />
        <StreakGoal s={s} />
      </div>

      <div className="grid gap-5 md:grid-cols-2 [&>*]:min-w-0">
        <WhyCard s={s} />
        <Link to="/journey" className="card flex items-center gap-4 p-5 transition hover:-translate-y-0.5">
          <span className="grid size-14 shrink-0 place-items-center rounded-full bg-white/5">
            <LevelArt level="full-bloom" size={44} />
          </span>
          <div className="min-w-0">
            <p className="eyebrow">Where it began</p>
            <p className="font-display text-lg font-bold">
              Bloom, complete <Check size={16} className="inline text-mint-400" strokeWidth={3} />
            </p>
            <p className="muted text-sm">{s.level.title} · {fmtPct(s.meter.percent)} engineer. Every classic project shipped.</p>
          </div>
        </Link>
      </div>
    </div>
  );
}

function ClassicMissions({ s }: { s: State }) {
  const u = s.ultimate!;
  const projects = useUltimateProjects(s);
  const currentSlug = s.next_action.project;
  return (
    <section className="space-y-3">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <p className="eyebrow">
            {u.name} · {Math.round(u.percent)}% · {u.level.title}
          </p>
          <h2 className="font-display text-xl font-bold">{u.goal ?? "Standout Engineer · 15+ LPA"}</h2>
        </div>
        <Link to="/journey" className="text-sm font-bold text-rose-500 hover:underline dark:text-rose-300">
          See all missions →
        </Link>
      </div>
      <div className="grid gap-4 md:grid-cols-3 [&>*]:min-w-0">
        {projects.map((p, i) => (
          <ProjectStarCard key={p.slug} p={p} current={p.slug === currentSlug} i={i} />
        ))}
      </div>
    </section>
  );
}

export function Home() {
  const { data: s } = useAppState();
  const night = useNight();
  const journey = useQuery({ queryKey: ["journey"], queryFn: () => api<Journey>("/journey") });
  if (!s) return null;
  if (night && s.ultimate) return <NightHome s={s} journey={journey.data} />;
  const name = firstName(s.learner?.name);
  const n = s.next_action;
  const current = journey.data?.projects.find((p) => p.status === "started") ?? journey.data?.projects.find((p) => p.slug === n.project);
  const tier = s.meter.tier;

  return (
    <div className="space-y-5">
      <div>
        <p className="muted text-sm font-bold">{new Date().toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}</p>
        <h1 className="mt-0.5 text-3xl font-bold sm:text-4xl">
          {s.comeback ? `Welcome back${name ? `, ${name}` : ""}` : `${timeOfDayGreeting()}${name ? `, ${name}` : ""}`}
          <Sparkle size={18} className="ml-2 inline text-rose-400" />
        </h1>
      </div>

      {s.comeback && (
        <div className="card flex flex-wrap items-center gap-4 border-lav-200 bg-gradient-to-r from-lav-100 to-blush-100 p-5 dark:from-plum-850 dark:to-plum-900">
          <span className="grid size-12 shrink-0 place-items-center rounded-2xl bg-white text-lav-500 dark:bg-plum-800">
            <Coffee size={24} />
          </span>
          <div className="min-w-[13rem] flex-1">
            <p className="font-display text-lg font-bold">So good to see you again ♡</p>
            <p className="muted text-sm">Breaks are part of every engineer's story. Here is a gentle 5-minute warm-up to get the gears turning.</p>
          </div>
          {s.warmup ? (
            <Link className="btn-soft" to={stagePath(s.warmup.project, s.warmup.stage, "recall")}>
              Warm up: {s.warmup.name}
            </Link>
          ) : null}
        </div>
      )}

      {/* The one giant Continue button */}
      <ContinueButton n={n} night={false} sub={current && n.project === current.slug ? `${current.name} · ` : ""} />

      {/* Midnight Bloom unlocked, worn in the classic look: same missions, pink frame. */}
      {s.ultimate && <ClassicMissions s={s} />}

      <div className="grid gap-5 md:grid-cols-[1.1fr_1fr] [&>*]:min-w-0">
        {/* Engineer meter */}
        <Link to="/me" className="card flex items-center gap-5 p-5 transition hover:-translate-y-0.5">
          <Ring percent={s.meter.percent} size={140} stroke={13} label={`Engineer meter ${fmtPct(s.meter.percent)}`}>
            <div>
              <p className="font-display text-3xl font-bold">{fmtPct(s.meter.percent)}</p>
              <p className="muted text-[11px] font-bold uppercase tracking-wider">engineer</p>
            </div>
          </Ring>
          <div className="min-w-0 flex-1">
            <p className="eyebrow">Engineer meter</p>
            <p className="mt-1 flex items-center gap-1 font-display text-2xl font-bold">
              <LevelArt level={s.level.key} size={34} /> {s.level.title}
            </p>
            <p className="muted mt-1 text-sm">{s.level.line}</p>
            {s.level.next && <p className="mt-2 text-xs font-bold text-rose-500 dark:text-rose-300">{s.level.next.title} at {s.level.next.at}%</p>}
          </div>
        </Link>

        {/* Streak and daily goal */}
        <StreakGoal s={s} />
      </div>

      {tier && (
        <Link to="/journey" className="card block p-5 transition hover:-translate-y-0.5">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <p className="font-display text-lg font-bold">
              {Math.round(tier.percent)}% of the way to <span className="text-rose-500 dark:text-rose-300">{readyLabel(tier.package)}</span>
            </p>
            <span className="chip bg-lav-100 text-lav-500 dark:bg-plum-800 dark:text-lav-300">{tier.name}</span>
          </div>
          <Bar percent={tier.percent} className="mt-3 !h-4" label={`${Math.round(tier.percent)}% to ${readyLabel(tier.package)}`} />
        </Link>
      )}

      <div className="grid gap-5 md:grid-cols-2 [&>*]:min-w-0">
        <WhyCard s={s} />
        {current && (
          <Link to={`/projects/${current.slug}`} className="card block p-5 transition hover:-translate-y-0.5">
            <p className="eyebrow">Current project</p>
            <div className="mt-2 flex items-center gap-3">
              <ProjectIcon icon={current.icon} color={current.color} />
              <div className="min-w-0">
                <p className="font-display text-xl font-bold">{current.name}</p>
                <p className="muted truncate text-sm">{current.tagline}</p>
              </div>
            </div>
            {current.percent !== undefined && <Bar percent={current.percent} className="mt-4" from="from-peach-400" to="to-rose-500" label={`${current.name} ${current.percent}%`} />}
          </Link>
        )}
      </div>

      <DsaCard />

      <div className="flex flex-wrap items-center gap-3 rounded-3xl border border-dashed border-rose-200 p-4 text-sm dark:border-plum-700">
        <Sparkles size={18} className="shrink-0 text-peach-500" />
        <p className="flex-1">
          <span className="font-bold">Today's tiny win: </span>
          {tinyWin(s)}
        </p>
        <Link to="/promise" className="font-bold text-rose-600 hover:underline dark:text-rose-300">
          Your promise →
        </Link>
      </div>
    </div>
  );
}
