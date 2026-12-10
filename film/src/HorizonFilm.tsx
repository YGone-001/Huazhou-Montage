import {AbsoluteFill, Audio, staticFile, useCurrentFrame} from 'remotion';
import {timeline} from './data';
import {Grain} from './Grain';
import {PlanACore} from './PlanAStage';
import scoreInfo from '../data/score.json';

export const HorizonFilm: React.FC = () => {
  const frame = useCurrentFrame();

  return (
    <AbsoluteFill style={{backgroundColor: '#0c1016', overflow: 'hidden'}}>
      <PlanACore showInscriptions />
      <Grain frame={frame === timeline.durationInFrames - 1 ? 0 : frame} />
      {scoreInfo.file ? <Audio src={staticFile(scoreInfo.file)} /> : null}
    </AbsoluteFill>
  );
};
