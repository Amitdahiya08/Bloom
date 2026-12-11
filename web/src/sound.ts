/** A soft two-note chime made with WebAudio: no audio files, works offline. */
let ctx: AudioContext | null = null;

export function chime(kind: "pass" | "small" | "big" = "pass") {
  try {
    ctx ??= new AudioContext();
    const c = ctx;
    if (c.state === "suspended") void c.resume();
    const notes = kind === "small" ? [880, 1174.7] : kind === "big" ? [659.3, 830.6, 987.8, 1318.5] : [784, 1046.5, 1318.5];
    const master = c.createGain();
    master.gain.value = kind === "small" ? 0.05 : 0.08;
    master.connect(c.destination);
    notes.forEach((f, i) => {
      const t = c.currentTime + i * 0.11;
      const o = c.createOscillator();
      const g = c.createGain();
      o.type = "sine";
      o.frequency.value = f;
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(1, t + 0.015);
      g.gain.exponentialRampToValueAtTime(0.001, t + 0.9);
      o.connect(g).connect(master);
      o.start(t);
      o.stop(t + 1);
    });
  } catch {
    /* audio unavailable */
  }
}
