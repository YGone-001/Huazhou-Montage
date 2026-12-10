import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {ArcInscription, ArcSweepOverlay} from './ArcInscription';
import {apexYAt, globalZoomAt} from './camera';
import {assetsById, config, H, ShotSlot, timeline, W} from './data';
import {useFontReady} from './fonts';
import {ProceduralHorizon, ProceduralVariant} from './ProceduralHorizon';
import {MixedMediaShot} from './Shot';

export const CleanPendingHorizonCard: React.FC<{
  slot: ShotSlot;
  apexY: number;
  zoom: number;
}> = ({slot, apexY, zoom}) => {
  const apexX = W * config.apex.x;
  const sagittaPx = config.apex.sagitta * H;
  const coeff = sagittaPx / (W / 2) ** 2 / Math.max(zoom, 0.5);
  const yAt = (x: number) => apexY + coeff * (x - apexX) ** 2;
  const yL = yAt(0);
  const yR = yAt(W);
  const yc = 2 * apexY - 0.5 * (yL + yR);
  const horizonPath = `M 0 ${yL.toFixed(2)} Q ${apexX.toFixed(2)} ${yc.toFixed(2)} ${W} ${yR.toFixed(2)}`;
  const groundPath = `${horizonPath} L ${W} ${H} L 0 ${H} Z`;
  const skyHex = slot.skyHex ?? '#1d2b36';
  const subjectHex = slot.subjectHex ?? '#3b4a3e';

  return (
    <AbsoluteFill style={{background: `linear-gradient(180deg, ${skyHex} 0%, ${skyHex}dd 55%, ${subjectHex}55 100%)`}}>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{position: 'absolute', inset: 0}}>
        <path d={groundPath} fill={subjectHex} />
      </svg>
    </AbsoluteFill>
  );
};

/**
 * Shared 36-shot Plan A City Anthem renderer (0..720 frames @ 30fps, 1920x1080).
 * Keeps unified 47%/14% horizon lock, continuous 1.000x->1.028x camera,
 * crisp hard cuts, and curved arc-top bilingual inscriptions strictly above horizon.
 */
export const PlanACore: React.FC<{showInscriptions?: boolean}> = ({showInscriptions = true}) => {
  useFontReady();
  const frame = useCurrentFrame();
  const allShots = timeline.allShots ?? [];
  const activeSlot =
    allShots.find((s) => frame >= s.from && frame < s.to) ??
    allShots[allShots.length - 1];
  const {end} = timeline;

  const zoom = frame >= end.from ? config.camera.zoomEnd : globalZoomAt(frame);
  const apexY = frame >= end.from ? config.apex.yEnd * H : apexYAt(frame);
  const asset = activeSlot.assetId ? assetsById[activeSlot.assetId] : undefined;

  let scene: React.ReactNode = null;
  if (activeSlot.mediaType === 'procedural') {
    const variant = (activeSlot.proceduralVariant as ProceduralVariant | undefined) ?? 'jianjiang';
    scene = (
      <ProceduralHorizon
        frame={frame - activeSlot.from}
        apexY={apexY}
        zoom={zoom}
        variant={variant}
      />
    );
  } else if (asset && asset.registration) {
    const dur = Math.max(1, activeSlot.to - activeSlot.from);
    const slicedAsset =
      asset.mediaType === 'video' && asset.validFrameRange
        ? {
            ...asset,
            validFrameRange: [
              asset.validFrameRange[0],
              Math.min(
                asset.validFrameRange[1],
                asset.validFrameRange[0] + dur,
              ),
            ] as [number, number],
          }
        : asset;
    scene = (
      <Sequence from={activeSlot.from} durationInFrames={dur}>
        <MixedMediaShot
          asset={slicedAsset}
          frame={frame}
          localFrame={frame - activeSlot.from}
          apexY={apexY}
          zoom={zoom}
        />
      </Sequence>
    );
  } else {
    scene = <CleanPendingHorizonCard slot={activeSlot} apexY={apexY} zoom={zoom} />;
  }

  const ink = activeSlot.ink ?? asset?.registration?.ink ?? 'light';
  const showFinaleSweep = activeSlot.role === 'end' || frame >= end.from;

  return (
    <AbsoluteFill style={{backgroundColor: '#0c1016', overflow: 'hidden'}}>
      {scene}
      {showFinaleSweep ? (
        <ArcSweepOverlay
          frame={frame}
          startFrame={end.from + 6}
          endFrame={timeline.durationInFrames - 18}
          apexY={apexY}
          zoom={zoom}
        />
      ) : null}
      {showInscriptions ? (
        <ArcInscription
          slot={activeSlot}
          frame={frame}
          apexY={apexY}
          zoom={zoom}
          ink={ink}
        />
      ) : null}
    </AbsoluteFill>
  );
};
