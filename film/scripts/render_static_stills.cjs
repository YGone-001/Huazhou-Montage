const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {bundle} = require('@remotion/bundler');
const {openBrowser, renderStill, selectComposition} = require('@remotion/renderer');

async function main() {
  const {registry, jobs} = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const bundleDir = fs.mkdtempSync(path.join(fs.realpathSync(os.tmpdir()), 'huazhou-static-stills-'));
  try {
    const serveUrl = await bundle({
      entryPoint: path.resolve(__dirname, '../src/static-visual-master.tsx'),
      outDir: bundleDir,
    });
    const chromePath = [process.env.CHROME_PATH, process.env.PUPPETEER_EXECUTABLE_PATH,
      ...[process.env.ProgramFiles, process.env['ProgramFiles(x86)'], process.env.LOCALAPPDATA]
        .filter(Boolean).map((base) => path.join(base, 'Google', 'Chrome', 'Application', 'chrome.exe')),
    ].find((candidate) => candidate && fs.existsSync(candidate));
    const browser = await openBrowser('chrome', {browserExecutable: chromePath,
      chromeMode: chromePath ? 'chrome-for-testing' : 'headless-shell'});
    const propsFor = (job) => ({shots: registry, stillFrame: job.frame,
      showInscriptions: job.inscribed, registeredView: job.registeredView ?? false});
    try {
      const composition = await selectComposition({serveUrl, id: 'StaticVisualMaster',
        puppeteerInstance: browser, inputProps: propsFor(jobs[0])});
      for (const job of jobs) {
        const props = propsFor(job);
        await renderStill({composition: {...composition, props}, serveUrl, puppeteerInstance: browser,
          frame: 0, output: job.output, imageFormat: 'png', inputProps: props});
      }
    } finally {
      await browser.close({silent: true});
    }
  } finally {
    fs.rmSync(bundleDir, {recursive: true, force: true, maxRetries: 3});
  }
}

main().catch((error) => {
  process.stderr.write(`${error.stack}\n`);
  process.exitCode = 1;
});
