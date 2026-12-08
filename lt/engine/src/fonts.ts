import {useEffect, useState} from 'react';
import {continueRender, delayRender} from 'remotion';
import {loadFont as loadInterTight} from '@remotion/google-fonts/InterTight';
import {loadFont as loadSerif} from '@remotion/google-fonts/InstrumentSerif';

const INTER = loadInterTight('normal', {weights: ['400', '500', '600', '700'], subsets: ['latin']}).fontFamily;
const INSTRUMENT = loadSerif('italic', {weights: ['400'], subsets: ['latin']}).fontFamily;

// Live bindings: setFont('tablet') switches every component that reads SANS / SERIF at render time.
export let SANS = INTER;
export let SERIF = INSTRUMENT;

// ---------------------------------------------------------------- type roles
// With the default (Inter Tight) set, type() returns {} and components keep their own values.
// With edl.font = 'tablet', each role maps to a Tablet Gothic width + weight (Adobe Fonts, read from this Mac).
export type Role = 'cap' | 'lead' | 'emph' | 'big' | 'stat' | 'num' | 'thin' | 'title' | 'label' | 'pill' | 'word' | 'ital' | 'script';
type Spec = {fontFamily: string; fontWeight: number; fontStyle?: 'italic' | 'normal'; letterSpacing: string; textTransform?: 'uppercase' | 'none'; scale?: number};

const TABLET: Record<Role, Spec> = {
  // Style guide v1.1: ONE family, one width - Tablet Gothic Narrow throughout, in different weights (no other widths of
  // Tablet Gothic, no other typefaces) plus Abril Text Italic. Over the speaker, mixed case: SemiBold in white for
  // running captions and emphasis, Bold in gold for the accent word, Regular for the small line above it.
  cap: {fontFamily: 'TGN', fontWeight: 600, letterSpacing: '0em'}, // running caption: Narrow SemiBold
  lead: {fontFamily: 'TGN', fontWeight: 400, letterSpacing: '0.005em'}, // small line over a big word: Narrow Regular
  emph: {fontFamily: 'TGN', fontWeight: 600, letterSpacing: '-0.01em'}, // big white word: Narrow SemiBold
  big: {fontFamily: 'TGN', fontWeight: 700, letterSpacing: '-0.01em'}, // big accent word: Narrow Bold
  stat: {fontFamily: 'TGN', fontWeight: 900, letterSpacing: '0em', textTransform: 'uppercase', scale: 1.12}, // numbers with units: Narrow Heavy caps
  num: {fontFamily: 'TGN', fontWeight: 900, letterSpacing: '0em', scale: 1.15}, // numbers: Narrow Heavy
  thin: {fontFamily: 'TGN', fontWeight: 300, letterSpacing: '0em'}, // quiet numbers (years): Narrow Light
  title: {fontFamily: 'TGN', fontWeight: 700, letterSpacing: '0.09em', textTransform: 'uppercase', scale: 0.9}, // eyebrow, scene and list title: Narrow Bold caps +9%
  label: {fontFamily: 'TGN', fontWeight: 600, letterSpacing: '0.07em', textTransform: 'uppercase', scale: 0.94}, // small label: Narrow SemiBold caps +7%
  pill: {fontFamily: 'TGN', fontWeight: 800, letterSpacing: '0.04em', textTransform: 'uppercase', scale: 0.96}, // chips: Narrow ExtraBold
  word: {fontFamily: 'TGN', fontWeight: 900, letterSpacing: '0.01em', textTransform: 'uppercase', scale: 1.2}, // title over a cutout
  // Abril Text Italic carries verses, list items and the quieter lines (Adobe Fonts; Instrument Serif only as a stand-in
  // until it is activated on this Mac)
  ital: {fontFamily: `AT, ${INSTRUMENT}`, fontWeight: 400, fontStyle: 'italic', letterSpacing: '-0.005em'},
  script: {fontFamily: `AT, ${INSTRUMENT}`, fontWeight: 400, fontStyle: 'italic', letterSpacing: '-0.005em'},
};

type Face = [family: string, weight: number, style: 'normal' | 'italic', names: string[]];
const FACES: Face[] = [
  ['TG', 200, 'normal', ['TabletGothic-Thin', 'Tablet Gothic Thin']],
  ['TG', 300, 'normal', ['TabletGothic-Light', 'Tablet Gothic Light']],
  ['TG', 400, 'normal', ['TabletGothic', 'Tablet Gothic', 'TabletGothic-Regular']],
  ['TG', 600, 'normal', ['TabletGothic-SemiBold', 'Tablet Gothic SemiBold']],
  ['TG', 700, 'normal', ['TabletGothic-Bold', 'Tablet Gothic Bold']],
  ['TG', 800, 'normal', ['TabletGothic-ExtraBold', 'Tablet Gothic ExtraBold']],
  ['TG', 900, 'normal', ['TabletGothic-Heavy', 'Tablet Gothic Heavy']],
  ['TG', 300, 'italic', ['TabletGothic-LightOblique', 'Tablet Gothic Light Oblique']],
  ['TG', 400, 'italic', ['TabletGothic-Oblique', 'Tablet Gothic Oblique']],
  ['TG', 600, 'italic', ['TabletGothic-SemiBoldOblique', 'Tablet Gothic SemiBold Oblique']],
  ['TGN', 300, 'normal', ['TabletGothicNarrow-Light', 'Tablet Gothic Narrow Lt', 'Tablet Gothic Narrow Light']],
  ['TGN', 400, 'normal', ['TabletGothicNarrow', 'Tablet Gothic Narrow', 'TabletGothicNarrow-Regular']],
  ['TGN', 600, 'normal', ['TabletGothicNarrow-SemiBold', 'Tablet Gothic Narrow Sb']],
  ['TGN', 700, 'normal', ['TabletGothicNarrow-Bold', 'Tablet Gothic Narrow Bold']],
  ['TGN', 800, 'normal', ['TabletGothicNarrow-ExtraBold', 'Tablet Gothic Narrow ExtraBold']],
  ['TGN', 900, 'normal', ['TabletGothicNarrow-Heavy', 'Tablet Gothic Narrow Heavy']],
  ['TGN', 900, 'italic', ['TabletGothicNarrow-HeavyOblique', 'Tablet Gothic Narrow Heavy Oblique']],
  ['AT', 400, 'italic', ['AbrilText-Italic', 'Abril Text Italic', 'AbrilText-RegularItalic']],
  ['AT', 600, 'italic', ['AbrilText-SemiBoldItalic', 'Abril Text SemiBold Italic']],
  ['TGS', 300, 'normal', ['TabletGothicSemiCondensed-Light', 'Tablet Gothic SemiCondensed Light']],
  ['TGS', 400, 'normal', ['TabletGothicSemiCondensed', 'Tablet Gothic SemiCondensed']],
  ['TGS', 500, 'normal', ['TabletGothicSemiCondensed-SemiBold', 'Tablet Gothic SemiCondensed SemiBold']],
  ['TGS', 600, 'normal', ['TabletGothicSemiCondensed-SemiBold', 'Tablet Gothic SemiCondensed SemiBold']],
  ['TGS', 700, 'normal', ['TabletGothicSemiCondensed-Bold', 'Tablet Gothic SemiCondensed Bold']],
  ['TGS', 800, 'normal', ['TabletGothicSemiCondensed-ExtraBold', 'Tablet Gothic SemiCondensed ExtraBold']],
  ['TGS', 400, 'italic', ['TabletGothicSemiCondensed-Oblique', 'Tablet Gothic SemiCondensed Oblique']],
];

let ACTIVE: Record<Role, Spec> | null = null;
let READY = true;
let started = false;
const listeners = new Set<() => void>();

const loadTablet = () => {
  if (started || typeof document === 'undefined') return;
  started = true;
  READY = false;
  const tag = document.createElement('style');
  tag.textContent = FACES.map(([family, weight, style, names]) => `@font-face{font-family:${family};font-weight:${weight};font-style:${style};src:${names.map((n) => `local("${n}")`).join(',')}}`).join('\n');
  document.head.appendChild(tag);
  const handle = delayRender('Loading Tablet Gothic');
  Promise.all(FACES.map(([family, weight, style]) => document.fonts.load(`${style} ${weight} 40px ${family}`)))
    .catch(() => undefined)
    .then(() => {
      const missing = FACES.filter(([family, weight, style]) => !document.fonts.check(`${style} ${weight} 40px ${family}`)).map((f) => f[3][0]);
      if (missing.length) console.warn(`Brand faces not installed (activate them in Adobe Fonts; Abril Text falls back to Instrument Serif): ${missing.join(', ')}`);
      READY = true;
      widths.clear();
      listeners.forEach((l) => l());
      // let React re-render with the real metrics before the frame is captured
      requestAnimationFrame(() => requestAnimationFrame(() => continueRender(handle)));
    });
};

/** Called once per render by DopeEdit with edl.font ('tablet' = Tablet Gothic, anything else = Inter Tight). */
export const setFont = (name: string | undefined) => {
  if (name === 'tablet') {
    ACTIVE = TABLET;
    SANS = 'TG';
    SERIF = `AT, ${INSTRUMENT}`; // Abril Text Italic (Instrument Serif if it is not activated)
    loadTablet();
  } else {
    ACTIVE = null;
    SANS = INTER;
    SERIF = INSTRUMENT;
  }
};

/** Re-renders the caller once the local fonts are loaded (text is measured with the real font). */
export const useFontsReady = () => {
  const [, bump] = useState(0);
  useEffect(() => {
    const l = () => bump((n) => n + 1);
    listeners.add(l);
    return () => {
      listeners.delete(l);
    };
  }, []);
  return READY;
};

/** Style overrides for a role ({} with the default font set). Spread it LAST in a style object. */
export const type = (role: Role): React.CSSProperties => {
  if (!ACTIVE) return {};
  const {scale: _s, ...css} = ACTIVE[role];
  return css;
};

const widths = new Map<string, number>();
let ctx: CanvasRenderingContext2D | null = null;
/** Width of one line of `text` in em for a role, measured with the real font (null when it can't be). */
const measure = (text: string, role: Role): number | null => {
  if (!ACTIVE || typeof document === 'undefined') return null;
  const s = ACTIVE[role];
  const t = s.textTransform === 'uppercase' ? text.toUpperCase() : text;
  const key = `${role}|${t}`;
  const hit = widths.get(key);
  if (hit !== undefined) return hit;
  ctx = ctx ?? document.createElement('canvas').getContext('2d');
  if (!ctx) return null;
  ctx.font = `${s.fontStyle ?? 'normal'} ${s.fontWeight} 200px ${s.fontFamily}`;
  const n = Array.from(t).length;
  const w = (ctx.measureText(t).width / 200) * 1.03 + parseFloat(s.letterSpacing) * Math.max(0, n - 1) + (s.fontStyle === 'italic' ? 0.12 : 0.02);
  widths.set(key, w);
  return w;
};

/**
 * Font size that keeps one line of `text` inside `maxW` px.
 * Measured with the real font for a role; falls back to k (average glyph width / font size).
 */
export const fitRole = (text: string, role: Role, base: number, maxW: number, k = 0.52) => {
  const b = base * (ACTIVE?.[role].scale ?? 1);
  const w = measure(text, role);
  if (w === null) return Math.min(base, maxW / (Math.max(1, Array.from(text).length) * k));
  return Math.min(b, maxW / Math.max(0.01, w));
};

/** Fixed size scaled for the role (roles in a narrow face read better a little larger). */
export const sizeRole = (role: Role, base: number) => base * (ACTIVE?.[role].scale ?? 1);
