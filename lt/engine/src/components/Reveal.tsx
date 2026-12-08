import {interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {isSnap, slow} from '../anim';
import {crtAmount} from '../crt';

// Per-character blur/rise reveal (the "industr es" letters-arriving look in the reference reels)
export const RevealText: React.FC<{text: string; at: number; style?: React.CSSProperties; charStagger?: number; dur?: number}> = ({text, at, style, charStagger = 0.7, dur = 6}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const f0 = at * fps;
  const chars = Array.from(text);
  return (
    <span style={{display: 'inline-block', whiteSpace: 'pre', ...style}}>
      {chars.map((c, i) => {
        // snap: the first letter is readable on the spoken frame itself and the whole word has landed 3 frames later
        const snap = isSnap();
        const local = snap ? Math.round(frame - f0) + 1 : slow(frame - f0) - i * charStagger;
        const p = interpolate(local, [0, snap ? 3 : dur], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
        const e = 1 - Math.pow(1 - p, 3);
        return (
          <span key={i} style={snap ? {display: 'inline-block', opacity: e} : {display: 'inline-block', opacity: e, filter: `blur(${(1 - e) * 10}px) brightness(${1 + (1 - e) * 2.2 * crtAmount()})`, transform: `translateY(${(1 - e) * 14}px)`}}>
            {c}
          </span>
        );
      })}
    </span>
  );
};
