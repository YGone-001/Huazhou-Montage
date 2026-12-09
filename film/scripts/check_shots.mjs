import {readFileSync, statSync} from 'node:fs';

const readData = (file) => JSON.parse(readFileSync(new URL(`../data/${file}`, import.meta.url), 'utf8'));
const cfg = readData('film.config.json');
const timeline = readData('timeline.json');
const {shots} = timeline;
const registration = readData('registration.json');

const expectedFrames = cfg.targetTotalFrames ?? 720;
const expectedTotalShots = cfg.targetTotalShots ?? 36;
const actualTotalShots = 1 + shots.length + 1;

if (timeline.durationInFrames !== expectedFrames) {
  console.error(`Invalid timeline durationInFrames: expected ${expectedFrames}, got ${timeline.durationInFrames}.`);
  process.exitCode = 1;
}
if (actualTotalShots !== expectedTotalShots) {
  console.error(`Invalid total shot count (open + montage + end): expected ${expectedTotalShots}, got ${actualTotalShots}.`);
  process.exitCode = 1;
}

const missing = shots.filter(({id}) => {
  const src = registration[id]?.src;
  return !src || !statSync(new URL(`../public/${src}`, import.meta.url), {throwIfNoEntry: false})?.isFile();
});

if (missing.length > 0) {
  console.error(`Missing ${missing.length} registered assets. Add confirmed source assets to public/shots_raw/ and run python scripts/register_horizons.py.`);
  console.error(missing.map(({id}) => id).join(', '));
  process.exitCode = 1;
}
