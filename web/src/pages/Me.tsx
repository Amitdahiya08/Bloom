import { Link } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { Award, Check, Flag, Flame, Flower2, Lock, Moon, Sparkles, Star, Trophy } from "lucide-react";
import { api, type Badge, type Journey, type MeterPoint } from "../api.ts";
import { useAppState } from "../App.tsx";
import { LineChart, Radar, fmtPct } from "../components/Charts.tsx";
import { HeartFlame, LevelArt, Shield } from "../components/Art.tsx";
import { Bar } from "../components/Charts.tsx";
import { SectionTitle } from "../components/ui.tsx";
import { DsaStats } from "../components/Dsa.tsx";
import { MiniSky, NightArt, NightBar } from "../components/Midnight.tsx";
import { useReveal } from "../rewards.tsx";
import type { State } from "../api.ts";

const NIGHT_LEVELS_FALLBACK = [
  { key: "moonflower", title: "Moonflower", at: 0, line: "" },
  { key: "starlight", title: "Starlight", at: 35, line: "" },
  { key: "supernova", title: "Supernova", at: 70, line: "" },
  { key: "midnight-bloom", title: "Midnight Bloom", at: 100, line: "" },
];

/** The ultimate meter and its own level ladder, on a night panel in either look. */
function NightLadder({ s, levels }: { s: State; levels: { key: string; title: string; at: number }[] }) {
  const u = s.ultimate!;
  const { replay } = useReveal();
  return (
    <section className="night-panel relative overflow-hidden p-5 text-white sm:p-6">
      <MiniSky />
      <div className="relative flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.25em] text-[#f2c66d]">{u.name}</p>
          <h2 className="font-display text-2xl font-bold">
            {Math.round(u.percent)}% standout · {u.level.title}
          </h2>
          <p className="mt-1 text-sm text-plum-300">{u.level.line}</p>
        </div>
        <button className="btn rounded-full bg-white/10 text-[#ffc6e4] ring-1 ring-white/15 hover:bg-white/15" onClick={replay}>
          <Sparkles size={15} /> Replay the reveal
        </button>
      </div>
      <NightBar percent={u.percent} className="relative mt-4" label={`${Math.round(u.percent)}% of ${u.name}`} />
      <ol className="relative mt-5 grid grid-cols-4 gap-1">
        {levels.map((l) => {
          const here = l.key === u.level.key;
          const reached = u.percent >= l.at;
          return (
            <li key={l.key} className={`flex flex-col items-center text-center ${reached ? "" : "opacity-45"}`}>
              <span className={`grid size-16 place-items-center rounded-full ${here ? "bg-white/10 shadow-[0_0_0_3px_rgba(255,98,176,0.5),0_0_30px_rgba(255,61,154,0.6)]" : "bg-white/5"}`}>
                <NightArt level={l.key} size={44} />
              </span>
              <p className={`mt-2 text-xs font-bold sm:text-sm ${here ? "text-[#ffa3d2]" : ""}`}>{l.title}</p>
              <p className="text-[11px] text-plum-300">{l.at}%</p>
            </li>
          );
        })}
      </ol>
    </section>
  );
}

const LEVELS_FALLBACK = [
  { key: "seedling", title: "Seedling", at: 0, line: "" },
  { key: "sprout", title: "Sprout", at: 15, line: "" },
  { key: "bud", title: "Bud", at: 35, line: "" },
  { key: "blossom", title: "Blossom", at: 60, line: "" },
  { key: "full-bloom", title: "Full Bloom", at: 100, line: "" },
];

const CHARM_COLORS = ["from-rose-400 to-rose-500", "from-lav-300 to-lav-500", "from-peach-200 to-peach-500", "from-mint-400 to-mint-600", "from-rose-300 to-lav-400"];

/** 0..1 position along an evenly spaced ladder, interpolated between level thresholds. */
function ladderPos(levels: { at: number }[], p: number) {
  const n = levels.length;
  for (let i = 0; i < n - 1; i++) {
    const a = levels[i]!.at;
    const b = levels[i + 1]!.at;
    if (p < b) return (i + Math.max(0, (p - a) / (b - a))) / (n - 1);
  }
  return 1;
}

function Charm({ b, i }: { b: Badge; i: number }) {
  const earned = !!b.earned_at;
  // Project charms would reveal project names that are still hidden; keep unearned ones a secret.
  const secret = !earned && b.key.startsWith("project-");
  return (
    <li className={`flex flex-col items-center rounded-3xl p-3 text-center ${earned ? "bg-white shadow-sm dark:bg-plum-850" : ""}`} title={earned ? b.description : secret ? "A secret charm" : b.title}>
      <span
        className={`grid size-14 place-items-center rounded-full ${earned ? `bg-gradient-to-br ${CHARM_COLORS[i % CHARM_COLORS.length]} text-white shadow-[0_8px_20px_-8px_rgba(232,74,138,0.7)]` : "border-2 border-dashed border-plum-200 text-plum-300 dark:border-plum-700 dark:text-plum-600"}`}
      >
        {earned ? (
          b.key.startsWith("tier") || b.key === "standout" ? <Trophy size={24} /> : b.key === "midnight" ? <Moon size={24} /> : b.key.startsWith("dsa") ? <Star size={24} /> : b.key.startsWith("streak") ? <Flame size={24} /> : b.key.startsWith("project") ? <Flower2 size={24} /> : <Award size={24} />
        ) : (
          <Lock size={18} />
        )}
      </span>
      <p className={`mt-2 text-xs font-bold leading-tight ${earned ? "" : "text-plum-400 dark:text-plum-500"}`}>{secret ? "Secret charm" : b.title}</p>
      {earned && <p className="muted mt-0.5 text-[11px] leading-tight">{b.description}</p>}
    </li>
  );
}

export function MePage() {
  const { data: s } = useAppState();
  const history = useQuery({ queryKey: ["meter-history"], queryFn: () => api<MeterPoint[]>("/meter/history") });
  const badges = useQuery({ queryKey: ["badges"], queryFn: () => api<Badge[]>("/badges") });
  const journey = useQuery({ queryKey: ["journey"], queryFn: () => api<Journey>("/journey") });
  if (!s) return null;
  const levels = journey.data?.levels ?? LEVELS_FALLBACK;
  const earned = (badges.data ?? []).filter((b) => b.earned_at).length;
  const sortedBadges = [...(badges.data ?? [])].sort((a, b) => Number(!!b.earned_at) - Number(!!a.earned_at));
  const stats = [
    { label: "Day streak", value: s.streak.current, icon: <HeartFlame size={22} lit={s.streak.today_done} /> },
    { label: "Best streak", value: s.streak.best, icon: <Flame size={20} className="text-peach-500" /> },
    { label: "Stages passed", value: s.stats?.stages_passed ?? "–", icon: <Check size={20} className="text-mint-600" /> },
    { label: "Total XP", value: s.xp.toLocaleString(), icon: <Flower2 size={20} className="text-rose-500" /> },
  ];

  return (
    <div className="space-y-6">
      <div>
        <p className="eyebrow">Your growth</p>
        <h1 className="text-3xl font-bold">Look how far you've come</h1>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {stats.map((x) => (
          <div key={x.label} className="card p-4">
            <div className="flex items-center gap-2">{x.icon}</div>
            <p className="mt-2 font-display text-3xl font-bold">{x.value}</p>
            <p className="muted text-xs font-bold">{x.label}</p>
          </div>
        ))}
      </div>
      <p className="muted -mt-3 flex items-center gap-1.5 text-xs">
        <Shield size={14} /> {s.streak.shields} streak shield{s.streak.shields === 1 ? "" : "s"}: a missed day is covered automatically. You earn one every 7 days in a row.
      </p>

      <DsaStats />

      {s.ultimate && <NightLadder s={s} levels={journey.data?.ultimate?.levels ?? NIGHT_LEVELS_FALLBACK} />}

      <div className="grid gap-5 lg:grid-cols-[1.4fr_1fr] [&>*]:min-w-0">
        <section className="card p-5">
          <SectionTitle eyebrow="Engineer meter" title={`${fmtPct(s.meter.percent)} engineer`} />
          <LineChart points={history.data ?? []} height={300} />
          <p className="muted mt-2 text-center text-xs">Every step up is a stage you built. It only ever grows.</p>
        </section>
        <section className="card p-5">
          <SectionTitle eyebrow="Skills" title="Your shape as an engineer" />
          <Radar skills={s.meter.skills} />
        </section>
      </div>

      <section className="card p-5">
        <SectionTitle eyebrow="Levels" title={`You are a ${s.level.title}`} />
        <ol className="relative mt-2 grid grid-cols-5 gap-1">
          <div className="absolute inset-x-[10%] top-9 h-1.5 rounded-full bg-blush-100 dark:bg-plum-800" />
          <div className="absolute left-[10%] top-9 h-1.5 rounded-full bg-gradient-to-r from-rose-500 to-lav-400" style={{ width: `${ladderPos(levels, s.meter.percent) * 80}%` }} />
          {levels.map((l) => {
            const here = l.key === s.level.key;
            const reached = s.meter.percent >= l.at;
            return (
              <li key={l.key} className="relative flex flex-col items-center text-center">
                <span className={`grid size-[4.5rem] place-items-center rounded-full ${here ? "bg-white shadow-[0_0_0_4px_rgba(240,107,160,0.35)] dark:bg-plum-800" : reached ? "bg-white dark:bg-plum-850" : "bg-blush-50 opacity-60 grayscale dark:bg-plum-900"}`}>
                  <LevelArt level={l.key} size={50} />
                </span>
                <p className={`mt-2 text-xs font-bold sm:text-sm ${here ? "text-rose-600 dark:text-rose-300" : ""}`}>{l.title}</p>
                <p className="muted text-[11px]">{l.at}%</p>
                {here && <span className="chip mt-1 bg-rose-500 text-[10px] text-white">you</span>}
              </li>
            );
          })}
        </ol>
        <p className="muted mt-4 text-center text-sm">{s.level.line}</p>
      </section>

      <section>
        <SectionTitle eyebrow="Milestones" title="Job-readiness" right={<Link to="/promise" className="text-sm font-bold text-rose-600 hover:underline dark:text-rose-300">Your promise →</Link>} />
        <div className={`grid gap-3 ${(journey.data?.tiers.length ?? 0) > 3 ? "sm:grid-cols-2 lg:grid-cols-4" : "md:grid-cols-3"}`}>
          {(journey.data?.tiers ?? []).map((t) => {
            const reached = t.reached ?? t.percent >= 100;
            return (
              <div key={t.key} className={`card p-5 ${reached ? "border-rose-300 bg-gradient-to-br from-white to-blush-100 shadow-[0_0_0_4px_rgba(240,107,160,0.15),0_20px_40px_-20px_rgba(232,74,138,0.7)] dark:from-plum-900 dark:to-plum-800" : ""}`}>
                <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-lav-500">
                  <Flag size={13} /> {t.name}
                </p>
                <p className="mt-1 font-display text-2xl font-bold">{t.package}</p>
                <p className="muted mt-1 text-sm">{reached && t.unlocked_message ? t.unlocked_message : t.headline}</p>
                {reached ? (
                  <Link to={`/celebrate/${t.key}`} className="btn-soft mt-3 !py-1.5 text-xs">
                    <Trophy size={14} /> Certificate
                  </Link>
                ) : (
                  <>
                    <Bar percent={t.percent} className="mt-3 !h-2.5" label={`${Math.round(t.percent)}% to ${t.package}`} />
                    <p className="muted mt-1 text-xs font-bold">{Math.round(t.percent)}% of the way</p>
                  </>
                )}
              </div>
            );
          })}
        </div>
      </section>

      <section className="card p-5">
        <SectionTitle eyebrow="Charms" title="Your charm bracelet" right={<span className="chip bg-blush-100 text-rose-600 dark:bg-plum-800 dark:text-rose-300">{earned} collected</span>} />
        <ul className="grid grid-cols-3 gap-2 sm:grid-cols-5 lg:grid-cols-7">
          {sortedBadges.map((b, i) => (
            <Charm key={b.key} b={b} i={i} />
          ))}
        </ul>
      </section>
    </div>
  );
}
