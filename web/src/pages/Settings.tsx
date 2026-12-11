import { useState } from "react";
import { useNavigate } from "react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, BellOff, CheckCircle2, CircleAlert, Monitor, Moon, Sun } from "lucide-react";
import { api, post, type AiTarget, type Health, type Settings, type Theme } from "../api.ts";
import { useAppState } from "../App.tsx";
import { applyTheme } from "../theme.ts";
import { chime } from "../sound.ts";
import { SectionTitle } from "../components/ui.tsx";
import { PreviewCard } from "../components/Preview.tsx";

function Segmented<T extends string>({ value, options, onChange, label }: { value: T; options: { value: T; label: string; icon?: React.ReactNode }[]; onChange: (v: T) => void; label: string }) {
  return (
    <div role="radiogroup" aria-label={label} className="flex w-full gap-1 rounded-2xl bg-blush-100 p-1 sm:inline-flex sm:w-auto sm:rounded-full dark:bg-plum-800">
      {options.map((o) => (
        <button
          key={o.value}
          role="radio"
          aria-checked={value === o.value}
          onClick={() => onChange(o.value)}
          className={`inline-flex flex-1 flex-col items-center justify-center gap-0.5 rounded-xl px-2 py-1.5 text-center sm:flex-row sm:gap-1.5 text-sm font-bold leading-tight transition sm:flex-none sm:rounded-full sm:px-3.5 ${value === o.value ? "bg-white text-rose-600 shadow-sm dark:bg-plum-950 dark:text-rose-300" : "text-plum-500 hover:text-rose-600 dark:text-plum-300"}`}
        >
          {o.icon && <span className="shrink-0">{o.icon}</span>}
          {o.label}
        </button>
      ))}
    </div>
  );
}

function HealthRow({ ok, label, detail }: { ok: boolean; label: string; detail?: string }) {
  return (
    <li className="flex items-start gap-2.5 py-2">
      {ok ? <CheckCircle2 size={18} className="mt-0.5 text-mint-600" /> : <CircleAlert size={18} className="mt-0.5 text-peach-500" />}
      <div>
        <p className="font-bold">{label}</p>
        {detail && <p className="muted break-all font-mono text-xs">{detail}</p>}
      </div>
    </li>
  );
}

export function SettingsPage() {
  const { data: s } = useAppState();
  const qc = useQueryClient();
  const navigate = useNavigate();
  const health = useQuery({ queryKey: ["health"], queryFn: () => api<Health>("/health") });
  const [path, setPath] = useState<string | null>(null);
  const [confirm, setConfirm] = useState("");
  const save = useMutation({
    mutationFn: (patch: Partial<Settings>) => post<Settings>("/settings", { ...s!.settings, ...patch }),
    onMutate: (patch) => {
      if (patch.theme) applyTheme(patch.theme);
    },
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["state"] }),
  });
  const reset = useMutation({
    mutationFn: () => post("/reset", { confirm: "RESET" }),
    onSuccess: async () => {
      await qc.invalidateQueries();
      navigate("/welcome");
    },
  });
  if (!s) return null;
  const st = s.settings;
  const uvOk = !!health.data?.uv;

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div>
        <p className="eyebrow">Settings</p>
        <h1 className="text-3xl font-bold">Make Bloom yours</h1>
      </div>

      <section className="card space-y-5 p-5">
        <div>
          <p className="mb-2 font-bold">Theme</p>
          <Segmented<Theme>
            label="Theme"
            value={st.theme}
            onChange={(theme) => save.mutate({ theme })}
            options={[
              { value: "light", label: "Light", icon: <Sun size={14} /> },
              { value: "dark", label: "Plum night", icon: <Moon size={14} /> },
              { value: "system", label: "Match my computer", icon: <Monitor size={14} /> },
            ]}
          />
        </div>
        <div>
          <p className="mb-2 font-bold">Sound</p>
          <div className="flex flex-wrap items-center gap-2">
            <Segmented<"on" | "off">
              label="Sound"
              value={st.sound ? "on" : "off"}
              onChange={(v) => {
                save.mutate({ sound: v === "on" });
                if (v === "on") chime("pass");
              }}
              options={[
                { value: "on", label: "Soft chime", icon: <Bell size={14} /> },
                { value: "off", label: "Quiet", icon: <BellOff size={14} /> },
              ]}
            />
            <button className="btn-ghost text-xs" onClick={() => chime("pass")}>
              Play it
            </button>
          </div>
        </div>
        <div>
          <p className="mb-1 font-bold">Your AI helper</p>
          <p className="muted mb-2 text-sm">Used by "Ask" when you select text. Only the words you select are sent, never your name or code.</p>
          <Segmented<AiTarget>
            label="Default AI"
            value={st.ai}
            onChange={(ai) => save.mutate({ ai })}
            options={[
              { value: "chatgpt", label: "ChatGPT" },
              { value: "claude", label: "Claude" },
            ]}
          />
        </div>
      </section>

      <section className="card p-5">
        <SectionTitle eyebrow="Your studio" title="Workspace" />
        <label htmlFor="ws" className="text-sm font-bold">
          Folder
        </label>
        <div className="mt-1 flex gap-2">
          <input id="ws" className="input font-mono text-sm" value={path ?? st.workspace_path} onChange={(e) => setPath(e.target.value)} disabled={s.workspace.exists} />
          {!s.workspace.exists && path !== null && path !== st.workspace_path && (
            <button className="btn-primary" onClick={() => save.mutate({ workspace_path: path })}>
              Save
            </button>
          )}
        </div>
        <p className="muted mt-1.5 text-xs">{s.workspace.exists ? "Your studio already lives here. To move it, reset progress first." : "You can change this before your studio is created."}</p>
        <ul className="mt-3 divide-y divide-blush-100 dark:divide-plum-800">
          <HealthRow ok={!!health.data?.ok} label={health.data ? `Bloom is running (${health.data.version})` : "Checking Bloom…"} />
          <HealthRow ok={uvOk} label={uvOk ? "uv found" : "uv not found"} detail={typeof health.data?.uv === "string" ? health.data.uv : uvOk ? undefined : "Open a new terminal and start Bloom again; the start script installs it."} />
          <HealthRow ok={s.workspace.ready} label={s.workspace.ready ? "Studio is ready" : s.workspace.exists ? "Studio folder exists but is not set up" : "No studio yet"} detail={s.workspace.path} />
          <HealthRow ok={s.workspace.python_ok} label={s.workspace.python_ok ? "Python 3.13 and Django installed" : "Python environment not ready"} />
        </ul>
      </section>

      <PreviewCard />

      <section className="card border-peach-200 p-5 dark:border-plum-700">
        <SectionTitle eyebrow="Careful" title="Start over" />
        <p className="muted text-sm">This wipes your progress, XP, streak and charms. Your studio folder and your code stay exactly as they are.</p>
        <form
          className="mt-3 flex flex-wrap gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (confirm === "RESET") reset.mutate();
          }}
        >
          <input className="input max-w-48 font-mono" placeholder="Type RESET" value={confirm} onChange={(e) => setConfirm(e.target.value)} aria-label="Type RESET to confirm" />
          <button className="btn bg-peach-500 text-white hover:bg-peach-400" disabled={confirm !== "RESET" || reset.isPending}>
            {reset.isPending ? "Resetting…" : "Reset my progress"}
          </button>
        </form>
        {reset.error && <p className="mt-2 text-sm text-rose-600">{(reset.error as Error).message}</p>}
      </section>
    </div>
  );
}
