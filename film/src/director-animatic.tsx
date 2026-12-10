import React from 'react';
import {AbsoluteFill, Composition, interpolate, registerRoot, Sequence, useCurrentFrame} from 'remotion';
import {apexYAt, globalZoomAt} from './camera';
import {assetsById, config, H, ShotSlot, timeline, W} from './data';
import {CaptionStyleVariant, CulturalCaption} from './CulturalCaption';
import {EndCard} from './EndCard';
import {SERIF, useFontReady} from './fonts';
import {Headline} from './Headline';
import {Limb} from './Limb';
import {PlanACore} from './PlanAStage';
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

const CleanPendingHorizonCard: React.FC<{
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

const AnimaticV2Core: React.FC<{
  showTitles: boolean;
  captionStyleVariant?: CaptionStyleVariant;
  isCandidatePreview?: boolean;
}> = ({showTitles, captionStyleVariant = 'styleA', isCandidatePreview = true}) => {
  useFontReady();
  const frame = useCurrentFrame();
  const allShots = timeline.allShots ?? [];
  const activeSlot =
    allShots.find((s) => frame >= s.from && frame < s.to) ??
    allShots[allShots.length - 1];
  const {open, texts, end} = timeline;

  let scene: React.ReactNode = null;
  let headline: React.ReactNode = null;
  let culturalCaption: React.ReactNode = null;

  if (frame < open.to) {
    scene = <Limb apexY={timeline.camera.openLimbApex * H} dawn={1} />;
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
    } else if (asset && asset.registration) {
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
      scene = <CleanPendingHorizonCard slot={activeSlot} apexY={apexY} zoom={zoom} />;
    }

    if (showTitles) {
      const ink = asset?.registration?.ink ?? activeSlot.ink ?? 'light';
      const beatIndex = texts.findIndex((t) => frame >= t.from && frame < t.to);
      const beat = texts[beatIndex];
      if (beat) {
        const first = texts[0];
        const sizeCandidates = [config.text.sizeStart, 96, 108, config.text.sizeEnd];
        const size = sizeCandidates[Math.min(beatIndex, sizeCandidates.length - 1)] ?? 96;
        const intro = interpolate(frame, [first.from, first.from + 7], [0, 1], clamp);
        headline = (
          <Headline
            beat={beat}
            frame={frame}
            apexY={apexY}
            size={size}
            ink={ink}
            intro={intro}
            styleVariant={captionStyleVariant}
          />
        );
      }

      if (activeSlot.captionText) {
        // Extend hold across adjacent merged slots with identical captionText
        const slotIdx = allShots.findIndex((s) => s.id === activeSlot.id);
        let runStart = activeSlot.from;
        let runEnd = activeSlot.to;
        for (let k = slotIdx - 1; k >= 0; k--) {
          if (allShots[k].captionText === activeSlot.captionText && allShots[k].captionTiming?.mergeWithNext) {
            runStart = allShots[k].from;
          } else {
            break;
          }
        }
        for (let k = slotIdx; k < allShots.length - 1; k++) {
          if (allShots[k].captionTiming?.mergeWithNext && allShots[k + 1].captionText === activeSlot.captionText) {
            runEnd = allShots[k + 1].to;
          } else {
            break;
          }
        }
        culturalCaption = (
          <CulturalCaption
            slot={activeSlot}
            frame={frame}
            runStart={runStart}
            runEnd={runEnd}
            ink={ink}
            styleVariant={captionStyleVariant}
            isCandidatePreview={isCandidatePreview}
          />
        );
      }
    }
  } else {
    scene = <EndCard frame={frame} hideText={!showTitles} />;
  }

  return (
    <AbsoluteFill style={{backgroundColor: '#0e1116', overflow: 'hidden'}}>
      {scene}
      {headline}
      {culturalCaption}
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

const DirectorAnimaticV2Clean720: React.FC = () => {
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
        <AnimaticV2Core showTitles />
      </div>
    </AbsoluteFill>
  );
};

const DirectorAnimaticV2Diag720: React.FC = () => {
  const frame = useCurrentFrame();
  const allShots = timeline.allShots ?? [];
  const activeSlot =
    allShots.find((s) => frame >= s.from && frame < s.to) ??
    allShots[allShots.length - 1];
  const shotIndex = Math.max(0, allShots.findIndex((s) => s.id === activeSlot.id));
  const asset = activeSlot.assetId ? assetsById[activeSlot.assetId] : undefined;

  let statusLabel = activeSlot.assetStatus ?? 'PENDING_INPUT';
  let badgeBg = '#b46e1c';
  if (activeSlot.assetId === 'P06') {
    statusLabel = 'P06 · CULTURAL_AUTHENTICITY_PENDING';
    badgeBg = '#ba7214';
  } else if (activeSlot.assetId === 'P07' || activeSlot.assetId === 'P07_V2_ENV') {
    statusLabel = `${activeSlot.assetId} · COMPLIANCE_PENDING`;
    badgeBg = '#9c5a18';
  } else if (activeSlot.role === 'open' || activeSlot.role === 'end') {
    statusLabel = activeSlot.role === 'open' ? 'REAL PROCEDURAL OPEN' : 'PROCEDURAL ENDCARD';
    badgeBg = '#246848';
  } else if (activeSlot.mediaType === 'procedural') {
    statusLabel = `PROCEDURAL · ${activeSlot.assetStatus ?? 'DRAFT'}`;
    badgeBg = '#366098';
  } else if (asset && asset.registration) {
    statusLabel = `REAL ${activeSlot.mediaType?.toUpperCase()} (${activeSlot.assetId}) · ${activeSlot.assetStatus ?? 'QUALIFIED'}`;
    badgeBg = activeSlot.assetStatus === 'PASS' ? '#1b764b' : '#2f6f8f';
  } else if (statusLabel === 'PARTIAL') {
    statusLabel = 'PARTIAL · GEOMETRY_DEFERRED';
    badgeBg = '#8f4a28';
  }

  const barH = 44;
  const viewH = 720 - barH;
  const viewW = Math.round((viewH * 16) / 9);
  const scale = viewW / W;
  const offsetX = Math.round((1280 - viewW) / 2);

  const apexX = W * config.apex.x;
  const apexY = config.apex.yStart * H;
  const coeff = (config.apex.sagitta * H) / (W / 2) ** 2;
  const yL = apexY + coeff * (0 - apexX) ** 2;
  const yR = apexY + coeff * (W - apexX) ** 2;
  const yc = 2 * apexY - 0.5 * (yL + yR);
  const arcPath = `M 0 ${yL.toFixed(1)} Q ${apexX.toFixed(1)} ${yc.toFixed(1)} ${W} ${yR.toFixed(1)}`;

  return (
    <AbsoluteFill style={{backgroundColor: '#0c0f14', overflow: 'hidden'}}>
      {/* External top diagnostic strip completely outside the 16:9 image viewport */}
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 0,
          height: barH,
          backgroundColor: '#161b24',
          borderBottom: '1px solid #2b3444',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 18px',
          color: '#eef2f6',
          fontFamily: 'system-ui, sans-serif',
          fontSize: 15,
        }}
      >
        <div style={{display: 'flex', gap: 12, alignItems: 'center'}}>
          <strong style={{color: '#82d8ff'}}>{activeSlot.id}</strong>
          <span>#{shotIndex + 1}/36</span>
          <span>ACT {activeSlot.act}</span>
          <span>
            f{String(frame).padStart(3, '0')}/720 ({(frame / timeline.fps).toFixed(2)}s)
          </span>
          <span>[{activeSlot.from},{activeSlot.to})</span>
          <span style={{color: '#cbd5e1'}}>{activeSlot.title}</span>
        </div>
        <div
          style={{
            padding: '4px 10px',
            borderRadius: 4,
            backgroundColor: badgeBg,
            color: '#fff',
            fontSize: 13,
            fontWeight: 700,
          }}
        >
          {statusLabel}
        </div>
      </div>

      <div
        style={{
          position: 'absolute',
          left: offsetX,
          top: barH,
          width: W,
          height: H,
          transformOrigin: '0 0',
          transform: `scale(${scale})`,
          overflow: 'hidden',
        }}
      >
        <AnimaticV2Core showTitles />
        <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>
          <path d={arcPath} fill="none" stroke="rgba(120, 240, 150, 0.75)" strokeWidth={2.5} strokeDasharray="10 8" />
        </svg>
      </div>
    </AbsoluteFill>
  );
};

const TypographyPreview1080: React.FC = () => <AnimaticStage />;
const CleanFilmPreview1080: React.FC = () => <AnimaticV2Core showTitles={false} />;
const TitledFilmPreview1080: React.FC<{styleVariant?: CaptionStyleVariant}> = ({styleVariant = 'styleA'}) => (
  <AnimaticV2Core showTitles captionStyleVariant={styleVariant} />
);

const DirectorAnimaticV3Clean1080: React.FC = () => <PlanACore showInscriptions />;
const PlanACleanStill1080: React.FC = () => <PlanACore showInscriptions={false} />;
const PlanAInscribedStill1080: React.FC = () => <PlanACore showInscriptions />;

const DirectorAnimaticV3Diag1140: React.FC = () => {
  const frame = useCurrentFrame();
  const allShots = timeline.allShots ?? [];
  const activeSlot =
    allShots.find((s) => frame >= s.from && frame < s.to) ??
    allShots[allShots.length - 1];
  const shotIndex = Math.max(0, allShots.findIndex((s) => s.id === activeSlot.id));
  const asset = activeSlot.assetId ? assetsById[activeSlot.assetId] : undefined;

  let statusLabel = activeSlot.assetStatus ?? 'PENDING_INPUT';
  let badgeBg = '#b46e1c';
  if (activeSlot.mediaType === 'procedural') {
    statusLabel = `PROCEDURAL (${activeSlot.proceduralVariant ?? 'study'}) · PASS`;
    badgeBg = '#2c68a8';
  } else if (asset && asset.registration) {
    statusLabel = `REAL ${activeSlot.mediaType?.toUpperCase()} (${activeSlot.assetId}) · ${activeSlot.assetStatus ?? 'READY'}`;
    badgeBg = activeSlot.assetStatus === 'PASS' ? '#1b764b' : '#2f6f8f';
  } else if (activeSlot.batch) {
    statusLabel = `PENDING · ${activeSlot.batch}`;
    badgeBg = '#9a581c';
  }

  const barH = 60;
  const apexX = W * config.apex.x;
  const apexY = config.apex.yStart * H;
  const coeff = (config.apex.sagitta * H) / (W / 2) ** 2;
  const yL = apexY + coeff * (0 - apexX) ** 2;
  const yR = apexY + coeff * (W - apexX) ** 2;
  const yc = 2 * apexY - 0.5 * (yL + yR);
  const arcPath = `M 0 ${yL.toFixed(1)} Q ${apexX.toFixed(1)} ${yc.toFixed(1)} ${W} ${yR.toFixed(1)}`;

  return (
    <AbsoluteFill style={{backgroundColor: '#0c0f14', overflow: 'hidden'}}>
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 0,
          height: barH,
          backgroundColor: '#161b24',
          borderBottom: '1px solid #2b3444',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 28px',
          color: '#eef2f6',
          fontFamily: 'system-ui, sans-serif',
          fontSize: 20,
        }}
      >
        <div style={{display: 'flex', gap: 18, alignItems: 'center'}}>
          <strong style={{color: '#82d8ff'}}>{activeSlot.id}</strong>
          <span>#{shotIndex + 1}/36</span>
          <span>ACT {activeSlot.act}</span>
          <span>
            f{String(frame).padStart(3, '0')}/720 ({(frame / timeline.fps).toFixed(2)}s)
          </span>
          <span>
            [{activeSlot.from},{activeSlot.to}) {activeSlot.frames ?? activeSlot.to - activeSlot.from}f
          </span>
          <span style={{color: '#cbd5e1'}}>{activeSlot.inscriptionZh ?? activeSlot.title}</span>
        </div>
        <div
          style={{
            padding: '6px 14px',
            borderRadius: 6,
            backgroundColor: badgeBg,
            color: '#fff',
            fontSize: 16,
            fontWeight: 700,
          }}
        >
          {statusLabel}
        </div>
      </div>

      <div style={{position: 'absolute', left: 0, top: barH, width: W, height: H, overflow: 'hidden'}}>
        <PlanACore showInscriptions />
        <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>
          <path d={arcPath} fill="none" stroke="rgba(120, 240, 150, 0.78)" strokeWidth={2.5} strokeDasharray="10 8" />
        </svg>
      </div>
    </AbsoluteFill>
  );
};

const Root: React.FC = () => (
  <>
    <Composition
      id="DirectorAnimaticV3"
      component={DirectorAnimaticV3Clean1080}
      durationInFrames={timeline.durationInFrames}
      fps={timeline.fps}
      width={W}
      height={H}
    />
    <Composition
      id="DirectorAnimaticV3Diagnostic"
      component={DirectorAnimaticV3Diag1140}
      durationInFrames={timeline.durationInFrames}
      fps={timeline.fps}
      width={W}
      height={H + 60}
    />
    <Composition
      id="PlanACleanStill1080"
      component={PlanACleanStill1080}
      durationInFrames={timeline.durationInFrames}
      fps={timeline.fps}
      width={W}
      height={H}
    />
    <Composition
      id="PlanAInscribedStill1080"
      component={PlanAInscribedStill1080}
      durationInFrames={timeline.durationInFrames}
      fps={timeline.fps}
      width={W}
      height={H}
    />
    <Composition
      id="DirectorAnimatic"
      component={DirectorAnimatic720}
      durationInFrames={timeline.durationInFrames}
      fps={timeline.fps}
      width={1280}
      height={720}
    />
    <Composition
      id="DirectorAnimaticV2"
      component={DirectorAnimaticV2Clean720}
      durationInFrames={timeline.durationInFrames}
      fps={timeline.fps}
      width={1280}
      height={720}
    />
    <Composition
      id="DirectorAnimaticV2Diagnostic"
      component={DirectorAnimaticV2Diag720}
      durationInFrames={timeline.durationInFrames}
      fps={timeline.fps}
      width={1280}
      height={720}
    />
    <Composition
      id="CleanFilmPreview1080"
      component={CleanFilmPreview1080}
      durationInFrames={timeline.durationInFrames}
      fps={timeline.fps}
      width={W}
      height={H}
    />
    <Composition
      id="TitledFilmPreview1080"
      component={TitledFilmPreview1080}
      durationInFrames={timeline.durationInFrames}
      fps={timeline.fps}
      width={W}
      height={H}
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
