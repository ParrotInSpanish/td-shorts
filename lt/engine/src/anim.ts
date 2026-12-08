// Global animation timing, set once per render by DopeEdit (edl.animSlow / edl.onTwos).
//   animSlow > 1 slows every reveal / spring / count-up (1 = the original snap, default 1.6)
//   onTwos   holds each graphic pose for 2 frames (15 fps motion over 30 fps footage), like hand-timed animation
let SLOW = 1.6;
let TWOS = true;
export const setAnim = (slowBy: number | undefined, onTwos: boolean | undefined) => {
  SLOW = slowBy && slowBy > 0 ? slowBy : 1.6;
  TWOS = onTwos ?? true;
};
/** Frame count a graphic animates on: stepped to twos, then slowed. */
export const slow = (frames: number) => (TWOS ? Math.floor(frames / 2) * 2 : frames) / SLOW;
/** The absolute frame stepped to twos (for flicker / grain seeds). */
export const step = (frame: number) => (TWOS ? Math.floor(frame / 2) * 2 : frame);
export const animSlow = () => SLOW;
export const onTwos = () => TWOS;

// Feature switches from the edl (set by DopeEdit): see references/pin-animations.md
export const flags = {scribble: true, hud: true, depth: true};
export const setFlags = (f: {scribble?: boolean; hud?: boolean; depthShapes?: boolean}) => {
  flags.scribble = f.scribble ?? true;
  flags.hud = f.hud ?? true;
  flags.depth = f.depthShapes ?? true;
};

// edl.calm: take the bounce out of every spring (critically damped, no overshoot) and drop the wobbles
let CALM = false;
export const setCalm = (v: boolean | undefined) => {
  CALM = !!v;
};
export const isCalm = () => CALM;
export const calm = <T extends {damping?: number; stiffness?: number; mass?: number}>(c: T): T =>
  CALM ? {...c, damping: Math.max(c.damping ?? 10, 2 * Math.sqrt((c.stiffness ?? 100) * (c.mass ?? 1)) * 1.1)} : c;

/** Font size that keeps one line of `text` inside `maxW` px (k = average glyph width / font size). */
export const fit = (text: string, base: number, maxW: number, k = 0.52) => Math.min(base, maxW / (Math.max(1, Array.from(text).length) * k));

/** Seeded 0..1 random (deterministic across render workers). */
export const rand = (seed: number) => {
  const x = Math.sin(seed * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

/** Velocity blur from a spring/progress value sampled now and 2 frames ago (px of travel per frame). */
export const velocityBlur = (pxPerFrame: number, axis: 'x' | 'y' = 'y'): {filter: string; stretch: string} => {
  const v = Math.min(60, Math.abs(pxPerFrame));
  const blur = v * 0.22;
  const s = 1 + v * 0.004;
  return {filter: blur > 0.3 ? `blur(${blur.toFixed(2)}px)` : '', stretch: axis === 'y' ? `scaleY(${s})` : `scaleX(${s})`};
};

// edl.snapText: text lands ON its spoken frame (a 3-frame settle) instead of the slowed blur-reveal, so captions,
// clicks and the voice coincide. edl.kinetic: image scenes carry ONE big word-for-word caption (no title + small line).
let SNAP = false;
let KINETIC = false;
export const setTextMode = (snap: boolean | undefined, kinetic: boolean | undefined) => {
  SNAP = !!snap;
  KINETIC = !!kinetic;
};
export const isSnap = () => SNAP;
export const isKinetic = () => KINETIC;
