import {Composition, staticFile} from 'remotion';
import {DopeEdit, type DopeEditProps} from './DopeEdit';
import {EDITS} from './edits.generated';
import type {Edl} from './types';

const calc = async ({props}: {props: DopeEditProps}) => {
  const res = await fetch(staticFile(`edits/${props.slug}/edl.json`));
  const edl = (await res.json()) as Edl;
  return {
    durationInFrames: Math.max(1, Math.round(edl.duration * edl.fps)),
    fps: edl.fps,
    width: edl.width,
    height: edl.height,
    props: {...props, edl},
  };
};

export const RemotionRoot: React.FC = () => {
  const latest = EDITS[EDITS.length - 1] ?? 'demo';
  return (
    <>
      <Composition id="DopeEdit" component={DopeEdit} durationInFrames={30} fps={30} width={1080} height={1920} defaultProps={{slug: latest}} calculateMetadata={calc} />
      {EDITS.map((slug) => (
        <Composition key={slug} id={`edit-${slug}`} component={DopeEdit} durationInFrames={30} fps={30} width={1080} height={1920} defaultProps={{slug}} calculateMetadata={calc} />
      ))}
    </>
  );
};
