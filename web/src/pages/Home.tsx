import { Link } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, BookOpen, Coffee, Hammer, HeartHandshake, NotebookPen, PartyPopper, Play, Sparkles, Sprout } from "lucide-react";
import { api, nextActionPath, readyLabel, stagePath, type Journey, type NextKind, type State } from "../api.ts";
import { useAppState } from "../App.tsx";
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

export function Home() {
  const { data: s } = useAppState();
  const journey = useQuery({ queryKey: ["journey"], queryFn: () => api<Journey>("/journey") });
  if (!s) return null;
  const name = firstName(s.learner?.name);
  const n = s.next_action;
  const k = KIND[n.kind] ?? KIND.lesson;
  const current = journey.data?.projects.find((p) => p.status === "started") ?? journey.data?.projects.find((p) => p.slug === n.project);
  const goalPct = s.today.goal ? (s.today.xp / s.today.goal) * 100 : 0;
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
      <Link
        to={nextActionPath(n)}
        className="group relative block overflow-hidden rounded-[2rem] bg-gradient-to-br from-rose-500 via-rose-400 to-lav-400 p-6 text-white shadow-[0_20px_50px_-20px_rgba(232,74,138,0.8)] transition hover:shadow-[0_24px_60px_-18px_rgba(232,74,138,0.9)] focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-rose-300 sm:p-8"
      >
        <SparkleField className="opacity-80 [&_svg]:!text-white" />
        <div className="relative flex items-center gap-5">
          <div className="min-w-0 flex-1">
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-white/85">{k.eyebrow}</p>
            <p className="mt-1 font-display text-2xl font-bold leading-tight sm:text-4xl">{n.label}</p>
            <p className="mt-2 text-sm text-white/85">
              {current && n.project === current.slug ? `${current.name} · ` : ""}
              {k.mins ?? "one click away"}
            </p>
          </div>
          <span className="grid size-16 shrink-0 place-items-center rounded-full bg-white text-rose-500 shadow-lg transition group-hover:scale-105 sm:size-20">
            <ArrowRight size={34} strokeWidth={2.6} />
          </span>
        </div>
        <span className="relative mt-5 inline-flex items-center gap-2 rounded-full bg-white/20 px-4 py-1.5 font-bold backdrop-blur">Continue</span>
      </Link>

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
        {s.learner?.why && (
          <div className="card relative overflow-hidden p-5">
            <HeartHandshake className="absolute -bottom-4 -right-4 text-blush-100 dark:text-plum-800/70" size={110} />
            <p className="eyebrow relative">My why</p>
            <blockquote className="relative mt-2 font-display text-lg font-semibold leading-snug">“{s.learner.why}”</blockquote>
            <p className="muted relative mt-2 text-xs">Aiming for {s.learner.target_package}</p>
          </div>
        )}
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
