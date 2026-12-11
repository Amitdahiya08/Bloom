import { useEffect, useState } from "react";
import { Navigate, useNavigate } from "react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ArrowRight, Check, FolderHeart, Heart, Loader2 } from "lucide-react";
import { api, ApiError, nextActionPath, post, type State, type WelcomeBody, type WorkspaceCreateResponse, type WorkspaceProgress } from "../api.ts";
import { useAppState } from "../App.tsx";
import { useReward } from "../rewards.tsx";
import { burst } from "../confetti.ts";
import { Flower, Logo, SparkleField } from "../components/Art.tsx";
import { Ring } from "../components/Charts.tsx";
import { firstName } from "../components/ui.tsx";

const PACKAGES = [
  { value: "Entry-level SDE", title: "Entry-level SDE", line: "Solid engineering foundations: web, databases, APIs." },
  { value: "8 LPA", title: "8 LPA", line: "Product companies. Logins, APIs, tests." },
  { value: "12 LPA", title: "12 LPA", line: "Interview-ready engineer. The full bloom." },
];
const GOALS = [
  { xp: 30, title: "Easy", line: "About 10 minutes a day. A lesson and a quiz." },
  { xp: 60, title: "Regular", line: "About 25 minutes. One step of a stage.", pick: true },
  { xp: 120, title: "Serious", line: "An hour. A whole stage most days." },
];
const WHY_IDEAS = ["A job I am proud of", "Financial freedom", "To build my own ideas", "To prove to myself I can"];

const CREATE_STEPS = ["Copying your studio", "Installing Python 3.13", "Installing Django and friends", "Setting up your database", "Watering the first seed"];

function Dots({ step, total }: { step: number; total: number }) {
  return (
    <div className="flex justify-center gap-1.5" aria-label={`Step ${step + 1}`}>
      {Array.from({ length: total }, (_, i) => (
        <span key={i} className={`h-1.5 rounded-full transition-all ${i === step ? "w-6 bg-rose-500" : i < step ? "w-1.5 bg-rose-300" : "w-1.5 bg-blush-200 dark:bg-plum-700"}`} />
      ))}
    </div>
  );
}

function Choice({ selected, onClick, title, line }: { selected: boolean; onClick: () => void; title: string; line: string }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={selected}
      className={`flex w-full items-center gap-3 rounded-2xl border-2 p-4 text-left transition ${selected ? "border-rose-400 bg-blush-100/80 shadow-[0_6px_20px_-10px_rgba(232,74,138,0.6)] dark:bg-plum-800" : "border-blush-200 bg-white hover:border-rose-300 dark:border-plum-700 dark:bg-plum-900"}`}
    >
      <span className={`grid size-6 shrink-0 place-items-center rounded-full border-2 ${selected ? "border-rose-500 bg-rose-500 text-white" : "border-blush-300 dark:border-plum-600"}`}>{selected && <Check size={14} strokeWidth={3} />}</span>
      <span>
        <span className="block font-display text-lg font-bold">{title}</span>
        <span className="muted block text-sm">{line}</span>
      </span>
    </button>
  );
}

export function Welcome() {
  const state = useAppState();
  const s = state.data!;
  const [step, setStep] = useState<number>(() => (!s.learner ? 0 : !s.workspace.ready ? 4 : 5));
  const [form, setForm] = useState<WelcomeBody>({ name: "", why: "", target_package: "8 LPA", daily_goal_xp: 60 });
  const [path, setPath] = useState(s.workspace.path || s.settings.workspace_path || "");
  const [createStep, setCreateStep] = useState(0);
  const [log, setLog] = useState<string>("");
  const celebrate = useReward();
  const qc = useQueryClient();
  const navigate = useNavigate();

  const saveLearner = useMutation({
    mutationFn: (b: WelcomeBody) => post<unknown>("/learner", { ...b, name: b.name?.trim() || null }),
    onSuccess: (r) => {
      celebrate(r);
      setStep(4);
    },
  });
  const create = useMutation({
    mutationFn: () => post<WorkspaceCreateResponse>("/workspace/create", path.trim() ? { path: path.trim() } : {}),
    onSuccess: (r) => {
      setLog(Array.isArray(r.log) ? r.log.join("\n") : (r.log ?? ""));
      if (r.ok) {
        celebrate(r);
        setStep(5);
        window.setTimeout(() => burst("big"), 300);
      }
    },
  });
  const progress = useQuery({
    queryKey: ["workspace-progress"],
    queryFn: () => api<WorkspaceProgress>("/workspace/progress"),
    enabled: create.isPending,
    refetchInterval: 900,
  });
  const liveStep = create.isPending && progress.data?.running ? progress.data.step : "";
  const liveLines = create.isPending && progress.data?.running ? progress.data.lines.slice(-4) : [];
  // Real steps from the server, in the order they appear; the timed list is only a fallback.
  const [seen, setSeen] = useState<string[]>([]);
  useEffect(() => {
    if (liveStep) setSeen((xs) => (xs.includes(liveStep) ? xs : [...xs, liveStep]));
  }, [liveStep]);
  useEffect(() => {
    if (!create.isPending) return;
    setSeen([]);
    setCreateStep(0);
    const t = window.setInterval(() => setCreateStep((n) => Math.min(n + 1, CREATE_STEPS.length - 1)), 2200);
    return () => window.clearInterval(t);
  }, [create.isPending]);

  if (step === 5 && !create.isSuccess && s.learner && s.workspace.ready) return <Navigate to="/" replace />;

  const name = firstName(step >= 4 ? s.learner?.name : form.name);
  const card = "card relative mx-auto w-full max-w-xl overflow-hidden p-6 sm:p-9";

  return (
    <div className="flex min-h-screen flex-col items-center justify-center px-4 py-10">
      <div className="mb-6 flex items-center gap-2 font-display text-xl font-bold">
        <Logo size={30} /> Bloom
      </div>

      {step === 0 && (
        <form
          className={card}
          onSubmit={(e) => {
            e.preventDefault();
            setStep(1);
          }}
        >
          <SparkleField />
          <Dots step={0} total={4} />
          <Flower size={84} className="mx-auto mt-6 animate-sway" />
          <h1 className="mt-4 text-center text-3xl font-bold sm:text-4xl">Hello, future engineer</h1>
          <p className="muted mx-auto mt-2 max-w-md text-center">
            You already know Python. Bloom turns that into a software engineering job, one small win at a time. Four quick questions and we begin.
          </p>
          <label htmlFor="w-name" className="mt-8 block font-bold">
            What should Bloom call you? <span className="muted font-normal">(optional)</span>
          </label>
          <input id="w-name" className="input mt-2" autoFocus maxLength={40} value={form.name ?? ""} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Your first name" />
          <p className="muted mt-1.5 text-xs">It stays on this computer. It is never sent to any AI.</p>
          <button className="btn-primary mt-8 w-full py-3 text-base">
            {form.name?.trim() ? `Nice to meet you, ${firstName(form.name)}` : "Let's begin"} <ArrowRight size={18} />
          </button>
        </form>
      )}

      {step === 1 && (
        <form
          className={card}
          onSubmit={(e) => {
            e.preventDefault();
            setStep(2);
          }}
        >
          <Dots step={1} total={4} />
          <Heart className="mx-auto mt-6 text-rose-400" size={40} fill="currentColor" />
          <h1 className="mt-3 text-center text-2xl font-bold sm:text-3xl">Why do you want to become a software engineer?</h1>
          <p className="muted mx-auto mt-2 max-w-md text-center text-sm">Write it in your own words. Bloom keeps it on your home page, so on slow days you remember why you started.</p>
          <textarea
            className="input mt-6 min-h-32 resize-y"
            autoFocus
            required
            maxLength={400}
            value={form.why}
            onChange={(e) => setForm({ ...form, why: e.target.value })}
            placeholder="I want to…"
            aria-label="Your reason"
          />
          <div className="mt-3 flex flex-wrap gap-2">
            {WHY_IDEAS.map((w) => (
              <button key={w} type="button" className="chip bg-blush-100 py-1 text-rose-700 hover:bg-blush-200 dark:bg-plum-800 dark:text-rose-300" onClick={() => setForm({ ...form, why: form.why ? `${form.why.trim()} ${w}.` : `${w}.` })}>
                + {w}
              </button>
            ))}
          </div>
          <div className="mt-8 flex gap-2">
            <button type="button" className="btn-ghost" onClick={() => setStep(0)}>
              <ArrowLeft size={16} /> Back
            </button>
            <button className="btn-primary flex-1 py-3 text-base" disabled={!form.why.trim()}>
              This is my why <ArrowRight size={18} />
            </button>
          </div>
        </form>
      )}

      {step === 2 && (
        <div className={card}>
          <Dots step={2} total={4} />
          <h1 className="mt-6 text-center text-2xl font-bold sm:text-3xl">What are you aiming for?</h1>
          <p className="muted mx-auto mt-2 max-w-md text-center text-sm">Every milestone in Bloom is a real readiness level. Aim high; you will pass the others on the way.</p>
          <div className="mt-6 space-y-2.5">
            {PACKAGES.map((p) => (
              <Choice key={p.value} selected={form.target_package === p.value} onClick={() => setForm({ ...form, target_package: p.value })} title={p.title} line={p.line} />
            ))}
          </div>
          <div className="mt-8 flex gap-2">
            <button type="button" className="btn-ghost" onClick={() => setStep(1)}>
              <ArrowLeft size={16} /> Back
            </button>
            <button className="btn-primary flex-1 py-3 text-base" onClick={() => setStep(3)}>
              Next <ArrowRight size={18} />
            </button>
          </div>
        </div>
      )}

      {step === 3 && (
        <div className={card}>
          <Dots step={3} total={4} />
          <h1 className="mt-6 text-center text-2xl font-bold sm:text-3xl">A daily goal you can keep</h1>
          <p className="muted mx-auto mt-2 max-w-md text-center text-sm">Small and steady beats big and rare. You can change this any time.</p>
          <div className="mt-6 space-y-2.5">
            {GOALS.map((g) => (
              <Choice key={g.xp} selected={form.daily_goal_xp === g.xp} onClick={() => setForm({ ...form, daily_goal_xp: g.xp })} title={`${g.title} · ${g.xp} XP`} line={g.line} />
            ))}
          </div>
          {saveLearner.error && <p className="mt-3 text-sm text-rose-600">{(saveLearner.error as Error).message}</p>}
          <div className="mt-8 flex gap-2">
            <button type="button" className="btn-ghost" onClick={() => setStep(2)}>
              <ArrowLeft size={16} /> Back
            </button>
            <button className="btn-primary flex-1 py-3 text-base" disabled={saveLearner.isPending} onClick={() => saveLearner.mutate(form)}>
              {saveLearner.isPending ? "Saving…" : "That's me"} <ArrowRight size={18} />
            </button>
          </div>
        </div>
      )}

      {step === 4 && (
        <div className={card}>
          <SparkleField />
          <FolderHeart className="mx-auto text-rose-400" size={44} />
          <h1 className="mt-3 text-center text-2xl font-bold sm:text-3xl">Let's build your studio{name ? `, ${name}` : ""}</h1>
          <p className="muted mx-auto mt-2 max-w-md text-center text-sm">
            Your studio is a real Django project on your computer. Every app you build lives in it. Bloom installs Python and Django for you; the first time takes a minute or two.
          </p>
          {!create.isPending && !create.isSuccess && (
            <>
              <label htmlFor="w-path" className="mt-6 block text-sm font-bold">
                Where should it live?
              </label>
              <input id="w-path" className="input mt-2 font-mono text-sm" value={path} onChange={(e) => setPath(e.target.value)} />
              <p className="muted mt-1.5 text-xs">The default is perfect. Bloom only writes inside this folder.</p>
            </>
          )}
          {create.isPending && (
            <ol className="mt-6 space-y-2" aria-live="polite">
              {(seen.length ? seen : CREATE_STEPS).map((c, i, list) => (
                <li key={c} className={`flex items-center gap-3 rounded-2xl px-3 py-2 transition ${i === (seen.length ? list.length - 1 : createStep) ? "bg-blush-100 font-bold dark:bg-plum-800" : i < (seen.length ? list.length - 1 : createStep) ? "text-mint-600 dark:text-mint-400" : "muted"}`}>
                  {i < (seen.length ? list.length - 1 : createStep) ? <Check size={18} /> : i === (seen.length ? list.length - 1 : createStep) ? <Loader2 size={18} className="animate-spin text-rose-500" /> : <span className="size-[18px] rounded-full border-2 border-blush-200 dark:border-plum-700" />}
                  {c}
                  {i === (seen.length ? list.length - 1 : createStep) && "…"}
                </li>
              ))}
            </ol>
          )}
          {create.isPending && liveLines.length > 0 && (
            <div className="mt-3 rounded-2xl bg-blush-100/60 p-3 text-xs dark:bg-plum-850" aria-live="polite">
              {liveLines.length > 0 && <pre className="mt-1 whitespace-pre-wrap font-mono text-plum-500">{liveLines.join("\n")}</pre>}
            </div>
          )}
          {create.data && !create.data.ok && (
            <div role="alert" className="mt-4 rounded-2xl bg-peach-100 p-3 text-sm dark:bg-peach-400/10">
              <p className="font-bold">{create.data.error ?? "The studio could not be created."}</p>
              {create.data.fix && <p className="mt-1">{create.data.fix}</p>}
            </div>
          )}
          {create.error && (
            <div role="alert" className="mt-4 rounded-2xl bg-peach-100 p-3 text-sm dark:bg-peach-400/10">
              <p className="font-bold">{(create.error as Error).message}</p>
              {create.error instanceof ApiError && create.error.fix && <p className="mt-1">{create.error.fix}</p>}
              {create.error instanceof ApiError && create.error.body.log ? (
                <pre className="log log-line mt-2">{Array.isArray(create.error.body.log) ? (create.error.body.log as string[]).join("\n") : String(create.error.body.log)}</pre>
              ) : null}
            </div>
          )}
          {log && !create.data?.ok && <pre className="log log-line mt-3">{log}</pre>}
          {!create.isPending && (
            <button className="btn-primary mt-8 w-full py-3 text-base" onClick={() => create.mutate()}>
              {create.isError || create.data ? "Try again" : "Create my studio"} <ArrowRight size={18} />
            </button>
          )}
        </div>
      )}

      {step === 5 && <Done state={s} log={log} onGo={() => (void qc.invalidateQueries(), navigate(nextActionPath(s.next_action)))} />}
    </div>
  );
}

function Done({ state, log, onGo }: { state: State; log: string; onGo: () => void }) {
  const pct = Math.max(3, state.meter.percent || 3);
  return (
    <div className="card animate-pop relative mx-auto w-full max-w-xl overflow-hidden p-6 text-center sm:p-9">
      <SparkleField />
      <p className="eyebrow">Your studio is ready</p>
      <div className="mt-5 flex justify-center">
        <Ring percent={pct} size={170} label={`Engineer meter ${pct}%`}>
          <div>
            <p className="font-display text-4xl font-bold">{Math.round(pct)}%</p>
            <p className="muted text-xs font-bold">engineer</p>
          </div>
        </Ring>
      </div>
      <h1 className="mt-5 text-3xl font-bold">You're already {Math.round(pct)}% engineer!</h1>
      <p className="muted mx-auto mt-2 max-w-md">You set up a real Django project. Every working engineer did exactly this on their first day. Your first project is waiting.</p>
      {log && (
        <details className="mt-4 text-left">
          <summary className="cursor-pointer text-center text-xs font-bold text-rose-500">What Bloom just did</summary>
          <pre className="log log-line mt-2">{log}</pre>
        </details>
      )}
      <button className="btn-primary mt-8 w-full py-3.5 text-base" onClick={onGo} autoFocus>
        Start my first project <ArrowRight size={18} />
      </button>
    </div>
  );
}
