import {AbsoluteFill} from 'remotion';

// Output-resolution finishing over the talking-head footage only (graphics stay clean):
// raster = faint 4px scanlines (matches the CRT scanline pitch on the graphics), vignette = edge falloff.
export const FootageLook: React.FC<{raster?: number; vignette?: number}> = ({raster = 0, vignette = 0}) => (
  <>
    {raster > 0 && (
      <AbsoluteFill
        style={{
          pointerEvents: 'none',
          mixBlendMode: 'multiply',
          opacity: raster,
          backgroundImage: 'repeating-linear-gradient(180deg, rgba(0,0,0,0.85) 0px, rgba(0,0,0,0.85) 1px, rgba(0,0,0,0) 1px, rgba(0,0,0,0) 4px)',
        }}
      />
    )}
    {vignette > 0 && (
      <AbsoluteFill
        style={{
          pointerEvents: 'none',
          opacity: vignette,
          background: 'radial-gradient(ellipse 78% 62% at 50% 38%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.55) 85%, rgba(0,0,0,0.85) 100%)',
        }}
      />
    )}
  </>
);
