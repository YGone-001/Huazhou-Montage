// The registrar writes the actual file before rendering. This type also lets a
// clean checkout type-check before the local pilot assets are available.
declare module '*pilot-registration.json' {
  const registration: Record<string, {
    src: string;
    w: number;
    h: number;
    apex: [number, number];
    scale: number;
    apexX: number;
  } | undefined>;

  export default registration;
}
