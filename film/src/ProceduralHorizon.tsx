import React from 'react';
import {config, H, W} from './data';

export type ProceduralVariant = 'jianjiang' | 'citrus_veins' | 'confluence_ink' | 'city_dawn';

interface ProceduralHorizonProps {
  frame: number;
  apexY: number;
  zoom?: number;
  apexX?: number;
  width?: number;
  height?: number;
  sagittaPx?: number;
  variant?: ProceduralVariant;
}

/**
 * Deterministic SVG shared-horizon studies anchored to the 47%/14% parabola.
 * Purely a function of timeline frame and global camera parameters — zero randomness.
 */
export const ProceduralHorizon: React.FC<ProceduralHorizonProps> = ({
  frame,
  apexY,
  zoom = 1,
  apexX = W * config.apex.x,
  width = W,
  height = H,
  sagittaPx = config.apex.sagitta * H,
  variant = 'jianjiang',
}) => {
  const coeff = sagittaPx / (width / 2) ** 2 / Math.max(zoom, 0.5);
  const yAt = (x: number) => apexY + coeff * (x - apexX) ** 2;

  const yLeft = yAt(0);
  const yRight = yAt(width);
  // Quadratic Bezier control point matching parabola y(x) = a*(x-ax)^2 + ay on [0, width]:
  const yc = 2 * apexY - 0.5 * (yLeft + yRight);
  const horizonPath = `M 0 ${yLeft.toFixed(2)} Q ${apexX.toFixed(2)} ${yc.toFixed(2)} ${width} ${yRight.toFixed(2)}`;
  const groundFillPath = `${horizonPath} L ${width} ${height} L 0 ${height} Z`;

  if (variant === 'citrus_veins') {
    const phase = frame * 0.18;
    const ribs = [-3, -2, -1, 0, 1, 2, 3].map((k) => {
      const spread = 175 * k;
      const x1 = apexX + spread * 0.65;
      const x2 = apexX + spread * 1.45;
      const y1 = yAt(x1) + 40;
      const y2 = height + 40;
      const cx = apexX + spread * 0.95 + Math.sin(phase + k) * 14;
      const cy = apexY + 260;
      return {key: k, d: `M ${x1.toFixed(1)} ${y1.toFixed(1)} Q ${cx.toFixed(1)} ${cy.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`, opacity: 0.25 + 0.08 * Math.cos(phase + k)};
    });
    return (
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{position: 'absolute', inset: 0, display: 'block'}}>
        <defs>
          <linearGradient id="citrusSky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#efe7d4" />
            <stop offset="100%" stopColor="#dfd2b6" />
          </linearGradient>
          <linearGradient id="citrusBody" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#264336" />
            <stop offset="55%" stopColor="#1b3227" />
            <stop offset="100%" stopColor="#101f18" />
          </linearGradient>
          <clipPath id="citrusClip"><path d={groundFillPath} /></clipPath>
        </defs>
        <rect x={0} y={0} width={width} height={height} fill="url(#citrusSky)" />
        <path d={groundFillPath} fill="url(#citrusBody)" />
        <g clipPath="url(#citrusClip)">
          {ribs.map((r) => (
            <path key={r.key} d={r.d} fill="none" stroke="#d5aa5c" strokeOpacity={r.opacity} strokeWidth={2.5} strokeLinecap="round" />
          ))}
        </g>
        <path d={horizonPath} fill="none" stroke="#c89e52" strokeOpacity={0.65} strokeWidth={3} />
      </svg>
    );
  }

  if (variant === 'confluence_ink') {
    const phase = frame * 0.22;
    const band = (dy: number, stroke: string, op: number) => {
      const yL = yLeft + dy;
      const yR = yRight + dy;
      const yC = 2 * (apexY + dy) - 0.5 * (yL + yR);
      return <path d={`M 0 ${yL.toFixed(1)} Q ${(apexX + Math.sin(phase) * 18).toFixed(1)} ${yC.toFixed(1)} ${width} ${yR.toFixed(1)}`} fill="none" stroke={stroke} strokeOpacity={op} strokeWidth={3} />;
    };
    return (
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{position: 'absolute', inset: 0, display: 'block'}}>
        <defs>
          <linearGradient id="confSky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#14222c" />
            <stop offset="100%" stopColor="#263c4a" />
          </linearGradient>
          <linearGradient id="confGround" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#c9b38c" />
            <stop offset="32%" stopColor="#6a5e4b" />
            <stop offset="100%" stopColor="#1c272d" />
          </linearGradient>
          <clipPath id="confClip"><path d={groundFillPath} /></clipPath>
        </defs>
        <rect x={0} y={0} width={width} height={height} fill="url(#confSky)" />
        <path d={groundFillPath} fill="url(#confGround)" />
        <g clipPath="url(#confClip)">
          {band(56, '#27424f', 0.55)}
          {band(115, '#e7d6b3', 0.4)}
          {band(185, '#1e3540', 0.65)}
        </g>
        <path d={horizonPath} fill="none" stroke="#e2cfab" strokeOpacity={0.7} strokeWidth={2.5} />
      </svg>
    );
  }

  if (variant === 'city_dawn') {
    const phase = frame * 0.25;
    return (
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{position: 'absolute', inset: 0, display: 'block'}}>
        <defs>
          <linearGradient id="dawnSky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#0f151e" />
            <stop offset="72%" stopColor="#182534" />
            <stop offset="100%" stopColor="#353f49" />
          </linearGradient>
          <linearGradient id="dawnGround" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#46221f" />
            <stop offset="35%" stopColor="#26191a" />
            <stop offset="100%" stopColor="#121417" />
          </linearGradient>
          <clipPath id="dawnClip"><path d={groundFillPath} /></clipPath>
        </defs>
        <rect x={0} y={0} width={width} height={height} fill="url(#dawnSky)" />
        <path d={groundFillPath} fill="url(#dawnGround)" />
        <g clipPath="url(#dawnClip)">
          {[-4, -3, -2, -1, 0, 1, 2, 3, 4].map((idx) => {
            const lx = apexX + idx * 140;
            const ly = yAt(lx) + 38 + (Math.abs(idx) % 2) * 16;
            const op = 0.45 + 0.15 * Math.sin(phase + idx);
            return <circle key={idx} cx={lx} cy={ly} r={4} fill="#f0b666" fillOpacity={op} />;
          })}
        </g>
        <path d={horizonPath} fill="none" stroke="#d95f32" strokeOpacity={0.85} strokeWidth={3.5} />
      </svg>
    );
  }

  // Default: 'jianjiang' (exact original PROC_JIANJIANG twilight river study, zero pixel drift)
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
          <path d={groundFillPath} />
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

      <path d={groundFillPath} fill="url(#procWater)" />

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
