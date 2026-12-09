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
