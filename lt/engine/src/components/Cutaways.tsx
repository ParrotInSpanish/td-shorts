import {AbsoluteFill, Freeze, Img, OffthreadVideo, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import type {Credit, Overlay, BrollCutaway, CaptionGroup, CardsCutaway, ChipsCutaway, PipCutaway, Segment, StatCard, ThreadSpec} from '../types';
import type {Palette} from '../palettes';
import {SANS, fitRole, type} from '../fonts';
import {calm, slow, velocityBlur} from '../anim';
import {Thread} from './Threads';
import {useInBoard} from './Board';
import {Deco, Hud} from './Extras';
import {PhosphorLayer, PhosphorTrail, phosphorGlow} from '../crt';
import {Paper, PaperGrain} from './Paper';
import {Footage} from './Footage';
import {CaptionView, activeGroup} from './Captions';
import {RevealText} from './Reveal';

const isVideo = (p: string) => /\.(mp4|mov|webm|m4v)$/i.test(p);
const ROT = [-3.2, 2.6, -1.6, 3.4, -2.4, 1.8];

const Media: React.FC<{src: string; style?: React.CSSProperties}> = ({src, style}) =>
  isVideo(src) ? <OffthreadVideo src={src} muted style={{width: '100%', height: '100%', objectFit: 'cover', ...style}} /> : <Img src={src} style={{width: '100%', height: '100%', objectFit: 'cover', ...style}} />;

// ---------- CARD DECK on grid paper (the signature cut-away) ----------
export const Cards: React.FC<{c: CardsCutaway; groups: CaptionGroup[]; segments: Segment[]; video: string; base: string; palette: Palette}> = ({c, groups, segments, video, base, palette}) => {
  const frame = useCurrentFrame(); // relative to cut-away start
  const {fps, width, height} = useVideoConfig();
  const startF = Math.round(c.start * fps);
  const t = c.start + frame / fps;

  const changes = [c.start, ...groups.filter((g) => g.start > c.start + 0.25 && g.start < c.end - 0.2).map((g) => g.start)];
  const cardW = Math.round(width * 0.48);
  const cardH = Math.round(cardW * 16 / 9);
  const visible = changes.map((at, i) => ({at, i})).filter((x) => x.at <= t + 1e-6).slice(-4);

  const g = activeGroup(groups, t);
  const tagIn = spring({frame: slow(frame), fps, config: calm({damping: 13, stiffness: 180})});

  return (
    <AbsoluteFill>
      <Paper palette={palette} />
      <Deco kind={Math.round(c.start * 7) % 2 ? 'line' : 'none'} palette={palette} seed={Math.round(c.start * 7)} layer="back" />
      {/* label */}
      <PhosphorLayer style={{position: 'absolute', top: height * 0.155, left: 0, right: 0, display: 'flex', justifyContent: 'center'}}>
        {c.label === 'tag' ? (
          <div style={{background: palette.accent, color: palette.accentInk, fontFamily: SANS, fontWeight: 600, fontSize: 84, letterSpacing: '-0.05em', padding: '10px 22px 14px', lineHeight: 1, transform: `scale(${0.7 + 0.3 * tagIn})`, opacity: tagIn, boxShadow: `0 0 18px ${palette.accent}88, 0 0 40px ${palette.accent}44`, textShadow: phosphorGlow(palette.accentInk, {strength: 0.5})}}>
            {c.tagText}
          </div>
        ) : g ? (
          <Sequence from={-startF} layout="none">
            <CaptionView key={g.start} group={{...g, style: 'plain'}} palette={palette} dark scale={0.95} />
          </Sequence>
        ) : null}
      </PhosphorLayer>
      {/* deck */}
      {visible.map(({at, i}, k) => {
        const local = Math.round((at - c.start) * fps);
        const s = spring({frame: slow(frame - local), fps, config: calm({damping: 15, stiffness: 140, mass: 0.9})});
        const isTop = k === visible.length - 1;
        const rot = ROT[i % ROT.length];
        const depth = visible.length - 1 - k;
        const y = interpolate(s, [0, 1], [height * 0.55, 0]) + depth * -10;
        const sPrev = spring({frame: slow(frame - local - 2), fps, config: calm({damping: 15, stiffness: 140, mass: 0.9})});
        const vb = velocityBlur(((s - sPrev) / 2) * height * 0.55);
        const r = interpolate(s, [0, 1], [rot * 4, rot]);
        const media = c.media && i > 0 ? c.media[(i - 1) % c.media.length] : undefined;
        return (
          <div key={i} style={{position: 'absolute', left: (width - cardW) / 2, top: height * 0.53 - cardH / 2, width: cardW, height: cardH, transform: `translateY(${y}px) rotate(${r}deg) scale(${1 - depth * 0.025}) ${vb.stretch}`, borderRadius: 26, overflow: 'hidden', boxShadow: '0 28px 60px rgba(0,0,0,0.28), 0 4px 10px rgba(0,0,0,0.12)', background: '#111', filter: `${vb.filter} ${depth > 0 ? `brightness(${1 - depth * 0.08})` : ''}`.trim() || undefined}}>
            {media ? (
              <Media src={staticFile(`${base}/${media}`)} />
            ) : isTop ? (
              <Sequence from={-startF} layout="none">
                <Footage segments={segments} video={video} muted filter={palette.grade} zoomScale={0} />
              </Sequence>
            ) : (
              <Freeze frame={local}>
                <Sequence from={-startF} layout="none">
                  <Footage segments={segments} video={video} muted filter={palette.grade} zoomScale={0} />
                </Sequence>
              </Freeze>
            )}
          </div>
        );
      })}
      <PhosphorLayer style={{position: 'absolute', inset: 0}}>
        <Hud color={palette.ink} seed={Math.round(c.start * 7)} />
      </PhosphorLayer>
    </AbsoluteFill>
  );
};

// ---------- "WE HANDLE" heading + popping pills ----------
export const Chips: React.FC<{c: ChipsCutaway; palette: Palette}> = ({c, palette}) => {
  const frame = useCurrentFrame();
  const {fps, height} = useVideoConfig();
  const line = interpolate(slow(frame), [0, 8], [0, 1], {extrapolateRight: 'clamp', easing: (x) => 1 - Math.pow(1 - x, 3)});
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{background: 'linear-gradient(90deg, rgba(0,0,0,0.35), rgba(0,0,0,0) 70%)'}} />
      <PhosphorLayer style={{position: 'absolute', inset: 0}}>
      <PhosphorTrail>
      <div style={{position: 'absolute', left: 0, top: height * 0.5, width: '100%'}}>
        <div style={{display: 'flex', alignItems: 'center'}}>
          <div style={{width: 64 * line, height: 5, background: palette.accent, marginRight: 14, boxShadow: `0 0 10px ${palette.accent}, 0 0 24px ${palette.accent}88`}} />
          <RevealText text={c.title.toUpperCase()} at={0.1} charStagger={0.5} style={{fontFamily: SANS, fontWeight: 600, fontSize: fitRole(c.title, 'word', 78, 900, 0.6), letterSpacing: '-0.06em', color: '#fff', lineHeight: 1, textShadow: phosphorGlow('#FFFFFF', {dark: true}), ...type('word')}} />
        </div>
        <div style={{display: 'flex', flexWrap: 'wrap', gap: '12px 12px', marginTop: 16, marginLeft: 40, maxWidth: 940}}>
          {c.items.map((it, i) => {
            const s = spring({frame: slow(frame - Math.round((it.at - c.start) * fps)), fps, config: calm({damping: 11, stiffness: 220})});
            if (s <= 0.001) return null;
            return (
              <div key={i} style={{background: palette.accent, color: palette.accentInk, fontFamily: SANS, fontWeight: 500, fontSize: 40, letterSpacing: '-0.04em', padding: '8px 28px 11px', borderRadius: 999, lineHeight: 1, transform: `scale(${0.4 + 0.6 * s})`, opacity: Math.min(1, s * 1.6), boxShadow: `0 6px 18px rgba(0,0,0,0.2), 0 0 16px ${palette.accent}AA, 0 0 36px ${palette.accent}55`, textShadow: phosphorGlow(palette.accentInk, {strength: 0.45}), ...type('pill')}}>
                {it.text}
              </div>
            );
          })}
        </div>
      </div>
      </PhosphorTrail>
      </PhosphorLayer>
    </AbsoluteFill>
  );
};

// ---------- full-screen b-roll with slow push ----------
const ease = (x: number) => 1 - Math.pow(1 - Math.max(0, Math.min(1, x)), 3);

const BrollMedia: React.FC<{src: string; trim?: number; rate?: number; focus?: [number, number]; filter?: string; style?: React.CSSProperties}> = ({src, trim = 0, rate = 1, focus, filter, style}) => {
  const {fps} = useVideoConfig();
  const css: React.CSSProperties = {width: '100%', height: '100%', objectFit: 'cover', objectPosition: `${(focus?.[0] ?? 0.5) * 100}% ${(focus?.[1] ?? 0.5) * 100}%`, filter, ...style};
  return isVideo(src) ? <OffthreadVideo src={staticFile(src)} muted playbackRate={rate} trimBefore={Math.round(trim * fps)} style={css} /> : <Img src={staticFile(src)} style={css} />;
};

// channel + view count, set as type only (no box behind it): the number counts up from `at`
const ViewBadge: React.FC<{b: NonNullable<BrollCutaway['badge']>; start: number; palette: Palette; top: number}> = ({b, start, palette, top}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const f0 = Math.round(((b.at ?? start + 0.25) - start) * fps);
  const p = ease((frame - f0) / (fps * 1.1));
  const o = interpolate(frame, [f0, f0 + 5], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  if (o <= 0) return null;
  const shown = b.views === undefined ? null : `${Math.round(b.views * p).toLocaleString('en-US')}${b.unit ?? ''}`;
  const sh = '0 2px 14px rgba(0,0,0,0.85), 0 0 3px rgba(0,0,0,0.9)';
  return (
    <div style={{position: 'absolute', left: 64, right: 64, top, opacity: o, transform: `translateY(${(1 - o) * 14}px)`, color: palette.caption, textShadow: sh}}>
      {b.channel && <div style={{fontSize: 64, lineHeight: 1.05, ...type('big')}}>{b.channel}</div>}
      {shown !== null && (
        <div style={{display: 'flex', alignItems: 'baseline', gap: 16, marginTop: 4}}>
          <div style={{fontSize: 104, lineHeight: 1, fontVariantNumeric: 'tabular-nums', ...type('num')}}>{shown}</div>
          <div style={{fontSize: 40, lineHeight: 1, color: palette.captionAccent ?? palette.accent, ...type('title')}}>{b.label ?? 'views'}</div>
        </div>
      )}
    </div>
  );
};

// the whole source frame in a window over a blurred copy of itself; `push` moves in on one region (the facecam)
const BrollWindow: React.FC<{src: string; trim?: number; rate?: number; aspect?: number; push?: BrollCutaway['push']; start: number; palette: Palette}> = ({src, trim, rate, aspect = 16 / 9, push, start, palette}) => {
  const frame = useCurrentFrame();
  const {fps, width: W} = useVideoConfig();
  const H = Math.round(W / aspect);
  const top = 270;
  let r: [number, number, number, number] = [0, 0, 1, 1];
  let mark = 0;
  if (push) {
    const f0 = Math.round((push.at - start) * fps);
    const p = ease((frame - f0 - 8) / (fps * (push.dur ?? 0.9)));
    r = [0, 1, 2, 3].map((i) => [0, 0, 1, 1][i] * (1 - p) + push.rect[i] * p) as typeof r;
    mark = interpolate(frame, [f0 - 6, f0 + 2], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  }
  const k = Math.min(1 / (r[2] - r[0]), 1 / (r[3] - r[1]));
  // centre the region, but never show past the edge of the source
  const tx = Math.min(0, Math.max(W - W * k, W / 2 - ((r[0] + r[2]) / 2) * W * k));
  const ty = Math.min(0, Math.max(H - H * k, H / 2 - ((r[1] + r[3]) / 2) * H * k));
  const pr = push?.rect;
  const col = palette.captionAccent ?? palette.accent;
  const T = 6 / k; // marks keep their weight as the picture is enlarged
  const corner = (x: number, y: number, dx: number, dy: number) => {
    const L = (46 * mark) / Math.sqrt(k);
    return (
      <>
        <div style={{position: 'absolute', left: dx > 0 ? x : x - L, top: dy > 0 ? y : y - T, width: L, height: T, background: col}} />
        <div style={{position: 'absolute', left: dx > 0 ? x : x - T, top: dy > 0 ? y : y - L, width: T, height: L, background: col}} />
      </>
    );
  };
  return (
    <AbsoluteFill style={{overflow: 'hidden', background: '#000'}}>
      <AbsoluteFill style={{transform: 'scale(1.25)'}}>
        <BrollMedia src={src} trim={trim} rate={rate} filter={`${palette.grade ? palette.grade + ' ' : ''}blur(34px) brightness(0.6) saturate(0.85)`} />
      </AbsoluteFill>
      <div style={{position: 'absolute', left: 0, top, width: W, height: H, overflow: 'hidden', boxShadow: '0 30px 80px rgba(0,0,0,0.6)'}}>
        <div style={{position: 'absolute', left: 0, top: 0, width: W, height: H, transformOrigin: '0 0', transform: `translate(${tx}px, ${ty}px) scale(${k})`}}>
          <BrollMedia src={src} trim={trim} rate={rate} filter={palette.grade} style={{objectFit: 'fill'}} />
          {pr && mark > 0 && (
            <div style={{position: 'absolute', inset: 0, opacity: mark}}>
              {corner(pr[0] * W + 8, pr[1] * H + 8, 1, 1)}
              {corner(pr[2] * W, pr[1] * H + 8, -1, 1)}
              {corner(pr[0] * W + 8, pr[3] * H, 1, -1)}
              {corner(pr[2] * W, pr[3] * H, -1, -1)}
            </div>
          )}
        </div>
      </div>
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0) 50%, rgba(0,0,0,0.7) 100%)'}} />
    </AbsoluteFill>
  );
};

export const Broll: React.FC<{c: BrollCutaway; base: string; palette: Palette}> = ({c, base, palette}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const dur = (c.end - c.start) * fps;
  const [z0, z1] = c.zoom ?? [1.04, 1.12];
  const z = interpolate(frame, [0, dur], [z0, z1]);
  const wide = c.fit === 'wide';
  const fade = <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0.5) 0%, rgba(0,0,0,0) 16%, rgba(0,0,0,0) 45%, rgba(0,0,0,0.78) 100%)'}} />;
  const badge = c.badge && <ViewBadge b={c.badge} start={c.start} palette={palette} top={wide ? 92 : 150} />;

  // fast montage: back-to-back shots, a short flash and a small punch on every cut
  if (c.shots?.length) {
    const each = (c.end - c.start) / c.shots.length;
    let acc = 0;
    return (
      <AbsoluteFill style={{overflow: 'hidden', background: '#000'}}>
        {c.shots.map((s, i) => {
          const from = Math.round(acc * fps);
          acc += s.len ?? each;
          const len = Math.max(1, Math.round(acc * fps) - from);
          const k = frame - from;
          const punch = interpolate(k, [0, 5], [wide ? 1.04 : 1.1, wide ? 1.0 : 1.03], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}) + Math.max(0, k) * (wide ? 0.0006 : 0.0012);
          return (
            <Sequence key={i} from={from} durationInFrames={len} layout="absolute-fill">
              <AbsoluteFill style={{transform: `scale(${punch})`, transformOrigin: wide ? '50% 35%' : '50% 50%'}}>
                {wide ? <BrollWindow src={`${base}/${s.src}`} trim={s.trimStart} rate={s.rate ?? c.rate} aspect={s.aspect ?? c.aspect} start={c.start} palette={palette} /> : <BrollMedia src={`${base}/${s.src}`} trim={s.trimStart} rate={s.rate ?? c.rate} focus={s.focus} filter={palette.grade} />}
              </AbsoluteFill>
              <AbsoluteFill style={{background: '#fff', opacity: interpolate(k, [0, 3], [0.5, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}} />
            </Sequence>
          );
        })}
        {!wide && fade}
        {badge}
      </AbsoluteFill>
    );
  }

  if (wide) {
    return (
      <AbsoluteFill style={{overflow: 'hidden', background: '#000'}}>
        <BrollWindow src={`${base}/${c.src}`} trim={c.trimStart} rate={c.rate} aspect={c.aspect} push={c.push} start={c.start} palette={palette} />
        {badge}
      </AbsoluteFill>
    );
  }

  return (
    <AbsoluteFill style={{overflow: 'hidden', background: '#000'}}>
      <AbsoluteFill style={{transform: `scale(${z})`, transformOrigin: `${(c.focus?.[0] ?? 0.5) * 100}% ${(c.focus?.[1] ?? 0.5) * 100}%`}}>
        <BrollMedia src={`${base}/${c.src}`} trim={c.trimStart} rate={c.rate} focus={c.focus} filter={palette.grade} />
      </AbsoluteFill>
      {c.badge ? fade : <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0) 45%, rgba(0,0,0,0.75) 100%)'}} />}
      {badge}
    </AbsoluteFill>
  );
};

// ---------- picture-in-picture thumbnails stacking top-left ----------
export const Pip: React.FC<{c: PipCutaway; base: string}> = ({c, base}) => {
  const frame = useCurrentFrame();
  const {fps, width} = useVideoConfig();
  const w = Math.round(width * 0.19);
  return (
    <AbsoluteFill>
      {c.items.map((it, i) => {
        const s = spring({frame: slow(frame - Math.round((it.at - c.start) * fps)), fps, config: calm({damping: 12, stiffness: 200})});
        if (s <= 0.001) return null;
        return (
          <div key={i} style={{position: 'absolute', left: 36 + i * (w + 14), top: 120, width: w, height: w * 1.45, borderRadius: 16, overflow: 'hidden', border: '3px solid rgba(255,255,255,0.9)', boxShadow: '0 14px 30px rgba(0,0,0,0.35)', transform: `translateY(${(1 - s) * -60}px) scale(${0.6 + 0.4 * s}) rotate(${(i % 2 ? 1 : -1) * 1.5}deg)`, opacity: Math.min(1, s * 1.5)}}>
            <Media src={staticFile(`${base}/${it.src}`)} />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

// ---------- big number on paper ----------
export const Stat: React.FC<{c: StatCard; palette: Palette}> = ({c, palette}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const m = c.value.match(/^([^0-9]*)([0-9][0-9,.]*)(.*)$/);
  let shown = c.value;
  if (m) {
    const target = parseFloat(m[2].replace(/,/g, ''));
    const p = interpolate(slow(frame), [4, 4 + fps * 0.9], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: (x) => 1 - Math.pow(1 - x, 4)});
    const decimals = (m[2].split('.')[1] ?? '').length;
    const v = target * p;
    shown = m[1] + (m[2].includes(',') ? Math.round(v).toLocaleString('en-US') : v.toFixed(decimals)) + m[3];
  }
  const s = spring({frame: slow(frame), fps, config: calm({damping: 14, stiffness: 160})});
  const big = fitRole(c.value, 'num', 230, 940, 0.6);
  const inBoard = useInBoard();
  return (
    <AbsoluteFill>
      {!inBoard && <Paper palette={palette} />}
      <Deco kind={c.deco ?? 'pulse'} palette={palette} seed={Math.round(c.start * 7)} layer="back" />
      <Thread spec={(c as StatCard & {thread?: ThreadSpec}).thread} palette={palette} layer="back" />
      <PhosphorLayer style={{position: 'absolute', inset: 0, display: 'flex', justifyContent: 'center', alignItems: 'center', flexDirection: 'column'}}>
        {[-1, 1].map((k) => (
          <div key={k} style={{position: 'absolute', top: '50%', left: 0, right: 0, textAlign: 'center', transform: `translateY(calc(-50% + ${k * 250 * s + 30}px))`, fontFamily: SANS, fontWeight: 600, fontSize: big, whiteSpace: 'nowrap', letterSpacing: '-0.06em', lineHeight: 1, color: 'transparent', WebkitTextStroke: `2px ${palette.accent}`, opacity: 0.35 * s, ...type('num')}}>{shown}</div>
        ))}
        <RevealText text={c.lead} at={0} style={{fontFamily: SANS, fontWeight: 500, fontSize: fitRole(c.lead, 'title', 58, 920, 0.6), letterSpacing: '-0.045em', color: palette.ink, ...type('title')}} />
        <div style={{fontFamily: SANS, fontWeight: 600, fontSize: big, whiteSpace: 'nowrap', letterSpacing: '-0.06em', color: palette.accent, lineHeight: 1, transform: `scale(${0.85 + 0.15 * s})`, opacity: s, textShadow: phosphorGlow(palette.accent, {strength: 1.3}), ...type('num')}}>{shown}</div>
      </PhosphorLayer>
      <Deco kind={c.deco ?? 'pulse'} palette={palette} seed={Math.round(c.start * 7)} layer="front" />
      {!inBoard && <PaperGrain palette={palette} />}
      {!inBoard && (
        <PhosphorLayer style={{position: 'absolute', inset: 0}}>
          <Hud color={palette.ink} seed={Math.round(c.start * 7)} />
        </PhosphorLayer>
      )}
    </AbsoluteFill>
  );
};

// ---------- an image over the talking head (a logo as the speaker names it): lifts in, holds, fades out ----------
export const CreditTag: React.FC<{c: Credit; at: number}> = ({c, at}) => {
  // fades only where the credit begins or ends for real (not at a hard cut between two pieces of the same report)
  const frame = useCurrentFrame();
  const {fps, height, width} = useVideoConfig();
  const wide = width > height; // 16:9 (td-vod intro): top-left like a news bug, clear of the lower-third captions
  const dur = Math.round((c.end - c.start) * fps);
  const a = at === 0 ? 1 : interpolate(frame, [0, 4], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const out = interpolate(frame, [dur - 4, dur], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div style={{position: 'absolute', left: wide ? 56 : 0, right: 0, top: height * (wide ? 0.055 : 0.905), display: 'flex', justifyContent: wide ? 'flex-start' : 'center', opacity: Math.min(a, out)}}>
        <div style={{background: 'rgba(12,10,10,0.72)', border: '1.5px solid rgba(255,255,255,0.22)', borderRadius: 10, padding: '10px 22px 9px', color: '#F2ECE0', fontFamily: SANS, fontSize: 34, lineHeight: 1, whiteSpace: 'nowrap', ...type('label')}}>
          {c.text}
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const OverlayImg: React.FC<{o: Overlay; base: string}> = ({o, base}) => {
  const frame = useCurrentFrame();
  const {fps, height} = useVideoConfig();
  const dur = Math.round((o.end - o.start) * fps);
  const a = interpolate(frame, [0, 5], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const out = interpolate(frame, [dur - 5, dur], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const w = o.width ?? 460;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div style={{position: 'absolute', left: 0, right: 0, top: height * (o.y ?? 0.62), display: 'flex', justifyContent: 'center', transform: `translateY(calc(-50% + ${(1 - ease(a)) * 18}px))`, opacity: Math.min(a, out)}}>
        <Img src={staticFile(`${base}/${o.src}`)} style={{width: w, height: 'auto', filter: 'drop-shadow(0 6px 22px rgba(0,0,0,0.55))'}} />
      </div>
    </AbsoluteFill>
  );
};
