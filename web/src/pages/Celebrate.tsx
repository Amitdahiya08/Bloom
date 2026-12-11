import { Link, useParams } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { useEffect } from "react";
import { api, type Journey } from "../api.ts";
import { TierCelebration } from "../components/Certificate.tsx";
import { ErrorState, Loading } from "../components/ui.tsx";
import { burst } from "../confetti.ts";

/** Tier celebration as a page (reachable again later from Journey and Growth). */
export function CelebratePage() {
  const { tier = "" } = useParams();
  const q = useQuery({ queryKey: ["journey"], queryFn: () => api<Journey>("/journey") });
  const t = q.data?.tiers.find((x) => x.key === tier);
  const reached = t ? (t.reached ?? t.percent >= 100) : false;
  useEffect(() => {
    if (reached) burst("big");
  }, [reached]);
  if (q.isLoading) return <Loading />;
  if (q.error) return <ErrorState error={q.error} />;
  if (!t || !reached)
    return (
      <div className="card mx-auto max-w-lg p-8 text-center">
        <h1 className="text-2xl font-bold">This milestone is still growing</h1>
        <p className="muted mt-2">{t ? `You are ${Math.round(t.percent)}% of the way to ${t.package}.` : "Keep going, it is closer than it looks."}</p>
        <Link to="/journey" className="btn-primary mt-5">
          See my journey
        </Link>
      </div>
    );
  return (
    <div className="card mx-auto max-w-2xl">
      <TierCelebration tier={{ key: t.key, name: t.name, package: t.package, headline: t.headline, unlocked_message: t.unlocked_message ?? "" }} />
    </div>
  );
}
