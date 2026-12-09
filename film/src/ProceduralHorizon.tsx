import React from 'react';
import {config, H, W} from './data';

interface ProceduralHorizonProps {
  frame: number;
  apexY: number;
  zoom?: number;
  apexX?: number;
  width?: number;
  height?: number;
  sagittaPx?: number;
}

/**
 * Deterministic SVG/CSS shared-horizon twilight river study ("鉴江墨韵").
 * Purely a function of timeline frame and global shared parabola parameters —
 * zero randomness and zero independent camera motion.
 */
export const ProceduralHorizon: React.FC<ProceduralHorizonProps> = ({
  frame,
  apexY,
  zoom = 1,
  apexX = W * config.apex.x,
  width = W,
  height = H,
  sagittaPx = config.apex.sagitta * H,
}) => {
  const coeff = sagittaPx / (width / 2) ** 2 / Math.max(zoom, 0.5);
  const yAt = (x: number) => apexY + coeff * (x - apexX) ** 2;

  const yLeft = yAt(0);
  const yRight = yAt(width);
  // Quadratic Bezier control point matching parabola y(x) = a*(x-ax)^2 + ay on [0, width]:
  // Midpoint at t=0.5 has y_mid = 0.25*y0 + 0.5*yc + 0.25*y1 -> yc = 2*apexY - 0.5*(yLeft + yRight)
  const yc = 2 * apexY - 0.5 * (yLeft + yRight);
  const horizonPath = `M 0 ${yLeft.toFixed(2)} Q ${apexX.toFixed(2)} ${yc.toFixed(2)} ${width} ${yRight.toFixed(2)}`;
  const waterFillPath = `${horizonPath} L ${width} ${height} L 0 ${height} Z`;

  // Deterministic subtle ink-wash & Jianjiang surface light drift (frames 0..23+ smooth).
  const phase = frame * 0.14;
  const ripples = [0, 1, 2, 3, 4].map((idx) => {
    const dy = 28 + idx * 44;
    const shift = Math.sin(phase + idx * 0.95) * 26;
    const spread = 240 + idx * 85;
    const rx1 = apexX - spread + shift;
    const rx2 = apexX + spread + shift;
    const ryLeft = yAt(rx1) + dy;
    const ryRight = yAt(rx2) + dy;
    const ryc = 2 * (apexY + dy) - 0.5 * (ryLeft + ryRight);
    const opacity = (0.34 - idx * 0.045) * (0.88 + 0.12 * Math.cos(phase + idx));
    return {
      key: idx,
      d: `M ${rx1.toFixed(1)} ${ryLeft.toFixed(1)} Q ${(apexX + shift * 0.6).toFixed(1)} ${ryc.toFixed(1)} ${rx2.toFixed(1)} ${ryRight.toFixed(1)}`,
      opacity: Math.max(0.08, opacity),
      strokeWidth: 2.2 - idx * 0.2,
    };
  });

  const mistDrift = Math.sin(phase * 0.7) * 18;

  return (
    <svg
      width={width}
      height={height}
      viewBox={`0 0 ${width} ${height}`}
      style={{position: 'absolute', inset: 0, display: 'block'}}
    >
      <defs>
        <linearGradient id="procSky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#0b111a" />
          <stop offset="68%" stopColor="#172334" />
          <stop offset="100%" stopColor="#2c3a48" />
        </linearGradient>
        <linearGradient id="procWater" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#354652" />
          <stop offset="22%" stopColor="#1b2630" />
          <stop offset="100%" stopColor="#090e14" />
        </linearGradient>
        <radialGradient id="procGlow" cx="50%" cy="46%" r="52%">
          <stop offset="0%" stopColor="#d9b174" stopOpacity="0.22" />
          <stop offset="55%" stopColor="#8a6c45" stopOpacity="0.08" />
          <stop offset="100%" stopColor="#0b111a" stopOpacity="0" />
        </radialGradient>
        <clipPath id="procBelowHorizon">
          <path d={waterFillPath} />
        </clipPath>
      </defs>

      <rect x={0} y={0} width={width} height={height} fill="url(#procSky)" />
      <ellipse
        cx={apexX + mistDrift}
        cy={apexY + 30}
        rx={620}
        ry={160}
        fill="url(#procGlow)"
      />

      <path d={waterFillPath} fill="url(#procWater)" />

      <g clipPath="url(#procBelowHorizon)">
        {ripples.map((r) => (
          <path
            key={r.key}
            d={r.d}
            fill="none"
            stroke="#e4c68e"
            strokeOpacity={r.opacity}
            strokeWidth={r.strokeWidth}
            strokeLinecap="round"
          />
        ))}
        <ellipse
          cx={apexX - mistDrift * 0.8}
          cy={apexY + 135}
          rx={380}
          ry={42}
          fill="#d7b377"
          fillOpacity={0.07 + 0.03 * Math.sin(phase)}
        />
      </g>

      <path
        d={horizonPath}
        fill="none"
        stroke="#d8c39d"
        strokeOpacity={0.55}
        strokeWidth={2.5}
      />
    </svg>
  );
};
