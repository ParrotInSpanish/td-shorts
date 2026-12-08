// Discourse lines: one drawn line per paper scene whose shape follows what is being said.
//   rise    growth, a jump, a way out            fall    collapse, decline (best tapered)
//   across  "and then", a quote being underlined  drop    authority, something handed down
//   fork    either / or                           cut     blocked, refused, disallowed (runs, hits a bar, dashed ghost continues)
//   orbit   surrounded, protected, embraced       spiral  from within, closing in
//   strike  invalidated, "is not" (drawn in front) steps   stage by stage
// Options: segmented (dashes), taper (thick -> thin), flip (mirror left/right), delay (frames).
// Motion is eased (no bounce) and held on twos with the rest of the graphics.
import {useCurrentFrame, useVideoConfig} from 'remotion';
import type {ThreadSpec} from '../types';
import {step} from '../anim';
import type {Palette} from '../palettes';

type Pt = [number, number];
type Fn = (t: number) => Pt;
type Stroke = {f: Fn; t0: number; t1: number; ghost?: boolean; w?: number; arrow?: boolean; bar?: boolean};

export const easeInOut = (x: number) => {
  const t = Math.min(1, Math.max(0, x));
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
};
export const easeOut = (x: number) => 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3);

const cubic = (a: Pt, b: Pt, c: Pt, d: Pt): Fn => (t) => {
  const u = 1 - t;
  return [u * u * u * a[0] + 3 * u * u * t * b[0] + 3 * u * t * t * c[0] + t * t * t * d[0], u * u * u * a[1] + 3 * u * u * t * b[1] + 3 * u * t * t * c[1] + t * t * t * d[1]];
};
const seg = (a: Pt, b: Pt): Fn => (t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];

/** cy = centre of the thing the line relates to, band = free strip under it (for across / cut / fork). */
const strokes = (kind: ThreadSpec['kind'], W: number, H: number, cy: number, band: number): Stroke[] => {
  switch (kind) {
    case 'rise':
      return [{f: cubic([-40, cy + 620], [W * 0.4, cy + 600], [W * 0.58, cy - 330], [W + 40, cy - 520]), t0: 0, t1: 1, arrow: false}];
    case 'fall':
      return [{f: cubic([-40, cy - 560], [W * 0.36, cy - 520], [W * 0.62, cy + 480], [W + 40, cy + 640]), t0: 0, t1: 1}];
    case 'across':
      return [{f: (t) => [-40 + (W + 80) * t, band + 22 * Math.sin(t * Math.PI * 3)], t0: 0, t1: 1}];
    case 'drop':
      return [{f: (t) => [W * 0.5 + 14 * Math.sin(t * 7), -30 + (cy - 420 + 30) * t], t0: 0, t1: 1}];
    case 'fork':
      return [
        {f: seg([-40, band], [W * 0.4, band]), t0: 0, t1: 0.45},
        {f: cubic([W * 0.4, band], [W * 0.62, band], [W * 0.66, band - 210], [W + 40, band - 230]), t0: 0.45, t1: 1},
        {f: cubic([W * 0.4, band], [W * 0.62, band], [W * 0.66, band + 210], [W + 40, band + 230]), t0: 0.45, t1: 1},
      ];
    case 'cut':
      return [
        {f: (t) => [-40 + (W * 0.6 + 40) * t, band + 10 * Math.sin(t * 9)], t0: 0, t1: 0.7, bar: true},
        {f: seg([W * 0.66, band], [W + 40, band]), t0: 0.75, t1: 1, ghost: true},
      ];
    case 'orbit':
      return [{f: (t) => {
        const a = -Math.PI * 0.62 + t * Math.PI * 2.25;
        const k = 1 + 0.07 * t;
        return [W * 0.5 + Math.cos(a) * W * 0.455 * k, cy + Math.sin(a) * W * 0.44 * k];
      }, t0: 0, t1: 1}];
    case 'spiral':
      return [{f: (t) => {
        const a = -Math.PI * 0.5 + t * Math.PI * 4.2;
        const r = W * (0.66 - 0.27 * t);
        return [W * 0.5 + Math.cos(a) * r, cy + Math.sin(a) * r * 0.96];
      }, t0: 0, t1: 1}];
    case 'strike':
      return [{f: cubic([W * 0.1, cy + 330], [W * 0.36, cy + 150], [W * 0.62, cy - 190], [W * 0.9, cy - 350]), t0: 0, t1: 1, w: 1.25}];
    case 'steps': {
      const n = 4;
      const pts: Pt[] = [[-40, band + 60]];
      for (let i = 0; i < n; i++) {
        const x = W * (0.12 + (0.8 * (i + 1)) / n);
        const y = band + 60 - ((i + 1) * 150);
        pts.push([x, pts[pts.length - 1][1]], [x, y]);
      }
      pts.push([W + 40, pts[pts.length - 1][1]]);
      const m = pts.length - 1;
      return [{f: (t) => {
        const p = Math.min(m - 1e-6, t * m);
        const i = Math.floor(p);
        return seg(pts[i], pts[i + 1])(p - i);
      }, t0: 0, t1: 1}];
    }
  }
};

export const Thread: React.FC<{spec?: ThreadSpec; palette: Palette; layer: 'back' | 'front'; cy?: number; band?: number}> = ({spec, palette, layer, cy, band}) => {
  const frame = step(useCurrentFrame()); // drawn on twos like the rest of the graphics
  const {width: W, height: H} = useVideoConfig();
  if (!spec) return null;
  const front = spec.kind === 'strike';
  if ((layer === 'front') !== front) return null;
  const p = easeInOut((frame - (spec.delay ?? 4)) / (spec.kind === 'spiral' || spec.kind === 'orbit' ? 44 : 34));
  if (p <= 0) return null;
  const list = strokes(spec.kind, W, H, cy ?? H * 0.45, band ?? H * 0.77);
  const base = 13;
  const N = 150;
  const els: React.ReactNode[] = [];
  list.forEach((s, si) => {
    const local = Math.min(1, Math.max(0, (p - s.t0) / (s.t1 - s.t0)));
    if (local <= 0) return;
    const segmented = spec.segmented || s.ghost;
    let arc = 0;
    let prev = s.f(0);
    const last = Math.max(1, Math.round(N * local));
    for (let i = 1; i <= last; i++) {
      const t = i / N;
      const cur = s.f(t);
      const d = Math.hypot(cur[0] - prev[0], cur[1] - prev[1]);
      arc += d;
      const on = !segmented || arc % 74 < 44;
      if (on) {
        const w = base * (s.w ?? 1) * (s.ghost ? 0.5 : 1) * (spec.taper ? 1.7 - 1.5 * t : 1);
        els.push(<line key={`${si}-${i}`} x1={prev[0]} y1={prev[1]} x2={cur[0]} y2={cur[1]} stroke={palette.accent} strokeWidth={Math.max(2, w)} strokeLinecap="round" opacity={s.ghost ? 0.45 : 1} />);
      }
      prev = cur;
    }
    const tip = s.f(last / N);
    const back = s.f(Math.max(0, last / N - 0.02));
    const ang = Math.atan2(tip[1] - back[1], tip[0] - back[0]);
    if (s.bar && local > 0.92) {
      // the line runs into a wall
      const k = easeOut((local - 0.92) / 0.08);
      els.push(<line key={`${si}-bar`} x1={tip[0] + 10} y1={tip[1] - 70 * k} x2={tip[0] + 10} y2={tip[1] + 70 * k} stroke={palette.ink} strokeWidth={16} strokeLinecap="round" />);
    }
    if (s.arrow && local > 0.2 && tip[0] < W && tip[1] > 0) {
      for (const sgn of [-1, 1]) {
        const a = ang + Math.PI + sgn * 0.5;
        els.push(<line key={`${si}-ah${sgn}`} x1={tip[0]} y1={tip[1]} x2={tip[0] + Math.cos(a) * 46} y2={tip[1] + Math.sin(a) * 46} stroke={palette.accent} strokeWidth={base} strokeLinecap="round" />);
      }
    }
  });
  const g = spec.flip ? `translate(${W} 0) scale(-1 1)` : undefined;
  return (
    <svg width={W} height={H} style={{position: 'absolute', inset: 0, pointerEvents: 'none', filter: `drop-shadow(0 0 5px ${palette.accent}66)`}}>
      <g transform={g} opacity={front ? 0.92 : 0.88}>{els}</g>
    </svg>
  );
};
