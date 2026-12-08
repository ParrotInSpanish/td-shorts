import {Freeze, useCurrentFrame} from 'remotion';
import {step} from './anim';

// Phosphor CRT treatment for the animated graphics (never the footage).
// Rules follow the KOD CRT spec: single-hue bloom in the text's own colour (4 / 14 / 28 px), soft analog
// diffusion (blur ~0.85px, contrast 115%), 4px scanlines, NO chromatic aberration on type.
// Plus the two phosphor traits: ignite (letters flash white-hot then cool, see RevealText) and persistence
// (decaying afterglow trails on moving graphics, captions decaying out instead of hard-cutting).

let CRT = 1; // 0 = off, 1 = default, up to ~1.5 = heavy
export const setCrt = (v: number | undefined) => {
  CRT = v === undefined ? 1 : Math.max(0, v);
};
export const crtAmount = () => CRT;

const rgba = (hex: string, a: number) => {
  const h = hex.replace('#', '');
  const n = parseInt(h.length === 3 ? h.split('').map((c) => c + c).join('') : h.slice(0, 6), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${Math.min(1, a)})`;
};

/** text-shadow: phosphor bloom in the text's own hue (+ an optional dark lift for legibility on footage). */
export const phosphorGlow = (color: string, opts: {dark?: boolean; strength?: number} = {}) => {
  const k = CRT * (opts.strength ?? 1);
  if (k <= 0) return opts.dark ? '0 2px 18px rgba(0,0,0,0.35)' : 'none';
  const tiers = [`0 0 ${4 * k}px ${rgba(color, 0.9)}`, `0 0 ${14 * k}px ${rgba(color, 0.55)}`, `0 0 ${28 * k}px ${rgba(color, 0.32)}`];
  return [...tiers, ...(opts.dark ? ['0 2px 16px rgba(0,0,0,0.35)'] : [])].join(', ');
};

const hash = (n: number) => {
  const x = Math.sin(n * 12.9898) * 43758.5453;
  return x - Math.floor(x);
};

/** Wraps a block of graphics: scanline mask, analog diffusion, a faint 2-frame phosphor flicker. */
export const PhosphorLayer: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => {
  const frame = useCurrentFrame();
  if (CRT <= 0) return <div style={style}>{children}</div>;
  const flick = 1; // no brightness flicker: on type it read as shaking (2026-11-16)
  const dim = Math.max(0.35, 1 - 0.4 * CRT); // scanline gap brightness
  const mask = `repeating-linear-gradient(to bottom, #000 0px, #000 2px, rgba(0,0,0,${dim}) 2px, rgba(0,0,0,${dim}) 4px)`;
  return (
    // A mask CLIPS at the box it is set on, and Chrome ignores mask-clip: no-clip, so a swaying SWAY lost its left edge
    // at the layer's box (2026-11-16). The mask and filter sit on a wrapper that bleeds well past the frame; the
    // caller's box (its layout) is the inner div, and text may leave that box freely.
    <div style={{position: 'absolute', inset: -400, pointerEvents: 'none', opacity: flick, filter: `blur(${0.85 * Math.min(CRT, 1.2)}px) contrast(${1 + 0.15 * CRT})`, WebkitMaskImage: mask, maskImage: mask} as React.CSSProperties}>
      <div style={{position: 'absolute', inset: 400}}>
        <div style={style}>{children}</div>
      </div>
    </div>
  );
};

/** Phosphor persistence: the graphic plus fading ghosts of where it was 2 and 4 frames ago. */
export const PhosphorTrail: React.FC<{children: React.ReactNode; ghosts?: number}> = ({children, ghosts = 2}) => {
  const frame = useCurrentFrame();
  if (CRT <= 0) return <>{children}</>;
  const layers = [];
  for (let g = ghosts; g >= 1; g--) {
    const f = frame - g * 2;
    if (f < 0) continue;
    layers.push(
      <div key={g} style={{position: 'absolute', inset: 0, opacity: (0.32 / g) * CRT, filter: `blur(${1.2 * g}px)`, pointerEvents: 'none'}}>
        <Freeze frame={f}>{children}</Freeze>
      </div>,
    );
  }
  return (
    <div style={{position: 'absolute', inset: 0}}>
      {layers}
      <div style={{position: 'absolute', inset: 0}}>{children}</div>
    </div>
  );
};
