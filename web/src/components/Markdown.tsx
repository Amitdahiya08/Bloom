/**
 * Lesson / brief / recall / intro markdown (SPEC section 3): GFM, highlighted
 * code, mermaid fences, GitHub-style callouts (TIP, NOTE, WARNING, INTERVIEW,
 * CLEAN, WIN) and <details> blocks. Raw HTML is parsed and then sanitised with
 * GitHub's allow-list, so <details>/<summary> work and scripts never run.
 */
import { useRef, useState, type ComponentProps, type ReactNode } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeRaw from "rehype-raw";
import rehypeSanitize from "rehype-sanitize";
import rehypeHighlight from "rehype-highlight";
import type { Element, ElementContent, Root, RootContent } from "hast";
import { AlertTriangle, Check, Copy, Info, Lightbulb, MessageCircleHeart, PartyPopper, Sparkles } from "lucide-react";
import { Mermaid } from "./Mermaid.tsx";

const KINDS = ["tip", "note", "warning", "interview", "clean", "win"] as const;
type Kind = (typeof KINDS)[number];
const MARKER = /^\s*\[!(TIP|NOTE|WARNING|INTERVIEW|CLEAN|WIN)\][ \t]*\n?/i;

/** rehype plugin: `> [!TIP]` blockquotes get data-callout="tip" and lose the marker. */
function rehypeCallouts() {
  const visit = (node: Root | Element) => {
    for (const child of node.children as (RootContent | ElementContent)[]) {
      if (child.type !== "element") continue;
      if (child.tagName === "blockquote") {
        const p = child.children.find((c): c is Element => c.type === "element");
        const first = p?.tagName === "p" ? p.children[0] : undefined;
        if (p && first?.type === "text") {
          const m = MARKER.exec(first.value);
          if (m) {
            child.properties = { ...child.properties, dataCallout: m[1]!.toLowerCase() };
            first.value = first.value.slice(m[0].length);
            if (!first.value) p.children.shift();
            if (p.children[0]?.type === "element" && p.children[0].tagName === "br") p.children.shift();
            if (p.children.length === 0) child.children = child.children.filter((c) => c !== p);
          }
        }
      }
      visit(child);
    }
  };
  return (tree: Root) => visit(tree);
}

function textOf(node: ElementContent | Element | undefined): string {
  if (!node) return "";
  if (node.type === "text") return node.value;
  if (node.type === "element") return node.children.map(textOf).join("");
  return "";
}
function reactText(node: ReactNode): string {
  if (typeof node === "string" || typeof node === "number") return String(node);
  if (Array.isArray(node)) return node.map(reactText).join("");
  return "";
}

const CALLOUT: Record<Kind, { title: string; icon: typeof Info; box: string; chip: string }> = {
  tip: { title: "Tip", icon: Lightbulb, box: "border-mint-400/60 bg-mint-100/60 dark:border-mint-400/30 dark:bg-mint-400/10", chip: "bg-mint-400 text-white" },
  note: { title: "Note", icon: Info, box: "border-lav-300 bg-lav-100/70 dark:border-lav-400/30 dark:bg-lav-400/10", chip: "bg-lav-400 text-white" },
  warning: { title: "Careful", icon: AlertTriangle, box: "border-peach-400/70 bg-peach-100 dark:border-peach-400/30 dark:bg-peach-400/10", chip: "bg-peach-500 text-white" },
  interview: {
    title: "Interview gold",
    icon: MessageCircleHeart,
    box: "border-rose-300 bg-gradient-to-br from-blush-100 to-lav-100 dark:border-rose-400/40 dark:from-rose-500/15 dark:to-lav-400/10",
    chip: "bg-gradient-to-r from-rose-500 to-lav-400 text-white",
  },
  clean: { title: "Clean code corner", icon: Sparkles, box: "border-plum-200 bg-white dark:border-plum-700 dark:bg-plum-850", chip: "bg-plum-700 text-white dark:bg-plum-200 dark:text-plum-900" },
  win: { title: "Small win", icon: PartyPopper, box: "border-rose-200 bg-blush-50 dark:border-rose-400/30 dark:bg-rose-500/10", chip: "bg-rose-500 text-white" },
};

function Callout({ kind, children }: { kind: Kind; children: ReactNode }) {
  const c = CALLOUT[kind];
  const Icon = c.icon;
  return (
    <aside className={`not-prose my-6 rounded-2xl border px-5 py-4 ${c.box}`} data-callout={kind}>
      <p className={`chip mb-2 ${c.chip}`}>
        <Icon size={13} /> {c.title}
      </p>
      <div className={`prose prose-sm max-w-none dark:prose-invert [&>*:first-child]:mt-0 [&>*:last-child]:mb-0 ${kind === "interview" ? "font-display text-[1.02rem] font-semibold" : ""}`}>{children}</div>
    </aside>
  );
}

function Pre({ node, children, ...rest }: ComponentProps<"pre"> & { node?: Element }) {
  const code = node?.children.find((c): c is Element => c.type === "element" && c.tagName === "code");
  const cls = (code?.properties?.className as string[] | undefined) ?? [];
  const ref = useRef<HTMLPreElement>(null);
  const [copied, setCopied] = useState(false);
  if (cls.includes("language-mermaid")) return <Mermaid chart={textOf(code)} />;
  const lang = cls.find((c) => c.startsWith("language-"))?.slice(9);
  return (
    <div className="group relative">
      {lang && <span className="absolute left-4 top-2 text-[10px] font-bold uppercase tracking-widest text-rose-300">{lang}</span>}
      <button
        type="button"
        onClick={() => {
          void navigator.clipboard.writeText(ref.current?.innerText ?? "").then(() => {
            setCopied(true);
            setTimeout(() => setCopied(false), 1200);
          });
        }}
        className="absolute right-2 top-2 inline-flex items-center gap-1 rounded-full bg-white/90 px-2 py-0.5 text-xs font-bold text-rose-600 opacity-0 shadow-sm transition group-hover:opacity-100 focus:opacity-100 dark:bg-plum-800 dark:text-rose-300"
        aria-label="Copy code"
      >
        {copied ? <Check size={12} /> : <Copy size={12} />} {copied ? "Copied" : "Copy"}
      </button>
      <pre ref={ref} {...rest} className={lang ? "!pt-7" : ""}>
        {children}
      </pre>
    </div>
  );
}

const components = {
  pre: Pre,
  blockquote: ({ node, children, ...rest }: ComponentProps<"blockquote"> & { node?: Element }) => {
    const kind = node?.properties?.dataCallout as Kind | undefined;
    if (kind && KINDS.includes(kind)) return <Callout kind={kind}>{children}</Callout>;
    return <blockquote {...rest}>{children}</blockquote>;
  },
  a: ({ node: _n, ...props }: ComponentProps<"a"> & { node?: Element }) => {
    const external = props.href?.startsWith("http");
    return <a {...props} target={external ? "_blank" : undefined} rel={external ? "noreferrer" : undefined} />;
  },
  h2: ({ node: _n, ...props }: ComponentProps<"h2"> & { node?: Element }) => {
    const text = reactText(props.children);
    if (/^interview (corner|questions)$/i.test(text))
      return (
        <h2 {...props} className="flex items-center gap-2">
          {props.children}
          <span className="chip not-prose bg-gradient-to-r from-rose-500 to-lav-400 text-[10px] uppercase tracking-wider text-white">Interview</span>
        </h2>
      );
    return <h2 {...props} />;
  },
};

export function Markdown({ md, className = "" }: { md: string; className?: string }) {
  return (
    <div className={`prose max-w-none dark:prose-invert prose-headings:font-display prose-a:font-semibold ${className}`}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeRaw, rehypeSanitize, rehypeCallouts, [rehypeHighlight, { plainText: ["mermaid", "text", "txt"] }]]}
        components={components}
      >
        {md}
      </ReactMarkdown>
    </div>
  );
}

/** Splits a markdown document on `## ` headings: [{title, md}] (text before the first heading has title ""). */
export function splitSections(md: string): { title: string; md: string }[] {
  const out: { title: string; md: string }[] = [];
  let cur = { title: "", md: "" };
  let fence = false;
  for (const line of md.split("\n")) {
    if (/^\s*(```|~~~)/.test(line)) fence = !fence;
    const m = !fence && /^## (.+)$/.exec(line);
    if (m) {
      if (cur.title || cur.md.trim()) out.push(cur);
      cur = { title: m[1]!.trim(), md: "" };
    } else cur.md += `${line}\n`;
  }
  if (cur.title || cur.md.trim()) out.push(cur);
  return out;
}
