import React, {useId} from 'react';
import {interpolate} from 'remotion';
import {config, H, ShotSlot, W} from './data';
import {LATIN_SERIF, SERIF, useFontReady} from './fonts';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export type InscriptionRole = 'opening' | 'body' | 'reveal' | 'finale';

export interface ArcInscriptionProps {
  slot: ShotSlot;
  frame: number;
  apexY: number;
  zoom?: number;
  ink?: 'light' | 'dark';
}

interface RoleLayout {
  zhOffset: number;
  enOffset: number;
  zhSize: number;
  enSize: number;
  zhWeight: number;
  zhTracking: string;
  enTracking: string;
}

const ROLE_LAYOUTS: Record<InscriptionRole, RoleLayout> = {
  opening: {
    zhOffset: 104,
    enOffset: 62,
    zhSize: 68,
    enSize: 17,
    zhWeight: 700,
    zhTracking: '0.24em',
    enTracking: '0.40em',
  },
  body: {
    zhOffset: 76,
    enOffset: 48,
    zhSize: 34,
    enSize: 13,
    zhWeight: 600,
    zhTracking: '0.14em',
    enTracking: '0.22em',
  },
  reveal: {
    zhOffset: 102,
    enOffset: 64,
    zhSize: 52,
    enSize: 15,
    zhWeight: 600,
    zhTracking: '0.28em',
    enTracking: '0.36em',
  },
  finale: {
    zhOffset: 112,
    enOffset: 66,
    zhSize: 72,
    enSize: 18,
    zhWeight: 700,
    zhTracking: '0.20em',
    enTracking: '0.34em',
  },
};

function buildParallelArcPath(
  apexX: number,
  apexY: number,
  coeff: number,
  offsetAboveHorizonPx: number,
): string {
  const halfSpan = 880;
  const x1 = apexX - halfSpan;
  const x2 = apexX + halfSpan;
  const targetApexY = apexY - offsetAboveHorizonPx;
  const yEnd = targetApexY + coeff * halfSpan * halfSpan;
  const yc = 2 * targetApexY - yEnd;
  return `M ${x1.toFixed(2)} ${yEnd.toFixed(2)} Q ${apexX.toFixed(2)} ${yc.toFixed(2)} ${x2.toFixed(2)} ${yEnd.toFixed(2)}`;
}

/**
 * Centered bilingual inscription curving parallel to the 47%/14% shared horizon,
 * strictly above the horizon with >= 32px clearance at 1080p.
 */
export const ArcInscription: React.FC<ArcInscriptionProps> = ({
  slot,
  frame,
  apexY,
  zoom = 1,
  ink = slot.ink ?? 'light',
}) => {
  useFontReady();
  const uid = useId().replace(/:/g, '');
  const zhText = slot.inscriptionZh ?? slot.captionText ?? '';
  const enText = slot.inscriptionEn ?? '';
  if (!zhText && !enText) {
    return null;
  }

  const role: InscriptionRole = slot.inscriptionRole ?? (slot.role === 'open' ? 'opening' : slot.role === 'end' ? 'finale' : 'body');
  const layout = ROLE_LAYOUTS[role];
  const extraLift = slot.inscriptionLiftPx ?? 0;

  const dur = Math.max(slot.to - slot.from, 1);
  let opacity = 1;
  if (role === 'opening') {
    opacity =
      interpolate(frame, [slot.from, slot.from + 8], [0, 1], clamp) *
      interpolate(frame, [slot.to - 6, slot.to], [1, 0], clamp);
  } else if (role === 'reveal') {
    opacity =
      interpolate(frame, [slot.from + 4, slot.from + 16], [0, 1], clamp) *
      interpolate(frame, [slot.to - 10, slot.to], [1, 0], clamp);
  } else if (role === 'finale') {
    opacity = interpolate(frame, [slot.from + 6, slot.from + 22], [0, 1], clamp);
  } else {
    const fadeInEnd = Math.min(slot.from + 2, slot.from + Math.max(1, Math.floor(dur / 3)));
    opacity = interpolate(frame, [slot.from, fadeInEnd], [0.65, 1], clamp);
  }

  const apexX = W * config.apex.x;
  const sagittaPx = config.apex.sagitta * H;
  const coeff = sagittaPx / (W / 2) ** 2 / Math.max(zoom, 0.5);

  const zhPath = buildParallelArcPath(apexX, apexY, coeff, layout.zhOffset + extraLift);
  const enPath = buildParallelArcPath(apexX, apexY, coeff, layout.enOffset + extraLift);
  const zhPathId = `arc-zh-${uid}`;
  const enPathId = `arc-en-${uid}`;
  const shadowId = `arc-shadow-${uid}`;

  const color = ink === 'dark' ? config.text.darkInk : config.text.lightInk;
  const shadowColor = ink === 'dark' ? 'rgba(255,255,255,0.92)' : 'rgba(0,0,0,0.95)';
  const shadowOpacity = ink === 'dark' ? 0.78 : 0.88;

  // Gentle vertical settle (upward only, never dips closer to horizon below resting baseline)
  const liftY =
    role === 'opening' || role === 'reveal' || role === 'finale'
      ? interpolate(frame, [slot.from, slot.from + 12], [-8, 0], clamp)
      : 0;

  return (
    <svg
      width={W}
      height={H}
      viewBox={`0 0 ${W} ${H}`}
      style={{
        position: 'absolute',
        inset: 0,
        pointerEvents: 'none',
        opacity,
      }}
    >
      <defs>
        <path id={zhPathId} d={zhPath} />
        <path id={enPathId} d={enPath} />
        <filter id={shadowId} x="-10%" y="-25%" width="120%" height="150%">
          <feDropShadow dx="0" dy="2" stdDeviation="4.5" floodColor={shadowColor} floodOpacity={shadowOpacity} />
          <feDropShadow dx="0" dy="1" stdDeviation="1.6" floodColor={shadowColor} floodOpacity={shadowOpacity} />
        </filter>
      </defs>
      <g transform={`translate(0 ${liftY.toFixed(2)})`} filter={`url(#${shadowId})`}>
        {zhText ? (
          <text
            fill={color}
            fontFamily={SERIF}
            fontSize={layout.zhSize}
            fontWeight={layout.zhWeight}
            letterSpacing={layout.zhTracking}
            textAnchor="middle"
          >
            <textPath href={`#${zhPathId}`} startOffset="50%">
              {zhText}
            </textPath>
          </text>
        ) : null}
        {enText ? (
          <text
            fill={color}
            fillOpacity={0.86}
            fontFamily={LATIN_SERIF}
            fontSize={layout.enSize}
            fontWeight={500}
            letterSpacing={layout.enTracking}
            textAnchor="middle"
          >
            <textPath href={`#${enPathId}`} startOffset="50%">
              {enText}
            </textPath>
          </text>
        ) : null}
      </g>
    </svg>
  );
};

/**
 * Finale horizontal luminous arc sweep tracing the 47%/14% shared horizon across S36.
 */
export const ArcSweepOverlay: React.FC<{
  frame: number;
  startFrame: number;
  endFrame: number;
  apexY: number;
  zoom?: number;
}> = ({frame, startFrame, endFrame, apexY, zoom = 1}) => {
  const uid = useId().replace(/:/g, '');
  const apexX = W * config.apex.x;
  const coeff = (config.apex.sagitta * H) / (W / 2) ** 2 / Math.max(zoom, 0.5);
  const yL = apexY + coeff * (0 - apexX) ** 2;
  const yR = apexY + coeff * (W - apexX) ** 2;
  const yc = 2 * apexY - 0.5 * (yL + yR);
  const pathD = `M 0 ${yL.toFixed(2)} Q ${apexX.toFixed(2)} ${yc.toFixed(2)} ${W} ${yR.toFixed(2)}`;

  const progress = interpolate(frame, [startFrame, endFrame], [0, 1], clamp);
  const glowOpacity =
    interpolate(frame, [startFrame, startFrame + 14], [0, 0.92], clamp) *
    interpolate(frame, [endFrame - 10, endFrame + 8], [1, 0.38], clamp);
  const pathLen = 2020;
  const dashOffset = pathLen * (1 - progress);
  const gradId = `sweep-grad-${uid}`;
  const blurId = `sweep-blur-${uid}`;

  return (
    <svg
      width={W}
      height={H}
      viewBox={`0 0 ${W} ${H}`}
      style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}
    >
      <defs>
        <linearGradient id={gradId} x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#88cfff" stopOpacity="0.1" />
          <stop offset="35%" stopColor="#f5e6be" stopOpacity="0.95" />
          <stop offset="50%" stopColor="#ffffff" stopOpacity="1" />
          <stop offset="65%" stopColor="#f5c976" stopOpacity="0.95" />
          <stop offset="100%" stopColor="#88cfff" stopOpacity="0.1" />
        </linearGradient>
        <filter id={blurId} x="-5%" y="-20%" width="110%" height="140%">
          <feGaussianBlur stdDeviation="5" />
        </filter>
      </defs>
      <path
        d={pathD}
        fill="none"
        stroke={`url(#${gradId})`}
        strokeOpacity={glowOpacity * 0.65}
        strokeWidth={10}
        strokeDasharray={pathLen}
        strokeDashoffset={dashOffset}
        strokeLinecap="round"
        filter={`url(#${blurId})`}
      />
      <path
        d={pathD}
        fill="none"
        stroke={`url(#${gradId})`}
        strokeOpacity={glowOpacity}
        strokeWidth={2.6}
        strokeDasharray={pathLen}
        strokeDashoffset={dashOffset}
        strokeLinecap="round"
      />
    </svg>
  );
};
