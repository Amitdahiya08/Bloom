import confetti from "canvas-confetti";

const PINKS = ["#e84a8a", "#f06ba0", "#f7a3c4", "#b794f4", "#ffb38a", "#ffffff"];

/** Pink confetti; canvas-confetti skips itself when the user prefers reduced motion. */
export function burst(size: "small" | "medium" | "big" = "medium", origin?: { x: number; y: number }) {
  const base = { colors: PINKS, disableForReducedMotion: true, zIndex: 80, scalar: 0.9, ticks: 220 } as const;
  if (size === "small") {
    void confetti({ ...base, particleCount: 40, spread: 60, startVelocity: 28, origin: origin ?? { x: 0.5, y: 0.6 } });
    return;
  }
  if (size === "medium") {
    void confetti({ ...base, particleCount: 110, spread: 80, startVelocity: 40, origin: origin ?? { x: 0.5, y: 0.6 } });
    return;
  }
  const end = Date.now() + 1400;
  const frame = () => {
    void confetti({ ...base, particleCount: 6, angle: 60, spread: 70, origin: { x: 0, y: 0.7 } });
    void confetti({ ...base, particleCount: 6, angle: 120, spread: 70, origin: { x: 1, y: 0.7 } });
    if (Date.now() < end) requestAnimationFrame(frame);
  };
  frame();
  void confetti({ ...base, particleCount: 160, spread: 120, startVelocity: 48, origin: { x: 0.5, y: 0.45 }, shapes: ["circle", "square"] });
}
