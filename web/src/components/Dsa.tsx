/**
 * DSA Daily (docs/ULTIMATE.md 5): one NeetCode 150 problem a day, solved on
 * LeetCode itself. Bloom only points to it, takes her word that she solved it,
 * and keeps the streak. No problem statements, no code runner.
 */
import { useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, CheckCircle2, ExternalLink, Flame, Lightbulb, Shuffle, X } from "lucide-react";
import { api, post, type DsaOverview, type DsaSolveBody, type DsaToday } from "../api.ts";
import { useAppState } from "../App.tsx";
import { useReward } from "../rewards.tsx";
import { buildHintUrl } from "./askPrompt.ts";

export const useDsa = () => useQuery({ queryKey: ["dsa"], queryFn: () => api<DsaOverview>("/dsa"), retry: 0 });

export function DifficultyChip({ d }: { d: string }) {
  const easy = d === "Easy";
  return (
    <span
      className={`chip ${easy ? "bg-mint-100 text-mint-600 dark:bg-mint-400/15 dark:text-mint-400" : "bg-peach-100 text-peach-500 dark:bg-peach-400/15 dark:text-peach-400"}`}
    >
      {d}
    </span>
  );
}

function HintButton({ t }: { t: DsaToday }) {
  const { data: s } = useAppState();
  const ai = s?.settings.ai ?? "chatgpt";
  const name = ai === "claude" ? "Claude" : "ChatGPT";
  return (
    <a
      className="btn-ghost"
      href={buildHintUrl(ai, t)}
      target="_blank"
      rel="noopener noreferrer"
      title={`Opens ${name} with a prompt that asks for the pattern and one hint, never the answer`}
    >
      <Lightbulb size={16} /> Ask {name} for a hint
    </a>
  );
}

function SolveForm({ t, onClose }: { t: DsaToday; onClose: () => void }) {
  const celebrate = useReward();
  const btn = useRef<HTMLButtonElement>(null);
  const [minutes, setMinutes] = useState("");
  const [note, setNote] = useState("");
  const m = useMutation({
    mutationFn: (body: DsaSolveBody) => post<unknown>("/dsa/solve", body),
    onSuccess: (r) => {
      celebrate(r, btn.current);
      onClose();
    },
  });
  return (
    <form
      className="animate-rise mt-4 grid gap-3 rounded-2xl bg-blush-100/60 p-4 sm:grid-cols-[7rem_1fr] dark:bg-plum-850/80"
      onSubmit={(e) => {
        e.preventDefault();
        const mins = Number(minutes);
        m.mutate({ slug: t.slug, ...(minutes && mins > 0 ? { minutes: Math.round(mins) } : {}), ...(note.trim() ? { note: note.trim() } : {}) });
      }}
    >
      <label className="text-sm font-bold">
        Minutes <span className="muted font-normal">(optional)</span>
        <input className="input mt-1 !py-2" type="number" inputMode="numeric" min={1} max={600} value={minutes} onChange={(e) => setMinutes(e.target.value)} placeholder="25" />
      </label>
      <label className="text-sm font-bold">
        Your approach in one line <span className="muted font-normal">(optional)</span>
        <input className="input mt-1 !py-2" maxLength={160} value={note} onChange={(e) => setNote(e.target.value)} placeholder="e.g. a hash map from value to index, one pass" />
      </label>
      <div className="flex flex-wrap items-center gap-2 sm:col-span-2">
        <button ref={btn} className="btn-primary" disabled={m.isPending}>
          <Check size={16} /> {m.isPending ? "Saving…" : "Save it"}
        </button>
        <button type="button" className="btn-ghost" onClick={onClose}>
          <X size={14} /> Not yet
        </button>
        <span className="muted text-xs">Writing your approach down is how it sticks for interviews.</span>
      </div>
      {m.error && <p className="text-sm text-rose-600 sm:col-span-2 dark:text-rose-300">{(m.error as Error).message}</p>}
    </form>
  );
}

/** The Home card. Hidden quietly if the server has no DSA Daily yet. */
export function DsaCard() {
  const q = useDsa();
  const qc = useQueryClient();
  const [solving, setSolving] = useState(false);
  const swap = useMutation({
    mutationFn: () => post<unknown>("/dsa/swap"),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["dsa"] }),
  });
  if (q.isLoading || q.error || !q.data) return null;
  const { today: t, stats } = q.data;
  const streak = stats.streak?.current ?? 0;
  const last = q.data.recent?.[0];

  return (
    <section className="card relative overflow-hidden p-5" aria-label="DSA Daily">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="eyebrow">DSA Daily</p>
        <div className="flex items-center gap-1.5">
          <span className="chip bg-blush-100 text-rose-600 dark:bg-plum-800 dark:text-rose-300" title={`Best DSA streak: ${stats.streak?.best ?? 0} days`}>
            <Flame size={12} /> {streak} {streak === 1 ? "day" : "days"}
          </span>
          <span className="chip bg-lav-100 text-lav-500 dark:bg-plum-800 dark:text-lav-300">{stats.solved} solved</span>
        </div>
      </div>

      {!t ? (
        <p className="mt-3 font-display text-lg font-bold">Every Easy and Medium problem on the list is solved. That is rare. Truly.</p>
      ) : (
        <>
          <h2 className="mt-2 font-display text-2xl font-bold leading-tight">{t.title}</h2>
          <div className="mt-2 flex flex-wrap items-center gap-1.5">
            <DifficultyChip d={t.difficulty} />
            <span className="chip bg-lav-100 text-lav-500 dark:bg-plum-800 dark:text-lav-300">{t.category}</span>
          </div>

          {t.solved ? (
            <div className="animate-rise mt-4 flex items-start gap-3 rounded-2xl bg-mint-100/70 p-4 dark:bg-mint-400/10">
              <CheckCircle2 className="mt-0.5 shrink-0 text-mint-600" />
              <div className="min-w-0">
                <p className="font-bold">Solved today. One more pattern in your pocket.</p>
                {last?.slug === t.slug && last.note && <p className="muted mt-0.5 text-sm">“{last.note}”</p>}
                <p className="muted mt-0.5 text-xs">A new problem is waiting tomorrow.</p>
              </div>
            </div>
          ) : (
            <>
              <div className="mt-4 flex flex-wrap items-center gap-2">
                <a className="btn-primary px-5" href={t.url} target="_blank" rel="noopener noreferrer">
                  Solve on LeetCode <ExternalLink size={15} />
                </a>
                {!solving && (
                  <button className="btn-soft" onClick={() => setSolving(true)}>
                    <Check size={16} /> I solved it
                  </button>
                )}
              </div>
              {solving && <SolveForm t={t} onClose={() => setSolving(false)} />}
              <div className="mt-2 flex flex-wrap items-center gap-1">
                <HintButton t={t} />
                <button
                  className="btn-ghost"
                  onClick={() => swap.mutate()}
                  disabled={t.swapped || swap.isPending}
                  title={t.swapped ? "You already swapped today. A fresh one comes tomorrow." : "Take the next problem instead (once a day)"}
                >
                  <Shuffle size={15} /> {t.swapped ? "Swapped today" : "Swap"}
                </button>
              </div>
              {swap.error && <p className="mt-1 text-sm text-rose-600 dark:text-rose-300">{(swap.error as Error).message}</p>}
            </>
          )}
        </>
      )}
    </section>
  );
}

/** Two small numbers for the Growth page. */
export function DsaStats() {
  const q = useDsa();
  if (!q.data) return null;
  const st = q.data.stats;
  return (
    <div className="card flex flex-wrap items-center gap-x-6 gap-y-2 p-4 text-sm">
      <p className="eyebrow w-full sm:w-auto">DSA Daily</p>
      <p>
        <span className="font-display text-2xl font-bold">{st.solved}</span> <span className="muted font-bold">solved</span>
        <span className="muted ml-1 text-xs">
          ({st.easy} Easy · {st.medium} Medium)
        </span>
      </p>
      <p className="flex items-center gap-1">
        <Flame size={16} className="text-rose-500" />
        <span className="font-display text-2xl font-bold">{st.streak?.current ?? 0}</span> <span className="muted font-bold">day DSA streak</span>
        <span className="muted ml-1 text-xs">(best {st.streak?.best ?? 0})</span>
      </p>
    </div>
  );
}
