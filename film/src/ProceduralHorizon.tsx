import React from 'react';
import {config, H, W} from './data';

export type ProceduralVariant =
  | 'jianjiang'
  | 'citrus_veins'
  | 'confluence_ink'
  | 'city_dawn'
  | 'xuegong_blueprint'
  | 'baimei_ink'
  | 'lingnan_woodblock'
  | 'citrus_gold_flow'
  | 'dawn_reveal';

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

  const curvePath = (dy: number, spanRatio = 1) => {
    const x1 = apexX * (1 - spanRatio);
    const x2 = apexX + (width - apexX) * spanRatio;
    const yl = yAt(x1) + dy;
    const yr = yAt(x2) + dy;
    const yctrl = 2 * (apexY + dy) - 0.5 * (yl + yr);
    return `M ${x1.toFixed(2)} ${yl.toFixed(2)} Q ${apexX.toFixed(2)} ${yctrl.toFixed(2)} ${x2.toFixed(2)} ${yr.toFixed(2)}`;
  };

  if (variant === 'xuegong_blueprint') {
    const phase = frame * 0.16;
    const sweepRatio = Math.min(1, 0.35 + frame * 0.045);
    const roofPillars = [-4, -3, -2, -1, 0, 1, 2, 3, 4].map((idx) => {
      const px = apexX + idx * 145;
      const py = yAt(px);
      return {idx, px, py};
    });
    return (
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{position: 'absolute', inset: 0, display: 'block'}}>
        <defs>
          <linearGradient id="bpSky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#081d34" />
            <stop offset="65%" stopColor="#10365c" />
            <stop offset="100%" stopColor="#194e80" />
          </linearGradient>
          <linearGradient id="bpGround" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#143e69" />
            <stop offset="100%" stopColor="#07182b" />
          </linearGradient>
          <radialGradient id="bpGlow" cx="50%" cy="54%" r="48%">
            <stop offset="0%" stopColor="#7ad7ff" stopOpacity="0.34" />
            <stop offset="55%" stopColor="#2c84c2" stopOpacity="0.12" />
            <stop offset="100%" stopColor="#081d34" stopOpacity="0" />
          </radialGradient>
          <clipPath id="bpClip"><path d={groundFillPath} /></clipPath>
        </defs>
        <rect x={0} y={0} width={width} height={height} fill="url(#bpSky)" />
        <ellipse cx={apexX} cy={apexY + 70} rx={720} ry={220} fill="url(#bpGlow)" />
        {[120, 240, 360, 480, 600, 720, 840, 960].map((gy) => (
          <line key={`h-${gy}`} x1={0} y1={gy} x2={width} y2={gy} stroke="#59b4f2" strokeOpacity={0.11} strokeWidth={1} />
        ))}
        {[240, 480, 720, 960, 1200, 1440, 1680].map((gx) => (
          <line key={`v-${gx}`} x1={gx} y1={0} x2={gx} y2={height} stroke="#59b4f2" strokeOpacity={0.11} strokeWidth={1} />
        ))}
        <circle cx={apexX} cy={apexY + 240} r={340} fill="none" stroke="#85d7ff" strokeOpacity={0.18} strokeDasharray="8 6" strokeWidth={1.5} />
        <circle cx={apexX} cy={apexY + 240} r={470} fill="none" stroke="#85d7ff" strokeOpacity={0.12} strokeWidth={1} />
        <path d={groundFillPath} fill="url(#bpGround)" fillOpacity={0.82} />
        <g clipPath="url(#bpClip)">
          {[28, 62, 108, 170, 245].map((dy, i) => (
            <path key={dy} d={curvePath(dy)} fill="none" stroke="#8cdbff" strokeOpacity={0.55 - i * 0.08} strokeWidth={i === 0 ? 2 : 1.3} />
          ))}
          {roofPillars.map(({idx, px, py}) => (
            <g key={idx}>
              <line x1={px} y1={py} x2={px} y2={height} stroke="#7ed4ff" strokeOpacity={0.32} strokeWidth={1.4} />
              <circle cx={px} cy={py + 44} r={5} fill="none" stroke="#b9ecff" strokeOpacity={0.55} strokeWidth={1.3} />
            </g>
          ))}
          <ellipse cx={apexX} cy={apexY + 190} rx={210} ry={105} fill="none" stroke="#a6e6ff" strokeOpacity={0.45 + 0.1 * Math.sin(phase)} strokeWidth={2} />
        </g>
        <path d={curvePath(0, sweepRatio)} fill="none" stroke="#b8eeff" strokeOpacity={0.92} strokeWidth={3} strokeLinecap="round" />
        <path d={horizonPath} fill="none" stroke="#62bff5" strokeOpacity={0.55} strokeWidth={1.6} />
      </svg>
    );
  }

  if (variant === 'baimei_ink') {
    const drift = Math.sin(frame * 0.18) * 14;
    const pillars = [-3, -2, -1, 0, 1, 2, 3].map((k) => {
      const px = apexX + k * 155;
      const py = yAt(px);
      return {k, px, py};
    });
    return (
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{position: 'absolute', inset: 0, display: 'block'}}>
        <defs>
          <linearGradient id="inkPaper" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#efe8d9" />
            <stop offset="62%" stopColor="#e4dac5" />
            <stop offset="100%" stopColor="#d7cab1" />
          </linearGradient>
          <linearGradient id="inkBridge" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#3c3a37" />
            <stop offset="30%" stopColor="#56524b" />
            <stop offset="100%" stopColor="#1e1e1c" />
          </linearGradient>
          <radialGradient id="inkWash" cx="50%" cy="46%" r="55%">
            <stop offset="0%" stopColor="#3b3936" stopOpacity="0.16" />
            <stop offset="65%" stopColor="#59544c" stopOpacity="0.06" />
            <stop offset="100%" stopColor="#e4dac5" stopOpacity="0" />
          </radialGradient>
          <clipPath id="inkClip"><path d={groundFillPath} /></clipPath>
        </defs>
        <rect x={0} y={0} width={width} height={height} fill="url(#inkPaper)" />
        <path
          d={`M 0 ${height} L 0 ${(apexY - 18).toFixed(1)} Q ${(340 + drift).toFixed(1)} ${(apexY - 62).toFixed(1)} 720 ${(apexY - 12).toFixed(1)} T 1420 ${(apexY - 26).toFixed(1)} Q 1680 ${(apexY - 58).toFixed(1)} ${width} ${(apexY - 10).toFixed(1)} L ${width} ${height} Z`}
          fill="#8c8476"
          fillOpacity={0.18}
        />
        <path d={`M 0 ${apexY + 42} Q 145 ${apexY - 35} 265 ${apexY - 18} Q 315 ${apexY - 10} 365 ${apexY - 32}`} fill="none" stroke="#2f2c28" strokeOpacity={0.52} strokeWidth={4} strokeLinecap="round" />
        <circle cx={210} cy={apexY - 28} r={5.5} fill="#a84136" fillOpacity={0.62} />
        <circle cx={275} cy={apexY - 12} r={4.5} fill="#a84136" fillOpacity={0.55} />
        <circle cx={340} cy={apexY - 24} r={5} fill="#a84136" fillOpacity={0.58} />
        <path d={groundFillPath} fill="url(#inkBridge)" />
        <ellipse cx={apexX} cy={apexY + 120} rx={580} ry={170} fill="url(#inkWash)" />
        <g clipPath="url(#inkClip)">
          {[32, 68].map((dy) => (
            <path key={dy} d={curvePath(dy)} fill="none" stroke="#b9ad97" strokeOpacity={0.28} strokeWidth={2} />
          ))}
          <path
            d={`M ${(apexX - 240).toFixed(1)} ${height} A 240 230 0 0 1 ${(apexX + 240).toFixed(1)} ${height} Z`}
            fill="#dcd1bc"
            fillOpacity={0.9}
          />
          <ellipse cx={apexX} cy={height - 25} rx={210} ry={34} fill="#504d48" fillOpacity={0.22} />
          {pillars.map(({k, px, py}) => (
            <line key={k} x1={px} y1={py} x2={px} y2={py + 68} stroke="#d5cab4" strokeOpacity={0.35} strokeWidth={2} />
          ))}
        </g>
        <path d={horizonPath} fill="none" stroke="#252320" strokeOpacity={0.85} strokeWidth={3.5} />
      </svg>
    );
  }

  if (variant === 'lingnan_woodblock') {
    const phase = frame * 0.2;
    const waveBands = [
      {dy: 0, fill: '#b83c2b', stroke: '#232b32', amp: 14},
      {dy: 72, fill: '#d68932', stroke: '#1d262e', amp: 16},
      {dy: 148, fill: '#2c5b6e', stroke: '#161f26', amp: 18},
      {dy: 228, fill: '#1a3a4a', stroke: '#0f171c', amp: 20},
      {dy: 315, fill: '#122633', stroke: '#0b1015', amp: 16},
    ];
    return (
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{position: 'absolute', inset: 0, display: 'block'}}>
        <defs>
          <linearGradient id="wbPaper" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#efe5d1" />
            <stop offset="100%" stopColor="#e0d0b4" />
          </linearGradient>
          <clipPath id="wbClip"><path d={groundFillPath} /></clipPath>
        </defs>
        <rect x={0} y={0} width={width} height={height} fill="url(#wbPaper)" />
        <path d={groundFillPath} fill="#1d3542" />
        <g clipPath="url(#wbClip)">
          {waveBands.map((wb, bi) => {
            const xShift = Math.sin(phase + bi * 0.8) * wb.amp;
            const crv = curvePath(wb.dy);
            const bandFill = `${crv} L ${width} ${height} L 0 ${height} Z`;
            return (
              <g key={bi}>
                <path d={bandFill} fill={wb.fill} />
                <path d={crv} fill="none" stroke="#f0e4cd" strokeOpacity={0.62} strokeWidth={3} strokeDasharray="16 10" strokeDashoffset={xShift} />
                <path d={curvePath(wb.dy + 22)} fill="none" stroke={wb.stroke} strokeOpacity={0.7} strokeWidth={2.5} />
              </g>
            );
          })}
        </g>
        <path d={horizonPath} fill="none" stroke="#212529" strokeOpacity={0.92} strokeWidth={4.5} />
      </svg>
    );
  }

  if (variant === 'citrus_gold_flow') {
    const phase = frame * 0.28;
    const strands = [0, 1, 2, 3, 4, 5].map((i) => {
      const dy = 14 + i * 44;
      const sx = Math.sin(phase + i * 0.9) * 38;
      const yl = yAt(0) + dy;
      const yr = yAt(width) + dy;
      const ycOffset = 2 * (apexY + dy) - 0.5 * (yl + yr);
      const d = `M 0 ${yl.toFixed(1)} Q ${(apexX + sx).toFixed(1)} ${ycOffset.toFixed(1)} ${width} ${yr.toFixed(1)}`;
      return {i, d, width: 5.5 - i * 0.65, op: 0.92 - i * 0.12};
    });
    return (
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{position: 'absolute', inset: 0, display: 'block'}}>
        <defs>
          <radialGradient id="goldCore" cx="50%" cy="56%" r="55%">
            <stop offset="0%" stopColor="#ffcf70" stopOpacity="0.52" />
            <stop offset="35%" stopColor="#d96b1f" stopOpacity="0.32" />
            <stop offset="72%" stopColor="#421706" stopOpacity="0.14" />
            <stop offset="100%" stopColor="#050404" stopOpacity="0" />
          </radialGradient>
          <linearGradient id="goldDome" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#d97b24" />
            <stop offset="28%" stopColor="#692a0a" />
            <stop offset="100%" stopColor="#090504" />
          </linearGradient>
          <filter id="goldBlur" x="-10%" y="-10%" width="120%" height="120%">
            <feGaussianBlur stdDeviation="8" />
          </filter>
          <clipPath id="goldClip"><path d={groundFillPath} /></clipPath>
        </defs>
        <rect x={0} y={0} width={width} height={height} fill="#060505" />
        <ellipse cx={apexX} cy={apexY + 45} rx={760} ry={175} fill="url(#goldCore)" />
        <path d={groundFillPath} fill="url(#goldDome)" />
        <g clipPath="url(#goldClip)">
          {strands.map((st) => (
            <g key={st.i}>
              <path d={st.d} fill="none" stroke="#ff9f38" strokeOpacity={st.op * 0.45} strokeWidth={st.width * 3.2} filter="url(#goldBlur)" />
              <path d={st.d} fill="none" stroke="#ffe19c" strokeOpacity={st.op} strokeWidth={st.width} />
            </g>
          ))}
        </g>
        <path d={horizonPath} fill="none" stroke="#ffd27d" strokeOpacity={0.95} strokeWidth={3.5} />
      </svg>
    );
  }

  if (variant === 'dawn_reveal') {
    const sunLift = Math.min(24, frame * 0.32);
    const mistShift = Math.sin(frame * 0.08) * 22;
    return (
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{position: 'absolute', inset: 0, display: 'block'}}>
        <defs>
          <linearGradient id="drSky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#141926" />
            <stop offset="48%" stopColor="#352533" />
            <stop offset="82%" stopColor="#8a4c32" />
            <stop offset="100%" stopColor="#d9944c" />
          </linearGradient>
          <radialGradient id="drSun" cx="50%" cy="52%" r="48%">
            <stop offset="0%" stopColor="#fff0bd" stopOpacity="0.88" />
            <stop offset="30%" stopColor="#f0a854" stopOpacity="0.48" />
            <stop offset="70%" stopColor="#8e3f27" stopOpacity="0.16" />
            <stop offset="100%" stopColor="#141926" stopOpacity="0" />
          </radialGradient>
          <linearGradient id="drCloudSea" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#cc7a45" />
            <stop offset="28%" stopColor="#6e4234" />
            <stop offset="100%" stopColor="#141317" />
          </linearGradient>
          <clipPath id="drClip"><path d={groundFillPath} /></clipPath>
        </defs>
        <rect x={0} y={0} width={width} height={height} fill="url(#drSky)" />
        <ellipse cx={apexX} cy={apexY - sunLift} rx={780} ry={340} fill="url(#drSun)" />
        <path d={groundFillPath} fill="url(#drCloudSea)" />
        <g clipPath="url(#drClip)">
          {[36, 92, 162, 248].map((dy, i) => (
            <ellipse
              key={dy}
              cx={apexX + (i % 2 === 0 ? mistShift : -mistShift)}
              cy={apexY + dy}
              rx={780 + i * 95}
              ry={44 + i * 16}
              fill={i < 2 ? '#f4b976' : '#854e3c'}
              fillOpacity={0.18 - i * 0.03}
            />
          ))}
        </g>
        <path d={horizonPath} fill="none" stroke="#f8cc88" strokeOpacity={0.78} strokeWidth={2.5} />
      </svg>
    );
  }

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
