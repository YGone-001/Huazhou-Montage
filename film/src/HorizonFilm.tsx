import {AbsoluteFill, Audio, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {apexYAt, globalZoomAt} from './camera';
import {assetsById, config, H, registration, timeline} from './data';
import {EndCard} from './EndCard';
import {Grain} from './Grain';
import {Headline} from './Headline';
import {Limb} from './Limb';
import {Shot} from './Shot';
import scoreInfo from '../data/score.json';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export const HorizonFilm: React.FC = () => {
  const frame = useCurrentFrame();
  const {open, shots, texts, end} = timeline;

  let scene: React.ReactNode;
  let headline: React.ReactNode = null;
  if (frame < open.to) {
    scene = <Limb apexY={timeline.camera.openLimbApex * H} dawn={1} />;
  } else if (frame < end.from) {
    const slot = shots.find((s) => frame >= s.from && frame < s.to)!;
    const asset = (slot.assetId && assetsById[slot.assetId]) || assetsById[slot.id];
    const zoom = globalZoomAt(frame);
    scene = <Shot slot={slot} frame={frame} asset={asset} zoom={zoom} />;
    const beatIndex = texts.findIndex((t) => frame >= t.from && frame < t.to);
    const beat = texts[beatIndex];
    if (beat) {
      const first = texts[0];
      const size = [config.text.sizeStart, 96, config.text.sizeEnd][beatIndex];
      const intro = interpolate(frame, [first.from, first.from + 7], [0, 1], clamp);
      const ink = asset?.registration?.ink ?? registration[slot.id]?.ink ?? slot.ink ?? 'light';
      headline = (
        <Headline
          beat={beat}
          frame={frame}
          apexY={apexYAt(frame)}
          size={size}
          ink={ink}
          intro={intro}
        />
      );
    }
  } else {
    scene = <EndCard frame={frame} />;
  }

  return (
    <AbsoluteFill style={{backgroundColor: '#0f1217', overflow: 'hidden'}}>
      {scene}
      {headline}
      <Grain frame={frame === timeline.durationInFrames - 1 ? 0 : frame} />
      {scoreInfo.file ? <Audio src={staticFile(scoreInfo.file)} /> : null}
    </AbsoluteFill>
  );
};
