import type { Mode, Theme } from "./api.ts";

const ultimateOn = () => document.documentElement.dataset.mode === "ultimate";

export function applyTheme(theme: Theme) {
  try {
    localStorage.setItem("bloom-theme", theme);
  } catch {
    /* storage unavailable */
  }
  // Midnight Bloom is always night, whatever the light/dark setting says.
  const dark = ultimateOn() || theme === "dark" || (theme === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.classList.toggle("dark", dark);
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", ultimateOn() ? "#07050b" : dark ? "#1d1419" : "#fff7fa");
  window.dispatchEvent(new Event("bloom-theme"));
}

/** Switches the whole app between the pink look and Midnight Bloom (docs/ULTIMATE.md). */
export function applyMode(mode: Mode, theme: Theme) {
  try {
    localStorage.setItem("bloom-mode", mode);
  } catch {
    /* storage unavailable */
  }
  if (mode === "ultimate") document.documentElement.dataset.mode = "ultimate";
  else delete document.documentElement.dataset.mode;
  applyTheme(theme);
}

export function isDark() {
  return document.documentElement.classList.contains("dark");
}

export function prefersReducedMotion() {
  return matchMedia("(prefers-reduced-motion: reduce)").matches;
}
