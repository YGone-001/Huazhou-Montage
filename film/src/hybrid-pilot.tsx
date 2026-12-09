import React from 'react';
import {AbsoluteFill, Composition, interpolate, registerRoot, Sequence, useCurrentFrame} from 'remotion';
import {MediaAssetEntry, validateMediaAsset} from './assetRegistry';
import config from '../data/film.config.json';
import pilotRegistration from '../out/pilot-registration.json';
import {MixedMediaShot} from './Shot';

const {width, height} = config;
const FPS = 30;
const FRAMES_PER_SHOT = 24;
const TOTAL_SHOTS = 4;
const DURATION_IN_FRAMES = FRAMES_PER_SHOT * TOTAL_SHOTS; // 96 frames (3.200s)
const ZOOM_END = 1.028;
const APEX_Y = height * config.apex.yStart; // 507.6 px
const APEX_X = width * config.apex.x; // 960 px

export interface HybridPilotSpec {
  shots: MediaAssetEntry[];
}

function buildDefaultAssets(): MediaAssetEntry[] {
  const p01 = pilotRegistration.P01;
  const p04 = pilotRegistration.P04;
  return [
    {
      shotId: 'P01',
      title: '化橘红（静态）',
      mediaType: 'still',
      sourcePath: 'film/public/shots_raw/P01.png',
      sourceHash: '5458f61454295937982f83a55e662ef9943ec623b444fa1f6e0831839e9d1040',
      actualFormat: 'PNG',
      width: p01.w,
      height: p01.h,
      registration: {
        src: p01.src,
        w: p01.w,
        h: p01.h,
        apex: p01.apex as [number, number],
        scale: p01.scale,
        apexX: p01.apexX,
        ink: p01.ink as 'light' | 'dark',
      },
      culturalStatus: 'PASS',
      geometryStatus: 'PASS',
      visualStatus: 'PASS',
    },
    {
      shotId: 'P03_MOTION',
      title: '化州牛杂（Google Flow 动态素材）',
      mediaType: 'video',
      sourcePath: 'film/public/videos_raw/P03_motion.mp4',
      sourceHash: null,
      actualFormat: 'H264/MP4',
      width: 1920,
      height: 1080,
      fps: 30,
      durationSec: null,
      totalFrames: null,
      validFrameRange: [0, FRAMES_PER_SHOT],
      registration: {
        src: 'videos_raw/P03_motion.mp4',
        w: 1920,
        h: 1080,
        apex: [APEX_X, APEX_Y],
        scale: 1,
        apexX: APEX_X,
        ink: 'light',
      },
      culturalStatus: 'PASS',
      geometryStatus: 'PENDING_INPUT',
      visualStatus: 'PENDING_INPUT',
      notes: 'Requires verified Google Flow P03_motion.mp4 and TemporalHorizonLock output before final render.',
    },
    {
      shotId: 'P04',
      title: '化州香油鸡（静态）',
      mediaType: 'still',
      sourcePath: 'film/public/shots_raw/P04.png',
      sourceHash: 'a37f033a126b606675e386c2d133577a3ed942a3d6d7df0a2abc4003cd89c523',
      actualFormat: 'JPEG-in-.png',
      width: p04.w,
      height: p04.h,
      registration: {
        src: p04.src,
        w: p04.w,
        h: p04.h,
        apex: p04.apex as [number, number],
        scale: p04.scale,
        apexX: p04.apexX,
        ink: p04.ink as 'light' | 'dark',
      },
      culturalStatus: 'PASS',
      geometryStatus: 'PASS',
      visualStatus: 'PASS',
    },
    {
      shotId: 'PROC_JIANJIANG',
      title: '鉴江墨韵（程序化共享圆弧场景）',
      mediaType: 'procedural',
      sourcePath: null,
      sourceHash: null,
      actualFormat: 'PROCEDURAL_SVG',
      width: 1920,
      height: 1080,
      fps: 30,
      durationSec: FRAMES_PER_SHOT / FPS,
      totalFrames: FRAMES_PER_SHOT,
      validFrameRange: [0, FRAMES_PER_SHOT],
      registration: null,
      culturalStatus: 'PASS',
      geometryStatus: 'PASS',
      visualStatus: 'PASS',
      notes: 'Deterministic local SVG horizon scene generated from film.config.json 47%/14% parabola.',
    },
  ];
}

const HybridMediaPilot: React.FC<{spec?: HybridPilotSpec}> = ({spec}) => {
  const frame = useCurrentFrame();
  const assets = spec?.shots ?? buildDefaultAssets();
  const zoom = interpolate(frame, [0, DURATION_IN_FRAMES - 1], [1, ZOOM_END]);

  return (
    <AbsoluteFill style={{backgroundColor: '#000', overflow: 'hidden'}}>
      {assets.map((asset, idx) => {
        const errors = validateMediaAsset(asset);
        if (errors.length > 0) {
          throw new Error(`Invalid asset ${asset.shotId}: ${errors.join('; ')}`);
        }
        const from = idx * FRAMES_PER_SHOT;
        return (
          <Sequence key={asset.shotId} from={from} durationInFrames={FRAMES_PER_SHOT}>
            <MixedMediaShot
              asset={asset}
              frame={frame}
              localFrame={frame - from}
              apexY={APEX_Y}
              zoom={zoom}
            />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};

const Root: React.FC = () => (
  <Composition
    id="HybridMediaPilot"
    component={HybridMediaPilot}
    durationInFrames={DURATION_IN_FRAMES}
    fps={FPS}
    width={width}
    height={height}
    defaultProps={{spec: {shots: buildDefaultAssets()}}}
  />
);

registerRoot(Root);
