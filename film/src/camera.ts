import {Easing, interpolate} from 'remotion';
import {config, H, timeline} from './data';

const {from, to} = timeline.montage;
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

// One camera follows the configured shared apex across every hard cut.
export const apexYAt = (frame: number) =>
  interpolate(frame, [from, to], [config.apex.yStart, config.apex.yEnd], {
    ...clamp,
    easing: Easing.inOut(Easing.sin),
  }) * H;

// Continuous global camera scale spanning all montage hard cuts without per-shot reset.
export const globalZoomAt = (frame: number) => {
  const cam = (config as {camera?: {zoomStart?: number; zoomEnd?: number}}).camera;
  const z0 = cam?.zoomStart ?? 1.0;
  const z1 = cam?.zoomEnd ?? 1.028;
  return interpolate(frame, [from, Math.max(from + 1, to - 1)], [z0, z1], clamp);
};
