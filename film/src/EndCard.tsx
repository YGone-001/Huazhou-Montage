import {Easing, interpolate} from 'remotion';
import {config, H, timeline} from './data';
import {LATIN_SERIF, SERIF, SERIF_WEIGHT, useFontReady} from './fonts';
import {Limb} from './Limb';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export const EndCard: React.FC<{frame: number; hideText?: boolean}> = ({frame, hideText = false}) => {
  useFontReady();
  const {beats: [tagline, lockup], tilt, limbApexStart, limbApexEnd} = timeline.end;
  const returnToDawn = interpolate(frame, [tilt.from, tilt.to], [0, 1], {
    ...clamp,
    easing: Easing.inOut(Easing.sin),
  });
  const limbY = interpolate(returnToDawn, [0, 1], [limbApexStart, limbApexEnd]) * H;
  // The timeline overlaps the start of the closing move with 45% of its duration.
  const fadeStart = tilt.from + Math.round(0.45 * (tilt.to - tilt.from));
  const opacity =
    interpolate(frame, [lockup.from - 1, lockup.from + 5], [0, 1], clamp) *
    interpolate(frame, [fadeStart, tilt.to], [1, 0], clamp);

  return (
    <>
      <Limb apexY={limbY} dawn={0.76 + 0.24 * returnToDawn} />
      {!hideText && opacity > 0 && (
        <div
          lang="zh-CN"
          style={{
            position: 'absolute',
            inset: 0,
            textAlign: 'center',
            color: config.text.lightInk,
            fontFamily: SERIF,
            fontWeight: SERIF_WEIGHT,
            lineHeight: 1,
            textShadow: '0 0 24px rgba(0,0,0,0.4)',
            opacity,
          }}
        >
          <div style={{position: 'absolute', inset: '148px 0 auto', transform: 'translateY(-50%)', fontSize: 112}}>
            {lockup.text}
          </div>
          <div style={{position: 'absolute', inset: '253px 0 auto', transform: 'translateY(-50%)', fontSize: 46}}>
            {config.title}
          </div>
          <div lang="en" style={{position: 'absolute', inset: '325px 0 auto', transform: 'translateY(-50%)', fontFamily: LATIN_SERIF, fontSize: 28, letterSpacing: '0.08em'}}>
            HUAZHOU — A WORLD WITHIN
          </div>
          <div style={{position: 'absolute', inset: '405px 0 auto', transform: 'translateY(-50%)', fontSize: 40}}>
            {tagline.text}
          </div>
        </div>
      )}
    </>
  );
};
