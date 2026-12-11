import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Eye, EyeOff, ShieldCheck } from "lucide-react";
import { useNavigate } from "react-router";
import { post, type State } from "../api.ts";
import { useAppState } from "../App.tsx";
import { SectionTitle } from "./ui.tsx";

/** Turns preview mode on or off. Every page reloads its data from the other database. */
export function usePreview() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  return useMutation({
    mutationFn: (on: boolean) => post<State>("/preview", { on }),
    onSuccess: async (state) => {
      qc.clear();
      qc.setQueryData(["state"], state);
      navigate(state.preview ? "/journey" : "/");
    },
  });
}

/** The strip under the header while preview mode is on. */
export function PreviewBanner() {
  const toggle = usePreview();
  return (
    <div className="border-b border-peach-200 bg-peach-100/80 dark:border-plum-700 dark:bg-plum-900">
      <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-3 gap-y-2 px-4 py-2 text-sm">
        <Eye size={16} className="shrink-0 text-peach-500" />
        <p className="min-w-0 flex-1">
          <span className="font-bold">Preview mode.</span> Every project is unlocked with sample progress. Your real progress is saved and
          untouched.
        </p>
        <button className="btn-soft !py-1 text-sm" onClick={() => toggle.mutate(false)} disabled={toggle.isPending}>
          <EyeOff size={14} /> Back to my progress
        </button>
      </div>
    </div>
  );
}

/** The Settings card that switches preview mode. */
export function PreviewCard() {
  const { data: s } = useAppState();
  const toggle = usePreview();
  const on = !!s?.preview;
  return (
    <section id="preview" className="card scroll-mt-24 p-5">
      <SectionTitle eyebrow="See everything" title="Preview mode" />
      <p className="muted">
        Unlock every project, stage, chart, charm and milestone with sample progress, to look around the whole app. Nothing you do in
        preview changes your real progress or your studio, and your real progress comes back exactly as it was when you turn preview off.
      </p>
      <p className="mt-2 flex items-center gap-1.5 text-sm text-mint-600">
        <ShieldCheck size={16} /> Your real progress is kept in its own database and is never written to in preview.
      </p>
      <div className="mt-4 flex flex-wrap items-center gap-3">
        <button className={on ? "btn-soft" : "btn-primary"} onClick={() => toggle.mutate(!on)} disabled={toggle.isPending}>
          {on ? <EyeOff size={16} /> : <Eye size={16} />}
          {toggle.isPending ? (on ? "Switching back..." : "Filling the sample journey...") : on ? "Turn preview off" : "Turn preview on"}
        </button>
        {on && <span className="chip bg-peach-100 text-plum-700 dark:bg-plum-800 dark:text-peach-200">Preview is on</span>}
      </div>
      {toggle.error && <p className="mt-2 text-sm text-peach-500">{(toggle.error as Error).message}</p>}
    </section>
  );
}
