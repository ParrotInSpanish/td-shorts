// Scripture card: a verse set as type on the paper, with its reference and translation. Three layouts:
//   A  reference first   the reference large at the top, the verse below in italic serif, translation in a small tag
//   B  key phrase        the verse with one phrase lifted out huge in the accent, reference on a solid tab
//   C  centred           an opening quotation mark, the verse centred in upright serif, reference between two rules
import {useVideoConfig} from 'remotion';
import type {Palette} from '../palettes';
import type {ScriptureCard} from '../types';
import {SANS, SERIF, fitRole, type} from '../fonts';
import {PhosphorLayer, phosphorGlow} from '../crt';

/** Font size that sets `chars` characters of serif text inside a w x h box. */
const fitBlock = (chars: number, w: number, h: number, max: number, min = 46, k = 0.43, lh = 1.14) => Math.max(min, Math.min(max, Math.sqrt((w * h) / (Math.max(1, chars) * k * lh)) * 0.9));

/** Largest size at which `chars` characters wrap into lines that fit a w x h box (counts lines, plus one spare line
 *  for balanced wrapping), so a long verse is never cut off: it is set smaller instead. */
const fitLines = (chars: number, w: number, h: number, max: number, min = 40, k = 0.41, lh = 1.14) => {
  for (let size = max; size > min; size -= 2) {
    const lines = Math.ceil((chars * size * k) / w) + (chars > 60 ? 1 : 0);
    if (lines * size * lh <= h) return size;
  }
  return min;
};

export const Scripture: React.FC<{c: ScriptureCard; palette: Palette}> = ({c, palette}) => {
  const {width: W, height: H} = useVideoConfig();
  const M = 96;
  const ink = palette.ink;
  const glow = (col: string, s = 0.4) => phosphorGlow(col, {strength: s});
  const serif: React.CSSProperties = {fontFamily: SERIF, color: ink, textShadow: glow(ink), ...type('ital'), textWrap: 'balance'} as React.CSSProperties;
  const variant = c.variant ?? 'A';

  if (variant === 'B') {
    const key = c.key && c.text.includes(c.key) ? c.key : '';
    // punctuation that followed the key phrase would start the next line: drop it there
    const [before, after] = key ? [c.text.slice(0, c.text.indexOf(key)).trim(), c.text.slice(c.text.indexOf(key) + key.length).replace(/^[\s:;,.]+/, '')] : [c.text, ''];
    const keySize = key ? fitRole(key, 'word', 210, W - 2 * M, 0.64) : 0;
    const rest = before.length + after.length;
    const size = fitBlock(rest, W - 2 * M, H * 0.56 - keySize, 112);
    return (
      <PhosphorLayer style={{position: 'absolute', left: M, right: M, top: H * 0.11, height: H * 0.7, display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
        <div style={{fontFamily: SANS, fontSize: 40, color: palette.accent, marginBottom: 46, textShadow: glow(palette.accent), ...type('title')}}>{c.version ?? 'King James Version'}</div>
        {before && <div style={{...serif, fontSize: size, lineHeight: 1.14}}>{before}</div>}
        {key && <div style={{fontFamily: SANS, fontWeight: 600, fontSize: keySize, lineHeight: 1, color: palette.accent, textShadow: glow(palette.accent), margin: '22px 0 18px', ...type('word')}}>{key}</div>}
        {after && <div style={{...serif, fontSize: size, lineHeight: 1.14}}>{after}</div>}
        <div style={{alignSelf: 'flex-start', marginTop: 64, background: palette.accent, color: palette.accentInk, fontFamily: SANS, fontSize: 58, padding: '14px 30px 16px', ...type('label')}}>{c.ref}</div>
      </PhosphorLayer>
    );
  }

  if (variant === 'C') {
    const size = fitBlock(c.text.length, W - 2 * M - 40, H * 0.5, 120, 46, 0.44, 1.2);
    return (
      <PhosphorLayer style={{position: 'absolute', left: M, right: M, top: H * 0.1, height: H * 0.72, display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', textAlign: 'center'}}>
        <div style={{fontFamily: SERIF, fontSize: 360, lineHeight: 0.62, height: 170, color: palette.accent, textShadow: glow(palette.accent)}}>&ldquo;</div>
        <div style={{fontFamily: SERIF, fontStyle: 'normal', fontSize: size, lineHeight: 1.2, color: ink, textShadow: glow(ink), letterSpacing: '-0.01em', textWrap: 'balance'} as React.CSSProperties}>{c.text}</div>
        <div style={{display: 'flex', alignItems: 'center', gap: 28, marginTop: 70}}>
          <div style={{width: 110, height: 5, background: palette.accent}} />
          <div style={{fontFamily: SANS, fontWeight: 600, fontSize: fitRole(c.ref, 'word', 84, 560, 0.64), color: ink, textShadow: glow(ink), ...type('word')}}>{c.ref}</div>
          <div style={{width: 110, height: 5, background: palette.accent}} />
        </div>
        <div style={{fontFamily: SANS, fontSize: 34, color: palette.accent, marginTop: 22, ...type('title')}}>{c.version ?? 'King James Version'}</div>
      </PhosphorLayer>
    );
  }

  const refSize = fitRole(c.ref, 'word', 170, W - 2 * M, 0.64);
  // what is left of the sheet under the label, the reference, the rule and the translation tag
  // k 0.45 (not 0.41): balanced wrapping of a long verse (Matthew 24:43) ran one line over and pushed the tag onto the line
  const size = fitLines(c.text.length, W - 2 * M, H * 0.72 - (50 + refSize + 85 + 120), 132, 40, 0.45);
  return (
    <PhosphorLayer style={{position: 'absolute', left: M, right: M, top: H * 0.1, height: H * 0.72, display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
      <div style={{fontFamily: SANS, fontSize: 38, color: palette.accent, textShadow: glow(palette.accent), ...type('title')}}>Scripture</div>
      <div style={{fontFamily: SANS, fontWeight: 600, fontSize: refSize, lineHeight: 1, color: ink, textShadow: glow(ink), marginTop: 10, ...type('word')}}>{c.ref}</div>
      <div style={{width: 190, height: 7, background: palette.accent, margin: '34px 0 44px'}} />
      <div style={{...serif, fontSize: size, lineHeight: 1.14}}>{c.text}</div>
      <div style={{alignSelf: 'flex-start', marginTop: 54, border: `3px solid ${ink}`, color: ink, fontFamily: SANS, fontSize: 32, padding: '8px 18px 9px', ...type('label')}}>{c.version ?? 'King James Version'}</div>
    </PhosphorLayer>
  );
};
