import {Easing, interpolate} from 'remotion';
import {ARC_RADIUS, config, H, TextBeat, W} from './data';
import {advance, SERIF, SERIF_WEIGHT, useFontReady} from './fonts';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

// The morph target must be the source with letters inserted in one place.
const splitInsertion = (from: string, to: string) => {
  let i = 0;
  while (i < from.length && from[i] === to[i]) i++;
  let j = 0;
  while (j < from.length - i && from[from.length - 1 - j] === to[to.length - 1 - j]) j++;
  return {head: to.slice(0, i), inserted: to.slice(i, to.length - j), tail: to.slice(to.length - j)};
};

// Shared-horizon title: set on a circle concentric with the registered arc, so the
// words sit on every world the same way. Ink flips light/dark with the sky.
export const Headline: React.FC<{
  beat: TextBeat;
  frame: number;
  apexY: number;
  size: number;
  ink: 'light' | 'dark';
  intro: number; // 0..1 focus-pull on the very first appearance
  styleVariant?: 'styleA' | 'styleB';
}> = ({beat, frame, apexY, size, ink, intro, styleVariant = 'styleA'}) => {
  useFontReady();
  const color = ink === 'dark' ? config.text.darkInk : config.text.lightInk;
  const halo = ink === 'dark' ? 'rgba(255,255,255,0.58)' : 'rgba(6,10,16,0.74)';
  const tightHalo = ink === 'dark' ? 'rgba(255,255,255,0.38)' : 'rgba(0,0,0,0.60)';
  // Clearance (0.062*H = 66.96px) guarantees 90-118px glyphs + drop-shadow remain >= 32px above the arc at 1080p.
  const clearanceFrac = styleVariant === 'styleB' ? 0.065 : 0.062;
  const r = ARC_RADIUS + Math.max(config.text.gapAboveApex, clearanceFrac) * H;
  const cx = W / 2;
  const cy = apexY + ARC_RADIUS; // same centre as the horizon arc
  const t = 0.5;
  const d = `M ${cx - r * Math.sin(t)} ${cy - r * Math.cos(t)} A ${r} ${r} 0 0 1 ${cx + r * Math.sin(t)} ${cy - r * Math.cos(t)}`;
  const effectiveSize = styleVariant === 'styleB' ? Math.round(size * 1.06) : size;
  const weight = styleVariant === 'styleB' ? 550 : SERIF_WEIGHT;

  let content: React.ReactNode = beat.text;
  if (beat.morph) {
    // e.g. "a word" -> "a world": the inserted letters grow in and push the rest aside.
    const {head, inserted, tail} = splitInsertion(beat.morph.from, beat.text);
    const p = interpolate(frame, [beat.morph.start, beat.morph.start + beat.morph.frames], [0, 1], {
      ...clamp,
      easing: Easing.bezier(0.2, 0.7, 0.2, 1),
    });
    const adv = advance(inserted, effectiveSize);
    const per = inserted.length ? adv / inserted.length : 0;
    content = (
      <>
        {head}
        <tspan opacity={p} letterSpacing={-(1 - p) * per} dy={(1 - p) * effectiveSize * 0.12}>
          {inserted}
        </tspan>
        <tspan dy={-(1 - p) * effectiveSize * 0.12}>{tail}</tspan>
      </>
    );
  }
  const blur = (1 - intro) * 1.5;
  return (
    <svg
      width={W}
      height={H}
      style={{
        position: 'absolute',
        inset: 0,
        filter: `blur(${blur}px) drop-shadow(0 1px 4px ${tightHalo}) drop-shadow(0 2px 10px ${halo})`,
      }}
    >
      <defs>
        <path id="headline-arc" d={d} />
      </defs>
      <text
        xmlLang="zh-CN"
        fill={color}
        fontFamily={SERIF}
        fontSize={effectiveSize}
        style={{fontWeight: weight, letterSpacing: '0.12em'}}
      >
        <textPath href="#headline-arc" startOffset="50%" textAnchor="middle">
          {content}
        </textPath>
      </text>
    </svg>
  );
};
