import {ARC_RADIUS, W, H} from './data';

// Planet limb seen from orbit, drawn as concentric gradient rings around a far-away
// centre. `dawn` blends the night palette (cold blue airglow) into the sunrise
// palette (thin orange band), sampled from the reference film's bookends.
const LIMB_RADIUS = ARC_RADIUS;

// [distance above the limb in px @1080p, dawn colour, night colour]
const SKY: [number, string, string][] = [
  [0, '#ce4727', '#3d5866'],
  [10, '#cf642c', '#4f6d7c'],
  [32, '#d58f49', '#5f7d89'],
  [54, '#be8d64', '#67838e'],
  [80, '#ab8875', '#5d7a86'],
  [108, '#9b8681', '#4a6878'],
  [150, '#89848a', '#355466'],
  [180, '#7c848f', '#263f4e'],
  [215, '#6c8991', '#1b2c38'],
  [270, '#6a878f', '#151f28'],
  [315, '#678590', '#11171e'],
  [345, '#4a6f81', '#0f1318'],
  [390, '#304f63', '#0f1217'],
  [440, '#1c3343', '#0f1217'],
  [490, '#142431', '#0f1217'],
  [560, '#132029', '#0f1217'],
];
// [distance below the limb, dawn, night]
const GROUND: [number, string, string][] = [
  [1, '#3f1b1b', '#05080a'],
  [50, '#2c1e1e', '#0b0e11'],
  [140, '#1c191b', '#0d1013'],
  [400, '#161616', '#0e1114'],
];

const hex = (c: string) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
const mix = (a: string, b: string, t: number) => {
  const [x, y] = [hex(a), hex(b)];
  return `rgb(${x.map((v, i) => Math.round(v * t + y[i] * (1 - t))).join(',')})`;
};

export const Limb: React.FC<{apexY: number; dawn: number}> = ({apexY, dawn}) => {
  const k = H / 1080;
  const outer = LIMB_RADIUS + 700 * k;
  const cy = apexY + LIMB_RADIUS;
  const stops = [
    ...GROUND.slice()
      .reverse()
      .map(([d, a, b]) => [(LIMB_RADIUS - d * k) / outer, mix(a, b, dawn)] as const),
    ...SKY.map(([d, a, b]) => [(LIMB_RADIUS + d * k * 0.18) / outer, mix(a, b, dawn)] as const),
  ];
  return (
    <svg
      width={W}
      height={H}
      style={{position: 'absolute', inset: 0}}
    >
      <defs>
        <radialGradient id="limb" gradientUnits="userSpaceOnUse" cx={W / 2} cy={cy} r={outer}>
          <stop offset={0} stopColor={mix(GROUND[3][1], GROUND[3][2], dawn)} />
          {stops.map(([o, c], i) => (
            <stop key={i} offset={o} stopColor={c} />
          ))}
        </radialGradient>
      </defs>
      <rect width={W} height={H} fill="url(#limb)" />
    </svg>
  );
};
