import { useEffect, useRef, type ReactNode } from "react";
import { Link } from "react-router";
import {
  Activity,
  Bot,
  Brain,
  BookHeart,
  CalendarHeart,
  ChartLine,
  ChevronRight,
  CreditCard,
  CupSoda,
  Flower2,
  Image,
  Landmark,
  MessageSquare,
  Moon,
  Radio,
  RadioTower,
  LayoutGrid,
  Rocket,
  Scissors,
  Shirt,
  Sparkles,
  Sprout,
  Star,
  Store,
  TrendingUp,
  Wallet,
  Zap,
  type LucideIcon,
} from "lucide-react";
import { ApiError } from "../api.ts";
import { Petal } from "./Art.tsx";

export function Loading({ what = "Loading" }: { what?: string }) {
  return (
    <div className="flex items-center gap-3 py-16 text-sm text-plum-500 dark:text-plum-400" role="status">
      <span className="relative inline-block size-6">
        {[0, 120, 240].map((r) => (
          <Petal key={r} size={14} rotate={r} className="absolute left-1 top-1 animate-spin-slow text-rose-400" />
        ))}
      </span>
      {what}…
    </div>
  );
}

export function ErrorState({ error, retry }: { error: unknown; retry?: () => void }) {
  const message = error instanceof Error ? error.message : String(error);
  const fix = error instanceof ApiError ? error.fix : null;
  return (
    <div role="alert" className="card my-6 border-peach-200 p-5 dark:border-plum-700">
      <p className="font-display text-lg font-bold">Hmm, a petal fell off</p>
      <p className="mt-1">{message}</p>
      {fix && <p className="muted mt-1 text-sm">{fix}</p>}
      {retry && (
        <button onClick={retry} className="btn-soft mt-3">
          Try again
        </button>
      )}
    </div>
  );
}

export function Crumbs({ items }: { items: { to?: string; label: string }[] }) {
  return (
    <nav className="mb-4 flex flex-wrap items-center gap-1 text-sm text-plum-500 dark:text-plum-400" aria-label="Breadcrumb">
      {items.map((it, i) => (
        <span key={i} className="inline-flex items-center gap-1">
          {i > 0 && <ChevronRight size={14} className="text-rose-300" />}
          {it.to ? (
            <Link className="hover:text-rose-600 dark:hover:text-rose-300" to={it.to}>
              {it.label}
            </Link>
          ) : (
            <span className="font-semibold text-plum-700 dark:text-plum-200">{it.label}</span>
          )}
        </span>
      ))}
    </nav>
  );
}

const ICONS: Record<string, LucideIcon> = {
  "book-heart": BookHeart,
  shirt: Shirt,
  "cup-soda": CupSoda,
  image: Image,
  sprout: Sprout,
  scissors: Scissors,
  store: Store,
  "calendar-heart": CalendarHeart,
  flower: Flower2,
  "layout-grid": LayoutGrid,
  // Midnight Bloom projects; the content picks one of these names.
  wallet: Wallet,
  "credit-card": CreditCard,
  landmark: Landmark,
  bot: Bot,
  brain: Brain,
  sparkles: Sparkles,
  "message-square": MessageSquare,
  radio: Radio,
  "radio-tower": RadioTower,
  activity: Activity,
  zap: Zap,
  "trending-up": TrendingUp,
  "chart-line": ChartLine,
  rocket: Rocket,
  star: Star,
  moon: Moon,
};

export function ProjectIcon({ icon, color = "#e84a8a", size = 44 }: { icon?: string; color?: string; size?: number }) {
  const I = (icon && ICONS[icon]) || Flower2;
  return (
    <span className="grid shrink-0 place-items-center rounded-2xl text-white shadow-sm" style={{ width: size, height: size, background: `linear-gradient(135deg, ${color}, ${color}bb)` }}>
      <I size={size * 0.5} strokeWidth={2.2} />
    </span>
  );
}

export function Modal({ children, onClose, label, wide = false }: { children: ReactNode; onClose: () => void; label: string; wide?: boolean }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = prev;
    };
  }, [onClose]);
  return (
    <div
      className="fixed inset-0 z-[70] flex items-end justify-center overflow-y-auto bg-plum-950/40 p-3 backdrop-blur-sm sm:items-center sm:p-6"
      role="dialog"
      aria-modal="true"
      aria-label={label}
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <div ref={ref} className={`card animate-pop my-auto w-full bg-white dark:bg-plum-900 ${wide ? "max-w-2xl" : "max-w-md"}`}>
        {children}
      </div>
    </div>
  );
}

export function SectionTitle({ eyebrow, title, right }: { eyebrow?: string; title: string; right?: ReactNode }) {
  return (
    <div className="mb-3 flex items-end justify-between gap-3">
      <div>
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h2 className="text-xl font-bold">{title}</h2>
      </div>
      {right}
    </div>
  );
}

export function timeOfDayGreeting(now = new Date()) {
  const h = now.getHours();
  return h < 5 ? "Still up" : h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
}

export function firstName(name: string | null | undefined) {
  const n = name?.trim();
  return n ? n.split(/\s+/)[0]! : null;
}
