// Chart cut-aways on paper: bars (with a jump arc), pie (donut), seats (parliament hemicycle), timeline.
// Eased motion (no bounce) held on twos; numbers count with the geometry they describe.
import {Sequence, useCurrentFrame, useVideoConfig} from 'remotion';
import type {CaptionGroup, ChartCutaway, ThreadSpec} from '../types';
import type {Palette} from '../palettes';
import {SANS, fitRole, sizeRole, type} from '../fonts';
import {step} from '../anim';
import {PhosphorLayer, phosphorGlow} from '../crt';
import {CaptionView, activeGroup} from './Captions';
import {PaperScene} from './Extras';
import {easeInOut, easeOut} from './Threads';

const MONO = 'ui-monospace, "SF Mono", Menlo, monospace';
const UP = 0.62; // average glyph width / font size, Inter Tight caps

const Title: React.FC<{text?: string; palette: Palette; y: number; frame: number}> = ({text, palette, y, frame}) => {
  if (!text) return null;
  const t = text.toUpperCase();
  const k = easeOut(frame / 16);
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: y, textAlign: 'center', fontFamily: SANS, fontWeight: 600, fontSize: fitRole(t, 'title', 56, 900, UP), letterSpacing: '-0.03em', color: palette.ink, opacity: k, transform: `translateY(${(1 - k) * 16}px)`, whiteSpace: 'nowrap', textShadow: phosphorGlow(palette.ink, {strength: 0.4}), ...type('title')}}>{t}</div>
  );
};

const Bars: React.FC<{c: ChartCutaway; palette: Palette; frame: number; W: number}> = ({c, palette, frame, W}) => {
  const bars = c.bars ?? [];
  const max = c.max ?? 100;
  const baseY = 1390;
  const topY = 740;
  const bw = 230;
  const gap = 170;
  const x0 = (W - (bars.length * bw + (bars.length - 1) * gap)) / 2;
  const starts = bars.map((b, i) => (b.at !== undefined ? b.at * 30 : 8 + i * 16));
  const after = Math.max(...starts, 0) + 26;
  const tops = bars.map((b, i) => {
    const p = easeInOut((frame - starts[i]) / 32);
    return {x: x0 + i * (bw + gap), p, h: ((baseY - topY) * b.value * p) / max};
  });
  const arcP = easeInOut((frame - after) / 26);
  const a = tops[0];
  const z = tops[tops.length - 1];
  const lift = sizeRole('num', 104) + 64;
  const A: [number, number] = [a.x + bw / 2, baseY - a.h - lift];
  const Z: [number, number] = [z.x + bw / 2, baseY - z.h - lift];
  const C: [number, number] = [(A[0] + Z[0]) / 2 - 40, Math.min(A[1], Z[1]) - 150];
  const q = (t: number): [number, number] => [(1 - t) * (1 - t) * A[0] + 2 * (1 - t) * t * C[0] + t * t * Z[0], (1 - t) * (1 - t) * A[1] + 2 * (1 - t) * t * C[1] + t * t * Z[1]];
  const arcPts = Array.from({length: Math.max(2, Math.round(40 * arcP) + 1)}).map((_, i) => q((i / 40)));
  const tip = arcPts[arcPts.length - 1];
  const prev = arcPts[Math.max(0, arcPts.length - 3)];
  const ang = Math.atan2(tip[1] - prev[1], tip[0] - prev[0]);
  const chip = easeOut((frame - after - 18) / 12);
  return (
    <>
      <svg width={W} height={1920} style={{position: 'absolute', inset: 0}}>
        {[0.25, 0.5, 0.75, 1].map((g) => (
          <g key={g} opacity={easeOut(frame / 14) * 0.5}>
            <line x1={150} x2={W - 110} y1={baseY - (baseY - topY) * g} y2={baseY - (baseY - topY) * g} stroke={palette.ink} strokeWidth={2} strokeDasharray="4 12" />
            <text x={138} y={baseY - (baseY - topY) * g + 8} textAnchor="end" fill={palette.ink} fontFamily={MONO} fontSize={24}>{Math.round(max * g)}</text>
          </g>
        ))}
        <line x1={150} x2={W - 110} y1={baseY} y2={baseY} stroke={palette.ink} strokeWidth={4} />
        {tops.map((t, i) => (
          <rect key={i} x={t.x} y={baseY - t.h} width={bw} height={t.h} rx={10} fill={bars[i].accent ? palette.accent : palette.ink} opacity={bars[i].accent ? 1 : 0.5} />
        ))}
        {arcP > 0 && bars.length > 1 && (
          <g>
            <polyline points={arcPts.map((p) => p.join(',')).join(' ')} fill="none" stroke={palette.accent} strokeWidth={9} strokeLinecap="round" strokeDasharray="26 18" />
            {[-1, 1].map((s) => (
              <line key={s} x1={tip[0]} y1={tip[1]} x2={tip[0] + Math.cos(ang + Math.PI + s * 0.5) * 40} y2={tip[1] + Math.sin(ang + Math.PI + s * 0.5) * 40} stroke={palette.accent} strokeWidth={9} strokeLinecap="round" />
            ))}
          </g>
        )}
      </svg>
      {tops.map((t, i) => (
        <div key={i} style={{position: 'absolute', left: t.x - 60, width: bw + 120, top: baseY - t.h - sizeRole('num', 104) - 22, textAlign: 'center', fontFamily: SANS, fontWeight: 600, fontSize: sizeRole('num', 104), letterSpacing: '-0.05em', lineHeight: 1, color: bars[i].accent ? palette.accent : palette.ink, opacity: Math.min(1, t.p * 3), textShadow: phosphorGlow(bars[i].accent ? palette.accent : palette.ink, {strength: 0.6}), ...type('num')}}>
          {Math.round(bars[i].value * t.p)}{bars[i].suffix ?? ''}
        </div>
      ))}
      {tops.map((t, i) => (
        <div key={`l${i}`} style={{position: 'absolute', left: t.x - 80, width: bw + 160, top: baseY + 26, textAlign: 'center', fontFamily: SANS, fontWeight: 600, fontSize: fitRole(bars[i].label, 'label', 38, bw + 150, UP), letterSpacing: '-0.02em', color: palette.ink, whiteSpace: 'nowrap', opacity: Math.min(1, t.p * 3), ...type('label')}}>{bars[i].label.toUpperCase()}</div>
      ))}
      {c.delta && chip > 0 && (
        <div style={{position: 'absolute', left: C[0] - 200, width: 400, top: C[1] - 40, display: 'flex', justifyContent: 'center'}}>
          <div style={{background: palette.accent, color: palette.accentInk, fontFamily: SANS, fontWeight: 600, fontSize: 46, letterSpacing: '-0.03em', padding: '8px 26px 12px', borderRadius: 999, lineHeight: 1, whiteSpace: 'nowrap', transform: `scale(${0.6 + 0.4 * chip})`, opacity: chip, boxShadow: `0 8px 22px rgba(0,0,0,0.18), 0 0 26px ${palette.accent}66`, ...type('pill')}}>{c.delta}</div>
        </div>
      )}
    </>
  );
};

const Pie: React.FC<{c: ChartCutaway; palette: Palette; frame: number; W: number}> = ({c, palette, frame, W}) => {
  const pct = c.pct ?? 0;
  const p = easeInOut((frame - 8) / 44);
  const cx = W / 2;
  const cy = 930;
  const r = 290;
  const sw = 130;
  const C = 2 * Math.PI * r;
  const ring = easeOut(frame / 14);
  const end = -Math.PI / 2 + 2 * Math.PI * pct * p;
  const lbl = easeOut((frame - 46) / 12);
  const label = (c.label ?? '').toUpperCase();
  const pctSize = fitRole(`${Math.round(pct * 100)}%`, 'num', 200, 2 * (r - sw / 2) - 70, 0.62);
  return (
    <>
      <svg width={W} height={1920} style={{position: 'absolute', inset: 0}}>
        <circle cx={cx} cy={cy} r={r} fill="none" stroke={palette.ink} strokeOpacity={0.16} strokeWidth={sw} strokeDasharray={`${C * ring} ${C}`} transform={`rotate(-90 ${cx} ${cy})`} />
        <circle cx={cx} cy={cy} r={r} fill="none" stroke={palette.accent} strokeWidth={sw + 14} strokeDasharray={`${C * pct * p} ${C}`} transform={`rotate(-90 ${cx} ${cy})`} style={{filter: `drop-shadow(0 0 14px ${palette.accent}77)`}} />
        {/* sweep hand */}
        <line x1={cx + Math.cos(end) * (r - sw / 2 - 16)} y1={cy + Math.sin(end) * (r - sw / 2 - 16)} x2={cx + Math.cos(end) * (r + sw / 2 + 34)} y2={cy + Math.sin(end) * (r + sw / 2 + 34)} stroke={palette.ink} strokeWidth={5} strokeLinecap="round" opacity={p > 0 ? 0.9 : 0} />
        {Array.from({length: 20}).map((_, i) => {
          const a = -Math.PI / 2 + (i / 20) * Math.PI * 2;
          return <line key={i} x1={cx + Math.cos(a) * (r + sw / 2 + 22)} y1={cy + Math.sin(a) * (r + sw / 2 + 22)} x2={cx + Math.cos(a) * (r + sw / 2 + (i % 5 === 0 ? 50 : 36))} y2={cy + Math.sin(a) * (r + sw / 2 + (i % 5 === 0 ? 50 : 36))} stroke={palette.ink} strokeWidth={3} opacity={0.45 * ring} />;
        })}
      </svg>
      <div style={{position: 'absolute', left: 0, right: 0, top: cy - pctSize * 0.52, textAlign: 'center', fontFamily: SANS, fontWeight: 600, fontSize: pctSize, letterSpacing: '-0.06em', lineHeight: 1, color: palette.accent, textShadow: phosphorGlow(palette.accent, {strength: 0.9}), ...type('num')}}>{Math.round(pct * 100 * p)}%</div>
      {label && (
        <div style={{position: 'absolute', left: 0, right: 0, top: cy + r + sw / 2 + 90, textAlign: 'center', fontFamily: SANS, fontWeight: 600, fontSize: fitRole(label, 'title', 54, 900, UP), letterSpacing: '-0.03em', color: palette.ink, whiteSpace: 'nowrap', opacity: lbl, transform: `translateY(${(1 - lbl) * 14}px)`, ...type('title')}}>{label}</div>
      )}
    </>
  );
};

const Seats: React.FC<{c: ChartCutaway; palette: Palette; frame: number; W: number}> = ({c, palette, frame, W}) => {
  const total = c.total ?? 120;
  const on = c.on ?? 0;
  const cx = W / 2;
  const cy = 1230;
  const radii = [206, 268, 330, 392, 454];
  const sum = radii.reduce((a, b) => a + b, 0);
  const counts = radii.map((r) => Math.round((total * r) / sum));
  counts[counts.length - 1] += total - counts.reduce((a, b) => a + b, 0);
  const seats: {x: number; y: number; a: number}[] = [];
  radii.forEach((r, ri) => {
    for (let j = 0; j < counts[ri]; j++) {
      const a = Math.PI - (Math.PI * (j + 0.5)) / counts[ri];
      seats.push({x: cx + r * Math.cos(a), y: cy - r * Math.sin(a), a});
    }
  });
  seats.sort((p, q) => q.a - p.a); // left to right, so the block reads as one wedge
  const fillStart = c.at !== undefined ? c.at * 30 : 30;
  const per = 1.7;
  const filled = Math.max(0, Math.min(on, (frame - fillStart) / per));
  const note = easeOut((frame - (c.noteAt !== undefined ? c.noteAt * 30 : fillStart + on * per + 6)) / 12);
  const unit = (c.unit ?? `of ${total} seats`).toUpperCase();
  const numSize = fitRole(String(on), 'num', 170, radii[0] * 1.5, 0.62);
  return (
    <>
      <svg width={W} height={1920} style={{position: 'absolute', inset: 0}}>
        {seats.map((s, i) => {
          const k = easeOut((frame - 4 - i * 0.16) / 9);
          const f = i < on ? easeOut((frame - fillStart - i * per) / 7) : 0;
          return (
            <g key={i}>
              <circle cx={s.x} cy={s.y} r={13 * k} fill={palette.ink} opacity={0.26} />
              {f > 0 && <circle cx={s.x} cy={s.y} r={13 + 3 * (1 - f) * 4} fill={palette.accent} opacity={f} style={{filter: `drop-shadow(0 0 6px ${palette.accent})`}} />}
            </g>
          );
        })}
        <line x1={cx - 480} x2={cx + 480} y1={cy + 34} y2={cy + 34} stroke={palette.ink} strokeWidth={4} opacity={0.6 * easeOut(frame / 14)} />
      </svg>
      <div style={{position: 'absolute', left: 0, right: 0, top: cy - numSize * 1.0, textAlign: 'center', fontFamily: SANS, fontWeight: 600, fontSize: numSize, letterSpacing: '-0.06em', lineHeight: 1, color: palette.accent, opacity: easeOut((frame - fillStart + 3) / 8), textShadow: phosphorGlow(palette.accent, {strength: 0.9}), ...type('num')}}>{Math.round(filled)}</div>
      <div style={{position: 'absolute', left: 0, right: 0, top: cy + 62, textAlign: 'center', fontFamily: SANS, fontWeight: 600, fontSize: fitRole(unit, 'label', 50, 860, UP), letterSpacing: '-0.02em', color: palette.ink, whiteSpace: 'nowrap', opacity: easeOut((frame - 10) / 12), ...type('label')}}>{unit}</div>
      {c.note && (
        <div style={{position: 'absolute', left: 0, right: 0, top: cy + 142, display: 'flex', justifyContent: 'center', opacity: note, transform: `translateY(${(1 - note) * 14}px)`}}>
          <div style={{background: palette.accent, color: palette.accentInk, fontFamily: SANS, fontWeight: 600, fontSize: fitRole(c.note.toUpperCase(), 'pill', 46, 800, UP), letterSpacing: '-0.02em', padding: '10px 30px 14px', borderRadius: 999, lineHeight: 1, whiteSpace: 'nowrap', boxShadow: `0 0 26px ${palette.accent}66`, ...type('pill')}}>{c.note.toUpperCase()}</div>
        </div>
      )}
    </>
  );
};

const Timeline: React.FC<{c: ChartCutaway; palette: Palette; frame: number; W: number}> = ({c, palette, frame, W}) => {
  const n = c.ticks ?? 10;
  const p = easeInOut((frame - 10) / 54);
  const y = 1040;
  const x0 = 140;
  const x1 = W - 140;
  const dx = (x1 - x0) / n;
  const head = x0 + (x1 - x0) * p;
  const done = easeOut((frame - 66) / 10);
  const unit = (c.unit ?? 'years').toUpperCase();
  const big = `${Math.round(n * p)} ${unit}`;
  const ends = [
    {x: x0, align: 'left' as const, year: c.from ?? '', label: c.fromLabel ?? '', k: easeOut((frame - 4) / 10)},
    {x: x1, align: 'right' as const, year: c.to ?? '', label: c.toLabel ?? '', k: done},
  ];
  return (
    <>
      <svg width={W} height={1920} style={{position: 'absolute', inset: 0}}>
        {/* one segment per year, each drawn in turn */}
        {Array.from({length: n}).map((_, i) => {
          const k = Math.min(1, Math.max(0, p * n - i));
          if (k <= 0) return null;
          return <line key={i} x1={x0 + i * dx + 6} x2={x0 + i * dx + 6 + (dx - 12) * k} y1={y} y2={y} stroke={palette.accent} strokeWidth={14 - (8 * i) / n} strokeLinecap="round" />;
        })}
        {Array.from({length: n + 1}).map((_, i) => (
          <line key={`t${i}`} x1={x0 + i * dx} x2={x0 + i * dx} y1={y + 26} y2={y + (i % 5 === 0 ? 62 : 44)} stroke={palette.ink} strokeWidth={3} opacity={(p * n >= i - 0.01 ? 0.75 : 0.18) * easeOut(frame / 12)} />
        ))}
        <circle cx={x0} cy={y} r={20} fill={palette.ink} opacity={easeOut(frame / 10)} />
        <circle cx={head} cy={y} r={15 + 14 * done} fill={palette.accent} opacity={p > 0 ? 1 : 0} style={{filter: `drop-shadow(0 0 12px ${palette.accent})`}} />
        <circle cx={head} cy={y} r={30 + 40 * ((frame % 30) / 30)} fill="none" stroke={palette.accent} strokeWidth={4} opacity={done * (1 - (frame % 30) / 30)} />
      </svg>
      <div style={{position: 'absolute', left: 0, right: 0, top: 560, textAlign: 'center', fontFamily: SANS, fontWeight: 600, fontSize: fitRole(`${n} ${unit}`, 'num', 210, 940, UP), letterSpacing: '-0.06em', lineHeight: 1, color: palette.accent, whiteSpace: 'nowrap', opacity: easeOut((frame - 6) / 8), textShadow: phosphorGlow(palette.accent, {strength: 0.9}), ...type('num')}}>{big}</div>
      {ends.map((e, i) => (
        <div key={i} style={{position: 'absolute', [e.align]: e.align === 'left' ? x0 - 20 : W - x1 - 20, top: y - 170, width: 440, textAlign: e.align, opacity: e.k, transform: `translateY(${(1 - e.k) * 14}px)`}}>
          <div style={{fontFamily: SANS, fontWeight: 600, fontSize: sizeRole('thin', 96), letterSpacing: '-0.05em', lineHeight: 1, color: palette.ink, ...type('thin')}}>{e.year}</div>
        </div>
      ))}
      {ends.map((e, i) => (
        <div key={`l${i}`} style={{position: 'absolute', [e.align]: e.align === 'left' ? x0 - 20 : W - x1 - 20, top: y + 86, width: 440, textAlign: e.align, opacity: e.k, fontFamily: SANS, fontWeight: 600, fontSize: fitRole(e.label, 'label', 38, 420, UP), letterSpacing: '-0.02em', color: i === 1 ? palette.accent : palette.ink, whiteSpace: 'nowrap', ...type('label')}}>{e.label.toUpperCase()}</div>
      ))}
    </>
  );
};

export const Chart: React.FC<{c: ChartCutaway & {thread?: ThreadSpec}; groups: CaptionGroup[]; palette: Palette; seed: number; startF: number}> = ({c, groups, palette, seed, startF}) => {
  const raw = useCurrentFrame();
  const frame = step(raw); // on twos
  const {fps, width: W, height: H} = useVideoConfig();
  const g = activeGroup(groups, (startF + raw) / fps);
  const pop = easeOut(frame / 12);
  return (
    <PaperScene palette={palette} deco={c.deco ?? 'none'} seed={seed} thread={c.thread} cy={H * 0.5} band={H * 0.76}>
      <PhosphorLayer style={{position: 'absolute', inset: 0, transform: `scale(${0.97 + 0.03 * pop})`}}>
        <Title text={c.title} palette={palette} y={c.kind === 'timeline' ? H * 0.2 : H * 0.17} frame={frame - (c.titleAt !== undefined ? Math.max(0, c.titleAt - c.start) * fps : 0)} />
        {c.kind === 'bars' && <Bars c={c} palette={palette} frame={frame} W={W} />}
        {c.kind === 'pie' && <Pie c={c} palette={palette} frame={frame} W={W} />}
        {c.kind === 'seats' && <Seats c={c} palette={palette} frame={frame} W={W} />}
        {c.kind === 'timeline' && <Timeline c={c} palette={palette} frame={frame} W={W} />}
      </PhosphorLayer>
      {g && (
        <div style={{position: 'absolute', left: 0, right: 0, top: H * 0.86, display: 'flex', justifyContent: 'center'}}>
          <Sequence from={-startF} layout="none">
            <CaptionView key={g.start} group={{...g, style: 'plain'}} palette={palette} dark scale={0.9} />
          </Sequence>
        </div>
      )}
    </PaperScene>
  );
};
