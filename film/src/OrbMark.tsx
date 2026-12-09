// Monochrome mark for the end lockup: a small planet with a lit sky above a thin
// horizon gap, echoing the film's single recurring shape.
export const OrbMark: React.FC<{size: number; color: string}> = ({size, color}) => (
  <svg width={size} height={size} viewBox="0 0 100 100" style={{display: 'block'}}>
    <defs>
      <clipPath id="orb-clip">
        <circle cx="50" cy="50" r="44" />
      </clipPath>
    </defs>
    <g clipPath="url(#orb-clip)">
      <rect width="100" height="100" fill={color} />
      <circle cx="50" cy="168" r="106" fill="#0f1217" />
      <circle cx="50" cy="172" r="106" fill={color} opacity="0.5" />
    </g>
  </svg>
);
