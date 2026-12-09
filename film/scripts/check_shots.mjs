import {readFileSync, statSync} from 'node:fs';

const readData = (file) => JSON.parse(readFileSync(new URL(`../data/${file}`, import.meta.url), 'utf8'));
const cfg = readData('film.config.json');
const timeline = readData('timeline.json');
const {shots, allShots = []} = timeline;
const registration = readData('registration.json');
const registry = readData('asset-registry.json');
const byId = Object.fromEntries((registry.assets ?? []).map((a) => [a.shotId, a]));

const expectedFrames = cfg.targetTotalFrames ?? 720;
const expectedTotalShots = cfg.targetTotalShots ?? 36;
const actualTotalShots = allShots.length || (1 + shots.length + 1);

if (timeline.durationInFrames !== expectedFrames) {
  console.error(`Invalid timeline durationInFrames: expected ${expectedFrames}, got ${timeline.durationInFrames}.`);
  process.exitCode = 1;
}
if (actualTotalShots !== expectedTotalShots) {
  console.error(`Invalid total shot count (open + montage + end): expected ${expectedTotalShots}, got ${actualTotalShots}.`);
  process.exitCode = 1;
}

// Half-open [from, to) contiguity check
let cursor = 0;
for (const s of allShots) {
  if (s.from !== cursor || s.to <= s.from) {
    console.error(`Timeline contiguity error at ${s.id}: expected from=${cursor}, got [${s.from}, ${s.to}).`);
    process.exitCode = 1;
    break;
  }
  cursor = s.to;
}
if (allShots.length > 0 && cursor !== expectedFrames) {
  console.error(`Timeline end mismatch: expected ${expectedFrames}, got ${cursor}.`);
  process.exitCode = 1;
}

const missing = shots.filter((s) => {
  if (s.mediaType === 'procedural') {
    return false;
  }
  const asset = (s.assetId && byId[s.assetId]) || byId[s.id];
  const src = asset?.registration?.src ?? registration[s.id]?.src;
  if (!src || !statSync(new URL(`../public/${src}`, import.meta.url), {throwIfNoEntry: false})?.isFile()) {
    return true;
  }
  if (asset && (asset.geometryStatus !== 'PASS' || asset.visualStatus !== 'PASS' || asset.culturalStatus !== 'PASS')) {
    return true;
  }
  return false;
});

if (missing.length > 0) {
  console.error(`Missing or unverified ${missing.length} formal montage shots. Complete asset generation/verification and registration before final HorizonFilm render.`);
  console.error(missing.map(({id, assetId}) => (assetId ? `${id}(${assetId})` : id)).join(', '));
  process.exitCode = 1;
}
