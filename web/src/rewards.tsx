/**
 * The global reward handler. Every mutating endpoint returns a reward object
 * (SPEC section 4); `useReward()(reward)` turns it into XP floaters, toasts,
 * pink confetti, a chime, and the level-up / project / tier moments.
 */
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Award, Flower2, Sparkles, Target, X } from "lucide-react";
import { api, rewardOf, type Journey, type LevelUp, type Reward, type State, type TierUp, type UltimateUnlocked } from "./api.ts";
import { Transformation } from "./components/Transformation.tsx";
import { NightArt } from "./components/Midnight.tsx";
import { burst } from "./confetti.ts";
import { chime } from "./sound.ts";
import { Flower, LevelArt, SparkleField } from "./components/Art.tsx";
import { TierCelebration } from "./components/Certificate.tsx";
import { Modal } from "./components/ui.tsx";
import { useNavigate } from "react-router";

type Anchor = HTMLElement | { x: number; y: number } | null | undefined;

interface Toast {
  id: number;
  icon: "xp" | "badge" | "goal" | "streak";
  title: string;
  body?: string;
}
interface Floater {
  id: number;
  x: number;
  y: number;
  text: string;
}
type Moment =
  | { kind: "level"; level: LevelUp }
  | { kind: "project"; project: { slug: string; name: string } }
  | { kind: "tier"; tier: TierUp }
  | { kind: "ultimate"; reveal: UltimateUnlocked; replay: boolean };

const Ctx = createContext<(r: unknown, anchor?: Anchor) => void>(() => {});
export const useReward = () => useContext(Ctx);

/**
 * The Midnight Bloom reveal. `holding` is true while a first-time reveal is
 * queued or playing, so the app keeps its pink look until the reveal ends.
 */
const RevealCtx = createContext<{ holding: boolean; replay: () => void }>({ holding: false, replay: () => {} });
export const useReveal = () => useContext(RevealCtx);

const REVEAL_KEY = "bloom-midnight-reveal";
/** Generic words for a replay when the server never sent the reveal text in this browser. */
const REVEAL_FALLBACK = "You finished Bloom. But there was always one more level, hidden for the engineers who made it this far.";
function rememberReveal(r: UltimateUnlocked) {
  try {
    localStorage.setItem(REVEAL_KEY, JSON.stringify(r));
  } catch {
    /* storage unavailable */
  }
}
function rememberedReveal(): UltimateUnlocked | null {
  try {
    const raw = localStorage.getItem(REVEAL_KEY);
    return raw ? (JSON.parse(raw) as UltimateUnlocked) : null;
  } catch {
    return null;
  }
}

let seq = 0;

export function RewardProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient();
  const state = useQuery({ queryKey: ["state"], queryFn: () => api<State>("/state") });
  const soundOn = state.data?.settings.sound ?? true;
  const soundRef = useRef(soundOn);
  soundRef.current = soundOn;
  const [toasts, setToasts] = useState<Toast[]>([]);
  const [floaters, setFloaters] = useState<Floater[]>([]);
  const [moments, setMoments] = useState<Moment[]>([]);
  const queuedReveal = useRef(false);

  const toast = useCallback((t: Omit<Toast, "id">) => {
    const id = ++seq;
    setToasts((ts) => [...ts.slice(-3), { ...t, id }]);
    window.setTimeout(() => setToasts((ts) => ts.filter((x) => x.id !== id)), 4200);
  }, []);

  const celebrate = useCallback(
    (raw: unknown, anchor?: Anchor) => {
      const r: Reward | null = rewardOf(raw);
      void qc.invalidateQueries();
      if (!r) return;
      let x = window.innerWidth / 2;
      let y = 90;
      if (anchor instanceof HTMLElement) {
        const b = anchor.getBoundingClientRect();
        x = b.left + b.width / 2;
        y = b.top;
      } else if (anchor) ({ x, y } = anchor);
      if (r.xp > 0) {
        const id = ++seq;
        setFloaters((f) => [...f, { id, x, y, text: `+${r.xp} XP` }]);
        window.setTimeout(() => setFloaters((f) => f.filter((v) => v.id !== id)), 1500);
      }
      const big = r.tier_up || r.project_complete;
      if (soundRef.current && (r.xp > 0 || big)) chime(big ? "big" : r.xp >= 60 ? "pass" : "small");
      for (const b of r.badges ?? []) toast({ icon: "badge", title: `New charm: ${b.title}`, body: b.description });
      if (r.goal_met_now) {
        toast({ icon: "goal", title: "Daily goal met ♡", body: "That is today's petal. Anything more is a bonus." });
        if (!big) burst("small", { x: x / window.innerWidth, y: Math.max(0.1, y / window.innerHeight) });
      }
      const m: Moment[] = [];
      if (r.level_up) m.push({ kind: "level", level: r.level_up });
      if (r.project_complete) m.push({ kind: "project", project: r.project_complete });
      if (r.tier_up) m.push({ kind: "tier", tier: r.tier_up });
      if (r.ultimate_unlocked && !queuedReveal.current) {
        queuedReveal.current = true;
        rememberReveal(r.ultimate_unlocked);
        m.push({ kind: "ultimate", reveal: r.ultimate_unlocked, replay: false });
      }
      if (m.length) {
        setMoments((cur) => [...cur, ...m]);
        burst("big");
      }
    },
    [qc, toast],
  );

  // Midnight Bloom appearing without a reward (preview mode turned on, for one)
  // still gets its reveal once: when this session sees `ultimate` go from absent to present.
  const hadUltimate = useRef<boolean | null>(null);
  const ult = state.data?.ultimate ?? null;
  const mode = state.data?.mode;
  const revealFor = useCallback((): UltimateUnlocked => {
    const j = qc.getQueryData<Journey>(["journey"]);
    const known = rememberedReveal();
    return {
      name: ult?.name ?? j?.ultimate?.name ?? known?.name ?? "Midnight Bloom",
      tagline: ult?.tagline ?? j?.ultimate?.tagline ?? known?.tagline ?? "",
      reveal: ult?.reveal ?? j?.ultimate?.reveal ?? known?.reveal ?? REVEAL_FALLBACK,
    };
  }, [qc, ult]);
  useEffect(() => {
    if (!state.data) return;
    const has = !!ult;
    if (hadUltimate.current === false && has && mode === "ultimate" && !queuedReveal.current) {
      queuedReveal.current = true;
      setMoments((cur) => [...cur, { kind: "ultimate", reveal: revealFor(), replay: false }]);
    }
    hadUltimate.current = has;
  }, [state.data, ult, mode, revealFor]);

  const replay = useCallback(() => setMoments((cur) => [...cur, { kind: "ultimate", reveal: revealFor(), replay: true }]), [revealFor]);
  const holding = moments.some((m) => m.kind === "ultimate" && !m.replay);

  const moment = moments[0];
  const next = () => setMoments((m) => m.slice(1));

  return (
    <RevealCtx.Provider value={{ holding, replay }}>
    <Ctx.Provider value={celebrate}>
      {children}
      <div className="pointer-events-none fixed inset-0 z-[90]" aria-hidden="true">
        {floaters.map((f) => (
          <span
            key={f.id}
            className="animate-float-up absolute rounded-full bg-gradient-to-r from-rose-500 to-lav-400 px-3 py-1 font-display text-sm font-bold text-white shadow-lg"
            style={{ left: f.x, top: f.y - 8 }}
          >
            {f.text}
          </span>
        ))}
      </div>
      <div className="fixed bottom-4 left-1/2 z-[85] flex w-[min(92vw,380px)] -translate-x-1/2 flex-col gap-2 sm:left-auto sm:right-4 sm:translate-x-0" role="status" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} className="card animate-rise flex items-start gap-3 p-3 pr-2">
            <span className="grid size-9 shrink-0 place-items-center rounded-2xl bg-gradient-to-br from-blush-100 to-lav-100 text-rose-500 dark:from-plum-800 dark:to-plum-700 dark:text-rose-300">
              {t.icon === "badge" ? <Award size={18} /> : t.icon === "goal" ? <Target size={18} /> : <Sparkles size={18} />}
            </span>
            <div className="min-w-0 flex-1">
              <p className="font-display font-bold">{t.title}</p>
              {t.body && <p className="muted text-sm">{t.body}</p>}
            </div>
            <button className="btn-ghost size-7 !p-0" onClick={() => setToasts((ts) => ts.filter((x) => x.id !== t.id))} aria-label="Dismiss">
              <X size={14} />
            </button>
          </div>
        ))}
      </div>
      {moment?.kind === "level" && <LevelUpModal level={moment.level} onClose={next} />}
      {moment?.kind === "project" && <ProjectModal project={moment.project} onClose={next} />}
      {moment?.kind === "tier" && <TierModal tier={moment.tier} onClose={next} />}
      {moment?.kind === "ultimate" && <Transformation key={String(moments.length)} reveal={moment.reveal} onDone={next} />}
    </Ctx.Provider>
    </RevealCtx.Provider>
  );
}

const NIGHT_KEYS = ["moonflower", "starlight", "supernova", "midnight-bloom"];

function LevelUpModal({ level, onClose }: { level: LevelUp; onClose: () => void }) {
  return (
    <Modal onClose={onClose} label={`You are now ${level.title}`}>
      <div className="relative overflow-hidden p-8 text-center">
        <SparkleField />
        <p className="eyebrow">New level</p>
        <div className="mx-auto my-4 grid size-28 place-items-center rounded-full bg-gradient-to-br from-blush-100 to-lav-100 dark:from-plum-800 dark:to-plum-700">
          {NIGHT_KEYS.includes(level.key) ? <NightArt level={level.key} size={88} /> : <LevelArt level={level.key} size={88} />}
        </div>
        <h2 className="text-3xl font-bold">You are a {level.title}</h2>
        <p className="muted mx-auto mt-2 max-w-sm">{level.line}</p>
        <button className="btn-primary mt-6 px-6" onClick={onClose} autoFocus>
          I love that
        </button>
      </div>
    </Modal>
  );
}

function ProjectModal({ project, onClose }: { project: { slug: string; name: string }; onClose: () => void }) {
  const navigate = useNavigate();
  return (
    <Modal onClose={onClose} label={`${project.name} is complete`}>
      <div className="relative overflow-hidden p-8 text-center">
        <SparkleField />
        <p className="eyebrow">Project complete</p>
        <Flower size={120} className="mx-auto my-4 animate-pop" />
        <h2 className="text-3xl font-bold">{project.name} has bloomed</h2>
        <p className="muted mx-auto mt-2 max-w-sm">You built a real app, start to finish. Engineers put projects like this on their CV. A new project is opening up for you now.</p>
        <div className="mt-6 flex flex-wrap justify-center gap-2">
          <button
            className="btn-primary px-6"
            autoFocus
            onClick={() => {
              onClose();
              navigate("/journey");
            }}
          >
            <Flower2 size={16} /> See my journey
          </button>
          <button className="btn-ghost" onClick={onClose}>
            Stay here
          </button>
        </div>
      </div>
    </Modal>
  );
}

function TierModal({ tier, onClose }: { tier: TierUp; onClose: () => void }) {
  useEffect(() => {
    const t = window.setTimeout(() => burst("big"), 900);
    return () => window.clearTimeout(t);
  }, []);
  return (
    <Modal onClose={onClose} label={tier.headline} wide>
      <TierCelebration tier={tier} onDone={onClose} />
    </Modal>
  );
}
