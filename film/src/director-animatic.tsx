import React from 'react';
import {AbsoluteFill, Composition, interpolate, registerRoot, Sequence, useCurrentFrame} from 'remotion';
import {apexYAt, globalZoomAt} from './camera';
import {assetsById, config, H, ShotSlot, timeline, W} from './data';
import {EndCard} from './EndCard';
import {SERIF, useFontReady} from './fonts';
import {Headline} from './Headline';
import {Limb} from './Limb';
import {ProceduralHorizon, ProceduralVariant} from './ProceduralHorizon';
import {MixedMediaShot} from './Shot';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

const PlaceholderHorizonCard: React.FC<{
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
  const textColor = slot.ink === 'dark' ? '#151412' : '#f4f1ea';

  return (
    <AbsoluteFill style={{backgroundColor: skyHex}}>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{position: 'absolute', inset: 0}}>
        <path d={groundPath} fill={subjectHex} />
        <path d={horizonPath} fill="none" stroke="rgba(255,255,255,0.68)" strokeWidth={3} strokeDasharray="12 10" />
        {[0.25, 0.5, 0.75].map((rx) => (
          <line
            key={rx}
            x1={W * rx}
            y1={yAt(W * rx)}
            x2={W * rx}
            y2={H}
            stroke="rgba(255,255,255,0.08)"
            strokeWidth={1.5}
          />
        ))}
      </svg>
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 660,
          textAlign: 'center',
          color: '#f7f4ec',
          fontFamily: SERIF,
          textShadow: '0 2px 12px rgba(0,0,0,0.65)',
        }}
      >
        <div
          style={{
            display: 'inline-block',
            padding: '6px 18px',
            borderRadius: 6,
            backgroundColor: 'rgba(15, 18, 24, 0.72)',
            border: '1px solid rgba(255,255,255,0.28)',
            fontSize: 20,
            letterSpacing: '0.16em',
            fontFamily: 'system-ui, sans-serif',
            fontWeight: 700,
          }}
        >
          PLACEHOLDER · {slot.id} · {(slot.mediaType ?? 'still').toUpperCase()}
          {slot.batch ? ` · ${slot.batch}` : ''}
        </div>
        <div style={{marginTop: 18, fontSize: 44, fontWeight: 600, letterSpacing: '0.06em'}}>
          {slot.title ?? slot.id}
        </div>
        <div
          style={{
            marginTop: 10,
            fontSize: 22,
            color: 'rgba(247, 244, 236, 0.88)',
            fontFamily: 'system-ui, sans-serif',
          }}
        >
          物理圆弧载体：{slot.arcCarrier ?? '47% / 14% 共享圆弧'}
        </div>
      </div>
      <div
        style={{
          position: 'absolute',
          left: 36,
          top: 28,
          fontSize: 16,
          color: textColor,
          opacity: 0.7,
          fontFamily: 'system-ui, sans-serif',
        }}
      >
        SKY {skyHex} / SUBJECT {subjectHex}
      </div>
    </AbsoluteFill>
  );
};

const StatusChip: React.FC<{slot: ShotSlot; hasRealAsset: boolean}> = ({slot, hasRealAsset}) => {
  let label = 'PLACEHOLDER';
  let bg = 'rgba(180, 110, 28, 0.86)';
  if (slot.role === 'open' || slot.role === 'end') {
    label = slot.role === 'open' ? 'REAL PROCEDURAL OPEN' : 'PROCEDURAL ENDCARD (DRAFT)';
    bg = slot.role === 'open' ? 'rgba(27, 118, 75, 0.86)' : 'rgba(54, 96, 152, 0.86)';
  } else if (slot.assetId === 'P06') {
    label = 'REAL ASSET (P06) · CULTURAL_AUTHENTICITY_PENDING';
    bg = 'rgba(186, 114, 20, 0.90)';
  } else if (slot.assetId === 'P07') {
    label = 'REAL ASSET (P07) · UPDATED RULE · COMPLIANCE_PENDING';
    bg = 'rgba(166, 98, 24, 0.90)';
  } else if (slot.mediaType === 'procedural' && slot.assetStatus === 'DRAFT') {
    label = 'PROCEDURAL DRAFT';
    bg = 'rgba(54, 96, 152, 0.86)';
  } else if (hasRealAsset) {
    label = `REAL ${slot.mediaType?.toUpperCase() ?? 'ASSET'} (${slot.assetId}) · PASS`;
    bg = 'rgba(27, 118, 75, 0.88)';
  }

  return (
    <div
      style={{
        position: 'absolute',
        right: 28,
        top: 24,
        padding: '7px 14px',
        borderRadius: 6,
        backgroundColor: bg,
        color: '#ffffff',
        fontFamily: 'system-ui, sans-serif',
        fontSize: 16,
        fontWeight: 600,
        letterSpacing: '0.04em',
        boxShadow: '0 2px 10px rgba(0,0,0,0.35)',
      }}
    >
      {label}
    </div>
  );
};

const AnimaticStage: React.FC = () => {
  useFontReady();
  const frame = useCurrentFrame();
  const allShots = timeline.allShots ?? [];
  const activeSlot =
    allShots.find((s) => frame >= s.from && frame < s.to) ??
    allShots[allShots.length - 1];
  const shotIndex = Math.max(0, allShots.findIndex((s) => s.id === activeSlot.id));
  const {open, texts, end} = timeline;

  let scene: React.ReactNode = null;
  let headline: React.ReactNode = null;
  let hasRealAsset = false;

  if (frame < open.to) {
    scene = <Limb apexY={timeline.camera.openLimbApex * H} dawn={1} />;
    hasRealAsset = true;
  } else if (frame < end.from) {
    const zoom = globalZoomAt(frame);
    const apexY = apexYAt(frame);
    const asset = activeSlot.assetId ? assetsById[activeSlot.assetId] : undefined;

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
      hasRealAsset = true;
    } else if (asset && asset.registration) {
      hasRealAsset = true;
      const slicedAsset =
        asset.mediaType === 'video' && asset.validFrameRange
          ? {
              ...asset,
              validFrameRange: [
                asset.validFrameRange[0],
                Math.min(
                  asset.validFrameRange[1],
                  asset.validFrameRange[0] + (activeSlot.frames ?? activeSlot.to - activeSlot.from),
                ),
              ] as [number, number],
            }
          : asset;
      scene = (
        <Sequence from={activeSlot.from} durationInFrames={activeSlot.to - activeSlot.from}>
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
      scene = <PlaceholderHorizonCard slot={activeSlot} apexY={apexY} zoom={zoom} />;
    }

    const beatIndex = texts.findIndex((t) => frame >= t.from && frame < t.to);
    const beat = texts[beatIndex];
    if (beat) {
      const first = texts[0];
      const size = [config.text.sizeStart, 96, config.text.sizeEnd][beatIndex];
      const intro = interpolate(frame, [first.from, first.from + 7], [0, 1], clamp);
      const ink = asset?.registration?.ink ?? activeSlot.ink ?? 'light';
      headline = (
        <Headline
          beat={beat}
          frame={frame}
          apexY={apexY}
          size={size}
          ink={ink}
          intro={intro}
        />
      );
    }
  } else {
    scene = <EndCard frame={frame} />;
    hasRealAsset = true;
  }

  const timeSec = (frame / timeline.fps).toFixed(2);
  const durFrames = activeSlot.to - activeSlot.from;

  return (
    <AbsoluteFill style={{backgroundColor: '#0f1217', overflow: 'hidden'}}>
      {scene}
      {headline}
      <StatusChip slot={activeSlot} hasRealAsset={hasRealAsset} />
      <div
        style={{
          position: 'absolute',
          left: 28,
          bottom: 24,
          padding: '8px 16px',
          borderRadius: 6,
          backgroundColor: 'rgba(10, 14, 20, 0.78)',
          border: '1px solid rgba(255,255,255,0.18)',
          color: '#eef2f6',
          fontFamily: 'system-ui, sans-serif',
          fontSize: 17,
          display: 'flex',
          gap: 14,
          alignItems: 'center',
        }}
      >
        <strong>{activeSlot.id}</strong>
        <span>#{shotIndex + 1}/36</span>
        <span>ACT {activeSlot.act}</span>
        <span>
          f{String(frame).padStart(3, '0')}/720 ({timeSec}s)
        </span>
        <span>
          [{activeSlot.from},{activeSlot.to}) {durFrames}f
        </span>
        <span>{activeSlot.title}</span>
      </div>
    </AbsoluteFill>
  );
};

const DirectorAnimatic720: React.FC = () => {
  const scale = 1280 / W;
  return (
    <AbsoluteFill style={{backgroundColor: '#000', overflow: 'hidden'}}>
      <div
        style={{
          position: 'absolute',
          left: 0,
          top: 0,
          width: W,
          height: H,
          transformOrigin: '0 0',
          transform: `scale(${scale})`,
        }}
      >
        <AnimaticStage />
      </div>
    </AbsoluteFill>
  );
};

const TypographyPreview1080: React.FC = () => <AnimaticStage />;

const Root: React.FC = () => (
  <>
    <Composition
      id="DirectorAnimatic"
      component={DirectorAnimatic720}
      durationInFrames={timeline.durationInFrames}
      fps={timeline.fps}
      width={1280}
      height={720}
    />
    <Composition
      id="TypographyPreview1080"
      component={TypographyPreview1080}
      durationInFrames={timeline.durationInFrames}
      fps={timeline.fps}
      width={W}
      height={H}
    />
  </>
);

registerRoot(Root);
