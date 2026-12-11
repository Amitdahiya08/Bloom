import { useQuery } from "@tanstack/react-query";
import { Download, Sprout } from "lucide-react";
import { Link } from "react-router";
import { api, type Journey, type State, type TierUp } from "../api.ts";
import { Flower, Logo, SparkleField } from "./Art.tsx";
import { firstName } from "./ui.tsx";

const today = () => new Date().toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" });

/** The certificate as it shows in the page. `saveCertificate` draws the same card onto a canvas. */
export function CertificateCard({ tier, name }: { tier: TierUp; name: string | null }) {
  return (
    <div className="relative overflow-hidden rounded-3xl border-4 border-double border-rose-300 bg-gradient-to-br from-blush-50 via-white to-lav-100 p-6 text-center text-plum-800 shadow-inner sm:p-8 dark:border-rose-400/60">
      <SparkleField />
      <Flower size={70} className="absolute -left-4 -top-4 opacity-80" color="#f7a3c4" />
      <Flower size={90} className="absolute -bottom-6 -right-6 opacity-80" color="#b794f4" center="#ffdcc6" />
      <div className="relative">
        <div className="flex items-center justify-center gap-2">
          <Logo size={22} />
          <span className="font-display text-sm font-bold tracking-[0.3em] text-rose-500">BLOOM</span>
        </div>
        <p className="mt-3 text-xs font-bold uppercase tracking-[0.25em] text-plum-500">Certificate of readiness</p>
        {name && <p className="mt-4 font-display text-3xl font-bold sm:text-4xl">{name}</p>}
        <p className="mx-auto mt-2 max-w-md text-sm text-plum-600">{tier.headline}</p>
        <p className="mt-4 inline-block rounded-full bg-gradient-to-r from-rose-500 to-lav-400 px-5 py-1.5 font-display text-xl font-bold text-white shadow">
          {tier.name} · {tier.package}
        </p>
        <p className="mt-4 text-xs text-plum-500">{today()}</p>
      </div>
    </div>
  );
}

function wrap(ctx: CanvasRenderingContext2D, text: string, x: number, y: number, maxW: number, lh: number) {
  const words = text.split(" ");
  let line = "";
  for (const w of words) {
    const test = line ? `${line} ${w}` : w;
    if (ctx.measureText(test).width > maxW && line) {
      ctx.fillText(line, x, y);
      line = w;
      y += lh;
    } else line = test;
  }
  ctx.fillText(line, x, y);
}

function flower(ctx: CanvasRenderingContext2D, x: number, y: number, r: number, color: string) {
  ctx.save();
  ctx.translate(x, y);
  ctx.globalAlpha = 0.85;
  for (let i = 0; i < 6; i++) {
    ctx.rotate(Math.PI / 3);
    ctx.beginPath();
    ctx.ellipse(0, -r * 0.55, r * 0.32, r * 0.55, 0, 0, Math.PI * 2);
    ctx.fillStyle = color;
    ctx.fill();
  }
  ctx.beginPath();
  ctx.arc(0, 0, r * 0.25, 0, Math.PI * 2);
  ctx.fillStyle = "#ffb38a";
  ctx.fill();
  ctx.restore();
}

export async function saveCertificate(tier: TierUp, name: string | null) {
  await document.fonts?.ready;
  const W = 1600;
  const H = 1000;
  const c = document.createElement("canvas");
  c.width = W;
  c.height = H;
  const ctx = c.getContext("2d")!;
  const bg = ctx.createLinearGradient(0, 0, W, H);
  bg.addColorStop(0, "#fff7fa");
  bg.addColorStop(0.55, "#ffffff");
  bg.addColorStop(1, "#f3edff");
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = "#f7a3c4";
  ctx.lineWidth = 6;
  ctx.strokeRect(40, 40, W - 80, H - 80);
  ctx.lineWidth = 2;
  ctx.strokeRect(58, 58, W - 116, H - 116);
  flower(ctx, 90, 90, 90, "#f7a3c4");
  flower(ctx, W - 90, H - 90, 120, "#cfb8fa");
  flower(ctx, W - 160, 150, 40, "#f06ba0");
  ctx.textAlign = "center";
  ctx.fillStyle = "#e84a8a";
  ctx.font = '700 34px "Quicksand Variable", Quicksand, sans-serif';
  ctx.fillText("B L O O M", W / 2, 190);
  ctx.fillStyle = "#85697b";
  ctx.font = '700 24px "Nunito Variable", Nunito, sans-serif';
  ctx.fillText("CERTIFICATE OF READINESS", W / 2, 250);
  ctx.fillStyle = "#3b2a33";
  ctx.font = '700 84px "Quicksand Variable", Quicksand, sans-serif';
  ctx.fillText(name ?? "Engineer in bloom", W / 2, 400);
  ctx.fillStyle = "#6b5162";
  ctx.font = '500 34px "Nunito Variable", Nunito, sans-serif';
  wrap(ctx, tier.headline, W / 2, 480, 1000, 46);
  const pill = `${tier.name} · ${tier.package}`;
  ctx.font = '700 48px "Quicksand Variable", Quicksand, sans-serif';
  const pw = ctx.measureText(pill).width + 100;
  const pg = ctx.createLinearGradient(W / 2 - pw / 2, 0, W / 2 + pw / 2, 0);
  pg.addColorStop(0, "#e84a8a");
  pg.addColorStop(1, "#b794f4");
  ctx.fillStyle = pg;
  ctx.beginPath();
  ctx.roundRect(W / 2 - pw / 2, 590, pw, 90, 45);
  ctx.fill();
  ctx.fillStyle = "#fff";
  ctx.fillText(pill, W / 2, 652);
  ctx.fillStyle = "#85697b";
  ctx.font = '500 26px "Nunito Variable", Nunito, sans-serif';
  ctx.fillText(today(), W / 2, 780);
  ctx.font = 'italic 500 22px "Nunito Variable", Nunito, sans-serif';
  ctx.fillText("Built every line herself, one petal at a time.", W / 2, 830);
  const url = c.toDataURL("image/png");
  const a = document.createElement("a");
  a.href = url;
  a.download = `bloom-${tier.key}-certificate.png`;
  a.click();
}

/** The tier moment: headline, unlocked message, certificate, next tier teaser. Used as modal and as page. */
export function TierCelebration({ tier, onDone }: { tier: TierUp; onDone?: () => void }) {
  const state = useQuery({ queryKey: ["state"], queryFn: () => api<State>("/state") });
  const journey = useQuery({ queryKey: ["journey"], queryFn: () => api<Journey>("/journey") });
  const name = firstName(state.data?.learner?.name);
  const tiers = journey.data?.tiers ?? [];
  const idx = tiers.findIndex((t) => t.key === tier.key);
  const nextTier = idx >= 0 ? tiers[idx + 1] : undefined;
  const teaser = tiers[idx]?.next_teaser;
  return (
    <div className="p-5 sm:p-8">
      <p className="eyebrow text-center">Milestone reached</p>
      <h2 className="mt-1 text-center text-3xl font-bold sm:text-4xl">{tier.headline}</h2>
      <p className="muted mx-auto mt-3 max-w-xl text-center">{tier.unlocked_message}</p>
      <div className="mt-6">
        <CertificateCard tier={tier} name={name} />
      </div>
      <div className="mt-5 flex flex-wrap justify-center gap-2">
        <button className="btn-soft" onClick={() => void saveCertificate(tier, name)}>
          <Download size={16} /> Save as image
        </button>
        {onDone ? (
          <button className="btn-primary px-6" onClick={onDone} autoFocus>
            Keep blooming
          </button>
        ) : (
          <Link to="/" className="btn-primary px-6">
            Keep blooming
          </Link>
        )}
      </div>
      {(teaser || nextTier) && (
        <div className="mt-6 flex items-start gap-3 rounded-2xl bg-lav-100/70 p-4 text-sm dark:bg-plum-800">
          <Sprout className="mt-0.5 shrink-0 text-lav-500" size={18} />
          <p>
            {teaser || nextTier?.headline}
            {nextTier && !(teaser ?? "").includes(nextTier.package) && <span className="muted"> Next up: {nextTier.package}.</span>}
          </p>
        </div>
      )}
    </div>
  );
}
