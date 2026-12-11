import type { Theme } from "./api.ts";

export function applyTheme(theme: Theme) {
  try {
    localStorage.setItem("bloom-theme", theme);
  } catch {
    /* storage unavailable */
  }
  const dark = theme === "dark" || (theme === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.classList.toggle("dark", dark);
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", dark ? "#1d1419" : "#fff7fa");
  window.dispatchEvent(new Event("bloom-theme"));
}

export function isDark() {
  return document.documentElement.classList.contains("dark");
}

export function prefersReducedMotion() {
  return matchMedia("(prefers-reduced-motion: reduce)").matches;
}
