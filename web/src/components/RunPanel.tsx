import { useEffect, useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { CheckCircle2, ChevronDown, CircleAlert, CircleDashed, CircleMinus, Play, RotateCcw, Wrench } from "lucide-react";
import { post, type RunResponse, type RunResult, type TestResult } from "../api.ts";
import { useReward } from "../rewards.tsx";
import { burst } from "../confetti.ts";
import { Flower, Petal } from "./Art.tsx";

const RUNNING_LINES = [
  "Watering your code…",
  "Opening a fresh test database…",
  "Checking every petal…",
  "Asking Django nicely…",
  "Making sure earlier stages still bloom…",
  "Almost there, this is the fun part…",
];

const PHASE: Record<string, { title: string; help: string }> = {
  setup: {
    title: "Your studio could not start its Python",
    help: "This is about the setup, not your code. Check your internet for the first install, then try again. If it keeps happening, open Settings and look at the health check.",
  },
  check: {
    title: "Django spotted a problem before the checks",
    help: "Django reads your settings and models first. The technical details below name the file and line. Usually it is a typo in a model or a missing app in INSTALLED_APPS.",
  },
  migrations: {
    title: "Your models changed, but the migrations did not",
    help: "You changed the shape of your data. Press Make migrations below (or run it in your terminal), then Migrate, then run your checks again.",
  },
  crash: {
    title: "The checker stopped unexpectedly",
    help: "Not your fault. Try once more. If it repeats, restart Bloom from your terminal.",
  },
  tests: { title: "Almost there", help: "Open the check marked below: it says what was expected and what to look at." },
};

function prettyStage(slug: string) {
  return slug.replace(/^\d+-/, "").replace(/-/g, " ").replace(/^./, (c) => c.toUpperCase());
}

function TestRow({ t, open: initial }: { t: TestResult; open: boolean }) {
  const [open, setOpen] = useState(initial);
  const [tech, setTech] = useState(false);
  const icon =
    t.status === "pass" ? <CheckCircle2 size={18} className="text-mint-600 dark:text-mint-400" /> : t.status === "skip" ? <CircleMinus size={18} className="text-plum-300" /> : <CircleAlert size={18} className="text-rose-500" />;
  const expandable = !!(t.message || t.details);
  return (
    <li className="py-2.5">
      <button type="button" disabled={!expandable} onClick={() => setOpen((o) => !o)} className="flex w-full items-start gap-2.5 text-left disabled:cursor-default" aria-expanded={open}>
        <span className="mt-0.5">{icon}</span>
        <span className={`flex-1 ${t.status === "pass" ? "" : "font-bold"}`}>{t.title || t.id}</span>
        {expandable && <ChevronDown size={16} className={`mt-1 shrink-0 text-plum-400 transition ${open ? "rotate-180" : ""}`} />}
      </button>
      {open && (
        <div className="ml-7 mt-2 space-y-2 text-sm">
          {t.message && <p className="rounded-2xl bg-blush-100/80 px-3 py-2 dark:bg-plum-800">{t.message}</p>}
          {t.details && (
            <>
              <button className="text-xs font-bold text-rose-600 underline-offset-2 hover:underline dark:text-rose-300" onClick={() => setTech((v) => !v)}>
                {tech ? "Hide the technical details" : "Show the technical details"}
              </button>
              {tech && <pre className="log log-line">{t.details}</pre>}
            </>
          )}
        </div>
      )}
    </li>
  );
}

function StageGroup({ stage, tests, firstFail, isCurrent }: { stage: string; tests: TestResult[]; firstFail: TestResult | undefined; isCurrent: boolean }) {
  const ok = tests.every((t) => t.status === "pass" || t.status === "skip");
  // Earlier stages that still pass fold into one happy line, so her eye goes to what needs love.
  const [open, setOpen] = useState(!ok || isCurrent);
  return (
    <div className="rounded-3xl border border-blush-200 bg-white/70 px-4 py-2 dark:border-plum-800 dark:bg-plum-950/30">
      <button type="button" onClick={() => setOpen((o) => !o)} aria-expanded={open} className="flex w-full items-center gap-2 py-1 text-left text-xs font-bold uppercase tracking-wider text-plum-500">
        {ok ? <CheckCircle2 size={14} className="text-mint-600" /> : <CircleDashed size={14} className="text-rose-500" />}
        {prettyStage(stage)}
        {ok && !open && <span className="font-semibold normal-case tracking-normal text-mint-600 dark:text-mint-400">all {tests.length} checks still pass</span>}
        {!ok && !isCurrent && <span className="chip bg-peach-100 normal-case tracking-normal text-peach-500 dark:bg-peach-400/10">an earlier stage needs a look</span>}
        <ChevronDown size={14} className={`ml-auto transition ${open ? "rotate-180" : ""}`} />
      </button>
      {open && (
        <ul className="divide-y divide-blush-100 dark:divide-plum-800">
          {tests.map((t) => (
            <TestRow key={t.stage + t.id} t={t} open={t === firstFail} />
          ))}
        </ul>
      )}
    </div>
  );
}

export function ResultView({ result }: { result: RunResult }) {
  const [tech, setTech] = useState(false);
  const groups = new Map<string, TestResult[]>();
  for (const t of result.tests) groups.set(t.stage, [...(groups.get(t.stage) ?? []), t]);
  const firstFail = result.tests.find((t) => t.status === "fail" || t.status === "error");
  const phase = !result.ok ? PHASE[result.phase ?? "tests"] ?? PHASE.tests! : null;
  const passCount = result.summary?.pass ?? result.tests.filter((t) => t.status === "pass").length;
  return (
    <div className="space-y-4">
      {result.ok ? (
        <div className="flex items-center gap-4 rounded-3xl bg-gradient-to-r from-mint-100 to-blush-100 p-4 dark:from-mint-400/15 dark:to-rose-500/15">
          <Flower size={56} color="#5fd3a5" className="animate-pop shrink-0" />
          <div>
            <p className="font-display text-lg font-bold">All green. You built it!</p>
            <p className="muted text-sm">
              {passCount} checks passed{result.duration_ms ? ` in ${(result.duration_ms / 1000).toFixed(1)} s` : ""}. This is exactly what engineers do every day.
            </p>
          </div>
        </div>
      ) : (
        <div className="rounded-3xl border border-peach-200 bg-peach-100/70 p-4 dark:border-peach-400/20 dark:bg-peach-400/10">
          <p className="font-display text-lg font-bold">{phase!.title}</p>
          {result.message && <p className="mt-1">{result.message}</p>}
          <p className="muted mt-1 text-sm">{phase!.help}</p>
          {result.phase === "tests" && passCount > 0 && <p className="mt-2 text-sm font-bold text-mint-600 dark:text-mint-400">{passCount} checks already pass. You are close.</p>}
        </div>
      )}

      {[...groups.entries()].map(([stage, tests], gi) => (
        <StageGroup key={stage} stage={stage} tests={tests} firstFail={firstFail} isCurrent={gi === groups.size - 1} />
      ))}

      {(result.details || result.output) && (
        <div>
          <button className="text-xs font-bold text-rose-600 underline-offset-2 hover:underline dark:text-rose-300" onClick={() => setTech((v) => !v)}>
            {tech ? "Hide the technical details" : "Show the technical details"}
          </button>
          {tech && <pre className="log log-line mt-2">{[result.details, result.output].filter(Boolean).join("\n\n")}</pre>}
        </div>
      )}
    </div>
  );
}

function Running() {
  const [i, setI] = useState(0);
  useEffect(() => {
    const t = window.setInterval(() => setI((n) => (n + 1) % RUNNING_LINES.length), 1600);
    return () => window.clearInterval(t);
  }, []);
  return (
    <div className="flex items-center gap-4 rounded-3xl bg-gradient-to-r from-blush-100 to-lav-100 p-5 dark:from-plum-800 dark:to-plum-850" role="status" aria-live="polite">
      <div className="relative size-14 shrink-0">
        {[0, 60, 120, 180, 240, 300].map((r, k) => (
          <span key={r} className="absolute inset-0 grid animate-pulse place-items-center" style={{ transform: `rotate(${r}deg)`, animationDelay: `${k * 0.2}s` }}>
            <Petal size={16} className="-translate-y-4 text-rose-400" />
          </span>
        ))}
        <span className="absolute inset-0 m-auto size-4 rounded-full bg-peach-400" />
      </div>
      <div>
        <p className="font-display font-bold">Running your checks</p>
        <p key={i} className="muted animate-rise text-sm">
          {RUNNING_LINES[i]}
        </p>
      </div>
    </div>
  );
}

/** "Run my checks": runs the grader (sync), shows a cute running state, then the grouped result. */
export function RunPanel({ project, stage, lastRun, onPassed }: { project: string; stage: string; lastRun: RunResult | null; onPassed?: () => void }) {
  const celebrate = useReward();
  const btn = useRef<HTMLButtonElement>(null);
  const [result, setResult] = useState<RunResult | null>(lastRun);
  useEffect(() => {
    setResult(lastRun);
  }, [lastRun, stage]);
  const run = useMutation({
    mutationFn: () => post<RunResponse>(`/projects/${project}/stages/${stage}/run`),
    onSuccess: (r) => {
      setResult(r.result);
      if (r.passed) {
        if (!r.reward?.project_complete && !r.reward?.tier_up) burst("medium");
        onPassed?.();
      }
      celebrate(r, btn.current);
    },
  });
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <button ref={btn} className="btn-primary px-6 py-3 text-base" onClick={() => run.mutate()} disabled={run.isPending}>
          {result && !result.ok ? <RotateCcw size={18} /> : <Play size={18} />}
          {run.isPending ? "Checking…" : result && !result.ok ? "Run my checks again" : "Run my checks"}
        </button>
        <p className="muted text-sm">Bloom runs this stage's checks and every earlier one, on a fresh test database. Your real data is safe.</p>
      </div>
      {run.isPending && <Running />}
      {run.error && (
        <div role="alert" className="flex gap-3 rounded-3xl bg-peach-100 p-4 text-sm dark:bg-peach-400/10">
          <Wrench size={18} className="shrink-0 text-peach-500" />
          <p>{(run.error as Error).message}</p>
        </div>
      )}
      {!run.isPending && result && <ResultView result={result} />}
    </div>
  );
}
