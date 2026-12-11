import React from 'react';
import {AbsoluteFill, Composition, Img, registerRoot, staticFile, useCurrentFrame} from 'remotion';
import {ArcInscription} from './ArcInscription';
import {apexYAt, globalZoomAt} from './camera';
import {config, H, timeline, W} from './data';
import {ProceduralHorizon, ProceduralVariant} from './ProceduralHorizon';

interface MasterStill {
  registered: string;
  inscriptionLiftPx?: number;
  inscriptionZh?: string;
  inscriptionEn?: string;
  ink?: 'light' | 'dark';
}

type MasterProps = {
  shots: Record<string, MasterStill>;
  showInscriptions: boolean;
  stillFrame?: number;
  registeredView?: boolean;
  preflightPassed?: boolean;
};

export const StaticVisualMaster: React.FC<MasterProps> = ({
  shots, showInscriptions, stillFrame, registeredView = false, preflightPassed = false,
}) => {
  const actualFrame = useCurrentFrame();
  if (stillFrame === undefined && !preflightPassed) {
    throw new Error('The static master must pass preflight before full encoding');
  }
  const frame = stillFrame ?? actualFrame;
  const slot = timeline.allShots?.find((shot) => frame >= shot.from && frame < shot.to);
  if (!slot) throw new Error(`Missing static shot for frame ${frame}`);
  const image = shots[slot.id];
  if (!image?.registered) throw new Error(`Missing static master ${slot.id}`);
  const baseApexY = config.apex.yStart * H;
  const apexY = registeredView ? baseApexY : apexYAt(frame);
  const zoom = registeredView ? 1 : globalZoomAt(frame);
  const translateY = apexY - baseApexY;

  return (
    <AbsoluteFill style={{overflow: 'hidden', backgroundColor: '#0c1016'}}>
      {registeredView && slot.mediaType === 'procedural' ? (
        <ProceduralHorizon frame={frame - slot.from} apexY={apexY} zoom={zoom}
          variant={slot.proceduralVariant as ProceduralVariant} />
      ) : (
        <Img src={staticFile(image.registered)} style={{width: W, height: H, objectFit: 'contain',
          transformOrigin: `${config.apex.x * W}px ${baseApexY}px`,
          transform: `translateY(${translateY}px) scale(${zoom})`}} />
      )}
      {showInscriptions ? (
        <ArcInscription slot={{...slot, ...image}} frame={frame} apexY={apexY} zoom={zoom} ink={image.ink ?? slot.ink} />
      ) : null}
    </AbsoluteFill>
  );
};

const Root: React.FC = () => (
  <Composition id="StaticVisualMaster" component={StaticVisualMaster} defaultProps={{shots: {}, showInscriptions: true}}
    durationInFrames={timeline.durationInFrames} fps={timeline.fps} width={W} height={H} />
);

registerRoot(Root);
