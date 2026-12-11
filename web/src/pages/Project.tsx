import { Link, useNavigate, useParams } from "react-router";
import { useMutation, useQuery } from "@tanstack/react-query";
import { ArrowRight, Check, Clock, Layers, Lock, Rocket, Sprout, Terminal } from "lucide-react";
import { api, post, stagePath, type ProjectDetail, type ProjectStage, type StepKey } from "../api.ts";
import { useReward } from "../rewards.tsx";
import { Markdown, splitSections } from "../components/Markdown.tsx";
import { Ring } from "../components/Charts.tsx";
import { Crumbs, ErrorState, Loading, ProjectIcon } from "../components/ui.tsx";
import { Flower, SparkleField } from "../components/Art.tsx";
import { useIsMission } from "../App.tsx";
import { StackBadges, stackOf } from "../components/Midnight.tsx";

const STEPS: { key: StepKey; label: string; mission: string }[] = [
  { key: "lesson", label: "Learn", mission: "Brief" },
  { key: "quiz", label: "Quiz", mission: "Check" },
  { key: "build", label: "Build", mission: "Ship" },
  { key: "recall", label: "Recall", mission: "Debrief" },
];

function firstTodo(s: ProjectStage): "learn" | "quiz" | "build" | "recall" {
  const k = STEPS.find((x) => s.steps?.[x.key] !== "done")?.key ?? "lesson";
  return k === "lesson" ? "learn" : k;
}

function StageRow({ project, s, prevName, mission }: { project: string; s: ProjectStage; prevName?: string; mission: boolean }) {
  const locked = s.locked || s.status === "locked";
  const done = s.status === "done" || s.steps?.build === "done";
  if (locked)
    return (
      <li className="flex items-center gap-3 rounded-2xl border border-dashed border-blush-300 p-4 dark:border-plum-700">
        <span className="grid size-10 place-items-center rounded-full bg-blush-100 text-plum-400 dark:bg-plum-800">
          <Lock size={16} />
        </span>
        <div>
          <p className="font-bold text-plum-500 dark:text-plum-300">{s.name}</p>
          <p className="muted text-xs">{mission ? "Unlocks when you ship" : "Opens when you pass"} {prevName ? `“${prevName}”` : "the stage before"}</p>
        </div>
      </li>
    );
  const current = !done;
  return (
    <li>
      <Link
        to={stagePath(project, s.slug, current ? firstTodo(s) : "learn")}
        className={`flex items-center gap-3 rounded-2xl border p-4 transition hover:-translate-y-0.5 ${current ? "border-rose-300 bg-white shadow-[0_10px_30px_-16px_rgba(232,74,138,0.7)] dark:border-rose-400/50 dark:bg-plum-900" : "border-blush-200 bg-white/60 dark:border-plum-800 dark:bg-plum-900/50"}`}
      >
        <span className={`grid size-10 shrink-0 place-items-center rounded-full ${done ? "bg-mint-400 text-white" : "bg-gradient-to-br from-rose-500 to-lav-400 text-white"}`}>{done ? <Check size={18} strokeWidth={3} /> : mission ? <Rocket size={17} /> : <Sprout size={18} />}</span>
        <div className="min-w-0 flex-1">
          <p className="font-bold">{s.name}</p>
          <div className="mt-1 flex flex-wrap items-center gap-1.5">
            {STEPS.map((st) => (
              <span key={st.key} className={`chip !px-2 text-[11px] ${s.steps?.[st.key] === "done" ? "bg-mint-100 text-mint-600 dark:bg-mint-400/15 dark:text-mint-400" : "bg-blush-100 text-plum-500 dark:bg-plum-800 dark:text-plum-400"}`}>
                {s.steps?.[st.key] === "done" && <Check size={10} strokeWidth={3} />} {mission ? st.mission : st.label}
              </span>
            ))}
            {current && (s.minutes || s.build_minutes) && (
              <span className="muted ml-1 inline-flex items-center gap-1 text-xs">
                <Clock size={12} /> ~{(s.minutes ?? 0) + (s.build_minutes ?? 0)} min
              </span>
            )}
          </div>
        </div>
        {current && <span className="btn-primary hidden sm:inline-flex">Continue <ArrowRight size={16} /></span>}
        {current && <ArrowRight className="text-rose-500 sm:hidden" />}
      </Link>
    </li>
  );
}

export function ProjectPage() {
  const { slug = "" } = useParams();
  const celebrate = useReward();
  const navigate = useNavigate();
  const q = useQuery({ queryKey: ["project", slug], queryFn: () => api<ProjectDetail>(`/projects/${slug}`) });
  const mission = useIsMission(slug, q.data);
  const start = useMutation({
    mutationFn: () => post<unknown>(`/projects/${slug}/start`),
    onSuccess: async (r) => {
      celebrate(r);
      const fresh = await q.refetch();
      const first = fresh.data?.stages[0];
      if (first) navigate(stagePath(slug, first.slug, "learn"));
    },
  });
  if (q.isLoading) return <Loading what="Opening the project" />;
  if (q.error) return <ErrorState error={q.error} retry={() => void q.refetch()} />;
  const p = q.data!;
  const sections = splitSections(p.intro_md);
  const story = sections.find((s) => /story/i.test(s.title));
  const rest = sections.filter((s) => s !== story && !/able to do/i.test(s.title));
  const pct = p.percent ?? 0;
  const stack = stackOf(p);

  return (
    <div>
      <Crumbs items={[{ to: "/journey", label: "Journey" }, { label: p.name }]} />
      <div className="card relative overflow-hidden p-6 sm:p-8" style={{ background: `linear-gradient(135deg, ${p.color ?? "#e84a8a"}1f, transparent 60%)` }}>
        <SparkleField />
        <div className="relative flex flex-wrap items-center gap-5">
          <ProjectIcon icon={p.icon} color={p.color} size={64} />
          <div className="order-last w-full min-w-0 sm:order-none sm:w-auto sm:flex-1">
            <p className="eyebrow">{mission ? (p.complete ? "Mission shipped ✦" : p.started ? "Mission in flight" : "Mission ready for launch") : p.complete ? "Bloomed ✿" : p.started ? "Growing now" : "Ready to start"}</p>
            <h1 className="text-3xl font-bold sm:text-4xl">{p.name}</h1>
            <p className="muted mt-1">{p.tagline}</p>
          </div>
          {p.started && (
            <div className="ml-auto sm:ml-0">
            <Ring percent={pct} size={96} stroke={10} from={p.color ?? "#e84a8a"} to="#b794f4" label={`${p.name} ${pct}% grown`}>
              <div>
                <p className="font-display text-xl font-bold">{Math.round(pct)}%</p>
                <p className="muted text-[10px] font-bold">{mission ? "shipped" : "grown"}</p>
              </div>
            </Ring>
            </div>
          )}
        </div>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_20rem] [&>*]:min-w-0">
        <div className="space-y-6">
          {p.started && (
            <section>
              <h2 className="mb-3 text-xl font-bold">{mission ? "Mission log" : "Your stages"}</h2>
              <ol className="space-y-2.5">
                {p.stages.map((s, i) => (
                  <StageRow key={s.slug || s.name} project={slug} s={s} prevName={p.stages[i - 1]?.name} mission={mission} />
                ))}
              </ol>
              {p.complete && (
                <div className="mt-4 flex items-center gap-3 rounded-2xl bg-mint-100/70 p-4 dark:bg-mint-400/10">
                  <Flower size={44} color="#5fd3a5" />
                  <p className="font-bold">{mission ? `${p.name} is shipped. Put it at the top of your resume and be ready to walk through every file.` : `You finished ${p.name}. It is yours forever, and it belongs on your CV.`}</p>
                </div>
              )}
            </section>
          )}
          {!p.started && (
            <div className="card flex flex-wrap items-center gap-4 p-5">
              <p className="flex-1 font-display text-lg font-bold">
                {mission ? "Launching adds the app's first files to your studio and installs its stack. Nothing runs that you do not run yourself." : "Ready when you are. Starting adds the app's first files to your studio."}
              </p>
              <button className="btn-primary px-6 py-3 text-base" onClick={() => start.mutate()} disabled={start.isPending}>
                {start.isPending ? (mission ? "Launching…" : "Planting…") : mission ? `Launch ${p.name}` : `Start ${p.name}`} {mission ? <Rocket size={18} /> : <ArrowRight size={18} />}
              </button>
              {start.error && <p className="w-full text-sm text-rose-600">{(start.error as Error).message}</p>}
            </div>
          )}
          <div className="card p-5 sm:p-7">
            {story && <Markdown md={`## ${story.title}\n${story.md}`} />}
            {rest.map((s) => (
              <Markdown key={s.title} md={s.title ? `## ${s.title}\n${s.md}` : s.md} />
            ))}
          </div>
        </div>
        <aside className="space-y-4">
          {mission && (stack.length > 0 || (p.dependencies?.length ?? 0) > 0) && (
            <div className="card p-5">
              <p className="eyebrow flex items-center gap-1.5">
                <Layers size={13} /> The stack
              </p>
              <p className="muted mt-1 text-sm">The real tools big systems run on. You will be able to point at the exact file where you used each one.</p>
              <StackBadges items={stack} className="mt-3" />
              {(p.install_command || (p.dependencies?.length ?? 0) > 0) && (
                <div className="mt-4">
                  <p className="flex items-center gap-1.5 text-xs font-bold">
                    <Terminal size={13} /> {p.started ? "Installed in your studio with" : "Launching runs"}
                  </p>
                  <code className="mt-1 block break-all rounded-xl bg-plum-950/90 px-3 py-2 font-mono [font-variant-ligatures:none] text-[11px] leading-relaxed text-rose-300">
                    {p.install_command ?? `uv add ${(p.dependencies ?? []).map((d) => (/[<>=~! ]/.test(d) ? `"${d}"` : d)).join(" ")}`}
                  </code>
                </div>
              )}
            </div>
          )}
          {p.outcomes && p.outcomes.length > 0 && (
            <div className="card p-5">
              <p className="eyebrow">{mission ? "What you will ship" : "You will be able to"}</p>
              <ul className="mt-3 space-y-2.5">
                {p.outcomes.map((o) => (
                  <li key={o} className="flex gap-2 text-sm">
                    <Check size={16} className="mt-0.5 shrink-0 text-rose-500" strokeWidth={3} /> {o}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {p.url_prefix && (
            <div className="card p-5 text-sm">
              <p className="eyebrow">Lives at</p>
              <p className="mt-1 font-mono font-bold">http://127.0.0.1:8000{p.url_prefix}</p>
              {p.app && <p className="muted mt-1">Django app: <span className="font-mono">{p.app}</span></p>}
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
