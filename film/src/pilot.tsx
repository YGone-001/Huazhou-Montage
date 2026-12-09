import {AbsoluteFill, Composition, Img, interpolate, registerRoot, staticFile, useCurrentFrame} from 'remotion';
import config from '../data/film.config.json';
import spec from '../data/pilot-shotlist.json';
import registration from '../out/pilot-registration.json';

const {width, height, apex} = config;
const {shots, framesPerShot, fps, zoomEnd} = spec;
const durationInFrames = shots.length * framesPerShot;
const pivot = {x: width * apex.x, y: height * apex.yStart};

const SevenIconsPilot: React.FC = () => {
  const frame = useCurrentFrame();
  const {id} = shots[Math.floor(frame / framesPerShot)];
  const shot = registration[id as keyof typeof registration];
  if (!shot) {
    throw new Error(`Missing pilot registration for ${id}. Run scripts/register_pilot.py first.`);
  }

  const zoom = interpolate(frame, [0, durationInFrames - 1], [1, zoomEnd]);
  const scale = shot.scale * zoom;
  const left = pivot.x + (shot.apexX - pivot.x) * zoom - shot.apex[0] * scale;
  const top = pivot.y - shot.apex[1] * scale;
  return (
    <AbsoluteFill style={{backgroundColor: '#000', overflow: 'hidden'}}>
      <Img key={id} src={staticFile(shot.src)} style={{
        position: 'absolute',
        left: 0,
        top: 0,
        width: shot.w,
        height: shot.h,
        transformOrigin: '0 0',
        transform: `translate(${left}px, ${top}px) scale(${scale})`,
      }} />
    </AbsoluteFill>
  );
};

const Root: React.FC = () => (
  <Composition id="SevenIconsPilot" component={SevenIconsPilot} {...{width, height, fps, durationInFrames}} />
);

registerRoot(Root);
