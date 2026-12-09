import {Config} from '@remotion/cli/config';
import {existsSync} from 'node:fs';
import {join} from 'node:path';

Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(94);
Config.setConcurrency(4);

const chrome = process.env.ProgramFiles && join(process.env.ProgramFiles, 'Google', 'Chrome', 'Application', 'chrome.exe');
const browser = process.env.HUAZHOU_BROWSER_EXECUTABLE || (chrome && existsSync(chrome) ? chrome : undefined);
if (browser) {
  Config.setBrowserExecutable(browser);
}
