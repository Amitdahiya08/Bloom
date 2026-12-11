import { useEffect, useId, useState } from "react";
import { isDark } from "../theme.ts";

let mermaidPromise: Promise<typeof import("mermaid").default> | undefined;
function loadMermaid() {
  mermaidPromise ??= import("mermaid").then((m) => m.default);
  return mermaidPromise;
}

const light = {
  primaryColor: "#ffeef4",
  primaryBorderColor: "#f06ba0",
  primaryTextColor: "#3b2a33",
  secondaryColor: "#f3edff",
  tertiaryColor: "#fff1e8",
  lineColor: "#b794f4",
  fontFamily: "Nunito Variable, Nunito, sans-serif",
};
const dark = {
  primaryColor: "#3b2a33",
  primaryBorderColor: "#f06ba0",
  primaryTextColor: "#fbf4f8",
  secondaryColor: "#2f2129",
  tertiaryColor: "#261a21",
  lineColor: "#cfb8fa",
  background: "#1d1419",
  mainBkg: "#3b2a33",
  fontFamily: "Nunito Variable, Nunito, sans-serif",
};

/** Lazy-loaded Mermaid, re-rendered when the theme changes. */
export function Mermaid({ chart }: { chart: string }) {
  const id = useId().replace(/[^a-zA-Z0-9]/g, "");
  const [svg, setSvg] = useState("");
  const [error, setError] = useState("");
  const [tick, setTick] = useState(0);

  useEffect(() => {
    const on = () => setTick((n) => n + 1);
    window.addEventListener("bloom-theme", on);
    const mq = matchMedia("(prefers-color-scheme: dark)");
    mq.addEventListener("change", on);
    return () => {
      window.removeEventListener("bloom-theme", on);
      mq.removeEventListener("change", on);
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    loadMermaid()
      .then(async (mermaid) => {
        mermaid.initialize({ startOnLoad: false, theme: "base", themeVariables: isDark() ? dark : light, securityLevel: "strict", fontFamily: "inherit" });
        await mermaid.parse(chart);
        const { svg } = await mermaid.render(`m${id}${tick}`, chart);
        if (!cancelled) setSvg(svg);
      })
      .catch((e: unknown) => !cancelled && setError(String((e as Error)?.message ?? e)));
    return () => {
      cancelled = true;
    };
  }, [chart, id, tick]);

  if (error) return <pre className="text-xs text-rose-600">This diagram could not be drawn: {error}</pre>;
  if (!svg) return <div className="not-prose my-6 h-40 animate-pulse rounded-2xl bg-blush-100 dark:bg-plum-800" aria-label="Drawing the diagram" />;
  return <figure className="not-prose my-6 flex justify-center overflow-x-auto rounded-2xl bg-white/60 p-4 dark:bg-plum-950/40" dangerouslySetInnerHTML={{ __html: svg }} aria-label="Diagram" />;
}
