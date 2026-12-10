import timelineJson from '../data/timeline.json';
import registrationJson from '../data/registration.json';
import configJson from '../data/film.config.json';
import assetRegistryJson from '../data/asset-registry.json';
import {AssetRegistryDocument, MediaAssetEntry} from './assetRegistry';

export type Registration = {
  src: string;
  w: number;
  h: number;
  apex: [number, number];
  scale: number;
  apexX: number;
  ink: 'light' | 'dark';
};

export type CaptionTiming = {
  fadeInFrames?: number;
  fadeOutFrames?: number;
  mergeWithNext?: boolean;
};

export type ShotSlot = {
  id: string;
  role?: 'open' | 'montage' | 'end';
  act: string;
  from: number;
  to: number;
  frames?: number;
  title?: string;
  catalogRef?: string;
  mediaType?: 'still' | 'video' | 'procedural' | 'sequence';
  proceduralVariant?: string | null;
  assetId?: string | null;
  assetStatus?: string;
  ink?: 'light' | 'dark';
  skyHex?: string;
  subjectHex?: string;
  arcCarrier?: string;
  batch?: string;
  locality?: string;
  culturalName?: string;
  captionText?: string;
  captionVisibility?: 'always' | 'merged' | 'candidate_animatic_only' | 'hidden';
  captionTiming?: CaptionTiming;
  captionStyle?: 'styleA' | 'styleB' | string;
  inscriptionZh?: string;
  inscriptionEn?: string;
  inscriptionRole?: 'opening' | 'body' | 'reveal' | 'finale';
  inscriptionLiftPx?: number;
};

export type TextBeat = {
  text: string;
  from: number;
  to: number;
  morph?: {from: string; start: number; frames: number};
};

export const timeline = timelineJson as unknown as Omit<typeof timelineJson, 'shots' | 'allShots' | 'texts'> & {
  shots: ShotSlot[];
  allShots?: ShotSlot[];
  texts: TextBeat[];
};
export const registration = registrationJson as unknown as Record<string, Registration>;
export const config = configJson;
export const assetRegistry = assetRegistryJson as unknown as AssetRegistryDocument;
export const assetsById: Record<string, MediaAssetEntry> = Object.fromEntries(
  (assetRegistry.assets ?? []).map((entry) => [entry.shotId, entry]),
);

export const W = timeline.width;
export const H = timeline.height;
// Circle with the same centre apex and side drop as the registered parabola.
const sagitta = config.apex.sagitta * H;
export const ARC_RADIUS = ((W / 2) ** 2 + sagitta ** 2) / (2 * sagitta);
