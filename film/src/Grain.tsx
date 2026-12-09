import {Img, random, staticFile} from 'remotion';
import {H, W} from './data';

const TILE = 720;

// Moving film grain plus a soft vignette; the grain also sits over the type so the
// title feels photographed, not overlaid.
export const Grain: React.FC<{frame: number; amount?: number}> = ({frame, amount = 0.16}) => {
  const ox = -Math.floor(random(`gx${frame}`) * TILE);
  const oy = -Math.floor(random(`gy${frame}`) * TILE);
  const src = staticFile(`grain/g${frame % 8}.png`);
  const tiles = [];
  for (let y = oy; y < H; y += TILE) {
    for (let x = ox; x < W; x += TILE) {
      tiles.push(
        <Img key={`${x}-${y}`} src={src} style={{position: 'absolute', left: x, top: y, width: TILE, height: TILE}} />,
      );
    }
  }
  return (
    <>
      <div style={{position: 'absolute', inset: 0, mixBlendMode: 'overlay', opacity: amount}}>{tiles}</div>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          background: 'radial-gradient(ellipse 75% 70% at 50% 48%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.32) 100%)',
        }}
      />
    </>
  );
};
