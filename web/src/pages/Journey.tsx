import { Fragment } from "react";
import { Link } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { Flag, Heart } from "lucide-react";
import { api, isSalaryPackage, type Journey, type JourneyProject, type JourneyTier, type Teaser } from "../api.ts";
import { Bud, Flower, MysteryBud } from "../components/Art.tsx";
import { Bar } from "../components/Charts.tsx";
import { ErrorState, Loading } from "../components/ui.tsx";
import { useAppState } from "../App.tsx";
import { Constellation, NightArt, NightBar, useUltimateProjects } from "../components/Midnight.tsx";

type Item = { kind: "project"; p: JourneyProject } | { kind: "teaser"; t: Teaser } | { kind: "tier"; t: JourneyTier };

/** Orders what the API sent into one path: each tier's visible projects, then its signpost. The teaser sits after the current project. */
function pathItems(j: Journey): Item[] {
  const tiers = [...j.tiers].sort((a, b) => (a.order ?? 0) - (b.order ?? 0));
  const projects = j.projects.filter((p) => !(p as unknown as { teaser?: boolean }).teaser);
  const teaser = j.teaser ?? (j.projects.find((p) => (p as unknown as { teaser?: boolean }).teaser) as unknown as Teaser | undefined) ?? null;
  const items: Item[] = [];
  let teaserPlaced = !teaser;
  const lastVisibleTier = projects.length ? (projects[projects.length - 1]!.tier ?? tiers[0]?.key) : tiers[0]?.key;
  for (const t of tiers) {
    for (const p of projects.filter((p) => (p.tier ?? tiers[0]?.key) === t.key)) items.push({ kind: "project", p });
    const teaserHere = teaser && !teaserPlaced && (teaser.tier ? teaser.tier === t.key : t.key === lastVisibleTier);
    if (teaserHere) {
      items.push({ kind: "teaser", t: teaser });
      teaserPlaced = true;
    }
    items.push({ kind: "tier", t });
  }
  if (!teaserPlaced && teaser) items.splice(items.length - 1, 0, { kind: "teaser", t: teaser });
  return items;
}

const ROW = { project: 150, teaser: 150, tier: 132 } as const;

/** Once Midnight Bloom is unlocked the classic path drops the ultimate tier and projects: they live in the constellation. */
function classicOnly(j: Journey, ultimateSlugs: string[]): Journey {
  const ultTier = (t: JourneyTier) => !!t.ultimate || t.key === "ultimate";
  const ultKeys = j.tiers.filter(ultTier).map((t) => t.key);
  return {
    ...j,
    tiers: j.tiers.filter((t) => !ultTier(t)),
    projects: j.projects.filter((p) => !ultimateSlugs.includes(p.slug) && !(p.tier && ultKeys.includes(p.tier))),
    teaser: j.teaser && j.teaser.tier && ultKeys.includes(j.teaser.tier) ? null : j.teaser,
  };
}

export function JourneyPage() {
  const q = useQuery({ queryKey: ["journey"], queryFn: () => api<Journey>("/journey") });
  const { data: s } = useAppState();
  const stars = useUltimateProjects(s);
  if (q.isLoading) return <Loading what="Drawing your path" />;
  if (q.error) return <ErrorState error={q.error} retry={() => void q.refetch()} />;
  const u = s?.ultimate ?? null;
  if (!u) return <ClassicPath j={q.data!} />;
  const j = classicOnly(q.data!, u.projects.map((p) => p.slug));
  const tier = q.data!.tiers.find((t) => t.ultimate || t.key === "ultimate");
  return (
    <div className="space-y-10">
      <section>
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="eyebrow">{u.name}</p>
            <h1 className="text-3xl font-bold">Your constellation</h1>
            <p className="muted mt-1 max-w-lg text-sm">{u.tagline} All three are open. Pick the one that excites you most; the others will wait.</p>
          </div>
          <div className="w-full max-w-xs rounded-2xl bg-plum-950/80 p-3 text-white sm:w-72">
            <div className="flex items-center gap-2">
              <NightArt level={u.level.key} size={30} />
              <p className="flex-1 font-display font-bold">{u.level.title}</p>
              <p className="font-display font-bold">{Math.round(u.percent)}%</p>
            </div>
            <NightBar percent={u.percent} className="mt-2" label={`${Math.round(u.percent)}% of ${u.name}`} />
            {tier && <p className="mt-1.5 text-xs text-plum-300">Toward {tier.name} · {tier.package}</p>}
          </div>
        </div>
        <div className="mt-6">
          <Constellation projects={stars} />
        </div>
      </section>
      <section>
        <div className="mb-2 flex items-center gap-3">
          <span className="h-px flex-1 bg-gradient-to-r from-transparent to-rose-300/50" />
          <p className="eyebrow">Where it all began · complete</p>
          <span className="h-px flex-1 bg-gradient-to-l from-transparent to-rose-300/50" />
        </div>
        <ClassicPath j={j} compact />
      </section>
    </div>
  );
}

function ClassicPath({ j, compact = false }: { j: Journey; compact?: boolean }) {
  const items = pathItems(j);
  let side = 0;
  const pts: { x: number; y: number }[] = [];
  let y = 0;
  const xs: number[] = [];
  for (const it of items) {
    const h = ROW[it.kind];
    const x = it.kind === "tier" ? 50 : side++ % 2 === 0 ? 24 : 76;
    xs.push(x);
    pts.push({ x, y: y + h / 2 });
    y += h;
  }
  const H = y;
  let d = pts.length ? `M${pts[0]!.x},${pts[0]!.y - 40}` : "";
  pts.forEach((p, i) => {
    const prev = i === 0 ? { x: p.x, y: p.y - 40 } : pts[i - 1]!;
    const my = (prev.y + p.y) / 2;
    d += ` C${prev.x},${my} ${p.x},${my} ${p.x},${p.y}`;
  });

  return (
    <div>
      <div className={`flex flex-wrap items-end justify-between gap-3 ${compact ? "hidden" : ""}`}>
        <div>
          <p className="eyebrow">Your journey</p>
          <h1 className="text-3xl font-bold">A path of petals</h1>
          <p className="muted mt-1 max-w-lg text-sm">Every flower is something you built. Every signpost is a real job-readiness level. The next bud opens when you get there.</p>
        </div>
        <Link to="/promise" className="btn-soft">
          <Heart size={16} /> What you'll be able to do
        </Link>
      </div>

      <div className="relative mx-auto mt-8 max-w-3xl" style={{ height: H }}>
        <svg className="absolute inset-0 h-full w-full" viewBox={`0 0 100 ${H}`} preserveAspectRatio="none" aria-hidden="true">
          <defs>
            <linearGradient id="jp" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#e84a8a" />
              <stop offset="0.6" stopColor="#b794f4" />
              <stop offset="1" stopColor="#cfb8fa" stopOpacity="0.4" />
            </linearGradient>
          </defs>
          <path d={d} fill="none" stroke="url(#jp)" strokeWidth="10" strokeLinecap="round" vectorEffect="non-scaling-stroke" opacity="0.18" />
          <path d={d} fill="none" stroke="url(#jp)" strokeWidth="3" strokeDasharray="2 10" strokeLinecap="round" vectorEffect="non-scaling-stroke" />
        </svg>
        {items.map((it, i) => {
          const top = pts[i]!.y;
          const x = xs[i]!;
          const left = x < 50;
          if (it.kind === "tier") return <Signpost key={`t${it.t.key}`} t={it.t} top={top} />;
          const node =
            it.kind === "project" ? (
              it.p.status === "complete" ? (
                <Flower size={84} color={it.p.color} />
              ) : (
                <div className="animate-bud">
                  <Bud size={84} color={it.p.color} />
                </div>
              )
            ) : (
              <MysteryBud size={78} className="text-lav-400" />
            );
          const label =
            it.kind === "project" ? (
              <Link to={`/projects/${it.p.slug}`} className="group block">
                <span className={`chip ${it.p.status === "complete" ? "bg-mint-100 text-mint-600 dark:bg-mint-400/15 dark:text-mint-400" : "bg-blush-100 text-rose-600 dark:bg-plum-800 dark:text-rose-300"}`}>
                  {it.p.status === "complete" ? "Bloomed ✿" : "Growing now"}
                </span>
                <span className="mt-1 block font-display text-xl font-bold group-hover:text-rose-600 dark:group-hover:text-rose-300">{it.p.name}</span>
                <span className="muted line-clamp-2 block text-sm">{it.p.tagline}</span>
              </Link>
            ) : (
              <div>
                <span className="chip bg-lav-100 text-lav-500 dark:bg-plum-800 dark:text-lav-300">A mystery bud</span>
                <p className="mt-1 font-display text-lg font-bold">Something new is growing</p>
                <p className="muted text-sm">{it.t.hint}</p>
              </div>
            );
          return (
            <Fragment key={it.kind === "project" ? it.p.slug : "teaser"}>
              <div className="absolute -translate-x-1/2 -translate-y-1/2" style={{ left: `${x}%`, top }}>
                {it.kind === "project" ? (
                  <Link to={`/projects/${it.p.slug}`} aria-label={it.p.name} className="block rounded-full bg-white/80 p-1.5 shadow-[0_10px_30px_-12px_rgba(232,74,138,0.6)] transition hover:scale-105 dark:bg-plum-900/80">
                    {node}
                  </Link>
                ) : (
                  <div className="rounded-full bg-white/60 p-1.5 dark:bg-plum-900/60">{node}</div>
                )}
              </div>
              <div className={`absolute w-[min(46%,17rem)] -translate-y-1/2 rounded-2xl bg-blush-50/85 p-2 backdrop-blur-sm dark:bg-plum-950/85 ${left ? "text-left" : "text-right"}`} style={left ? { left: `calc(${x}% + 56px)`, top } : { right: `calc(${100 - x}% + 56px)`, top }}>
                {label}
              </div>
            </Fragment>
          );
        })}
      </div>
    </div>
  );
}

function Signpost({ t, top }: { t: JourneyTier; top: number }) {
  const reached = t.reached ?? t.percent >= 100;
  return (
    <div className="absolute left-1/2 w-[min(92%,26rem)] -translate-x-1/2 -translate-y-1/2" style={{ top }}>
      <div className={`card p-4 text-center ${reached ? "border-rose-300 shadow-[0_0_0_4px_rgba(240,107,160,0.15),0_20px_40px_-20px_rgba(232,74,138,0.7)]" : ""}`}>
        <p className="flex items-center justify-center gap-1.5 text-xs font-bold uppercase tracking-wider text-lav-500">
          <Flag size={13} /> {t.name}
        </p>
        <p className="font-display text-2xl font-bold">
          {reached && isSalaryPackage(t.package) ? "Ready for " : ""}
          <span className="bg-gradient-to-r from-rose-500 to-lav-400 bg-clip-text text-transparent">{t.package}</span>
        </p>
        {reached ? (
          <Link to={`/celebrate/${t.key}`} className="mt-1 inline-block text-xs font-bold text-rose-600 hover:underline dark:text-rose-300">
            You reached this ♡ See your certificate
          </Link>
        ) : (
          <>
            <Bar percent={t.percent} className="mt-2 !h-2.5" label={`${Math.round(t.percent)}% to ${t.package}`} />
            <p className="muted mt-1 text-xs font-bold">{Math.round(t.percent)}% of the way</p>
          </>
        )}
      </div>
    </div>
  );
}
