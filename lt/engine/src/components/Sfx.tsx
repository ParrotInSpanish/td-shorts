import {Audio, Sequence, staticFile, useVideoConfig} from 'remotion';
import type {Edl} from '../types';

type Hit = {t: number; file: string; vol: number};

export const buildHits = (edl: Edl): Hit[] => {
  const hits: Hit[] = [];
  for (const c of edl.cutaways) {
    if (c.type === 'cards') {
      hits.push({t: c.start, file: 'whoosh.wav', vol: 0.45});
      for (const g of edl.captions) if (g.start > c.start + 0.25 && g.start < c.end - 0.2) hits.push({t: g.start, file: 'swipe.wav', vol: 0.3});
    } else if (c.type === 'chips') {
      hits.push({t: c.start, file: 'whoosh.wav', vol: 0.3});
      for (const it of c.items) hits.push({t: it.at, file: 'pop.wav', vol: 0.4});
    } else if (c.type === 'broll') hits.push({t: c.start, file: 'whoosh.wav', vol: 0.25});
    else if (c.type === 'pip') for (const it of c.items) hits.push({t: it.at, file: 'pop.wav', vol: 0.35});
    else if (c.type === 'statcard') hits.push({t: c.start, file: 'hit.wav', vol: 0.5});
  }
  for (const g of edl.captions) {
    if (g.style === 'stat') hits.push({t: g.words.find((w) => w.role === 'main')?.start ?? g.start, file: 'hit.wav', vol: 0.4});
    else if (g.style === 'accent' || g.style === 'serif') hits.push({t: g.words.find((w) => w.role === 'main')?.start ?? g.start, file: 'click.wav', vol: 0.35});
  }
  return hits;
};

export const Sfx: React.FC<{edl: Edl}> = ({edl}) => {
  const {fps} = useVideoConfig();
  if (!edl.sfx) return null;
  return (
    <>
      {buildHits(edl).map((h, i) => (
        <Sequence key={i} from={Math.max(0, Math.round(h.t * fps) - 1)} durationInFrames={Math.round(fps * 1.2)} layout="none">
          <Audio src={staticFile(`sfx/${h.file}`)} volume={h.vol} />
        </Sequence>
      ))}
    </>
  );
};
