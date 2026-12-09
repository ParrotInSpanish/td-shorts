import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {PALETTES} from '../palettes';
import {SANS, fitRole, setFont, type, useFontsReady} from '../fonts';
import {phosphorGlow} from '../crt';
import {Paper, PaperGrain} from './Paper';

/** A still thumbnail in the shorts' own look: the paper board, one of the short's ink drawings, and the title stacked
 *  big in the board's type (ink lines and crimson accent lines). Rendered with `remotion still` at frame 0. */
export type ThumbProps = {
  palette?: string; font?: string; img: string; imgScale?: number; imgY?: number;
  lines: {text: string; role: 'ink' | 'accent' | 'small'}[]; top?: number;
};

export const Thumb: React.FC<ThumbProps> = ({palette = 'crimson', font = 'tablet', img, imgScale = 1, imgY = 0, lines, top = 150}) => {
  setFont(font);
  useFontsReady();
  const p = PALETTES[palette as keyof typeof PALETTES] ?? PALETTES.crimson;
  const maxW = 1080 - 140;
  return (
    <AbsoluteFill>
      <Paper palette={p} />
      <AbsoluteFill style={{display: 'flex', justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 90 - imgY}}>
        <Img src={staticFile(img)} style={{width: 1000 * imgScale, height: 'auto', mixBlendMode: 'multiply'}} />
      </AbsoluteFill>
      <div style={{position: 'absolute', top, left: 70, right: 70, display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center'}}>
        {lines.map((l, i) => {
          const role = l.role === 'small' ? 'title' : 'word';
          const size = l.role === 'small' ? fitRole(l.text, 'title', 64, maxW, 0.6) : fitRole(l.text, 'word', 300, maxW, 0.6);
          const color = l.role === 'accent' ? p.accent : p.ink;
          return (
            <div key={i} style={{fontFamily: SANS, fontWeight: 600, fontSize: size, lineHeight: 0.94, color, whiteSpace: 'pre',
              textShadow: phosphorGlow(color, {strength: 0.4}), marginBottom: l.role === 'small' ? 18 : 4, ...type(role)}}>
              {l.text}
            </div>
          );
        })}
      </div>
      <PaperGrain palette={p} />
    </AbsoluteFill>
  );
};
