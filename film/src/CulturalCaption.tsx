import React from 'react';
import {interpolate} from 'remotion';
import {config, H, ShotSlot, W} from './data';
import {KAI_FONT, SERIF, useFontReady} from './fonts';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export type CaptionStyleVariant = 'styleA' | 'styleB';

export interface CulturalCaptionProps {
  slot: ShotSlot;
  frame: number;
  runStart?: number;
  runEnd?: number;
  ink?: 'light' | 'dark';
  styleVariant?: CaptionStyleVariant;
  isCandidatePreview?: boolean;
}

/**
 * Layer A: Top-right per-shot cultural identity label (inspired by documentary cultural pacing).
 * Renders cleanly in LXGW WenKai in the upper-right safe margin (5% W from right, ~7.8% H from top),
 * strictly above the 47%/14% shared horizon with zero collision with Layer B chapter headlines.
 */
export const CulturalCaption: React.FC<CulturalCaptionProps> = ({
  slot,
  frame,
  runStart = slot.from,
  runEnd = slot.to,
  ink = slot.ink ?? 'light',
  styleVariant = 'styleA',
  isCandidatePreview = true,
}) => {
  useFontReady();

  const visibility = slot.captionVisibility ?? 'always';
  if (visibility === 'hidden') {
    return null;
  }
  if (visibility === 'candidate_animatic_only' && !isCandidatePreview) {
    return null;
  }

  const label =
    slot.captionText ??
    (slot.locality && slot.culturalName ? `${slot.locality} · ${slot.culturalName}` : '');
  if (!label) {
    return null;
  }

  const fadeIn = slot.captionTiming?.fadeInFrames ?? 4;
  const fadeOut = slot.captionTiming?.fadeOutFrames ?? 3;
  const dur = Math.max(runEnd - runStart, 1);
  const effectiveIn = Math.min(fadeIn, Math.max(1, Math.floor(dur / 3)));
  const effectiveOut = Math.min(fadeOut, Math.max(1, Math.floor(dur / 3)));
  const opacity =
    interpolate(frame, [runStart, runStart + effectiveIn], [0, 1], clamp) *
    interpolate(frame, [runEnd - effectiveOut, runEnd], [1, 0], clamp);

  const color = ink === 'dark' ? config.text.darkInk : config.text.lightInk;
  const shadow =
    ink === 'dark'
      ? '0 1px 4px rgba(255,255,255,0.78), 0 2px 12px rgba(255,255,255,0.58)'
      : '0 1px 4px rgba(0,0,0,0.88), 0 3px 14px rgba(0,0,0,0.72), 0 6px 24px rgba(0,0,0,0.45)';

  const rightMargin = Math.round(W * 0.05); // 5% W = 96px
  const topMargin = styleVariant === 'styleA' ? Math.round(H * 0.075) : Math.round(H * 0.08); // 81-86px

  if (styleVariant === 'styleB') {
    const parts = label.split('·').map((s) => s.trim());
    const hasDot = parts.length === 2;
    return (
      <div
        lang="zh-CN"
        style={{
          position: 'absolute',
          right: rightMargin,
          top: topMargin,
          display: 'flex',
          alignItems: 'center',
          gap: 12,
          opacity,
          color,
          textShadow: shadow,
          pointerEvents: 'none',
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'baseline',
            gap: 10,
            textAlign: 'right',
            lineHeight: 1.15,
          }}
        >
          {hasDot ? (
            <>
              <span
                style={{
                  fontFamily: SERIF,
                  fontSize: 32,
                  fontWeight: 500,
                  letterSpacing: '0.14em',
                  opacity: 0.9,
                }}
              >
                {parts[0]}
              </span>
              <span style={{fontFamily: KAI_FONT, fontSize: 34, opacity: 0.72}}>·</span>
              <span
                style={{
                  fontFamily: KAI_FONT,
                  fontSize: 42,
                  fontWeight: 400,
                  letterSpacing: '0.1em',
                }}
              >
                {parts[1]}
              </span>
            </>
          ) : (
            <span
              style={{
                fontFamily: KAI_FONT,
                fontSize: 42,
                fontWeight: 400,
                letterSpacing: '0.1em',
              }}
            >
              {label}
            </span>
          )}
        </div>
        <div
          style={{
            width: 3,
            height: 36,
            borderRadius: 2,
            backgroundColor: color,
            opacity: 0.72,
            boxShadow: shadow,
          }}
        />
      </div>
    );
  }

  // styleA: Restrained single-line LXGW WenKai right-aligned documentary stamp
  return (
    <div
      lang="zh-CN"
      style={{
        position: 'absolute',
        right: rightMargin,
        top: topMargin,
        textAlign: 'right',
        fontFamily: KAI_FONT,
        fontSize: 40,
        fontWeight: 400,
        letterSpacing: '0.1em',
        lineHeight: 1.2,
        color,
        textShadow: shadow,
        opacity,
        pointerEvents: 'none',
      }}
    >
      {label}
    </div>
  );
};
