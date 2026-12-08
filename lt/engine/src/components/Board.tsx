// Connected board (edl.board): chained paper scenes live on ONE continuous sheet. The camera pans from scene to
// scene (eased, on twos, no bounce) instead of cutting, and an ink route line travels through each scene while it is
// on screen, reaching the edge exactly when the camera moves on. Also: the Quote scene (kinetic type) and KodSound
// (the KOD UI sound rules: one quiet click per word, one medium whoosh per move, no pops / hits / stingers).
import {createContext, useContext} from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import type {Cutaway, Edl, QuoteCutaway, ThreadSpec} from '../types';
import type {Palette} from '../palettes';
import {SANS, fitRole, type} from '../fonts';
import {animSlow, step} from '../anim';
import {PhosphorLayer, phosphorGlow} from '../crt';
import {Paper, PaperGrain} from './Paper';
import {RevealText} from './Reveal';
import {Rise, Rule} from './Mask';
import {keyPhrases} from './Captions';
import {easeInOut, easeOut} from './Threads';

export const BoardCtx = createContext(false);
export const useInBoard = () => useContext(BoardCtx);

type Pt = [number, number];
const GAP = 140;
const PAN = 44; // frames a camera move takes: slow and steady
const FORK_AT = 0.38; // how far across its scene the line runs before it splits
const DIRS: Pt[] = [[1, 0]]; // the sheet runs left to right so the line stays one unbroken stroke under the scenes
const LINE_Y = 0.84; // where the line crosses a scene (fraction of the height)
const LIFT = 150; // scenes on the upper / lower lane sit this much higher / lower on the sheet: the camera follows the lane

const lerp = (a: Pt, b: Pt, t: number): Pt => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
/** Where the route enters / leaves a scene, given the direction of travel. */
const anchor = (dir: Pt, W: number, H: number, side: 'in' | 'out'): Pt => {
  if (dir[0] !== 0) return [side === 'out' ? W : 0, H * LINE_Y];
  const top = (dir[1] > 0) === (side === 'in');
  return [W * 0.9, top ? 0 : H];
};

/** Polyline through waypoints with rounded corners, as a 0..1 function (by length). */
const routeThrough = (pts: Pt[], r = 70) => {
  const out: Pt[] = [pts[0]];
  for (let i = 1; i < pts.length - 1; i++) {
    const a = pts[i - 1];
    const b = pts[i];
    const c = pts[i + 1];
    const la = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const lc = Math.hypot(c[0] - b[0], c[1] - b[1]);
    const ra = Math.min(r, la / 2);
    const rc = Math.min(r, lc / 2);
    const p0: Pt = [b[0] + ((a[0] - b[0]) / la) * ra, b[1] + ((a[1] - b[1]) / la) * ra];
    const p1: Pt = [b[0] + ((c[0] - b[0]) / lc) * rc, b[1] + ((c[1] - b[1]) / lc) * rc];
    for (let k = 0; k <= 6; k++) {
      const t = k / 6;
      out.push([(1 - t) * (1 - t) * p0[0] + 2 * (1 - t) * t * b[0] + t * t * p1[0], (1 - t) * (1 - t) * p0[1] + 2 * (1 - t) * t * b[1] + t * t * p1[1]]);
    }
  }
  out.push(pts[pts.length - 1]);
  const len = [0];
  for (let i = 1; i < out.length; i++) len.push(len[i - 1] + Math.hypot(out[i][0] - out[i - 1][0], out[i][1] - out[i - 1][1]));
  const total = len[len.length - 1] || 1;
  return (t: number): Pt => {
    const d = Math.min(1, Math.max(0, t)) * total;
    let i = 1;
    while (i < len.length - 1 && len[i] < d) i++;
    const k = (d - len[i - 1]) / Math.max(1e-6, len[i] - len[i - 1]);
    return lerp(out[i - 1], out[i], k);
  };
};

export const Board: React.FC<{scenes: Cutaway[]; palette: Palette; render: (c: Cutaway, i: number) => React.ReactNode}> = ({scenes, palette, render}) => {
  const raw = useCurrentFrame();
  const f = step(raw);   // the line is drawn on twos (hand-made)
  const fc = raw;        // the camera moves on every frame: on twos a pan juddered
  const {fps, width: W, height: H} = useVideoConfig();
  const t0 = scenes[0].start;
  const starts = scenes.map((c) => Math.round((c.start - t0) * fps));
  const ends = scenes.map((c) => Math.round((c.end - t0) * fps));
  const pos: Pt[] = [[0, 0]];
  for (let i = 1; i < scenes.length; i++) {
    const d = DIRS[(i - 1) % DIRS.length];
    const lane = (scenes[i] as {lane?: 'upper' | 'lower'}).lane;
    pos.push([pos[i - 1][0] + d[0] * (W + GAP), lane === 'upper' ? -LIFT : lane === 'lower' ? LIFT : 0]);
  }
  // each move starts from wherever the camera is, so a scene shorter than a move never makes it jump
  const camAt = (fr: number): Pt => {
    let base: Pt = pos[0];
    let cur: Pt = pos[0];
    for (let i = 1; i < starts.length && starts[i] <= fr; i++) {
      if (i > 1) base = lerp(base, pos[i - 1], easeInOut((starts[i] - starts[i - 1]) / PAN));
      cur = lerp(base, pos[i], easeInOut((fr - starts[i]) / PAN));
    }
    return cur;
  };
  const cam = camAt(fc);
  const prev = camAt(fc - 2);
  const speed = Math.hypot(cam[0] - prev[0], cam[1] - prev[1]) / 2;
  const blur = Math.min(3, speed * 0.02);

  // ---- the line: ONE continuous accent line that the whole board hangs on. It crosses each scene while that scene
  // plays, jumps the gap with the camera, breathes (a travelling wave), and can FORK: a scene with `fork: <seconds>`
  // splits it in two on that spoken moment, and from there two lanes run side by side through the following scenes
  // (`lane: 'upper' | 'lower'` on a scene keeps one lane bright and fades the other: the way that is being talked about).
  type Meta = {fork?: number; lane?: 'upper' | 'lower'; thread?: ThreadSpec; labels?: {upper: string; lower: string; upperAt?: number; lowerAt?: number}};
  const meta = scenes.map((c) => c as Meta);
  // per scene: 'single' stroke, the 'fork' scene itself, or 'double' (two lanes) after a fork. A later fork scene
  // first draws the two lanes back together in the gap before it, so a board can fork more than once.
  let forked = false;
  const mode = meta.map((m) => {
    if (m.fork !== undefined) {
      forked = true;
      return 'fork' as const;
    }
    return forked ? ('double' as const) : ('single' as const);
  });
  const LANE = 66;
  const segs: {f: (t: number) => Pt; p: number; scene: number; inScene: boolean}[] = [];
  scenes.forEach((c, i) => {
    const dIn = i > 0 ? DIRS[(i - 1) % DIRS.length] : ([1, 0] as Pt);
    const dOut = DIRS[i % DIRS.length];
    const o = pos[i];
    const entry: Pt = i > 0 ? anchor(dIn, W, H, 'in') : [-40, H * LINE_Y];
    const exit = anchor(dOut, W, H, 'out');
    const A: Pt = [o[0] + entry[0], o[1] + entry[1]];
    const Z: Pt = [o[0] + exit[0], o[1] + exit[1]];
    if (i > 0) {
      const pOut = anchor(dIn, W, H, 'out');
      const from: Pt = [pos[i - 1][0] + pOut[0], pos[i - 1][1] + pOut[1]];
      // an S-curve across the gap, level at both ends, so the stroke climbs or dips into the next scene without a kink
      const h = (A[0] - from[0]) * 0.55;
      const gap = (t: number): Pt => {
        const u = 1 - t;
        return [u * u * u * from[0] + 3 * u * u * t * (from[0] + h) + 3 * u * t * t * (A[0] - h) + t * t * t * A[0], u * u * u * from[1] + 3 * u * u * t * from[1] + 3 * u * t * t * A[1] + t * t * t * A[1]];
      };
      segs.push({f: gap, p: easeInOut((f - starts[i]) / (PAN * 0.7)), scene: i, inScene: false});
    }
    // inside the scene: skip it when the scene draws its own line (the route picks up again at the exit)
    if (!meta[i].thread) {
      const corner: Pt = [o[0] + W * 0.9, o[1] + H * LINE_Y];
      const way: Pt[] = dIn[0] !== 0 || i === 0 ? (dOut[0] !== 0 ? [A, Z] : [A, corner, Z]) : [A, corner, Z];
      const begin = starts[i] + (i > 0 ? PAN * 0.7 : 4);
      const until = i + 1 < scenes.length ? starts[i + 1] : ends[i];
      const k = Math.min(1, Math.max(0, (f - begin) / Math.max(1, until - begin)));
      let p = k * (2 - k) * 0.5 + k * 0.5;
      if (mode[i] === 'fork') {
        // run up to the fork point and wait there; split on the spoken moment with a burst, then drift on
        const at = Math.round((meta[i].fork! - t0) * fps);
        const pre = easeOut((f - begin) / Math.max(6, at - begin));
        const burst = easeOut((f - at) / 18);
        const drift = Math.min(1, Math.max(0, (f - at - 18) / Math.max(1, until - at - 18)));
        p = f < at ? FORK_AT * pre : FORK_AT + (0.8 - FORK_AT) * burst + 0.2 * drift;
      }
      segs.push({f: routeThrough(way), p, scene: i, inScene: true});
    }
  });
  const lines: React.ReactNode[] = [];
  const dots: Pt[] = [];
  const tips: {pt: Pt; sgn: number; dim: boolean; scene: number; open: number}[] = [];
  const smooth = (x: number) => {
    const t = Math.min(1, Math.max(0, x));
    return t * t * (3 - 2 * t);
  };
  segs.forEach((s, si) => {
    if (s.p <= 0) return;
    const N = 90;
    const last = Math.max(1, Math.round(N * Math.min(1, s.p)));
    const a0 = s.f(0);
    const a1 = s.f(1);
    const len = Math.hypot(a1[0] - a0[0], a1[1] - a0[1]);
    const m = mode[s.scene];
    const before = s.scene > 0 ? mode[s.scene - 1] : 'single';
    const split = m === 'double' || (m === 'fork' && (s.inScene || before !== 'single'));
    const lane = meta[s.scene].lane;
    const lanes = split ? [{sgn: -1, dim: lane === 'lower'}, {sgn: 1, dim: lane === 'upper'}] : [{sgn: 0, dim: false}];
    for (const ln of lanes) {
      const at = (t: number): Pt => {
        const c = s.f(t);
        const b = s.f(Math.min(1, t + 0.01));
        const a = s.f(Math.max(0, t - 0.01));
        const tl = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
        const n: Pt = [(b[1] - a[1]) / tl, -(b[0] - a[0]) / tl]; // left of travel = up when the line runs right
        const open = m === 'fork' ? (s.inScene ? smooth((t - FORK_AT) / 0.2) : 1 - smooth(t / 0.9)) : 1;
        const wave = (s.inScene ? 15 : 7) * Math.sin(Math.PI * t) * Math.sin((t * len) / 150 - f * 0.085 + ln.sgn * 1.3 * open); // one stroke until the fork opens
        const off = -ln.sgn * LANE * open + wave;
        return [c[0] + n[0] * off, c[1] + n[1] * off];
      };
      let a = at(0);
      let arc = 0;
      for (let n = 1; n <= last; n++) {
        const b = at(n / N);
        arc += Math.hypot(b[0] - a[0], b[1] - a[1]);
        if (!ln.dim || arc % 54 < 26) lines.push(<line key={`${si}-${ln.sgn}-${n}`} x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke={palette.accent} strokeWidth={ln.dim ? 6 : 11} strokeLinecap="round" opacity={ln.dim ? 0.38 : 1} />);
        a = b;
      }
      if (s.p < 1 && !ln.dim) dots.push(a);
      const tipOpen = m === 'fork' ? (s.inScene ? smooth((Math.min(1, s.p) - FORK_AT) / 0.2) : 1 - smooth(Math.min(1, s.p) / 0.9)) : 1;
      if (s.p < 1 && ln.sgn !== 0) tips.push({pt: a, sgn: ln.sgn, dim: ln.dim, scene: s.scene, open: tipOpen});
    }
  });
  const minX = Math.min(...pos.map((p) => p[0]));
  const minY = Math.min(...pos.map((p) => p[1]));
  const maxX = Math.max(...pos.map((p) => p[0])) + W;
  const maxY = Math.max(...pos.map((p) => p[1])) + H;
  return (
    <BoardCtx.Provider value={true}>
      <AbsoluteFill style={{overflow: 'hidden'}}>
        <Paper palette={palette} shift={cam} />
        <div style={{position: 'absolute', left: 0, top: 0, transform: `translate(${-cam[0]}px, ${-cam[1]}px)`, filter: blur > 0.6 ? `blur(${blur.toFixed(1)}px)` : undefined}}>
          <svg width={maxX - minX} height={maxY - minY} viewBox={`${minX} ${minY} ${maxX - minX} ${maxY - minY}`} style={{position: 'absolute', left: minX, top: minY, pointerEvents: 'none', overflow: 'visible'}}>
            <g opacity={0.9} style={{filter: `drop-shadow(0 0 5px ${palette.accent}66)`}}>{lines}</g>
            {dots.map((d, i) => (
              <circle key={i} cx={d[0]} cy={d[1]} r={15 + 3 * Math.sin(f * 0.35)} fill={palette.accent} />
            ))}
            {tips.map((t, i) => {
              // the two lanes say what they are: each label rides just behind its lane's head, fading in when it is named
              let k = t.scene;
              while (k >= 0 && !meta[k].labels) k--;
              const lb = k >= 0 ? meta[k].labels : undefined;
              if (!lb) return null;
              const at = t.sgn < 0 ? lb.upperAt : lb.lowerAt;
              const from = at !== undefined ? Math.round((at - t0) * fps) : starts[k] + 10;
              // only while the two lanes are well apart: a name never rides into a fork or a rejoin
              const o = Math.min(1, Math.max(0, (f - from) / 10)) * (t.dim ? 0.45 : 1) * Math.min(1, Math.max(0, (t.open - 0.75) / 0.25));
              if (o <= 0) return null;
              return (
                <text key={`lb${i}`} x={t.pt[0] - 30} y={t.pt[1] + 54} textAnchor="end" opacity={o} fill={palette.ink} style={{fontFamily: SANS, fontSize: 44, fontWeight: 700, letterSpacing: '0.12em', textTransform: 'uppercase', ...type('title')}}>
                  {t.sgn < 0 ? lb.upper : lb.lower}
                </text>
              );
            })}
          </svg>
          {scenes.map((c, i) => {
            // only the scenes near the camera are mounted
            if (Math.abs(pos[i][0] - cam[0]) > W * 1.2 || Math.abs(pos[i][1] - cam[1]) > H * 1.2) return null;
            // a scene is only seen once the camera has (nearly) arrived on it, and fades as the camera leaves: text
            // never slides across the edge of the frame half cut. Between scenes only the line travels.
            const off = Math.max(Math.abs(pos[i][0] - cam[0]) / W, Math.abs(pos[i][1] - cam[1]) / H);
            const seen = 1 - Math.min(1, Math.max(0, (off - 0.015) / 0.075));
            if (seen <= 0) return null;
            return (
              <Sequence key={i} from={starts[i]} durationInFrames={Math.max(1, ends[i] - starts[i]) + PAN + 4} layout="none">
                <div style={{position: 'absolute', left: pos[i][0], top: pos[i][1], width: W, height: H, opacity: seen * seen * (3 - 2 * seen)}}>{render(c, i)}</div>
              </Sequence>
            );
          })}
        </div>
        <PaperGrain palette={palette} shift={cam} />
      </AbsoluteFill>
    </BoardCtx.Provider>
  );
};

// ---------------------------------------------------------------- Quote: the spoken line set as type
const ROLE = {big: 'word', accent: 'word', danger: 'word', serif: 'script', small: 'title'} as const;
const BASE = {big: 290, accent: 270, danger: 250, serif: 240, small: 58};

export const Quote: React.FC<{c: QuoteCutaway; palette: Palette}> = ({c, palette}) => {
  const {fps, width: W, height: H} = useVideoConfig();
  const frame = useCurrentFrame();   // the sway runs on every frame
  const maxW = W - 190;
  return (
    <PhosphorLayer style={{position: 'absolute', left: 95, right: 95, top: H * 0.15, height: H * 0.62, display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: c.align === 'center' ? 'center' : 'flex-start'}}>
      {c.lines.map((l, i) => {
        const role = ROLE[l.role];
        const size = fitRole(l.text, role, BASE[l.role], maxW, l.role === 'serif' ? 0.42 : 0.6);
        const next = c.lines[i + 1]?.at ?? c.end;
        const color = l.role === 'accent' ? palette.accent : l.role === 'danger' ? palette.danger ?? '#A6311F' : palette.ink;
        // fx 'sway': the word hangs and moves as if in a light wind (slow, small, never bouncy)
        const ws = (frame / fps) * 1.5;
        const sway = l.fx === 'sway' ? `rotate(${(Math.sin(ws) * 1.5 + Math.sin(ws * 2.3 + 1) * 0.4).toFixed(3)}deg) skewX(${(Math.sin(ws + 0.9) * 2.2).toFixed(3)}deg) translateX(${(Math.sin(ws + 0.5) * 7).toFixed(2)}px)` : undefined;
        // a caps line straight under an italic serif line sat on its descenders (the g and y of "change the way"):
        // leave a fifth of the serif line's size as room
        const prev = c.lines[i - 1];
        const under = prev && prev.role === 'serif' && l.role !== 'serif' && l.role !== 'small' ? Math.round(fitRole(prev.text, ROLE[prev.role], BASE[prev.role], maxW, 0.42) * 0.2) : 0;
        return (
          <div key={i} style={{marginTop: l.role === 'small' ? (i ? 34 : 0) : i ? 2 + under : 0, marginBottom: l.role === 'small' ? 12 : 0, lineHeight: l.role === 'serif' ? 1.02 : 0.96, transform: sway, transformOrigin: '50% -40%'}}>
            {(() => {
              // the line rises out of a clean edge as it is spoken; a big line word by word, two frames apart;
              // a small eyebrow line is led by a short rule that draws itself
              const st: React.CSSProperties = {fontFamily: SANS, fontWeight: 600, fontSize: size, color, textShadow: phosphorGlow(color, {strength: 0.4}), whiteSpace: 'pre', ...type(role), ...(l.role === 'serif' ? {textTransform: 'none' as const} : {})};
              const at = l.at - c.start;
              const dur = Math.max(6, Math.min(14, Math.round((next - l.at) * fps * 0.6)));
              if (l.role === 'small')
                return (
                  <span style={{display: 'inline-flex', alignItems: 'center', gap: 18}}>
                    <Rule at={at} width={56} color={palette.accent} thick={5} />
                    <Rise at={at} delay={3} dur={dur}><span style={st}>{l.text}</span></Rise>
                  </span>
                );
              if (l.role === 'serif') return <Rise at={at} dur={dur}><span style={st}>{l.text}</span></Rise>;
              const words = l.text.split(' ');
              return (
                <span style={{display: 'inline-flex', flexWrap: 'wrap', columnGap: size * 0.24}}>
                  {words.map((w, wi) => (
                    <Rise key={wi} at={at} delay={wi * 2} dur={dur}><span style={st}>{w}</span></Rise>
                  ))}
                </span>
              );
            })()}
          </div>
        );
      })}
    </PhosphorLayer>
  );
};

// ---------------------------------------------------------------- KOD sound rules
// 2026-11-18 (user: "reduce the volume of clicks and on-board whooshes"): clicks and the whooshes between scenes of a
// board halved (-6 dB). All of them also follow the voice: sound.py sets edl.sfxGain from the measured voice level.
const CLICK = {file: 'kod-sfx/click.wav', volume: 0.007, frames: 5}; // barely there: felt more than heard
const WHOOSH_VOL = 0.3;
const BOARD_WHOOSH = 1 / 10; // the camera moving inside a board, against a major transition
const WHOOSH = {short: {file: 'kod-sfx/short woosh.wav', onset: 3, peak: 8}, soft: {file: 'kod-sfx/soft sci-fi woosh.wav', onset: 8, peak: 14}};

/** One quiet click per caption word (and per list / chart landing), one medium whoosh per scene move. Nothing else. */
export const KodSound: React.FC<{edl: Edl; boards: Cutaway[][]}> = ({edl, boards}) => {
  const {fps} = useVideoConfig();
  const g = edl.sfxGain ?? 1;
  const frames = new Set<number>();
  // 1) ONE click when a big accented text lands: an accent quote line, a title over an image, a banner word,
  //    a stat number, or the big emphasised caption word over footage
  const covered = (t: number) => edl.cutaways.some((c) => c.type !== 'pip' && t >= c.start && t < c.end);
  for (const c of edl.cutaways) {
    if (c.type === 'quote') for (const l of c.lines) if (l.role === 'accent' || l.role === 'danger') frames.add(Math.round(l.at * fps));
    if (c.type === 'object' && edl.kinetic) {
      for (const g of keyPhrases(edl.captions, c.start, c.end)) frames.add(Math.round(g.words.find((w) => w.role === 'main')!.start * fps));
    } else if (c.type === 'object' && c.word) frames.add(Math.round((c.wordAt ?? c.start) * fps));
    if (c.type === 'banner') frames.add(Math.round((c.at ?? c.start + 0.45) * fps));
    if (c.type === 'statcard') frames.add(Math.round(c.start * fps) + 2);
  }
  for (const g of edl.captions) {
    const main = g.words.find((w) => w.role === 'main');
    if (g.style !== 'plain' && main && !covered(main.start)) frames.add(Math.round(main.start * fps));
  }
  // 2) talking head: the word-for-word subtitles click as each word appears (in sync with his speech)
  for (const g of edl.captions) for (const w of g.words) if (!covered(w.start)) frames.add(Math.round(w.start * fps));
  const clicks: number[] = [];
  for (const fr of [...frames].sort((a, b) => a - b)) if (!clicks.length || fr > clicks[clicks.length - 1] + 1) clicks.push(fr); // stacked clicks crackle
  // major = a real transition (footage into a board, the cut after the hook): full level. The camera drifting from
  // scene to scene inside a board is not one: its whoosh plays at a tenth of that, very subtle.
  const whooshes: {at: number; kind: 'short' | 'soft'; major: boolean}[] = [];
  for (const t of edl.extraTrans ?? []) whooshes.push({at: Math.round(t.at * fps) - 4, kind: 'short', major: true});
  for (const b of boards) b.forEach((c, i) => whooshes.push({at: Math.round(c.start * fps) + (i ? 5 : 3), kind: i ? 'short' : 'soft', major: i === 0}));
  return (
    <>
      {clicks.map((fr) => (
        <Sequence key={`c${fr}`} from={fr} durationInFrames={CLICK.frames} layout="none">
          <Audio src={staticFile(CLICK.file)} volume={CLICK.volume * g} />
        </Sequence>
      ))}
      {whooshes.map((w, i) => {
        const s = WHOOSH[w.kind];
        const from = Math.max(0, w.at - (s.peak - s.onset));
        return (
          <Sequence key={`w${i}`} from={from} durationInFrames={50} layout="none">
            <Audio src={staticFile(s.file)} volume={(w.major ? WHOOSH_VOL : WHOOSH_VOL * BOARD_WHOOSH) * g} trimBefore={s.onset} />
          </Sequence>
        );
      })}
    </>
  );
};

/** Split cut-aways into boards: paper scenes that follow each other without a gap share one sheet. */
export const boardable = (c: Cutaway) => c.type === 'statcard' || c.type === 'list' || c.type === 'banner' || c.type === 'object' || c.type === 'chart' || c.type === 'quote' || c.type === 'bubbles' || c.type === 'scripture';
export const splitBoards = (cutaways: Cutaway[]): Cutaway[][] => {
  const out: Cutaway[][] = [];
  for (const c of [...cutaways].filter(boardable).sort((a, b) => a.start - b.start)) {
    const last = out[out.length - 1];
    if (last && c.start - last[last.length - 1].end < 0.2) last.push(c);
    else out.push([c]);
  }
  return out;
};

export const boardEase = easeOut;
