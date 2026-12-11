/**
 * The transformation moment (docs/ULTIMATE.md 4): pink petals fall, the screen
 * darkens to night, the Midnight Bloom title glows in, the reveal text types in,
 * then the three standout projects appear. With prefers-reduced-motion it is a
 * single soft fade with everything already in place.
 */
import { useEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import { ArrowRight } from "lucide-react";
import type { UltimateUnlocked } from "../api.ts";
import { useAppState } from "../App.tsx";
import { prefersReducedMotion } from "../theme.ts";
import { chime } from "../sound.ts";
import { Flower, Petal } from "./Art.tsx";
import { MiniSky, Moon, NightGarden, ProjectStarCard, useUltimateProjects } from "./Midnight.tsx";

type Phase = "petals" | "night" | "title" | "type" | "projects";
const ORDER: Phase[] = ["petals", "night", "title", "type", "projects"];
const at = (p: Phase, now: Phase) => ORDER.indexOf(now) >= ORDER.indexOf(p);

const PETALS = Array.from({ length: 34 }, (_, i) => {
  const r = (n: number) => ((Math.sin(i * 12.9898 + n * 78.233) * 43758.5453) % 1 + 1) % 1;
  return {
    left: r(1) * 100,
    delay: i % 2 ? -r(2) * 4 : r(2) * 2.2,
    dur: 3.6 + r(3) * 3,
    size: 14 + r(4) * 18,
    drift: (r(5) - 0.5) * 220,
    spin: 280 + r(6) * 520,
    color: ["#f06ba0", "#f7a3c4", "#e84a8a", "#fbbcd3", "#b794f4"][i % 5]!,
  };
});

export function Transformation({ reveal, onDone }: { reveal: UltimateUnlocked; onDone: () => void }) {
  const { data: s } = useAppState();
  const projects = useUltimateProjects();
  const reduced = useMemo(() => prefersReducedMotion(), []);
  const [phase, setPhase] = useState<Phase>(reduced ? "projects" : "petals");
  const [typed, setTyped] = useState(reduced ? reveal.reveal.length : 0);
  const [shown, setShown] = useState(false);
  const enterRef = useRef<HTMLButtonElement>(null);
  const skipRef = useRef<HTMLButtonElement>(null);
  const soundOn = s?.settings.sound ?? true;

  // Fade in on mount (the reduced-motion path is only this fade).
  useEffect(() => {
    const t = requestAnimationFrame(() => setShown(true));
    return () => cancelAnimationFrame(t);
  }, []);

  useEffect(() => {
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    skipRef.current?.focus();
    return () => {
      document.body.style.overflow = prev;
    };
  }, []);

  // The timeline.
  useEffect(() => {
    if (reduced) return;
    const ts = [window.setTimeout(() => setPhase("night"), 1700), window.setTimeout(() => setPhase("title"), 4300), window.setTimeout(() => setPhase("type"), 6300)];
    return () => ts.forEach(window.clearTimeout);
  }, [reduced]);

  useEffect(() => {
    if (phase === "title" && soundOn) chime("big");
  }, [phase, soundOn]);

  // Typewriter.
  useEffect(() => {
    if (phase !== "type") return;
    if (typed >= reveal.reveal.length) {
      const t = window.setTimeout(() => setPhase("projects"), 600);
      return () => window.clearTimeout(t);
    }
    const ch = reveal.reveal[typed];
    const t = window.setTimeout(() => setTyped((n) => n + 1), ch === "." || ch === ":" ? 260 : ch === "," ? 120 : 24);
    return () => window.clearTimeout(t);
  }, [phase, typed, reveal.reveal]);

  useEffect(() => {
    if (phase === "projects") window.setTimeout(() => enterRef.current?.focus(), reduced ? 50 : 1200);
  }, [phase, reduced]);

  const skip = () => {
    setTyped(reveal.reveal.length);
    setPhase("projects");
  };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      if (phase === "projects") onDone();
      else skip();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }); // eslint-disable-line react-hooks/exhaustive-deps

  const night = at("night", phase);
  const fade = (on: boolean, ms: number, extra: CSSProperties = {}): CSSProperties => ({ opacity: on ? 1 : 0, transition: `opacity ${ms}ms ease`, ...extra });

  return (
    <div
      className="reveal-fade fixed inset-0 z-[100] overflow-hidden text-white"
      role="dialog"
      aria-modal="true"
      aria-label={`${reveal.name} unlocked`}
      style={fade(shown, reduced ? 700 : 500)}
      onClick={() => phase !== "projects" && at("type", phase) && skip()}
    >
      {/* the pink world she knows */}
      <div className="absolute inset-0 bg-gradient-to-b from-[#fff3f8]/90 via-[#ffe1ee]/90 to-[#f3e5ff]/90 backdrop-blur-md" />
      {/* the flower she grew, closing as night falls */}
      <div className="reveal-fade absolute inset-0 grid place-items-center" style={fade(!night, 1800)} aria-hidden="true">
        <div className="text-center">
          <div className="animate-bud mx-auto w-fit">
            <Flower size={150} />
          </div>
          <p className="mt-4 font-display text-lg font-bold text-[#6b5162]">Something is changing…</p>
        </div>
      </div>
      {/* night falls */}
      <div className="reveal-fade absolute inset-0" style={fade(night, 2600, { background: "radial-gradient(120% 80% at 50% 0%, #2a1240 0%, #12081d 45%, #050308 100%)" })}>
        <MiniSky className="animate-pulse [animation-duration:6s]" />
        <Moon size={84} className="absolute right-[8%] top-[7%]" />
        <NightGarden className="absolute inset-x-0 bottom-0 h-44 w-full opacity-70" />
      </div>
      {/* petals */}
      {!reduced && (
        <div className="pointer-events-none absolute inset-0" style={fade(!at("title", phase), 2400)} aria-hidden="true">
          {PETALS.map((p, i) => (
            <span
              key={i}
              className="absolute top-0"
              style={{ left: `${p.left}%`, animation: `petal-fall ${p.dur}s ${p.delay}s linear infinite both`, ["--drift" as string]: `${p.drift}px`, ["--spin" as string]: `${p.spin}deg`, color: night ? "#ff62b0" : p.color, transition: "color 2s" }}
            >
              <Petal size={p.size} />
            </span>
          ))}
        </div>
      )}

      <div className="relative flex h-full flex-col items-center overflow-y-auto px-5 py-10 sm:py-14">
        <div className="mx-auto my-auto w-full max-w-4xl text-center">
          <p className="reveal-fade text-xs font-bold uppercase tracking-[0.4em] text-[#f2c66d]" style={fade(at("title", phase), 1600)}>
            A secret level
          </p>
          <h1
            className="mt-3 text-6xl font-semibold italic leading-none tracking-wide sm:text-8xl"
            style={at("title", phase) ? { animation: reduced ? undefined : "title-in 2.2s cubic-bezier(.2,.7,.2,1) both" } : { opacity: 0 }}
          >
            <span className="glow-text font-serif">{reveal.name}</span>
          </h1>
          <p className="reveal-fade mx-auto mt-3 max-w-xl text-sm text-[#d9c6ff] sm:text-base" style={fade(at("title", phase), 1800)}>
            {reveal.tagline}
          </p>

          <p className="sr-only">{reveal.reveal}</p>
          <p className="mx-auto mt-7 min-h-[7.5rem] max-w-2xl text-left font-display text-lg leading-relaxed text-white/90 sm:text-center sm:text-xl" aria-hidden="true">
            {at("type", phase) && reveal.reveal.slice(0, typed)}
            {phase === "type" && <span className="ml-0.5 inline-block h-5 w-0.5 translate-y-1 bg-[#ff62b0]" style={{ animation: "caret 1s steps(1) infinite" }} />}
          </p>

          {phase === "projects" && (
            <div className="mt-8">
              <div className="grid gap-4 text-left md:grid-cols-3" onClickCapture={onDone}>
                {projects.map((p, i) => (
                  <ProjectStarCard key={p.slug} p={p} i={reduced ? 0 : i + 1} />
                ))}
              </div>
              <button
                ref={enterRef}
                className="btn mt-8 bg-gradient-to-r from-[#ff3d9a] via-[#c44dff] to-[#8f5cff] px-8 py-3.5 text-base text-white shadow-[0_0_40px_-6px_rgba(255,61,154,0.9)] hover:brightness-110"
                style={reduced ? undefined : { animation: "card-in .8s .6s both" }}
                onClick={onDone}
              >
                Enter {reveal.name} <ArrowRight size={18} />
              </button>
            </div>
          )}
        </div>
      </div>

      {phase !== "projects" && (
        <button ref={skipRef} className="absolute right-4 top-4 rounded-full bg-black/25 px-3 py-1.5 text-xs font-bold text-white/80 backdrop-blur hover:bg-black/40" onClick={(e) => (e.stopPropagation(), skip())}>
          Skip
        </button>
      )}
    </div>
  );
}
