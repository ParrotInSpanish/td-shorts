import {useCurrentFrame, useVideoConfig} from 'remotion';
import type {CaptionGroup} from '../types';
import type {Palette} from '../palettes';
import {SANS, SERIF, fitRole, sizeRole, type} from '../fonts';
import {RevealText} from './Reveal';
import {Rise} from './Mask';
import {Scribble} from './Extras';
import {phosphorGlow, crtAmount} from '../crt';
import {animSlow, isSnap, slow, step} from '../anim';

export const activeGroup = (groups: CaptionGroup[], t: number): CaptionGroup | null => {
  for (let i = 0; i < groups.length; i++) {
    const g = groups[i];
    const next = groups[i + 1];
    const hardEnd = Math.min(g.end + 0.25, next ? next.start : Infinity);
    if (t >= g.start && t < hardEnd) return g;
  }
  return null;
};

/** Reveal timing that always finishes while the words are still on screen (fast speech = faster reveal). */
const pace = (text: string, at: number, end: number, fps: number, stagger: number, dur: number) => {
  const n = Array.from(text).length;
  const total = ((n - 1) * stagger + dur) * animSlow() + 2; // frames the default reveal would take
  const target = Math.max(0.1, (end - at) * 0.7) * fps;
  const f = Math.min(1, target / total);
  return {charStagger: stagger * f, dur: Math.max(1.5, dur * f)};
};

export const CaptionView: React.FC<{group: CaptionGroup; palette: Palette; dark?: boolean; scale?: number; settled?: boolean; until?: number}> = ({group, palette, dark = false, scale = 1, settled = false, until}) => {
  const off = until ?? group.end; // when this caption leaves the screen
  const {fps} = useVideoConfig();
  // settled = fully revealed (used for the decaying ghost)
  if (settled) group = {...group, words: group.words.map((w) => ({...w, start: -99}))};
  const color = dark ? palette.ink : palette.caption;
  const shadow = phosphorGlow(color, {dark: !dark, strength: dark ? 0.6 : 1});
  const base: React.CSSProperties = {fontFamily: SANS, letterSpacing: '-0.045em', color, textShadow: shadow, lineHeight: 1};

  if (group.style === 'plain') {
    return (
      <div style={{...base, fontSize: 62 * scale, fontWeight: 500, textAlign: 'center', display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: '0.24em', rowGap: 6, maxWidth: 900, ...type('cap')}}>
        {group.words.map((w, i) => (
          <RevealText key={i} text={w.text} at={w.start} {...pace(w.text, w.start, off, fps, 0.7, 6)} />
        ))}
      </div>
    );
  }

  const main = group.words.filter((w) => w.role === 'main');
  const firstMain = group.words.findIndex((w) => w.role === 'main');
  const lastMain = group.words.reduce((a, w, i) => (w.role === 'main' ? i : a), -1);
  const lead = group.words.filter((w, i) => w.role !== 'main' && i < lastMain);
  const trail = group.words.filter((w, i) => w.role !== 'main' && i > lastMain && firstMain >= 0);
  const isAccent = group.style === 'accent' || group.style === 'stat';
  const isSerif = group.style === 'serif' || (palette.serifMain && group.style === 'accent');
  const mainRole = group.style === 'stat' ? 'stat' : isAccent ? 'big' : 'emph';
  // palettes with a dark accent (crimson) set the accent word in cream on a solid accent block: readable on any footage
  const boxed = isAccent && !dark && !!palette.boxAccent;
  const baseSize = (group.style === 'stat' ? 176 : isSerif ? 168 : 150) * scale;
  const k = group.style === 'stat' ? 0.6 : isSerif ? 0.42 : 0.5;
  const accentCol = (!dark && palette.captionAccent) || palette.accent;
  const maxW = boxed ? 850 : 950;
  const txt = (ws: typeof main) => ws.map((w) => w.text.trim()).join(' ');
  const sz = (ws: typeof main) => fitRole(txt(ws), mainRole, baseSize, maxW, k);
  // a long phrase reads better as two balanced lines than as one small line
  let lines = [main];
  const one = sz(main);
  if (main.length > 1 && one < sizeRole(mainRole, baseSize) * 0.7) {
    let best = one * 1.25;
    for (let n = 1; n < main.length; n++) {
      const two = Math.min(sz(main.slice(0, n)), sz(main.slice(n)));
      if (two > best) {
        best = two;
        lines = [main.slice(0, n), main.slice(n)];
      }
    }
  }
  const size = Math.min(...lines.map(sz));
  const mainStyle: React.CSSProperties = {
    ...base,
    fontSize: size,
    fontWeight: group.style === 'stat' ? 600 : 500,
    textTransform: group.style === 'stat' ? 'uppercase' : 'none',
    color: isAccent ? accentCol : color,
    fontFamily: isSerif ? SERIF : SANS,
    fontStyle: isSerif ? 'italic' : 'normal',
    letterSpacing: isSerif ? '-0.02em' : group.style === 'stat' ? '-0.05em' : '-0.055em',
    textShadow: isAccent ? phosphorGlow(accentCol, {dark: !dark, strength: 1.25}) : shadow,
    marginTop: -6 * scale,
    ...type(mainRole),
    ...(boxed ? {color: palette.accentInk, textShadow: 'none', marginTop: 0, padding: '0.05em 0.17em 0.11em', position: 'relative' as const} : {}),
  };
  return (
    <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center'}}>
      {lead.length > 0 && (
        <div style={{...base, fontSize: fitRole(lead.map((w) => w.text.trim()).join(' '), 'lead', 46 * scale, 920, 0.5), fontWeight: 500, display: 'flex', columnGap: '0.24em', marginBottom: boxed ? 12 * scale : 0, ...type('lead')}}>
          {lead.map((w, i) => (
            <RevealText key={i} text={w.text} at={w.start} {...pace(w.text, w.start, off, fps, 0.7, 6)} />
          ))}
        </div>
      )}
      {lines.map((ws, i) => {
        const at = ws[0]?.start ?? group.start;
        return (
          <span key={i} style={{position: 'relative', display: 'inline-block', marginTop: boxed && i > 0 ? -2 : 0, transform: boxed ? `rotate(${i % 2 ? 0.7 : -0.9}deg) translateX(${lines.length > 1 ? (i % 2 ? 14 : -14) : 0}px)` : undefined}}>
            {boxed && <BoxWipe at={at} color={palette.accent} />}
            <RevealText text={txt(ws)} at={at} {...pace(txt(ws), at, off, fps, 0.9, 7)} style={mainStyle} />
            {isAccent && !dark && !settled && !boxed && i === lines.length - 1 && <Scribble at={at} color={accentCol} seed={Math.round(group.start * 10)} />}
          </span>
        );
      })}
      {trail.length > 0 && (
        <div style={{...base, fontSize: fitRole(trail.map((w) => w.text.trim()).join(' '), 'lead', 46 * scale, 920, 0.5), fontWeight: 500, display: 'flex', columnGap: '0.24em', marginTop: 10 * scale, ...type('lead')}}>
          {trail.map((w, i) => (
            <RevealText key={i} text={w.text} at={w.start} {...pace(w.text, w.start, off, fps, 0.7, 6)} />
          ))}
        </div>
      )}
    </div>
  );
};

/** Accent block that wipes in from the left under a boxed word. */
const BoxWipe: React.FC<{at: number; color: string}> = ({at, color}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const x = Math.min(1, Math.max(0, slow(frame - at * fps) / 6));
  const p = 1 - Math.pow(1 - x, 3);
  return <span style={{position: 'absolute', inset: 0, background: color, transformOrigin: '0% 50%', transform: `scaleX(${p})`, boxShadow: `0 10px 30px rgba(0,0,0,0.35), 0 0 24px ${color}55`}} />;
};

const hardEnd = (groups: CaptionGroup[], i: number) => Math.min(groups[i].end + 0.25, groups[i + 1] ? groups[i + 1].start : Infinity);

export const Captions: React.FC<{groups: CaptionGroup[]; palette: Palette; hidden: boolean}> = ({groups, palette, hidden}) => {
  const frame = useCurrentFrame();
  const {fps, height, width} = useVideoConfig();
  if (hidden) return null;
  const t = frame / fps;
  const g = activeGroup(groups, t);
  // phosphor persistence: the previous caption decays out over ~6 frames (stepped on twos) instead of hard-cutting
  const decayF = 6;
  let ghost: {group: CaptionGroup; k: number} | null = null;
  if (crtAmount() > 0 && !isSnap()) { // no ghost of the last caption under the new one: it read as a shaking double image
    for (let i = 0; i < groups.length; i++) {
      const e = hardEnd(groups, i);
      const since = step(frame) - Math.round(e * fps);
      if (since >= 0 && since < decayF && groups[i] !== g) ghost = {group: groups[i], k: 1 - since / decayF};
    }
  }
  if (!g && !ghost) return null;
  // landscape edits (16:9 VODs): captions sit in the lower third, off the face
  const pos: React.CSSProperties = {position: 'absolute', left: 0, right: 0, top: height * (width > height ? 0.8 : 0.6), display: 'flex', justifyContent: 'center', transform: 'translateY(-50%)'};
  return (
    <>
      {ghost && (
        <div style={{...pos, opacity: 0.55 * ghost.k * Math.min(1, crtAmount()), filter: `blur(${(1 - ghost.k) * 4 + 1}px)`}}>
          <CaptionView key={`ghost-${ghost.group.start}`} group={ghost.group} palette={palette} settled />
        </div>
      )}
      {g && (
        <div style={pos}>
          <CaptionView key={g.start} group={g} palette={palette} until={hardEnd(groups, groups.indexOf(g))} />
        </div>
      )}
    </>
  );
};

// ---------------------------------------------------------------- kinetic caption (paper scenes, edl.kinetic)
const bare = (t: string) => t.replace(/[^A-Za-z0-9%']/g, '');
const STOP = new Set('a an the and or but of to in on at for from with by as is are was were be been it its this that these those he she they them their his her him we our you your i not no so if then than there here has have had do does did will would can could all one put says said caused go got get'.split(' '));
/** The word a group is built around: the hand-picked main word(s), else its longest word. */
export const kineticMain = (g: CaptionGroup): number[] => {
  const picked = g.words.map((w, i) => (w.role === 'main' ? i : -1)).filter((i) => i >= 0);
  if (picked.length) return picked;
  let best = -1;
  g.words.forEach((w, i) => {
    const b = bare(w.text).toLowerCase();
    if (!STOP.has(b) && (best < 0 || b.length >= bare(g.words[best].text).length)) best = i;
  });
  return [best < 0 ? g.words.length - 1 : best];
};
/** The caption group to show at t inside a scene: it holds until the next one starts (at most 1 s after it ends). */
export const kineticGroup = (groups: CaptionGroup[], t: number): CaptionGroup | null => {
  for (let i = groups.length - 1; i >= 0; i--) {
    const g = groups[i];
    if (t >= g.start - 0.02) return t < Math.min(groups[i + 1]?.start ?? Infinity, g.end + 1.0) ? g : null;
  }
  return null;
};

const picked = (g: CaptionGroup) => g.words.some((w) => w.role === 'main');
/** The hand-picked key phrases spoken inside [from, until): only these are set as type in an image scene. */
export const keyPhrases = (groups: CaptionGroup[], from: number, until: number) => groups.filter((g) => picked(g) && g.start >= from - 0.05 && g.start < until - 0.1);

/** ONE big caption for an image scene: only the key phrases (hand-picked with x.emph), each rising into place word by
 *  word as it is spoken and held until the next one, which it makes room for by rising away. */
export const KineticCaption: React.FC<{groups: CaptionGroup[]; palette: Palette; startF: number; from: number; until: number}> = ({groups, palette, startF, from, until}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const F = startF + frame;
  const keys = keyPhrases(groups, from, until);
  const startOf = (k: CaptionGroup) => k.words.find((w) => w.role === 'main')!.start;
  const shown = keys.filter((k, i) => F >= Math.round(startOf(k) * fps) - 1 && (i + 1 >= keys.length || F < Math.round(startOf(keys[i + 1]) * fps) + 9));
  if (!shown.length) return null;
  const local = (t: number) => t - startF / fps; // seconds local to this scene's Sequence
  return (
    <div style={{display: 'grid', justifyItems: 'center', alignItems: 'end'}}>
      {shown.map((g) => {
        const gi = keys.indexOf(g);
        const nxt = keys[gi + 1];
        const mains = g.words.filter((w) => w.role === 'main');
        const text = mains.map((w) => w.text.trim().replace(/[.,;:!?]+$/, '')).join(' ').replace(/ -/g, '-');
        const size = fitRole(text, 'word', 200, 900, 0.64);
        return (
          <div key={g.start} style={{gridArea: '1 / 1', display: 'flex', justifyContent: 'center', columnGap: size * 0.22, flexWrap: 'wrap'}}>
            {mains.map((w, i) => (
              <Rise key={i} at={local(w.start)} out={nxt ? local(startOf(nxt)) - 0.2 : undefined} dur={12}>
                <span style={{fontFamily: SANS, fontWeight: 600, fontSize: size, lineHeight: 0.98, color: palette.accent, textShadow: phosphorGlow(palette.accent, {strength: 0.4}), whiteSpace: 'pre', ...type('word')}}>
                  {w.text.trim().replace(/[.,;:!?]+$/, '').replace(/^-/, '')}
                </span>
              </Rise>
            ))}
          </div>
        );
      })}
    </div>
  );
};
