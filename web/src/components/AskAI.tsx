import { useCallback, useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { MessageCircleHeart, X } from "lucide-react";
import { api, type State } from "../api.ts";
import { buildAskUrl, type AskPromptInput, type AskTarget } from "./askPrompt.ts";

const SCOPE = ".prose, [data-ask-ai]";
const HINT_KEY = "bloom-ask-ai-hint-seen";
const MIN_CHARS = 2;
const BAR_HEIGHT = 44;
const GAP = 8;

interface Pending {
  top: number;
  left: number;
  input: AskPromptInput;
}

function hintSeen(): boolean {
  try {
    return localStorage.getItem(HINT_KEY) === "1";
  } catch {
    return true;
  }
}
function markHintSeen() {
  try {
    localStorage.setItem(HINT_KEY, "1");
  } catch {
    /* storage unavailable */
  }
}
function elementOf(node: Node | null): Element | null {
  if (!node) return null;
  return node.nodeType === Node.ELEMENT_NODE ? (node as Element) : node.parentElement;
}
function isEditable(el: Element | null): boolean {
  return !!el?.closest("input, textarea, select, [contenteditable=''], [contenteditable='true']");
}
/** Nearest h2 that comes before `node` in document order. */
function precedingH2(node: Node): string | null {
  let found: Element | null = null;
  for (const h of Array.from(document.querySelectorAll("main h2"))) {
    if (h.compareDocumentPosition(node) & Node.DOCUMENT_POSITION_FOLLOWING || h.contains(node)) found = h;
    else break;
  }
  return found?.textContent?.replace(/^✿\s*/, "") ?? null;
}
function readSelection(): Pending | null {
  const sel = window.getSelection();
  if (!sel || sel.isCollapsed || sel.rangeCount === 0) return null;
  const text = sel.toString().trim();
  if (text.length < MIN_CHARS) return null;
  const range = sel.getRangeAt(0);
  const anchor = elementOf(range.commonAncestorContainer);
  if (!anchor || isEditable(anchor) || isEditable(document.activeElement)) return null;
  if (!anchor.closest(SCOPE)) return null;
  const rect = range.getBoundingClientRect();
  if (rect.width === 0 && rect.height === 0) return null;
  const above = rect.top - BAR_HEIGHT - GAP;
  const top = above > 64 ? above : Math.min(rect.bottom + GAP, window.innerHeight - BAR_HEIGHT - GAP);
  const left = Math.max(110, Math.min(rect.left + rect.width / 2, window.innerWidth - 110));
  return { top, left, input: { selection: text, title: document.querySelector("main h1")?.textContent ?? null, section: precedingH2(range.startContainer) } };
}

/**
 * Select text in a lesson, brief or recall note and a floating pink button
 * offers to open ChatGPT or Claude with a "explain this simply" prompt. Nothing
 * is sent until she clicks; her name and code are never included.
 */
export function AskAI() {
  const state = useQuery({ queryKey: ["state"], queryFn: () => api<State>("/state") });
  const preferred: AskTarget = state.data?.settings.ai ?? "chatgpt";
  const other: AskTarget = preferred === "chatgpt" ? "claude" : "chatgpt";
  const [pending, setPending] = useState<Pending | null>(null);
  const [showHint, setShowHint] = useState(false);
  const timer = useRef<number | undefined>(undefined);
  const barRef = useRef<HTMLDivElement>(null);
  const hide = useCallback(() => setPending(null), []);

  useEffect(() => {
    const update = () => {
      window.clearTimeout(timer.current);
      timer.current = window.setTimeout(() => {
        if (barRef.current?.contains(document.activeElement)) return;
        setPending(readSelection());
      }, 150);
    };
    const onKey = (e: KeyboardEvent) => {
      const bar = barRef.current;
      if (e.key === "Escape") {
        if (bar?.contains(document.activeElement)) (document.activeElement as HTMLElement).blur();
        hide();
      } else if (e.key === "Tab" && !e.shiftKey && bar && !bar.contains(document.activeElement)) {
        e.preventDefault();
        bar.querySelector("button")?.focus();
      }
    };
    document.addEventListener("selectionchange", update);
    document.addEventListener("mouseup", update);
    document.addEventListener("keyup", update);
    document.addEventListener("keydown", onKey);
    window.addEventListener("scroll", hide, { passive: true, capture: true });
    window.addEventListener("resize", hide);
    return () => {
      window.clearTimeout(timer.current);
      document.removeEventListener("selectionchange", update);
      document.removeEventListener("mouseup", update);
      document.removeEventListener("keyup", update);
      document.removeEventListener("keydown", onKey);
      window.removeEventListener("scroll", hide, { capture: true });
      window.removeEventListener("resize", hide);
    };
  }, [hide]);

  useEffect(() => {
    if (hintSeen()) return;
    const t = window.setTimeout(() => document.querySelector(SCOPE) && setShowHint(true), 2500);
    return () => window.clearTimeout(t);
  }, []);
  useEffect(() => {
    if (pending && showHint) {
      markHintSeen();
      setShowHint(false);
    }
  }, [pending, showHint]);

  const open = (target: AskTarget) => {
    if (!pending) return;
    window.open(buildAskUrl(target, pending.input), "_blank", "noopener,noreferrer");
    markHintSeen();
    setShowHint(false);
    setPending(null);
  };
  const label = (t: AskTarget) => (t === "chatgpt" ? "ChatGPT" : "Claude");

  return (
    <>
      {pending && (
        <div
          ref={barRef}
          role="toolbar"
          aria-label="Explain the selected text"
          style={{ position: "fixed", top: pending.top, left: pending.left, transform: "translateX(-50%)" }}
          className="animate-pop z-40 flex items-center gap-1 rounded-full border border-rose-200 bg-white p-1 text-xs shadow-[0_10px_30px_-10px_rgba(232,74,138,0.6)] dark:border-plum-700 dark:bg-plum-900"
          onMouseDown={(e) => e.preventDefault()}
        >
          <button
            type="button"
            onClick={() => open(preferred)}
            aria-label={`Ask ${label(preferred)} to explain the selected text (opens a new tab)`}
            className="inline-flex items-center gap-1.5 rounded-full bg-gradient-to-r from-rose-500 to-rose-400 px-3 py-1.5 font-bold text-white hover:from-rose-600"
          >
            <MessageCircleHeart size={14} /> Ask {label(preferred)}
          </button>
          <button
            type="button"
            onClick={() => open(other)}
            aria-label={`Ask ${label(other)} to explain the selected text (opens a new tab)`}
            className="rounded-full px-2.5 py-1.5 font-bold text-plum-600 hover:bg-blush-100 dark:text-plum-300 dark:hover:bg-plum-800"
          >
            {label(other)}
          </button>
        </div>
      )}
      {showHint && !pending && (
        <div role="status" className="card animate-rise fixed bottom-4 left-4 z-40 flex max-w-xs items-start gap-3 p-3 text-sm">
          <MessageCircleHeart size={18} className="mt-0.5 shrink-0 text-rose-500" />
          <p>Tip: select any words you are unsure about, and ask {label(preferred)} to explain them simply.</p>
          <button type="button" onClick={() => (markHintSeen(), setShowHint(false))} aria-label="Dismiss tip" className="btn-ghost size-6 !p-0">
            <X size={14} />
          </button>
        </div>
      )}
    </>
  );
}
