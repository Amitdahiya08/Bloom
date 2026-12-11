/**
 * Builds the prompt that "Ask ChatGPT" / "Ask Claude" opens with (ported from
 * Forge). Pure and deterministic. It never takes the learner's name or her
 * code: only the selected text and where it sits (page title and section).
 */

export const MAX_SELECTION_CHARS = 1500;

export interface AskPromptInput {
  selection: string;
  /** The page's h1: lesson or stage title. */
  title?: string | null;
  /** Nearest h2 above the selection. */
  section?: string | null;
}

/** Collapses whitespace and cuts to `max` characters, ending with "…". */
export function truncateSelection(text: string, max = MAX_SELECTION_CHARS): string {
  const clean = text.replace(/\r\n?/g, "\n").replace(/[ \t]+/g, " ").replace(/\n{3,}/g, "\n\n").trim();
  if (clean.length <= max) return clean;
  return `${clean.slice(0, max - 1).trimEnd()}…`;
}

function oneLine(s: string | null | undefined, max = 120): string | null {
  if (!s) return null;
  const t = s.replace(/\s+/g, " ").trim();
  if (!t) return null;
  return t.length > max ? `${t.slice(0, max - 1)}…` : t;
}

export function buildAskPrompt(input: AskPromptInput): string {
  const selection = truncateSelection(input.selection, MAX_SELECTION_CHARS);
  const title = oneLine(input.title);
  const section = oneLine(input.section);
  const context = [
    "I am learning web development with Python and Django (Django 5.2, Python 3.13, SQLite) in a course called Bloom, building small, cute real apps.",
    "I already know basic Python: variables, functions, lists, dicts, classes. Web apps, databases, the terminal, Git and APIs are new to me.",
    title ? `Page: ${title}` : null,
    section ? `Section: ${section}` : null,
  ].filter(Boolean);
  return [
    "Please explain the selected text below in the simplest way that is still correct.",
    "",
    "How to answer:",
    "1. Start with a plain answer in one or two sentences.",
    "2. Give one everyday analogy (cooking, a café, a library, a wardrobe…), then one tiny Python or Django example if it helps (at most 10 lines).",
    "3. Define any technical word the first time you use it, in a few words.",
    '4. Add one line on "why engineers care" (what it is used for at work or asked in interviews).',
    "5. End with one or two short follow-up questions I could ask.",
    "",
    "Keep it to about 150–350 words, warm and encouraging. If the text is an exercise, explain the idea behind it but do not write the solution for me.",
    "",
    "Context:",
    ...context.map((c) => `- ${c}`),
    "",
    'Selected text (between the """ lines):',
    '"""',
    selection,
    '"""',
  ].join("\n");
}

export const MAX_URL_CHARS = 7000;

export const ASK_TARGETS = {
  chatgpt: "https://chatgpt.com/?q=",
  claude: "https://claude.ai/new?q=",
} as const;
export type AskTarget = keyof typeof ASK_TARGETS;

/** The full URL to open; the selection is cut further if the encoded URL is too long. */
export function buildAskUrl(target: AskTarget, input: AskPromptInput, maxUrl = MAX_URL_CHARS): string {
  const base = ASK_TARGETS[target];
  let budget = MAX_SELECTION_CHARS;
  for (;;) {
    const selection = truncateSelection(input.selection, budget);
    const url = base + encodeURIComponent(buildAskPrompt({ ...input, selection }));
    if (url.length <= maxUrl || budget <= 100) return url;
    budget = Math.floor(budget * 0.8);
  }
}

// ---------------------------------------------------------------- DSA hint (docs/ULTIMATE.md 5)

export interface HintProblem {
  title: string;
  slug: string;
  difficulty: string;
  category: string;
}

/** Asks for the pattern name and one hint, never code or the full solution. */
export function buildHintPrompt(p: HintProblem): string {
  return [
    `I am practising the LeetCode problem "${oneLine(p.title) ?? p.slug}" (https://leetcode.com/problems/${p.slug}/), ${p.difficulty}, from the NeetCode 150 "${oneLine(p.category) ?? ""}" list. I want to solve it myself.`,
    "",
    "Please give me:",
    "1. The name of the pattern or technique this problem uses (one line).",
    "2. One small hint that gets me unstuck: what to notice, or what to keep track of. One or two sentences.",
    "3. One guiding question I can ask myself next.",
    "",
    "Rules: do NOT write any code or pseudocode. Do NOT give the full algorithm or the solution. If I ask for more later, give the next smallest hint instead of the answer.",
  ].join("\n");
}

export function buildHintUrl(target: AskTarget, p: HintProblem): string {
  return ASK_TARGETS[target] + encodeURIComponent(buildHintPrompt(p));
}
