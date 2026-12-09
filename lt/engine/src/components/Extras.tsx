// Techniques from the Pinterest reference reels (references/pin-animations.md):
// transitions (flash / bloom / wipe), HUD frame, depth decorations (blob / organic line / ECG pulse),
// hand-drawn underline, italic serif bullet list, chat bubbles, ribbon banner fold, cutout object.
import {AbsoluteFill, Img, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import type {BannerCard, BubblesCutaway, CaptionGroup, ListCutaway, ObjectCutaway, ThreadSpec, Transition} from '../types';
import type {Palette} from '../palettes';
import {SANS, SERIF, fitRole, type} from '../fonts';
import {calm, flags, isCalm, rand, slow, step, velocityBlur, isKinetic} from '../anim';
import {Thread} from './Threads';
import {useInBoard} from './Board';
import {PhosphorLayer, phosphorGlow} from '../crt';
import {Paper, PaperGrain} from './Paper';
import {CaptionView, KineticCaption, activeGroup} from './Captions';
import {RevealText} from './Reveal';
import {Rise, Rule, easeInOutCubic, easeOutQuart, inkMask} from './Mask';

const MONO = 'ui-monospace, "SF Mono", Menlo, monospace';
const ease = (x: number) => 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3);

// ---------------------------------------------------------------- transitions
/** Rendered in a Sequence that starts `lead` seconds before the cut; the cut lands on local frame `pivot`. */
export const TransitionFx: React.FC<{kind: Transition; palette: Palette; pivot: number}> = ({kind, palette, pivot}) => {
  const raw = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const f = step(raw) - pivot; // on twos, 0 = the cut
  if (kind === 'cut') return null;
  if (kind === 'bloom') {
    // P3: brighten to near-white into the cut, come down on the new scene
    const a = f < 0 ? interpolate(f, [-6, 0], [0, 0.96], {extrapolateLeft: 'clamp'}) : interpolate(f, [0, 8], [0.96, 0], {extrapolateRight: 'clamp'});
    return <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 45%, rgba(255,255,255,${a}), rgba(255,250,245,${a * 0.85}) 70%)`, pointerEvents: 'none'}} />;
  }
  if (kind === 'flash') {
    // P2: warm light leak + a bright diagonal streak whipping across, peaking on the cut
    const p = interpolate(f, [-6, 6], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
    const peak = 1 - Math.abs(p - 0.5) * 2;
    const x = interpolate(p, [0, 1], [-0.4, 1.4]) * width;
    return (
      <AbsoluteFill style={{pointerEvents: 'none', mixBlendMode: 'screen'}}>
        <AbsoluteFill style={{background: `radial-gradient(circle at ${x}px ${height * 0.35}px, rgba(255,120,30,${0.95 * peak}), rgba(220,30,20,${0.55 * peak}) 35%, rgba(0,0,0,0) 70%)`}} />
        <div style={{position: 'absolute', left: x - 60, top: -height * 0.2, width: 120, height: height * 1.4, transform: 'rotate(18deg)', background: `linear-gradient(90deg, rgba(255,200,120,0), rgba(255,240,210,${peak}), rgba(255,200,120,0))`, filter: 'blur(14px)'}} />
      </AbsoluteFill>
    );
  }
  // wipe (P4): accent bar grows across, then to full cover on the cut, then clears to the right
  let x0 = 0;
  let x1 = 0;
  let y0 = height * 0.46;
  let y1 = height * 0.54;
  if (f < -4) {
    x1 = width * ease(interpolate(f, [-8, -4], [0, 1], {extrapolateLeft: 'clamp'}));
  } else if (f < 2) {
    x1 = width;
    const k = ease(interpolate(f, [-4, 0], [0, 1], {extrapolateRight: 'clamp'}));
    y0 = height * 0.46 * (1 - k);
    y1 = height * 0.54 + height * 0.46 * k;
  } else {
    x1 = width;
    x0 = width * ease(interpolate(f, [2, 8], [0, 1], {extrapolateRight: 'clamp'}));
    y0 = 0;
    y1 = height;
  }
  if (x1 - x0 < 1) return null;
  return <div style={{position: 'absolute', left: x0, top: y0, width: x1 - x0, height: y1 - y0, background: palette.accent, boxShadow: `0 0 40px ${palette.accent}88`}} />;
};

// ---------------------------------------------------------------- HUD frame (P2)
export const Hud: React.FC<{color: string; seed?: number}> = ({color, seed = 1}) => {
  const frame = useCurrentFrame();
  const {width: W, height: H, fps} = useVideoConfig();
  if (!flags.hud) return null;
  const k = ease(slow(frame) / 10);
  const inset = 46 - (1 - k) * 40;
  const L = 64;
  const ticks = [];
  for (let y = 300; y <= H - 300; y += 28) {
    const i = (y - 300) / 28;
    ticks.push(<line key={y} x1={30} x2={30 + (i % 5 === 0 ? 22 : 10)} y1={y} y2={y} stroke={color} strokeWidth={2} opacity={i * 28 < (H - 600) * k ? 0.7 : 0} />);
  }
  const tc = `${String(Math.floor(step(frame) / fps)).padStart(2, '0')}:${String(step(frame) % fps).padStart(2, '0')}`;
  const code = `${Math.floor(100 + rand(seed) * 800)} JK / ${Math.floor(100 + rand(seed + 1) * 800)} G`;
  return (
    <svg width={W} height={H} style={{position: 'absolute', inset: 0, pointerEvents: 'none', opacity: 0.55 * k}}>
      {[[inset, inset, 1, 1], [W - inset, inset, -1, 1], [inset, H - inset, 1, -1], [W - inset, H - inset, -1, -1]].map(([x, y, sx, sy], i) => (
        <path key={i} d={`M ${x} ${y + sy * L} L ${x} ${y} L ${x + sx * L} ${y}`} fill="none" stroke={color} strokeWidth={3} />
      ))}
      {ticks}
      <line x1={30} x2={30} y1={300} y2={300 + (H - 600) * k} stroke={color} strokeWidth={2} opacity={0.5} />
      <text x={W - 34} y={H * 0.5} fill={color} fontFamily={MONO} fontSize={22} letterSpacing={2} transform={`rotate(90 ${W - 34} ${H * 0.5})`} textAnchor="middle">{code}</text>
      {Array.from({length: 9}).map((_, i) => (
        <line key={`h${i}`} x1={W - 140 + i * 9} x2={W - 150 + i * 9} y1={118} y2={140} stroke={color} strokeWidth={2.5} />
      ))}
      <text x={inset + 6} y={inset + L + 34} fill={color} fontFamily={MONO} fontSize={20} letterSpacing={2}>{`TC ${tc}`}</text>
      <circle cx={W - inset - 10} cy={H - inset - L - 20} r={6} fill={color} opacity={step(frame) % 16 < 8 ? 0.9 : 0.2} />
    </svg>
  );
};

// ---------------------------------------------------------------- depth decorations
type DecoKind = 'blob' | 'line' | 'pulse' | 'none';

/** Seeded wobbly path through the frame (P2's hand-drawn line). */
const organicPath = (W: number, H: number, seed: number) => {
  const pts: [number, number][] = [];
  const n = 7;
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    pts.push([W * (0.92 - 0.2 * rand(seed + i) + (rand(seed + 40) > 0.5 ? -0.75 : -0.6) * t), H * (-0.05 + 1.1 * t) + (rand(seed + i + 9) - 0.5) * 140]);
  }
  let d = `M ${pts[0][0]} ${pts[0][1]}`;
  for (let i = 1; i < pts.length; i++) {
    const [x, y] = pts[i];
    const [px, py] = pts[i - 1];
    d += ` Q ${px + (rand(seed + i * 3) - 0.5) * 220} ${(py + y) / 2} ${x} ${y}`;
  }
  return d;
};

const pulsePath = (W: number, y: number) => {
  const beats = [0.28, 0.6];
  let d = `M 0 ${y}`;
  for (const b of beats) {
    const x = W * b;
    d += ` L ${x - 70} ${y} L ${x - 50} ${y - 30} L ${x - 34} ${y + 22} L ${x - 14} ${y - 150} L ${x + 8} ${y + 110} L ${x + 28} ${y - 40} L ${x + 44} ${y}`;
  }
  return d + ` L ${W} ${y}`;
};

export const Deco: React.FC<{kind: DecoKind; palette: Palette; seed: number; layer: 'back' | 'front'}> = ({kind, palette, seed, layer}) => {
  const frame = useCurrentFrame();
  const {width: W, height: H, fps} = useVideoConfig();
  if (!flags.depth || kind === 'none') return null;
  if (kind === 'blob') {
    if (layer !== 'front') return null;
    // P3: huge out-of-focus accent asterisk drifting through the foreground
    const t = slow(frame) / fps;
    const x = W * (rand(seed) > 0.5 ? 0.82 : -0.08) + t * 40 * (rand(seed + 2) > 0.5 ? -1 : 1);
    const y = H * (0.78 + rand(seed + 3) * 0.12) - t * 25;
    const r = 260;
    const petals = Array.from({length: 4}).map((_, i) => {
      const a = (i * Math.PI) / 2 + rand(seed + 5) + t * 0.15;
      return `M 0 0 Q ${Math.cos(a - 0.35) * r} ${Math.sin(a - 0.35) * r} ${Math.cos(a) * r * 1.1} ${Math.sin(a) * r * 1.1} Q ${Math.cos(a + 0.35) * r} ${Math.sin(a + 0.35) * r} 0 0`;
    });
    return (
      <svg width={W} height={H} style={{position: 'absolute', inset: 0, pointerEvents: 'none', filter: 'blur(16px)', opacity: 0.85}}>
        <g transform={`translate(${x} ${y})`}>
          {petals.map((d, i) => (
            <path key={i} d={d} fill={palette.accent} stroke={palette.accent} strokeWidth={70} strokeLinejoin="round" />
          ))}
        </g>
      </svg>
    );
  }
  if (layer !== 'back') return null;
  const p = ease(slow(frame) / 22);
  const d = kind === 'pulse' ? pulsePath(W, H * 0.86) : organicPath(W, H, seed);
  return (
    <svg width={W} height={H} style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>
      <path d={d} pathLength={1} fill="none" stroke={palette.accent} strokeWidth={kind === 'pulse' ? 6 : 14} strokeLinecap="round" strokeLinejoin="round" strokeDasharray="1 1" strokeDashoffset={1 - p} style={{filter: `drop-shadow(0 0 ${kind === 'pulse' ? 12 : 4}px ${palette.accent})`}} opacity={kind === 'pulse' ? 0.9 : 0.85} />
    </svg>
  );
};

/** Paper background + HUD + depth decorations around a scene. */
export const PaperScene: React.FC<{palette: Palette; deco?: DecoKind; seed: number; children: React.ReactNode; thread?: ThreadSpec; cy?: number; band?: number}> = ({palette, deco = 'none', seed, children, thread, cy, band}) => {
  const inBoard = useInBoard(); // on a board the sheet and the HUD belong to the board, not to each scene
  return (
  <AbsoluteFill>
    {!inBoard && <Paper palette={palette} />}
    <Deco kind={deco} palette={palette} seed={seed} layer="back" />
    <Thread spec={thread} palette={palette} layer="back" cy={cy} band={band} />
    {children}
    <Thread spec={thread} palette={palette} layer="front" cy={cy} band={band} />
    <Deco kind={deco} palette={palette} seed={seed} layer="front" />
    {!inBoard && <PaperGrain palette={palette} />}
    {!inBoard && (
      <PhosphorLayer style={{position: 'absolute', inset: 0}}>
        <Hud color={palette.ink} seed={seed} />
      </PhosphorLayer>
    )}
  </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- hand-drawn underline (P2)
export const Scribble: React.FC<{at: number; color: string; seed: number}> = ({at, color, seed}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  if (!flags.scribble) return null;
  const p = ease((slow(frame - at * fps) - 6) / 10);
  if (p <= 0) return null;
  let d = 'M 2 12';
  for (let i = 1; i <= 6; i++) d += ` Q ${i * 16.6 - 8} ${12 + (rand(seed + i) - 0.5) * 14} ${i * 16.6} ${12 + (rand(seed + i + 7) - 0.5) * 6}`;
  return (
    <svg viewBox="0 0 100 24" preserveAspectRatio="none" style={{position: 'absolute', left: '-2%', width: '104%', bottom: '-0.12em', height: '0.24em', overflow: 'visible', pointerEvents: 'none'}}>
      <path d={d} pathLength={1} fill="none" stroke={color} strokeWidth={4} vectorEffect="non-scaling-stroke" strokeLinecap="round" strokeDasharray="1 1" strokeDashoffset={1 - p} style={{filter: `drop-shadow(0 0 6px ${color})`}} />
    </svg>
  );
};

// ---------------------------------------------------------------- italic serif bullet list (P1)
export const List: React.FC<{c: ListCutaway & {thread?: ThreadSpec}; palette: Palette; seed: number}> = ({c, palette, seed}) => {
  const {height, fps} = useVideoConfig();
  const frame = step(useCurrentFrame());
  const shown = c.items.slice(-5);
  const itemSize = Math.min(...shown.map((it) => fitRole(it.text, 'ital', 150, 760, 0.4)));
  const rowH = itemSize * 1.12;
  const local = (t: number) => t - c.start;
  // a thin rule runs down the left and reaches each item as it is spoken; the item's dot lands on it
  const reached = shown.reduce((acc, it, i) => {
    const d = (frame - Math.round(local(it.at) * fps)) / 10;
    return d > 0 ? i + Math.min(1, d) : acc;
  }, -1);
  const titleAt = c.titleAt !== undefined ? Math.max(0, c.titleAt - c.start) : 0.05;
  return (
    <PaperScene palette={palette} deco={c.deco ?? 'blob'} seed={seed} thread={c.thread} band={height * 0.7}>
      <PhosphorLayer style={{position: 'absolute', left: 96, right: 60, top: height * 0.15, height: height * 0.62, display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
        {c.title && (
          <div style={{display: 'flex', alignItems: 'center', gap: 18, marginBottom: 46}}>
            <Rule at={titleAt} width={56} color={palette.accent} thick={5} />
            <Rise at={titleAt} delay={3}>
              <span style={{fontFamily: SANS, fontWeight: 600, fontSize: fitRole(c.title, 'title', 58, 820, 0.6), letterSpacing: '-0.045em', color: palette.ink, textShadow: phosphorGlow(palette.ink, {strength: 0.5}), ...type('title')}}>{c.title}</span>
            </Rise>
          </div>
        )}
        <div style={{position: 'relative', paddingLeft: 58}}>
          <div style={{position: 'absolute', left: 9, top: rowH * 0.55, width: 3, height: Math.max(0, reached) * rowH, background: palette.accent, opacity: 0.55, borderRadius: 3}} />
          {shown.map((it, i) => {
            const d = frame - Math.round(local(it.at) * fps);
            const dot = d < 0 ? 0 : Math.min(1, d / 6);
            return (
              <div key={i} style={{position: 'relative', height: rowH, display: 'flex', alignItems: 'center'}}>
                <span style={{position: 'absolute', left: -58, top: rowH * 0.55 - 11, width: 22, height: 22, borderRadius: 11, background: palette.accent, transform: `scale(${dot})`, boxShadow: `0 0 0 6px ${palette.paper}`}} />
                <Rise at={local(it.at)} dur={12}>
                  <span style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: itemSize, letterSpacing: '-0.02em', color: palette.ink, lineHeight: 1.05, whiteSpace: 'pre', textShadow: phosphorGlow(palette.ink, {strength: 0.45}), ...type('ital')}}>{it.text}</span>
                </Rise>
              </div>
            );
          })}
        </div>
      </PhosphorLayer>
    </PaperScene>
  );
};

// ---------------------------------------------------------------- chat bubbles in a circle (P2)
export const Bubbles: React.FC<{c: BubblesCutaway; palette: Palette; seed: number}> = ({c, palette, seed}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const D = width * 0.62;
  const circleIn = spring({frame: slow(frame), fps, config: calm({damping: 14, stiffness: 120})});
  return (
    <PaperScene palette={palette} deco={c.deco ?? 'line'} seed={seed}>
      <div style={{position: 'absolute', left: (width - D) / 2, top: height * 0.5 - D / 2, width: D, height: D, borderRadius: '50%', background: '#0B0B0D', transform: `scale(${circleIn})`, boxShadow: '0 30px 60px rgba(0,0,0,0.25)'}} />
      <div style={{position: 'absolute', left: width * 0.18, right: width * 0.18, top: height * 0.5, transform: 'translateY(-50%)', display: 'flex', flexDirection: 'column', gap: 16}}>
        {c.items.map((it, i) => {
          const s = spring({frame: slow(frame - Math.round((it.at - c.start) * fps)), fps, config: calm({damping: 11, stiffness: 190})});
          if (s <= 0.001) return null;
          const last = i === c.items.length - 1;
          const me = (it.side ?? 'right') === 'right';
          return (
            <div key={i} style={{alignSelf: me ? 'flex-end' : 'flex-start', maxWidth: '82%', background: me ? '#2F7CF6' : '#E5E5EA', color: me ? '#fff' : '#111', fontFamily: SANS, fontWeight: 500, fontSize: last ? 54 : 40, letterSpacing: '-0.03em', lineHeight: 1.12, padding: last ? '20px 30px' : '14px 24px', borderRadius: 36, transform: `scale(${(0.5 + 0.5 * s) * (last ? 1.12 : 1)})`, transformOrigin: me ? '100% 100%' : '0% 100%', opacity: Math.min(1, s * 1.6), boxShadow: last ? '0 18px 40px rgba(47,124,246,0.45)' : 'none', textShadow: me ? phosphorGlow('#FFFFFF', {strength: 0.35}) : 'none'}}>
              {it.text}
            </div>
          );
        })}
      </div>
    </PaperScene>
  );
};

// ---------------------------------------------------------------- ribbon banner fold (P3)
export const Banner: React.FC<{c: BannerCard & {thread?: ThreadSpec}; palette: Palette; seed: number}> = ({c, palette, seed}) => {
  const frame = useCurrentFrame();
  const {fps, width: W, height: H} = useVideoConfig();
  const drop = spring({frame: slow(frame), fps, config: calm({damping: 16, stiffness: 110})});
  const dropPrev = spring({frame: slow(frame - 2), fps, config: calm({damping: 16, stiffness: 110})});
  const fold = spring({frame: slow(frame - Math.round((c.at !== undefined ? Math.max(0.3, c.at - c.start) : 0.45) * fps)), fps, config: calm({damping: 15, stiffness: 120})});
  const stripW = W * 0.34;
  const stripH = H * 0.5;
  const vb = velocityBlur(((drop - dropPrev) / 2) * stripH);
  const lead = c.lead.toUpperCase().split(/\s+/);
  return (
    <PaperScene palette={palette} deco={c.deco ?? 'blob'} seed={seed} thread={c.thread} cy={H * 0.62} band={H * 0.86}>
      <div style={{position: 'absolute', left: (W - stripW) / 2, top: 0, width: stripW, height: stripH * drop, background: `linear-gradient(180deg, ${palette.accent}, ${palette.accent}DD)`, boxShadow: `0 0 50px ${palette.accent}55`, filter: vb.filter, display: 'flex', flexDirection: 'column', justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 40, overflow: 'hidden'}}>
        {lead.map((w, i) => (
          <div key={i} style={{fontFamily: SANS, fontWeight: 600, fontSize: fitRole(w, 'pill', 64, stripW - 48, 0.68), letterSpacing: '0.02em', color: palette.accentInk, lineHeight: 1.15, opacity: ease((drop - 0.6) * 3 - i * 0.3), textShadow: phosphorGlow(palette.accentInk, {strength: 0.4}), ...type('pill')}}>{w}</div>
        ))}
      </div>
      <div style={{position: 'absolute', left: 0, right: 0, top: stripH - 1, height: H * 0.24, perspective: 900}}>
        <div style={{width: '100%', height: '100%', transformOrigin: '50% 0%', transform: `rotateX(${(1 - fold) * -88}deg)`, clipPath: `polygon(${50 - 17}% 0%, ${50 + 17}% 0%, 100% 100%, 0% 100%)`, background: `linear-gradient(180deg, ${palette.accent}, ${palette.accent}AA)`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
          <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: fitRole(c.word, 'script', 200, W * 0.56, 0.4), whiteSpace: 'nowrap', letterSpacing: '-0.02em', color: '#fff', marginTop: 40, opacity: fold, textShadow: `0 10px 30px rgba(0,0,0,0.35), ${phosphorGlow('#FFFFFF', {strength: 0.6})}`, ...type('script')}}>{c.word}</div>
        </div>
      </div>
    </PaperScene>
  );
};

// ---------------------------------------------------------------- cutout object (P1 / P4)
export const ObjectCut: React.FC<{c: ObjectCutaway & {thread?: ThreadSpec}; groups: CaptionGroup[]; base: string; palette: Palette; seed: number; startF: number}> = ({c, groups, base, palette, seed, startF}) => {
  const frame = useCurrentFrame();
  const {fps, width: W, height: H} = useVideoConfig();
  const src = staticFile(`${base}/${c.src}`);
  const motion = c.motion ?? 'rise';
  const cfg = calm({damping: 13, stiffness: 110});
  const s = spring({frame: slow(frame - 6), fps, config: cfg});
  const sp = spring({frame: slow(frame - 8), fps, config: cfg});
  const onBoard = useInBoard();
  // on a board the camera brings the scene in, so the image only settles a little and fades up (a long fly-in would cross the neighbouring scene)
  const travel = onBoard ? (motion === 'drop' ? -36 : 36) : motion === 'drop' ? -H * 0.7 : H * 0.7;
  const y = (1 - s) * travel;
  const vb = velocityBlur(((s - sp) / 2) * Math.abs(travel));
  const rot = isCalm() ? (motion === 'drop' ? (1 - s) * 10 : motion === 'spin' ? (1 - s) * -14 : (1 - s) * 5) : motion === 'drop' ? (1 - s) * 28 + Math.sin(s * Math.PI) * -6 : motion === 'spin' ? (1 - s) * -40 : (1 - s) * 8;
  const sc = motion === 'spin' ? (isCalm() ? 0.82 + 0.18 * s : 0.4 + 0.6 * s) : 1;
  // a held picture is never still: a slow eased push-in and lift across the whole scene
  const life = easeInOutCubic(frame / Math.max(1, (c.end - c.start) * fps));   // every frame: on twos the push-in shimmered
  const push = isCalm() ? 1 + 0.045 * life : 1;
  const kinB = isKinetic() && onBoard;
  const size = W * (c.size ?? (kinB ? 0.76 : 0.66));
  // on a board the picture stands on the line, like a scene on the road, with its key phrase just above it
  const top = c.centerY !== undefined ? H * c.centerY - size / 2 : kinB ? H * 0.79 - size : H * (c.word ? 0.36 : 0.26);   // just above the upper lane of a forked line
  // the ink is brushed onto the paper as the camera arrives
  const brush = onBoard && c.blend === 'multiply' ? inkMask((frame - 30) / (c.reveal ?? 26)) : {};
  const g = activeGroup(groups, (startF + frame) / fps);
  const kin = isKinetic(); // one big word-for-word caption instead of a title and a small caption line
  const halftone = c.halftone
    ? {WebkitMaskImage: `url(${src})`, maskImage: `url(${src})`, WebkitMaskSize: 'contain', maskSize: 'contain', WebkitMaskRepeat: 'no-repeat', maskRepeat: 'no-repeat', WebkitMaskPosition: 'center', maskPosition: 'center'}
    : null;
  return (
    <PaperScene palette={palette} deco={c.deco ?? (c.thread ? 'none' : 'line')} seed={seed} thread={c.thread} cy={top + size / 2} band={top + size + 70}>
      {kin && (
        <PhosphorLayer style={{position: 'absolute', top: kinB ? top - H * 0.25 : H * 0.085, left: 0, right: 0, height: kinB ? H * 0.235 : H * 0.3, display: 'flex', justifyContent: 'center', alignItems: kinB ? 'flex-end' : 'center'}}>
          <KineticCaption groups={groups} palette={palette} startF={startF} from={c.start} until={c.end} />
        </PhosphorLayer>
      )}
      {!kin && c.word && (
        <PhosphorLayer style={{position: 'absolute', top: H * 0.13, left: 0, right: 0, display: 'flex', justifyContent: 'center'}}>
          <div style={{fontFamily: SANS, fontWeight: 600, fontSize: fitRole(c.word, 'word', 170, 850, 0.64), letterSpacing: '-0.06em', color: palette.ink, display: 'flex', alignItems: 'center', textShadow: phosphorGlow(palette.ink, {strength: 0.4}), ...type('word')}}>
            {Array.from(c.word).map((ch, i) =>
              i === c.letterIndex ? (
                <Img key={i} src={src} style={{height: '0.78em', margin: '0 0.02em', transform: `translateY(0.06em) scale(${ease(slow(frame) / 8)})`}} />
              ) : (
                <RevealText key={i} text={ch} at={(c.wordAt !== undefined ? Math.max(0, c.wordAt - c.start) : 0) + 0.03 * i} dur={10} />
              ),
            )}
          </div>
        </PhosphorLayer>
      )}
      <div style={{position: 'absolute', left: (W - size) / 2, top, width: size, height: size, transformOrigin: '50% 92%', transform: `translateY(${y - 10 * life}px) rotate(${rot}deg) scale(${sc * push}) ${vb.stretch}`, filter: c.blend === 'multiply' ? vb.filter || undefined : `${vb.filter} drop-shadow(0 40px 40px rgba(0,0,0,0.28))`, mixBlendMode: c.blend === 'multiply' ? 'multiply' : undefined, opacity: onBoard ? Math.min(1, s * 1.4) : 1}}>
        <Img src={src} style={{width: '100%', height: '100%', objectFit: 'contain', ...brush}} />
        {halftone && <div style={{position: 'absolute', inset: 0, ...halftone, backgroundImage: 'radial-gradient(rgba(0,0,0,0.55) 32%, transparent 34%)', backgroundSize: '9px 9px', mixBlendMode: 'multiply'}} />}
      </div>
      {g && !kin && (
        <div style={{position: 'absolute', left: 0, right: 0, top: H * 0.84, display: 'flex', justifyContent: 'center'}}>
          <Sequence from={-startF} layout="none">
            <CaptionView key={g.start} group={{...g, style: 'plain'}} palette={palette} dark scale={0.95} />
          </Sequence>
        </div>
      )}
    </PaperScene>
  );
};
