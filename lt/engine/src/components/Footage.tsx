import {AbsoluteFill, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import type {FaceTrack, Segment} from '../types';

// Face track (scripts/facetrack.py): face centre in source fractions, sampled every `step` source seconds.
// When present, the cover-crop follows the face horizontally and punch-ins zoom around it.
let TRACK: FaceTrack | undefined;
let SRC_ASPECT = 16 / 9;
export const setFaceTrack = (track: FaceTrack | undefined, src: {width: number; height: number}) => {
  TRACK = track;
  SRC_ASPECT = src.width / src.height;
};

const sample = (arr: number[], step: number, t: number) => {
  const p = Math.max(0, Math.min(arr.length - 1, t / step));
  const i = Math.floor(p);
  const f = p - i;
  return i + 1 < arr.length ? arr[i] * (1 - f) + arr[i + 1] * f : arr[i];
};

const SegmentClip: React.FC<{seg: Segment; src: string; muted: boolean; filter?: string; zoomScale: number}> = ({seg, src, muted, filter, zoomScale}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const z = 1 + (seg.zoom - 1) * zoomScale;
  // tiny settle on each jump cut + slow drift so static shots breathe
  const settle = interpolate(frame, [0, 7], [1.018, 1], {extrapolateRight: 'clamp'});
  const drift = 1 + (frame / fps) * 0.004;
  let fy = (seg.focusY ?? 0.36) * 100;
  let ox = 50;
  let posX = 50;
  if (TRACK && TRACK.x.length) {
    const st = seg.srcStart + frame / fps;
    const fx = sample(TRACK.x, TRACK.step, st);
    fy = sample(TRACK.y, TRACK.step, st) * 100;
    const w = Math.min(1, width / height / SRC_ASPECT); // visible width fraction of the source under cover
    if (w < 1) {
      const left = Math.max(0, Math.min(1 - w, fx - w / 2));
      posX = (left / (1 - w)) * 100;
      ox = ((fx - left) / w) * 100;
    }
  }
  return (
    <AbsoluteFill style={{transform: `scale(${z * settle * drift})`, transformOrigin: `${ox}% ${fy}%`}}>
      <OffthreadVideo src={src} muted={muted} trimBefore={Math.round(seg.srcStart * fps)} style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: `${posX}% 50%`, filter}} />
    </AbsoluteFill>
  );
};

export const Footage: React.FC<{segments: Segment[]; video: string; muted?: boolean; filter?: string; zoomScale?: number}> = ({segments, video, muted = false, filter, zoomScale = 1}) => {
  const {fps} = useVideoConfig();
  const src = staticFile(video);
  return (
    <AbsoluteFill style={{overflow: 'hidden', backgroundColor: '#000'}}>
      {segments.map((seg, i) => {
        const from = Math.round(seg.outStart * fps);
        const len = Math.max(1, Math.round((seg.srcEnd - seg.srcStart) * fps));
        return (
          <Sequence key={i} from={from} durationInFrames={len} layout="none">
            <SegmentClip seg={seg} src={src} muted={muted} filter={filter} zoomScale={zoomScale} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
