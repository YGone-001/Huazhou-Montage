import React from 'react';
import {AbsoluteFill, Composition, interpolate, registerRoot, Sequence, useCurrentFrame} from 'remotion';
import {config, H, assetsById, W} from './data';
import {useFontReady} from './fonts';
import {Headline} from './Headline';
import {MixedMediaShot} from './Shot';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

type PilotBeat = {
  id: string;
  assetId: string;
  reviewFrames: number;
  rhythmFrames: number;
  headline?: string;
  ink?: 'light' | 'dark';
};

const PILOT_BEATS: PilotBeat[] = [
  {id: 'S02', assetId: 'S02_MOTION', reviewFrames: 30, rhythmFrames: 30, ink: 'dark'},
  {id: 'S04', assetId: 'P01_V2_ENV', reviewFrames: 54, rhythmFrames: 30, headline: '一方水土', ink: 'light'},
  {id: 'S15', assetId: 'P04', reviewFrames: 48, rhythmFrames: 18, headline: '万般烟火', ink: 'light'},
  {id: 'S12', assetId: 'P03_MOTION', reviewFrames: 24, rhythmFrames: 18, headline: '万般烟火', ink: 'light'},
  {id: 'S18', assetId: 'S18', reviewFrames: 54, rhythmFrames: 12, headline: '皆是化州', ink: 'light'},
  {id: 'S21', assetId: 'S21_MOTION', reviewFrames: 30, rhythmFrames: 12, headline: '皆是化州', ink: 'light'},
  {id: 'S25', assetId: 'P07_V2_ENV', reviewFrames: 54, rhythmFrames: 12, headline: '皆是化州', ink: 'light'},
  {id: 'S27', assetId: 'PROC_JIANJIANG', reviewFrames: 48, rhythmFrames: 8, ink: 'light'},
];

const buildSlots = (mode: 'review' | 'rhythm') => {
  let cursor = 0;
  return PILOT_BEATS.map((b) => {
    const dur = mode === 'review' ? b.reviewFrames : b.rhythmFrames;
    const slot = {...b, from: cursor, to: cursor + dur, frames: dur};
    cursor += dur;
    return slot;
  });
};

const REVIEW_SLOTS = buildSlots('review');
const RHYTHM_SLOTS = buildSlots('rhythm');
const REVIEW_TOTAL = REVIEW_SLOTS[REVIEW_SLOTS.length - 1].to;
const RHYTHM_TOTAL = RHYTHM_SLOTS[RHYTHM_SLOTS.length - 1].to;

const PilotTimeline: React.FC<{mode: 'review' | 'rhythm'}> = ({mode}) => {
  useFontReady();
  const frame = useCurrentFrame();
  const slots = mode === 'review' ? REVIEW_SLOTS : RHYTHM_SLOTS;
  const total = mode === 'review' ? REVIEW_TOTAL : RHYTHM_TOTAL;

  const active = slots.find((s) => frame >= s.from && frame < s.to) ?? slots[slots.length - 1];
  const asset = assetsById[active.assetId];
  const zoom = interpolate(frame, [0, total - 1], [config.camera.zoomStart, config.camera.zoomEnd], clamp);
  const apexY = config.apex.yStart * H;

  const slicedAsset =
    asset && asset.mediaType === 'video' && asset.validFrameRange
      ? {
          ...asset,
          validFrameRange: [
            asset.validFrameRange[0],
            Math.min(asset.validFrameRange[1], asset.validFrameRange[0] + active.frames),
          ] as [number, number],
        }
      : asset;

  // Group continuous headline runs so titles switch only on narrative boundaries
  let headlineNode: React.ReactNode = null;
  if (active.headline) {
    const runStart = slots.find((s) => s.headline === active.headline)?.from ?? active.from;
    const runEnd =
      [...slots].reverse().find((s) => s.headline === active.headline)?.to ?? active.to;
    const ink = asset?.registration?.ink ?? active.ink ?? 'light';
    headlineNode = (
      <Headline
        beat={{text: active.headline, from: runStart, to: runEnd}}
        frame={frame}
        apexY={apexY}
        size={config.text.sizeStart}
        ink={ink}
        intro={interpolate(frame, [runStart, runStart + 7], [0, 1], clamp)}
      />
    );
  }

  return (
    <AbsoluteFill style={{backgroundColor: '#0e1116', overflow: 'hidden'}}>
      {slicedAsset && (
        <Sequence from={active.from} durationInFrames={active.frames}>
          <MixedMediaShot
            asset={slicedAsset}
            frame={frame}
            localFrame={frame - active.from}
            apexY={apexY}
            zoom={zoom}
          />
        </Sequence>
      )}
      {headlineNode}
    </AbsoluteFill>
  );
};

const VisualPilotReview: React.FC = () => <PilotTimeline mode="review" />;
const VisualPilotRhythm: React.FC = () => <PilotTimeline mode="rhythm" />;

export const VisualDirectionPilotRoot: React.FC = () => (
  <>
    <Composition
      id="VisualDirectionPilotReview"
      component={VisualPilotReview}
      durationInFrames={REVIEW_TOTAL}
      fps={config.fps}
      width={W}
      height={H}
    />
    <Composition
      id="VisualDirectionPilotRhythm"
      component={VisualPilotRhythm}
      durationInFrames={RHYTHM_TOTAL}
      fps={config.fps}
      width={W}
      height={H}
    />
  </>
);

registerRoot(VisualDirectionPilotRoot);
