import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import type {Edl} from './types';
import {PALETTES} from './palettes';
import {setAnim, setCalm, setFlags, setTextMode} from './anim';
import {PhosphorLayer, setCrt} from './crt';
import {Footage, setFaceTrack} from './components/Footage';
import {FootageLook} from './components/FootageLook';
import {Captions} from './components/Captions';
import {Scripture} from './components/Scripture';
import {Broll, Cards, Chips, CreditTag, OverlayImg, Pip, Stat} from './components/Cutaways';
import {Banner, Bubbles, Hud, List, ObjectCut, PaperScene, TransitionFx} from './components/Extras';
import {Board, KodSound, Quote, boardable, splitBoards} from './components/Board';
import type {Cutaway} from './types';
import {Grain} from './components/Grain';
import {setFont, useFontsReady} from './fonts';
import {Chart} from './components/Charts';
import {Sfx} from './components/Sfx';

export type DopeEditProps = {slug: string; edl?: Edl};

export const DopeEdit: React.FC<DopeEditProps> = ({slug, edl}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  setFont(edl?.font);
  useFontsReady();
  if (!edl) return <AbsoluteFill style={{background: '#111'}} />;
  setAnim(edl.animSlow, edl.onTwos);
  setCrt(edl.crt);
  setFaceTrack(edl.faceTrack, edl.src);
  setTextMode(edl.snapText, edl.kinetic);
  // LifeAndTeachings has no viewfinder overlay (corner marks, timecode, side ruler): user, 2026-11-29
  setFlags({...edl, hud: edl.palette === 'teachings' ? false : edl.hud});
  setCalm(edl.calm);
  const basePalette = PALETTES[edl.palette] ?? PALETTES.ember;
  const palette = edl.footageGrade !== undefined ? {...basePalette, grade: edl.footageGrade} : basePalette;
  const base = `edits/${slug}`;
  const video = `${base}/${edl.video}`;
  const t = frame / fps;
  const seq = (s: number, e: number) => ({from: Math.round(s * fps), durationInFrames: Math.max(1, Math.round((e - s) * fps))});
  const hideCaptions = edl.cutaways.some((c) => c.type !== 'broll' && c.type !== 'pip' && t >= c.start && t < c.end);
  const order = {broll: 0, pip: 1, chips: 2, cards: 3, statcard: 3, list: 3, bubbles: 3, banner: 3, object: 3, chart: 3, quote: 3, scripture: 3} as const;
  const LEAD = 0.25; // transitions start this long before their cut
  // board mode: chained paper scenes share one sheet; only a board's first and last scene transition to / from footage
  const boards = edl.board ? splitBoards(edl.cutaways) : [];
  const inner = new Set<Cutaway>();
  const noIn = new Set<Cutaway>();
  const noOut = new Set<Cutaway>();
  for (const b of boards) b.forEach((c, i) => {
    inner.add(c);
    if (i > 0) noIn.add(c);
    if (i < b.length - 1) noOut.add(c);
  });
  const trans = [...(edl.extraTrans ?? []), ...edl.cutaways.flatMap((c) => [
    ...(c.transIn && c.transIn !== 'cut' && !noIn.has(c) ? [{at: c.start, kind: c.transIn}] : []),
    ...(c.transOut && c.transOut !== 'cut' && !noOut.has(c) ? [{at: c.end, kind: c.transOut}] : []),
  ])];
  const cutaways = [...edl.cutaways].filter((c) => !inner.has(c)).sort((a, b) => order[a.type] - order[b.type]);
  const scene = (c: Cutaway, i: number) => (
    <>
      {c.type === 'statcard' && <Stat c={c} palette={palette} />}
      {c.type === 'scripture' && (
        <PaperScene palette={palette} deco="none" seed={i + 1}>
          <Scripture c={c} palette={palette} />
        </PaperScene>
      )}
      {c.type === 'list' && <List c={c} palette={palette} seed={i + 1} />}
      {c.type === 'bubbles' && <Bubbles c={c} palette={palette} seed={i + 1} />}
      {c.type === 'banner' && <Banner c={c} palette={palette} seed={i + 1} />}
      {c.type === 'chart' && <Chart c={c} groups={edl.captions} palette={palette} seed={i + 1} startF={Math.round(c.start * fps)} />}
      {c.type === 'object' && <ObjectCut c={c} groups={edl.captions} base={base} palette={palette} seed={i + 1} startF={Math.round(c.start * fps)} />}
      {c.type === 'quote' && (
        <PaperScene palette={palette} deco={c.deco ?? 'none'} seed={i + 1} thread={c.thread}>
          <Quote c={c} palette={palette} />
        </PaperScene>
      )}
    </>
  );

  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Footage segments={edl.segments} video={video} filter={palette.grade} muted={!!edl.voiceTrack} />
      {edl.footageFx && <FootageLook raster={edl.footageFx.raster} vignette={edl.footageFx.vignette} />}
      <Grain amount={edl.grain} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0) 42%, rgba(0,0,0,0.55) 72%, rgba(0,0,0,0.92) 100%)', opacity: edl.footageFade ?? 1}} />
      {cutaways.map((c, i) => (
        <Sequence key={i} {...seq(c.start, c.end)} layout="absolute-fill">
          {c.type === 'cards' && <Cards c={c} groups={edl.captions} segments={edl.segments} video={video} base={base} palette={palette} />}
          {c.type === 'chips' && <Chips c={c} palette={palette} />}
          {c.type === 'broll' && <Broll c={c} base={base} palette={palette} />}
          {c.type === 'pip' && <Pip c={c} base={base} />}
          {boardable(c) && scene(c, i)}
        </Sequence>
      ))}
      {boards.map((b, bi) => (
        <Sequence key={`board${bi}`} {...seq(b[0].start, b[b.length - 1].end)} layout="absolute-fill">
          <Board scenes={b} palette={palette} render={(c, i) => scene(c, bi * 20 + i)} />
          <PhosphorLayer style={{position: 'absolute', inset: 0}}>
            <Hud color={palette.ink} seed={bi + 1} />
          </PhosphorLayer>
        </Sequence>
      ))}
      {trans.map((tr, i) => (
        <Sequence key={`tr${i}`} from={Math.max(0, Math.round((tr.at - LEAD) * fps))} durationInFrames={Math.round(0.6 * fps)} layout="absolute-fill">
          <TransitionFx kind={tr.kind} palette={palette} pivot={Math.round(tr.at * fps) - Math.max(0, Math.round((tr.at - LEAD) * fps))} />
        </Sequence>
      ))}
      {(edl.overlays ?? []).map((o, i) => (
        <Sequence key={`ov${i}`} {...seq(o.start, o.end)} layout="absolute-fill">
          <OverlayImg o={o} base={base} />
        </Sequence>
      ))}
      {(edl.rasterSpans ?? []).map((r, i) => (
        <Sequence key={`ra${i}`} {...seq(r.start, r.end)} layout="absolute-fill">
          <FootageLook raster={r.amount} />
        </Sequence>
      ))}
      {/* captions sit on top, clean: no screen flicker, no scanlines, no grain crawling over them (they shook) */}
      <AbsoluteFill style={{pointerEvents: 'none'}}>
        <Captions groups={edl.captions} palette={palette} hidden={hideCaptions} />
      </AbsoluteFill>
      {(edl.credits ?? []).map((c, i) => (
        <Sequence key={`cr${i}`} {...seq(c.start, c.end)} layout="absolute-fill">
          <CreditTag c={c} at={i} />
        </Sequence>
      ))}
      {edl.voiceTrack && <Audio src={staticFile(`${base}/${edl.voiceTrack}`)} />}
      {edl.audioMix && <Audio src={staticFile(`${base}/${edl.audioMix}`)} />}
      {(!edl.audioMix || edl.audioMixMusicOnly) && edl.sound !== 'kod' && <Sfx edl={edl} />}
      {edl.sound === 'kod' && <KodSound edl={edl} boards={boards} />}
    </AbsoluteFill>
  );
};
