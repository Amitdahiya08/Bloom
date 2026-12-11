import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, Check, ClipboardCopy, Database, ExternalLink, FolderOpen, KeyRound, Lightbulb, Lock, Play, Square, Terminal, UserPlus, Wand2 } from "lucide-react";
import { api, post, rewardOf, siteLines, type ChecklistResponse, type CommandName, type CommandResponse, type HintLevel, type HintsRevealed, type SiteInfo } from "../api.ts";
import { useReward } from "../rewards.tsx";
import { burst } from "../confetti.ts";

/** Copies a prompt that turns ChatGPT/Claude into a patient tutor for this stage (SPEC section 8). */
export function BuildWithAI({ project, stage }: { project: string; stage: string }) {
  const [state, setState] = useState<"idle" | "copying" | "copied" | "error">("idle");
  const [prompt, setPrompt] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fetchPrompt = async () => {
    const p = await api<{ prompt: string }>(`/projects/${project}/stages/${stage}/build-prompt`);
    setPrompt(p.prompt);
    return p.prompt;
  };
  const copy = async () => {
    setState("copying");
    setError(null);
    try {
      const p = await fetchPrompt();
      await navigator.clipboard.writeText(p);
      setState("copied");
      setTimeout(() => setState("idle"), 4000);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      setState("error");
    }
  };
  return (
    <section className="rounded-3xl border border-lav-200 bg-gradient-to-br from-lav-100/80 to-white p-4 dark:border-plum-700 dark:from-plum-850 dark:to-plum-900">
      <div className="flex flex-wrap items-center gap-3">
        <span className="grid size-10 shrink-0 place-items-center rounded-2xl bg-lav-400 text-white">
          <Bot size={20} />
        </span>
        <div className="min-w-[13rem] flex-1">
          <p className="font-display font-bold">Build it with your AI tutor</p>
          <p className="muted text-sm">Copies a prompt for ChatGPT or Claude with this stage and your studio's files. It guides you step by step while you type every line yourself. That is where the learning happens.</p>
        </div>
        <button type="button" onClick={copy} disabled={state === "copying"} className="btn shrink-0 bg-lav-500 text-white hover:bg-lav-400">
          {state === "copied" ? <Check size={16} /> : <ClipboardCopy size={16} />}
          {state === "copied" ? "Copied. Paste it into your AI" : state === "copying" ? "Copying…" : "Copy build prompt"}
        </button>
      </div>
      {error && <p className="mt-2 text-sm text-rose-600">Could not copy: {error}</p>}
      <details
        className="mt-2"
        onToggle={(e) => {
          if ((e.currentTarget as HTMLDetailsElement).open && !prompt) fetchPrompt().catch((err) => setError(String(err)));
        }}
      >
        <summary className="cursor-pointer text-xs font-bold text-lav-500">See what gets copied</summary>
        {prompt && <pre className="mt-2 max-h-80 overflow-auto whitespace-pre-wrap rounded-2xl bg-white p-3 font-mono text-xs dark:bg-plum-950">{prompt}</pre>}
      </details>
    </section>
  );
}

const LEVELS: { key: HintLevel; label: string; blurb: string }[] = [
  { key: "nudge", label: "A gentle nudge", blurb: "Points you at the right file or idea." },
  { key: "approach", label: "The plan", blurb: "The approach, in words." },
  { key: "almost", label: "Almost there", blurb: "A skeleton with blanks to fill." },
];

/** Hints unlock in order: nudge → approach → almost. */
export function HintLadder({ project, stage, revealed }: { project: string; stage: string; revealed: HintsRevealed }) {
  const qc = useQueryClient();
  const [local, setLocal] = useState<HintsRevealed>(revealed);
  useEffect(() => {
    setLocal(revealed);
  }, [revealed]);
  const reveal = useMutation({
    mutationFn: (level: HintLevel) => post<{ text: string }>(`/projects/${project}/stages/${stage}/hint`, { level }),
    onSuccess: (r, level) => {
      setLocal((h) => ({ ...h, [level]: r.text }));
      void qc.invalidateQueries({ queryKey: ["stage", project, stage] });
    },
  });
  const nextIdx = LEVELS.findIndex((l) => !local[l.key]);
  return (
    <section className="card p-4 sm:p-5">
      <div className="flex items-center gap-2">
        <Lightbulb size={18} className="text-peach-500" />
        <h3 className="font-display text-lg font-bold">Stuck? Hints, one petal at a time</h3>
      </div>
      <p className="muted mt-1 text-sm">Try for a few minutes first. Passing without hints earns a little bonus, but using them is completely fine.</p>
      <ol className="mt-3 space-y-2">
        {LEVELS.map((l, i) => {
          const text = local[l.key];
          const isNext = i === nextIdx;
          return (
            <li key={l.key} className={`rounded-2xl border p-3 ${text ? "border-peach-200 bg-peach-100/60 dark:border-peach-400/20 dark:bg-peach-400/10" : "border-blush-200 dark:border-plum-800"}`}>
              <div className="flex items-center gap-2">
                <span className="grid size-6 place-items-center rounded-full bg-peach-400 text-xs font-bold text-white">{i + 1}</span>
                <span className="font-bold">{l.label}</span>
                {!text &&
                  (isNext ? (
                    <button className="btn-soft ml-auto !py-1 text-xs" onClick={() => reveal.mutate(l.key)} disabled={reveal.isPending}>
                      Show
                    </button>
                  ) : (
                    <span className="muted ml-auto inline-flex items-center gap-1 text-xs">
                      <Lock size={12} /> after hint {i}
                    </span>
                  ))}
              </div>
              {text ? (
                l.key === "almost" ? (
                  <pre className="log log-line mt-2 bg-plum-850">{text}</pre>
                ) : (
                  <p className="mt-1.5 text-sm" data-ask-ai>
                    {text}
                  </p>
                )
              ) : (
                <p className="muted mt-0.5 text-xs">{l.blurb}</p>
              )}
            </li>
          );
        })}
      </ol>
    </section>
  );
}

function CommandOutput({ r }: { r: CommandResponse }) {
  return (
    <div className="mt-3">
      <p className="flex items-center gap-1.5 font-mono text-xs text-plum-500">
        <Terminal size={12} /> {r.command}
      </p>
      <pre className={`log log-line mt-1 ${r.ok ? "" : "ring-2 ring-peach-400"}`}>{r.output || (r.ok ? "Done." : "It did not work.")}</pre>
    </div>
  );
}

/** Make migrations, Migrate, her running site, Open folder, Create admin user. Each shows the real terminal command. */
export function CommandHelpers({ urlPrefix }: { urlPrefix?: string }) {
  const qc = useQueryClient();
  const site = useQuery({ queryKey: ["site"], queryFn: () => api<SiteInfo>("/site"), refetchInterval: (q) => (q.state.data?.running ? 4000 : false) });
  const [out, setOut] = useState<CommandResponse | null>(null);
  const [showAdmin, setShowAdmin] = useState(false);
  const [admin, setAdmin] = useState({ username: "admin", password: "", email: "" });
  const cmd = useMutation({
    mutationFn: (body: { name: CommandName; username?: string; password?: string; email?: string }) => post<CommandResponse>("/workspace/command", body),
    onSuccess: (r) => setOut(r),
    onError: (e) => setOut({ ok: false, command: "", output: (e as Error).message }),
  });
  const siteToggle = useMutation({
    mutationFn: (start: boolean) => post<SiteInfo>(start ? "/site/start" : "/site/stop"),
    onSuccess: (s) => {
      qc.setQueryData(["site"], s);
      void qc.invalidateQueries({ queryKey: ["state"] });
    },
  });
  const openFolder = useMutation({ mutationFn: () => post("/workspace/open") });
  const running = !!site.data?.running;
  const base = (site.data?.url ?? "http://127.0.0.1:8000").replace(/\/$/, "");
  const myUrl = `${base}${urlPrefix ?? "/"}`;
  const lines = siteLines(site.data);
  const busy = cmd.isPending ? (cmd.variables?.name ?? null) : null;
  return (
    <section className="card p-4 sm:p-5">
      <div className="flex items-center gap-2">
        <Wand2 size={18} className="text-rose-500" />
        <h3 className="font-display text-lg font-bold">Helpers</h3>
      </div>
      <p className="muted mt-1 text-sm">One click runs it for you. The exact terminal command is shown too, so you learn it.</p>
      <div className="mt-3 flex flex-wrap gap-2">
        <button className="btn-soft" onClick={() => cmd.mutate({ name: "makemigrations" })} disabled={!!busy}>
          <Database size={16} /> {busy === "makemigrations" ? "Making…" : "Make migrations"}
        </button>
        <button className="btn-soft" onClick={() => cmd.mutate({ name: "migrate" })} disabled={!!busy}>
          <Database size={16} /> {busy === "migrate" ? "Migrating…" : "Migrate"}
        </button>
        <button className="btn-soft" onClick={() => setShowAdmin((v) => !v)}>
          <UserPlus size={16} /> Create admin user
        </button>
        <button className="btn-soft" onClick={() => openFolder.mutate()} disabled={openFolder.isPending}>
          <FolderOpen size={16} /> {openFolder.isSuccess ? "Opened" : "Open folder"}
        </button>
      </div>

      {showAdmin && (
        <form
          className="mt-3 grid gap-2 rounded-2xl bg-blush-100/60 p-3 sm:grid-cols-3 dark:bg-plum-850"
          onSubmit={(e) => {
            e.preventDefault();
            cmd.mutate({ name: "createsuperuser", ...admin });
          }}
        >
          <label className="text-xs font-bold">
            Username
            <input className="input mt-1 !py-1.5" required value={admin.username} onChange={(e) => setAdmin({ ...admin, username: e.target.value })} autoComplete="off" />
          </label>
          <label className="text-xs font-bold">
            Password
            <input className="input mt-1 !py-1.5" required type="password" minLength={4} value={admin.password} onChange={(e) => setAdmin({ ...admin, password: e.target.value })} autoComplete="new-password" />
          </label>
          <label className="text-xs font-bold">
            Email (optional)
            <input className="input mt-1 !py-1.5" type="email" value={admin.email} onChange={(e) => setAdmin({ ...admin, email: e.target.value })} />
          </label>
          <p className="muted text-xs sm:col-span-2">
            <KeyRound size={12} className="mr-1 inline" />
            This is only for your own site on this computer. Log in at <span className="font-mono">/admin/</span>.
          </p>
          <button className="btn-primary !py-1.5" disabled={busy === "createsuperuser"}>
            {busy === "createsuperuser" ? "Creating…" : "Create"}
          </button>
        </form>
      )}

      {out && <CommandOutput r={out} />}

      <div className="mt-4 rounded-2xl border border-blush-200 p-3 dark:border-plum-800">
        <div className="flex flex-wrap items-center gap-2">
          <span className={`size-2.5 rounded-full ${running ? "bg-mint-400 shadow-[0_0_0_4px_rgba(95,211,165,0.25)]" : "bg-plum-300"}`} />
          <span className="font-bold">{running ? "Your site is running" : "Your site is resting"}</span>
          <div className="ml-auto flex flex-wrap gap-2">
            {running && (
              <a className="btn-primary !py-1.5" href={myUrl} target="_blank" rel="noreferrer">
                <ExternalLink size={15} /> Open {urlPrefix ?? "/"}
              </a>
            )}
            <button className="btn-soft !py-1.5" onClick={() => siteToggle.mutate(!running)} disabled={siteToggle.isPending}>
              {running ? <Square size={14} /> : <Play size={14} />}
              {siteToggle.isPending ? (running ? "Stopping…" : "Starting…") : running ? "Stop" : "Open my site"}
            </button>
          </div>
        </div>
        <p className="mt-1 font-mono text-xs text-plum-500">uv run python manage.py runserver 127.0.0.1:8000</p>
        {running && lines.length > 0 && <pre className="log log-line mt-2 max-h-40">{lines.slice(-12).join("\n")}</pre>}
        {siteToggle.error && <p className="mt-2 text-sm text-rose-600">{(siteToggle.error as Error).message}</p>}
      </div>
    </section>
  );
}

/** Self-checked stages (graded: false): "Done when" items as checkboxes; all ticked = stage done. */
export function Checklist({ project, stage, items, checked, onDone }: { project: string; stage: string; items: string[]; checked: boolean[] | undefined; onDone?: () => void }) {
  const celebrate = useReward();
  const [state, setState] = useState<boolean[]>(() => items.map((_, i) => !!checked?.[i]));
  useEffect(() => {
    setState(items.map((_, i) => !!checked?.[i]));
  }, [items, checked]);
  const ref = useRef<HTMLDivElement>(null);
  const save = useMutation({
    mutationFn: (next: boolean[]) => post<ChecklistResponse>(`/projects/${project}/stages/${stage}/checklist`, { items: next }),
    onSuccess: (r) => {
      // The server returns the reward at top level here (plus done/checklist).
      const rw = rewardOf(r);
      if (r.done && rw && rw.xp > 0) {
        if (!rw.project_complete && !rw.tier_up) burst("medium");
        onDone?.();
      }
      celebrate(r, ref.current);
    },
  });
  const all = state.every(Boolean);
  return (
    <section className="card p-4 sm:p-5" ref={ref}>
      <h3 className="font-display text-lg font-bold">Tick these off yourself</h3>
      <p className="muted mt-1 text-sm">This stage is self-checked. Be honest with yourself; when everything is ticked, the stage is done.</p>
      <ul className="mt-3 space-y-2">
        {items.map((it, i) => (
          <li key={i}>
            <label className={`flex cursor-pointer items-start gap-3 rounded-2xl border p-3 transition ${state[i] ? "border-mint-400/60 bg-mint-100/60 dark:bg-mint-400/10" : "border-blush-200 hover:bg-blush-100/60 dark:border-plum-800 dark:hover:bg-plum-850"}`}>
              <input
                type="checkbox"
                className="mt-0.5 size-5 accent-rose-500"
                checked={!!state[i]}
                onChange={(e) => {
                  const next = state.map((v, k) => (k === i ? e.target.checked : v));
                  setState(next);
                  save.mutate(next);
                }}
              />
              <span className={state[i] ? "line-through decoration-rose-300" : ""}>{it}</span>
            </label>
          </li>
        ))}
      </ul>
      {all && <p className="mt-3 font-bold text-mint-600 dark:text-mint-400">All done. Lovely work ♡</p>}
    </section>
  );
}
