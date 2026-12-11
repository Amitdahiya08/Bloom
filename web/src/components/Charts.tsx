/** Hand-written SVG charts: meter ring, goal ring, progress bar, line chart, skills radar. */
import { useId, useState, type ReactNode } from "react";

const clamp = (n: number, lo = 0, hi = 100) => Math.max(lo, Math.min(hi, Number.isFinite(n) ? n : 0));
export const fmtPct = (n: number) => `${Math.round(clamp(n) * 10) / 10 >= 10 ? Math.round(clamp(n)) : Math.round(clamp(n) * 10) / 10}%`;

export function Ring({
  percent,
  size = 160,
  stroke = 14,
  from = "#f06ba0",
  to = "#b794f4",
  track = "currentColor",
  children,
  label,
}: {
  percent: number;
  size?: number;
  stroke?: number;
  from?: string;
  to?: string;
  track?: string;
  children?: ReactNode;
  label: string;
}) {
  const id = useId().replace(/:/g, "");
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const p = clamp(percent);
  // A tiny visible arc even at 0–2% so the ring never looks empty.
  const shown = Math.max(p, 1.5);
  return (
    <div className="relative inline-grid place-items-center" style={{ width: size, height: size }} role="img" aria-label={label}>
      <svg width={size} height={size} className="-rotate-90">
        <defs>
          <linearGradient id={`r${id}`} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor={from} />
            <stop offset="1" stopColor={to} />
          </linearGradient>
        </defs>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={track} strokeWidth={stroke} className="text-blush-100 dark:text-plum-800" />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={`url(#r${id})`}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={`${(shown / 100) * c} ${c}`}
          className="transition-[stroke-dasharray] duration-1000 ease-out"
        />
      </svg>
      <div className="absolute inset-0 grid place-items-center text-center">{children}</div>
    </div>
  );
}

export function Bar({ percent, className = "", from = "from-rose-500", to = "to-lav-400", label }: { percent: number; className?: string; from?: string; to?: string; label: string }) {
  const p = clamp(percent);
  return (
    <div className={`h-3 w-full overflow-hidden rounded-full bg-blush-100 dark:bg-plum-800 ${className}`} role="progressbar" aria-valuenow={Math.round(p)} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
      <div className={`relative h-full rounded-full bg-gradient-to-r ${from} ${to} transition-[width] duration-1000 ease-out`} style={{ width: `${Math.max(p, 2)}%` }}>
        <div className="absolute inset-x-1 top-0.5 h-1 rounded-full bg-white/40" />
      </div>
    </div>
  );
}

/** Meter over time (meter_history). Days on x, percent on y, with a soft area fill. */
export function LineChart({ points, height = 200 }: { points: { day: string; percent: number }[]; height?: number }) {
  const id = useId().replace(/:/g, "");
  const [hover, setHover] = useState<number | null>(null);
  const width = 640;
  const pad = { l: 34, r: 14, t: 14, b: 26 };
  if (points.length === 0) return <p className="muted py-10 text-center text-sm">Your growth line starts with your first win.</p>;
  const pts = points.length === 1 ? [points[0]!, points[0]!] : points;
  const max = Math.max(10, Math.ceil(Math.max(...pts.map((p) => p.percent)) / 10) * 10);
  const x = (i: number) => pad.l + (i / (pts.length - 1)) * (width - pad.l - pad.r);
  const y = (v: number) => pad.t + (1 - v / max) * (height - pad.t - pad.b);
  // Smooth curve through the points (Catmull-Rom → Bezier).
  let d = `M${x(0)},${y(pts[0]!.percent)}`;
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)]!;
    const p1 = pts[i]!;
    const p2 = pts[i + 1]!;
    const p3 = pts[Math.min(pts.length - 1, i + 2)]!;
    const c1x = x(i) + (x(i + 1) - x(Math.max(0, i - 1))) / 6;
    const c1y = y(p1.percent) + (y(p2.percent) - y(p0.percent)) / 6;
    const c2x = x(i + 1) - (x(Math.min(pts.length - 1, i + 2)) - x(i)) / 6;
    const c2y = y(p2.percent) - (y(p3.percent) - y(p1.percent)) / 6;
    d += ` C${c1x},${c1y} ${c2x},${c2y} ${x(i + 1)},${y(p2.percent)}`;
  }
  const area = `${d} L${x(pts.length - 1)},${height - pad.b} L${x(0)},${height - pad.b} Z`;
  const ticks = [0, max / 2, max];
  const label = (day: string) => new Date(`${day}T00:00:00`).toLocaleDateString(undefined, { month: "short", day: "numeric" });
  const h = hover !== null ? pts[hover] : null;
  return (
    <div className="relative">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="w-full overflow-visible"
        role="img"
        aria-label={`Engineer meter over time, from ${pts[0]!.percent}% to ${pts[pts.length - 1]!.percent}%`}
        onMouseLeave={() => setHover(null)}
        onMouseMove={(e) => {
          const rect = (e.currentTarget as SVGSVGElement).getBoundingClientRect();
          const px = ((e.clientX - rect.left) / rect.width) * width;
          const i = Math.round(((px - pad.l) / (width - pad.l - pad.r)) * (pts.length - 1));
          setHover(Math.max(0, Math.min(pts.length - 1, i)));
        }}
      >
        <defs>
          <linearGradient id={`a${id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#f06ba0" stopOpacity="0.32" />
            <stop offset="1" stopColor="#b794f4" stopOpacity="0.02" />
          </linearGradient>
          <linearGradient id={`l${id}`} x1="0" y1="0" x2="1" y2="0">
            <stop offset="0" stopColor="#b794f4" />
            <stop offset="1" stopColor="#e84a8a" />
          </linearGradient>
        </defs>
        {ticks.map((t) => (
          <g key={t}>
            <line x1={pad.l} x2={width - pad.r} y1={y(t)} y2={y(t)} className="stroke-blush-200 dark:stroke-plum-800" strokeDasharray="3 5" />
            <text x={pad.l - 8} y={y(t) + 4} textAnchor="end" className="fill-plum-400 text-[11px]">
              {t}%
            </text>
          </g>
        ))}
        <path d={area} fill={`url(#a${id})`} />
        <path d={d} fill="none" stroke={`url(#l${id})`} strokeWidth="3.5" strokeLinecap="round" />
        <text x={pad.l} y={height - 6} className="fill-plum-400 text-[11px]">
          {label(pts[0]!.day)}
        </text>
        <text x={width - pad.r} y={height - 6} textAnchor="end" className="fill-plum-400 text-[11px]">
          {label(pts[pts.length - 1]!.day)}
        </text>
        <circle cx={x(pts.length - 1)} cy={y(pts[pts.length - 1]!.percent)} r="6" fill="#e84a8a" stroke="white" strokeWidth="2.5" />
        {h && hover !== null && (
          <g>
            <line x1={x(hover)} x2={x(hover)} y1={pad.t} y2={height - pad.b} className="stroke-rose-300" />
            <circle cx={x(hover)} cy={y(h.percent)} r="5" fill="#fff" stroke="#e84a8a" strokeWidth="2.5" />
          </g>
        )}
      </svg>
      {h && hover !== null && (
        <div
          className="pointer-events-none absolute -translate-x-1/2 rounded-xl bg-plum-800 px-2.5 py-1 text-xs font-bold text-white shadow-lg dark:bg-white dark:text-plum-800"
          style={{ left: `${(x(hover) / width) * 100}%`, top: 0 }}
        >
          {label(h.day)} · {h.percent}%
        </div>
      )}
    </div>
  );
}

/** Skills radar: one axis per skill, 0–100. */
export function Radar({ skills, size = 300 }: { skills: { key: string; label: string; percent: number }[]; size?: number }) {
  const id = useId().replace(/:/g, "");
  const n = skills.length;
  if (n < 3) return null;
  const cx = size / 2;
  const cy = size / 2;
  const R = size / 2 - 52;
  const padX = 78;
  const pt = (i: number, v: number) => {
    const a = -Math.PI / 2 + (i * 2 * Math.PI) / n;
    return [cx + Math.cos(a) * R * (v / 100), cy + Math.sin(a) * R * (v / 100)] as const;
  };
  // Small floor so a skill at 0 still shows a tiny petal.
  const poly = skills.map((s, i) => pt(i, Math.max(6, clamp(s.percent))).join(",")).join(" ");
  return (
    <svg viewBox={`${-padX} -6 ${size + padX * 2} ${size + 12}`} className="mx-auto w-full max-w-md overflow-visible" role="img" aria-label={`Skills: ${skills.map((s) => `${s.label} ${Math.round(s.percent)}%`).join(", ")}`}>
      <defs>
        <radialGradient id={`rg${id}`}>
          <stop offset="0" stopColor="#b794f4" stopOpacity="0.5" />
          <stop offset="1" stopColor="#e84a8a" stopOpacity="0.45" />
        </radialGradient>
      </defs>
      {[25, 50, 75, 100].map((ring) => (
        <polygon key={ring} points={skills.map((_, i) => pt(i, ring).join(",")).join(" ")} fill="none" className="stroke-blush-200 dark:stroke-plum-800" />
      ))}
      {skills.map((_, i) => {
        const [x, y] = pt(i, 100);
        return <line key={i} x1={cx} y1={cy} x2={x} y2={y} className="stroke-blush-200 dark:stroke-plum-800" />;
      })}
      <polygon points={poly} fill={`url(#rg${id})`} stroke="#e84a8a" strokeWidth="2.5" strokeLinejoin="round" />
      {skills.map((s, i) => {
        const [x, y] = pt(i, Math.max(6, clamp(s.percent)));
        const [lx, ly] = pt(i, 128);
        const anchor = Math.abs(lx - cx) < 8 ? "middle" : lx < cx ? "end" : "start";
        return (
          <g key={s.key}>
            <circle cx={x} cy={y} r="4" fill="#fff" stroke="#e84a8a" strokeWidth="2" />
            <text x={lx} y={ly} textAnchor={anchor} dominantBaseline="middle" className="fill-plum-600 text-[11px] font-bold dark:fill-plum-300">
              {s.label}
            </text>
            <text x={lx} y={ly + 13} textAnchor={anchor} dominantBaseline="middle" className="fill-rose-500 text-[10px] font-bold">
              {Math.round(s.percent)}%
            </text>
          </g>
        );
      })}
    </svg>
  );
}
