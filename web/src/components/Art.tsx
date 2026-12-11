/** Hand-drawn inline SVG: petals, sparkles, flowers and the streak heart-flame. */
import { useId, type CSSProperties } from "react";

export function Logo({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="-16 -16 32 32" aria-hidden="true">
      <defs>
        <linearGradient id="logo-g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#f06ba0" />
          <stop offset="1" stopColor="#b794f4" />
        </linearGradient>
      </defs>
      {[0, 72, 144, 216, 288].map((r) => (
        <ellipse key={r} rx="5.2" ry="8.6" cy="-6.6" fill="url(#logo-g)" opacity="0.92" transform={`rotate(${r})`} />
      ))}
      <circle r="3.6" fill="#ffb38a" />
      <circle r="1.4" cx="-0.8" cy="-0.8" fill="#fff" opacity="0.7" />
    </svg>
  );
}

export function Sparkle({ size = 14, className = "", style }: { size?: number; className?: string; style?: CSSProperties }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" className={className} style={style} aria-hidden="true">
      <path d="M12 0c.7 6.3 3.7 9.3 12 12-8.3 2.7-11.3 5.7-12 12-.7-6.3-3.7-9.3-12-12C8.3 9.3 11.3 6.3 12 0z" fill="currentColor" />
    </svg>
  );
}

export function Petal({ size = 18, className = "", rotate = 0 }: { size?: number; className?: string; rotate?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" className={className} style={{ transform: `rotate(${rotate}deg)` }} aria-hidden="true">
      <path d="M10 1C15 5 17 10 10 19 3 10 5 5 10 1z" fill="currentColor" />
      <path d="M10 4v12" stroke="white" strokeOpacity=".45" strokeWidth="1" />
    </svg>
  );
}

/** A small scatter of sparkles to dress a hero card. */
export function SparkleField({ className = "" }: { className?: string }) {
  // Kept to the edges so they never sit on top of text or inputs.
  const dots = [
    { x: 2, y: 6, s: 12, c: "text-rose-300", d: "0s" },
    { x: 90, y: 8, s: 16, c: "text-lav-300", d: ".6s" },
    { x: 95, y: 55, s: 10, c: "text-peach-400", d: "1.1s" },
    { x: 2, y: 84, s: 9, c: "text-lav-400", d: "1.6s" },
    { x: 96, y: 90, s: 8, c: "text-rose-400", d: ".3s" },
  ];
  return (
    <div className={`pointer-events-none absolute inset-0 overflow-hidden ${className}`} aria-hidden="true">
      {dots.map((d, i) => (
        <Sparkle key={i} size={d.s} className={`absolute ${d.c} animate-pulse opacity-70`} style={{ left: `${d.x}%`, top: `${d.y}%`, animationDelay: d.d }} />
      ))}
    </div>
  );
}

/** A bloomed flower. `open` 0..1 controls how far the petals open (bud → full bloom). */
export function Flower({ size = 64, color = "#e84a8a", open = 1, petals = 6, center = "#ffb38a", className = "" }: { size?: number; color?: string; open?: number; petals?: number; center?: string; className?: string }) {
  const id = useId().replace(/:/g, "");
  const spread = 0.35 + 0.65 * open;
  return (
    <svg width={size} height={size} viewBox="-32 -32 64 64" className={className} aria-hidden="true">
      <defs>
        <radialGradient id={`p${id}`} cx="0.5" cy="0.9" r="0.9">
          <stop offset="0" stopColor="#fff" stopOpacity="0.55" />
          <stop offset="0.5" stopColor={color} stopOpacity="0.85" />
          <stop offset="1" stopColor={color} />
        </radialGradient>
      </defs>
      {Array.from({ length: petals }, (_, i) => {
        const r = (360 / petals) * i;
        return <ellipse key={i} rx={8 * spread + 2} ry={15 * (0.6 + 0.4 * open)} cy={-13 * spread} fill={`url(#p${id})`} transform={`rotate(${r})`} />;
      })}
      <circle r={6 + 2 * open} fill={center} />
      <circle r={2} cx={-2} cy={-2} fill="#fff" opacity="0.6" />
    </svg>
  );
}

export function Bud({ size = 56, color = "#e84a8a", className = "" }: { size?: number; color?: string; className?: string }) {
  return (
    <svg width={size} height={size} viewBox="-32 -32 64 64" className={className} aria-hidden="true">
      <path d="M0 30 C0 14 0 10 0 6" stroke="#5fd3a5" strokeWidth="3" strokeLinecap="round" fill="none" />
      <path d="M0 16 C-10 14 -14 8 -14 4 C-8 4 -2 8 0 14" fill="#5fd3a5" />
      <path d="M0 10 C12 6 14 -2 14 -6 C8 -6 2 -2 0 6" fill="#7fe0b8" />
      <path d="M0 8 C-12 0 -10 -18 0 -26 C10 -18 12 0 0 8z" fill={color} />
      <path d="M0 8 C-6 0 -6 -14 0 -22" stroke="#fff" strokeOpacity=".5" strokeWidth="2" fill="none" />
    </svg>
  );
}

export function MysteryBud({ size = 56, className = "" }: { size?: number; className?: string }) {
  return (
    <svg width={size} height={size} viewBox="-32 -32 64 64" className={className} aria-hidden="true">
      <circle r="28" fill="none" stroke="currentColor" strokeOpacity=".35" strokeDasharray="3 5" strokeWidth="2" />
      <path d="M0 26 C0 14 0 10 0 6" stroke="currentColor" strokeOpacity=".5" strokeWidth="3" strokeLinecap="round" fill="none" />
      <path d="M0 8 C-10 0 -8 -16 0 -22 C8 -16 10 0 0 8z" fill="currentColor" fillOpacity=".35" />
      <text y="-4" textAnchor="middle" fontSize="13" fontWeight="700" fill="currentColor" fillOpacity=".8" fontFamily="var(--font-display)">?</text>
    </svg>
  );
}

/** The streak: a heart with a flame tip. Grey and gentle when today is not done yet. */
export function HeartFlame({ size = 40, lit = true }: { size?: number; lit?: boolean }) {
  const id = useId().replace(/:/g, "");
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <defs>
        <linearGradient id={`hf${id}`} x1="0" y1="1" x2="0" y2="0">
          <stop offset="0" stopColor={lit ? "#e84a8a" : "#c9adbf"} />
          <stop offset="0.6" stopColor={lit ? "#f06ba0" : "#d8c3cf"} />
          <stop offset="1" stopColor={lit ? "#ffb38a" : "#e2cfdb"} />
        </linearGradient>
      </defs>
      <path
        d="M24 44 C10 34 4 26 4 18 C4 11 9 7 14.5 7 C18.5 7 21.5 9.5 24 13 C24 7 27 3 31 1 C30 5 31 7.5 33.5 8 C38.5 8.3 44 12 44 18.5 C44 26 38 34 24 44z"
        fill={`url(#hf${id})`}
      />
      <path d="M13 17 C13 13.5 15.5 12 18 12.5" stroke="#fff" strokeOpacity=".7" strokeWidth="2.4" strokeLinecap="round" fill="none" />
    </svg>
  );
}

export function Shield({ size = 18, filled = true }: { size?: number; filled?: boolean }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 2l8 3v6c0 5-3.4 9.3-8 11-4.6-1.7-8-6-8-11V5z" fill={filled ? "#b794f4" : "none"} stroke="#b794f4" strokeWidth="1.8" />
      {filled && <path d="M12 8.5c1-1.7 4-1.4 4 1 0 2-2.5 3.5-4 4.8-1.5-1.3-4-2.8-4-4.8 0-2.4 3-2.7 4-1z" fill="#fff" />}
    </svg>
  );
}

/** Level art: a plant that grows with the level. */
export function LevelArt({ level, size = 56 }: { level: string; size?: number }) {
  const stage = ["seedling", "sprout", "bud", "blossom", "full-bloom"].indexOf(level);
  const s = Math.max(0, stage);
  return (
    <svg width={size} height={size} viewBox="-32 -32 64 64" aria-hidden="true">
      <ellipse cy="27" rx="18" ry="4" fill="#ffdcc6" />
      <path d={`M0 26 C0 ${18 - s * 4} 0 ${10 - s * 4} 0 ${6 - s * 5}`} stroke="#5fd3a5" strokeWidth="3" strokeLinecap="round" fill="none" />
      <path d="M0 20 C-9 19 -13 13 -13 9 C-7 9 -2 13 0 18" fill="#5fd3a5" />
      {s >= 1 && <path d="M0 14 C9 13 13 7 13 3 C7 3 2 7 0 12" fill="#7fe0b8" />}
      {s === 2 && <path d="M0 -2 C-8 -8 -6 -20 0 -24 C6 -20 8 -8 0 -2z" fill="#e84a8a" />}
      {s >= 3 &&
        [0, 72, 144, 216, 288].map((r) => (
          <ellipse key={r} rx={s === 4 ? 6.5 : 5} ry={s === 4 ? 9.5 : 8} cy={s === 4 ? -24 : -22} fill={r % 144 === 0 ? "#f06ba0" : "#f7a3c4"} transform={`rotate(${r} 0 -14)`} />
        ))}
      {s >= 3 && <circle cy="-14" r="4" fill="#ffb38a" />}
      {s === 0 && <circle cy="4" r="3" fill="#a4889a" />}
    </svg>
  );
}
