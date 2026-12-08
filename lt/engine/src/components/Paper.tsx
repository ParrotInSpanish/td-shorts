import {useEffect, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, staticFile} from 'remotion';
import type {Palette} from '../palettes';

// Organic paper (palette.texture = 'pulp', chosen 2026-11-29): handmade pulp paper with warm mottling and fibre flecks,
// no grid. Two seamless 1536 px tiles baked from SVG noise: the sheet itself (under everything) and a near-white grain
// layer (dark flecks, paper tooth, speckle) multiplied OVER the type and drawings so they sit in the paper.
// Both tiles move with the board camera, so the paper pans with the content.
const TILE = 1536;
const BASE = staticFile('paper/pulp-base.png');
const OVER = staticFile('paper/pulp-over.png');

let loaded: Promise<void> | null = null;
const loadTiles = () =>
  (loaded ??= Promise.all(
    [BASE, OVER].map(
      (src) =>
        new Promise<void>((res) => {
          const im = new Image();
          im.onload = () => res();
          im.onerror = () => res();
          im.src = src;
        }),
    ),
  ).then(() => undefined));

const useTiles = (on: boolean) => {
  const [handle] = useState(() => (on ? delayRender('paper texture') : null));
  useEffect(() => {
    if (handle === null) return;
    loadTiles().then(() => continueRender(handle));
  }, [handle]);
};

const pos = (shift?: [number, number]) => (shift ? `${-(shift[0] % TILE)}px ${-(shift[1] % TILE)}px` : '0px 0px');

const Glow = () => <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 45%, rgba(255,255,255,0.55), rgba(0,0,0,0.05) 85%)'}} />;

export const Paper: React.FC<{palette: Palette; shift?: [number, number]}> = ({palette, shift}) => {
  useTiles(palette.texture === 'pulp');
  if (palette.texture === 'pulp')
    return (
      <AbsoluteFill style={{backgroundColor: palette.paper, backgroundImage: `url(${BASE})`, backgroundSize: `${TILE}px ${TILE}px`, backgroundPosition: pos(shift)}}>
        <Glow />
      </AbsoluteFill>
    );
  return (
    <AbsoluteFill
      style={{
        backgroundColor: palette.paper,
        backgroundImage: `linear-gradient(${palette.grid} 1px, transparent 1px), linear-gradient(90deg, ${palette.grid} 1px, transparent 1px)`,
        backgroundSize: '54px 54px',
        backgroundPosition: shift ? `${-1 - (shift[0] % 54)}px ${-1 - (shift[1] % 54)}px` : '-1px -1px',
      }}
    >
      <Glow />
    </AbsoluteFill>
  );
};

/** The paper's grain over the content (multiply): put it after the type and drawings of a paper scene or board. */
export const PaperGrain: React.FC<{palette: Palette; shift?: [number, number]}> = ({palette, shift}) => {
  useTiles(palette.texture === 'pulp');
  if (palette.texture !== 'pulp') return null;
  return <AbsoluteFill style={{pointerEvents: 'none', mixBlendMode: 'multiply', backgroundImage: `url(${OVER})`, backgroundSize: `${TILE}px ${TILE}px`, backgroundPosition: pos(shift)}} />;
};
