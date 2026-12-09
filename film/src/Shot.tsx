import React from 'react';
import {Img, OffthreadVideo, staticFile} from 'remotion';
import {MediaAssetEntry, TemporalCorrectionFrame} from './assetRegistry';
import {apexYAt} from './camera';
import {config, H, registration, ShotSlot, W} from './data';
import {ProceduralHorizon, ProceduralVariant} from './ProceduralHorizon';

export interface MixedMediaShotProps {
  asset: MediaAssetEntry;
  frame: number;
  localFrame?: number;
  apexY?: number;
  zoom?: number;
}

function formatSequencePath(pattern: string, frameIndex: number): string {
  const match = pattern.match(/%0?(\d*)d/);
  if (!match) {
    return pattern;
  }
  const pad = match[1] ? Number(match[1]) : 0;
  const formatted = String(frameIndex).padStart(pad, '0');
  return pattern.replace(match[0], formatted);
}

function findTemporalCorrection(
  list: TemporalCorrectionFrame[] | null | undefined,
  sourceFrame: number,
): TemporalCorrectionFrame | null {
  if (!list || list.length === 0) {
    return null;
  }
  const exact = list.find((item) => item.frame === sourceFrame);
  return exact ?? null;
}

export const MixedMediaShot: React.FC<MixedMediaShotProps> = ({
  asset,
  frame,
  localFrame = frame,
  apexY = apexYAt(frame),
  zoom = 1,
}) => {
  const apexX = W * config.apex.x;

  if (asset.mediaType === 'procedural') {
    const variant = (asset.proceduralVariant as ProceduralVariant | undefined) ?? 'jianjiang';
    return <ProceduralHorizon frame={localFrame} apexY={apexY} zoom={zoom} apexX={apexX} variant={variant} />;
  }

  const reg = asset.registration;
  if (!reg) {
    return (
      <div
        style={{
          position: 'absolute',
          top: '68%',
          width: '100%',
          textAlign: 'center',
          color: '#bbb',
          font: '24px system-ui',
        }}
      >
        Awaiting registered media asset: {asset.shotId} ({asset.mediaType})
      </div>
    );
  }

  const startOffset = asset.validFrameRange?.[0] ?? 0;
  const sourceFrame = startOffset + Math.max(0, localFrame);
  const corr = findTemporalCorrection(asset.temporalStabilization, sourceFrame);
  const dScale = corr?.usable ? corr.dScale : 1;
  const dx = corr?.usable ? corr.dx : 0;
  const dy = corr?.usable ? corr.dy : 0;

  const s = reg.scale * dScale * zoom;
  const left = apexX + (reg.apexX - apexX) * zoom - reg.apex[0] * s + dx * zoom;
  const top = apexY - reg.apex[1] * s + dy * zoom;
  const sharedStyle: React.CSSProperties = {
    position: 'absolute',
    left: 0,
    top: 0,
    width: reg.w,
    height: reg.h,
    transformOrigin: '0 0',
    transform: `translate(${left}px, ${top}px) scale(${s})`,
  };

  if (asset.mediaType === 'video') {
    const startFrom = asset.validFrameRange?.[0] ?? 0;
    const endAt = asset.validFrameRange?.[1] ?? undefined;
    return (
      <OffthreadVideo
        src={staticFile(reg.src)}
        startFrom={startFrom}
        endAt={endAt}
        muted
        pauseWhenBuffering
        style={{...sharedStyle, objectFit: 'fill'}}
      />
    );
  }

  if (asset.mediaType === 'sequence') {
    if (!asset.framePattern) {
      throw new Error(`Sequence asset ${asset.shotId} is missing framePattern`);
    }
    const seqSrc = formatSequencePath(asset.framePattern, sourceFrame);
    return <Img src={staticFile(seqSrc)} style={sharedStyle} />;
  }

  return <Img src={staticFile(reg.src)} style={sharedStyle} />;
};

// The registered scale and position hold across each cut.
export const Shot: React.FC<{slot: ShotSlot; frame: number; asset?: MediaAssetEntry; zoom?: number}> = ({
  slot,
  frame,
  asset,
  zoom = 1,
}) => {
  if (asset) {
    return (
      <MixedMediaShot
        asset={asset}
        frame={frame}
        localFrame={frame - slot.from}
        apexY={apexYAt(frame)}
        zoom={zoom}
      />
    );
  }

  const reg = registration[slot.id];
  const apexY = apexYAt(frame);
  if (!reg) {
    return (
      <div style={{position: 'absolute', top: '70%', width: '100%', textAlign: 'center', color: '#bbb', font: '24px system-ui'}}>
        Awaiting registered still: {slot.id}
      </div>
    );
  }
  const s = reg.scale * zoom;
  const apexX = W * config.apex.x;
  const left = apexX + (reg.apexX - apexX) * zoom - reg.apex[0] * s;
  const top = apexY - reg.apex[1] * s;
  return (
    <Img
      src={staticFile(reg.src)}
      style={{
        position: 'absolute',
        left: 0,
        top: 0,
        width: reg.w,
        height: reg.h,
        transformOrigin: '0 0',
        transform: `translate(${left}px, ${top}px) scale(${s})`,
      }}
    />
  );
};
