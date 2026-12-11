import { Link } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Check, Flag } from "lucide-react";
import { api, nextActionPath, type Journey } from "../api.ts";
import { useAppState } from "../App.tsx";
import { Flower, SparkleField } from "../components/Art.tsx";
import { ErrorState, Loading } from "../components/ui.tsx";

export function PromisePage() {
  const q = useQuery({ queryKey: ["journey"], queryFn: () => api<Journey>("/journey") });
  const { data: s } = useAppState();
  if (q.isLoading) return <Loading />;
  if (q.error) return <ErrorState error={q.error} retry={() => void q.refetch()} />;
  const j = q.data!;
  return (
    <div className="space-y-6">
      <div className="card relative overflow-hidden p-6 text-center sm:p-10">
        <SparkleField />
        <Flower size={76} className="mx-auto animate-sway" />
        <p className="eyebrow mt-4">Your promise</p>
        <h1 className="mx-auto mt-1 max-w-2xl text-3xl font-bold sm:text-4xl">{j.promise.headline}</h1>
        <ul className="mx-auto mt-8 grid max-w-3xl gap-3 text-left sm:grid-cols-2">
          {j.promise.outcomes.map((o, i) => (
            <li key={o} className="animate-rise flex gap-3 rounded-2xl bg-blush-50 p-4 dark:bg-plum-850" style={{ animationDelay: `${i * 60}ms` }}>
              <span className="grid size-6 shrink-0 place-items-center rounded-full bg-gradient-to-br from-rose-500 to-lav-400 text-white">
                <Check size={14} strokeWidth={3} />
              </span>
              <span>{o}</span>
            </li>
          ))}
        </ul>
      </div>
      <div className="grid gap-3 md:grid-cols-3">
        {j.tiers.map((t) => (
          <div key={t.key} className="card p-5">
            <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-lav-500">
              <Flag size={13} /> {t.name}
            </p>
            <p className="mt-1 font-display text-2xl font-bold">{t.package}</p>
            <p className="muted mt-1 text-sm">{t.headline}</p>
          </div>
        ))}
      </div>
      <p className="muted text-center text-xs">Bloom gets you ready to interview with confidence. The offer is yours to win, and you will be ready.</p>
      {s && (
        <div className="text-center">
          <Link to={nextActionPath(s.next_action)} className="btn-primary px-8 py-3 text-base">
            Continue growing <ArrowRight size={18} />
          </Link>
        </div>
      )}
    </div>
  );
}
