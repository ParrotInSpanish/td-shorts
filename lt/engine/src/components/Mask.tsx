// Editorial reveals: type that lifts into place, a rule that draws itself, ink that is brushed onto the paper.
// Clean and calm (eased, no bounce), keyed to the spoken frame. These run on EVERY frame: on twos, moving type read
// as jitter (2026-11-16).
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {step} from '../anim';

const clamp = (x: number) => Math.min(1, Math.max(0, x));
export const easeOutQuart = (x: number) => 1 - Math.pow(1 - clamp(x), 4);
export const easeInOutCubic = (x: number) => {
  const t = clamp(x);
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
};

/** Frames since `at` seconds (local to the enclosing Sequence), on twos. */
export const useSince = (at: number) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return frame - Math.round(at * fps);
};

/** A line of type that lifts gently into place as it is spoken (and, with `out`, lifts away and fades). Nothing is
 *  ever clipped: an earlier version slid the words out from behind a hidden edge, and every word in motion showed
 *  as cut off (2026-11-16). The words are whole on every frame; they only fade and move a little. */
export const Rise: React.FC<{at: number; out?: number; dur?: number; delay?: number; children: React.ReactNode; style?: React.CSSProperties; block?: boolean}> = ({at, out, dur = 12, delay = 0, children, style, block}) => {
  const d = useSince(at) - delay;
  const {fps} = useVideoConfig();
  const frame = useCurrentFrame();
  const e = easeOutQuart(d / dur);
  let y = (1 - e) * 0.28;          // em
  let o = d < 0 ? 0 : Math.min(1, e * 1.25);
  if (out !== undefined) {
    const x = clamp((frame - Math.round(out * fps)) / 8);
    if (x > 0) {
      y = -easeInOutCubic(x) * 0.18;
      o = 1 - easeInOutCubic(x);
    }
  }
  return (
    <span style={{display: block ? 'block' : 'inline-block', ...style}}>
      <span style={{display: block ? 'block' : 'inline-block', transform: `translateY(${y.toFixed(3)}em)`, opacity: o, willChange: 'transform'}}>{children}</span>
    </span>
  );
};

/** A short rule that draws itself from the left. */
export const Rule: React.FC<{at: number; width: number; color: string; thick?: number; dur?: number; style?: React.CSSProperties}> = ({at, width, color, thick = 5, dur = 14, style}) => {
  const e = easeOutQuart(useSince(at) / dur);
  return <span style={{display: 'inline-block', width: width * e, height: thick, background: color, borderRadius: thick, ...style}} />;
};

/** CSS mask that brushes a picture onto the paper: a soft diagonal edge sweeps across it. */
export const inkMask = (p: number): React.CSSProperties => {
  const x = -25 + clamp(p) * 150;
  const m = `linear-gradient(112deg, #000 ${x.toFixed(1)}%, rgba(0,0,0,0.35) ${(x + 9).toFixed(1)}%, transparent ${(x + 22).toFixed(1)}%)`;
  return {WebkitMaskImage: m, maskImage: m};
};
