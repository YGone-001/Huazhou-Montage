export type MediaType = 'still' | 'video' | 'procedural' | 'sequence';

export type AcceptanceStatus =
  | 'PASS'
  | 'FAIL'
  | 'PARTIAL'
  | 'PENDING_VERIFICATION'
  | 'PENDING_INPUT'
  | 'DRAFT'
  | 'NOT_EXECUTED';

export interface AssetRegistrationParams {
  src: string;
  w: number;
  h: number;
  apex: [number, number];
  scale: number;
  apexX: number;
  ink?: 'light' | 'dark';
  sourceHash?: string;
}

export interface TemporalCorrectionFrame {
  frame: number;
  dx: number;
  dy: number;
  dScale: number;
  confidence: number;
  usable: boolean;
}

export interface MediaAssetEntry {
  shotId: string;
  title?: string;
  mediaType: MediaType;
  sourcePath: string | null;
  normalizedPath?: string | null;
  sourceHash: string | null;
  renderInputHash?: string;
  renderFps?: number;
  renderTotalFrames?: number;
  proceduralVersion?: string;
  actualFormat: string;
  width: number;
  height: number;
  fps?: number | null;
  durationSec?: number | null;
  totalFrames?: number | null;
  validFrameRange?: [number, number] | null;
  framePattern?: string | null;
  proceduralVariant?: string | null;
  registration?: AssetRegistrationParams | null;
  temporalStabilization?: TemporalCorrectionFrame[] | null;
  culturalStatus: AcceptanceStatus;
  geometryStatus: AcceptanceStatus;
  visualStatus: AcceptanceStatus;
  notes?: string;
}

export interface AssetRegistryDocument {
  schemaVersion: number;
  generatedAt: string;
  geometryContract: {
    width: number;
    height: number;
    fps: number;
    apexX: number;
    apexY: number;
    sagitta: number;
  };
  assets: MediaAssetEntry[];
}

const VALID_MEDIA_TYPES: ReadonlySet<string> = new Set([
  'still',
  'video',
  'procedural',
  'sequence',
]);

const VALID_STATUSES: ReadonlySet<string> = new Set([
  'PASS',
  'FAIL',
  'PARTIAL',
  'PENDING_VERIFICATION',
  'PENDING_INPUT',
  'DRAFT',
  'NOT_EXECUTED',
]);

const SHA256_RE = /^[0-9a-f]{64}$/;

export function validateMediaAsset(entry: MediaAssetEntry): string[] {
  const errors: string[] = [];
  const prefix = entry.shotId ? `[${entry.shotId}]` : '[UNKNOWN_SHOT]';

  if (!entry.shotId || typeof entry.shotId !== 'string') {
    errors.push(`${prefix} shotId must be a non-empty string`);
  }
  if (!VALID_MEDIA_TYPES.has(entry.mediaType)) {
    errors.push(`${prefix} invalid mediaType: ${String(entry.mediaType)}`);
  }
  if (!Number.isFinite(entry.width) || entry.width <= 0 || !Number.isFinite(entry.height) || entry.height <= 0) {
    errors.push(`${prefix} width and height must be positive finite numbers`);
  }
  if (!entry.actualFormat || typeof entry.actualFormat !== 'string') {
    errors.push(`${prefix} actualFormat must be specified`);
  }
  if (entry.sourcePath && (entry.sourceHash === null || !SHA256_RE.test(entry.sourceHash))) {
    errors.push(`${prefix} sourceHash must be a lowercase SHA-256 for a declared source`);
  }
  if (entry.renderInputHash && !SHA256_RE.test(entry.renderInputHash)) {
    errors.push(`${prefix} renderInputHash must be a lowercase SHA-256`);
  }
  if (entry.mediaType === 'still' && entry.sourcePath && !entry.registration && entry.visualStatus === 'PASS') {
    errors.push(`${prefix} PASS still asset must include registration metadata`);
  }
  if (entry.mediaType === 'video' || entry.mediaType === 'sequence') {
    if (entry.fps !== undefined && entry.fps !== null && entry.fps <= 0) {
      errors.push(`${prefix} fps must be positive for ${entry.mediaType}`);
    }
    if (entry.validFrameRange) {
      const [start, end] = entry.validFrameRange;
      if (!Number.isInteger(start) || !Number.isInteger(end) || start < 0 || end <= start) {
        errors.push(`${prefix} invalid validFrameRange [${start}, ${end}]`);
      }
      const renderFrames = entry.renderTotalFrames ?? entry.totalFrames;
      if (renderFrames !== undefined && renderFrames !== null && end > renderFrames) {
        errors.push(`${prefix} validFrameRange end (${end}) exceeds render frame count (${renderFrames})`);
      }
    }
  }
  if (entry.mediaType === 'sequence' && !entry.framePattern) {
    errors.push(`${prefix} sequence asset requires framePattern (e.g. "sequences/S01/frame_%04d.png")`);
  }
  if (entry.registration) {
    const reg = entry.registration;
    if (
      reg.sourceHash &&
      entry.sourceHash &&
      reg.sourceHash !== entry.sourceHash
    ) {
      errors.push(
        `${prefix} registration sourceHash (${reg.sourceHash.slice(0, 12)}) does not match sourceHash (${entry.sourceHash.slice(0, 12)})`
      );
    }
    if (!Number.isFinite(reg.scale) || reg.scale <= 0) {
      errors.push(`${prefix} registration scale must be positive`);
    }
  }
  for (const field of ['culturalStatus', 'geometryStatus', 'visualStatus'] as const) {
    if (!VALID_STATUSES.has(entry[field])) {
      errors.push(`${prefix} invalid ${field}: ${String(entry[field])}`);
    }
  }
  return errors;
}

export function validateAssetRegistry(doc: AssetRegistryDocument): {
  valid: boolean;
  errors: string[];
} {
  const errors: string[] = [];
  if (!doc || !Array.isArray(doc.assets)) {
    return {valid: false, errors: ['AssetRegistryDocument must contain an assets array']};
  }
  const seen = new Set<string>();
  for (const entry of doc.assets) {
    if (entry.shotId) {
      if (seen.has(entry.shotId)) {
        errors.push(`[${entry.shotId}] duplicate shotId in asset registry`);
      }
      seen.add(entry.shotId);
    }
    errors.push(...validateMediaAsset(entry));
  }
  return {valid: errors.length === 0, errors};
}
