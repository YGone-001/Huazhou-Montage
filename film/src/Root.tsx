import {Composition} from 'remotion';
import {HorizonFilm} from './HorizonFilm';
import {timeline} from './data';

export const Root: React.FC = () => (
  <Composition
    id="HorizonFilm"
    component={HorizonFilm}
    durationInFrames={timeline.durationInFrames}
    fps={timeline.fps}
    width={timeline.width}
    height={timeline.height}
  />
);
