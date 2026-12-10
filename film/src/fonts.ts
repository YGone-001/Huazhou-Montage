import {useEffect, useState} from 'react';
import {loadFont} from '@remotion/fonts';
import {staticFile} from 'remotion';
import {config} from './data';

export const SERIF = config.text.font;
export const KAI_FONT = 'LXGW WenKai';
export const LATIN_SERIF = 'Newsreader';
export const SERIF_WEIGHT = 450;

// @remotion/fonts holds the render (delayRender) until the face is ready, in every tab.
export const fontReady = Promise.all([
  loadFont({family: SERIF, url: staticFile('fonts/NotoSerifSC.ttf'), weight: '200 900'}),
  loadFont({family: KAI_FONT, url: staticFile('fonts/LXGWWenKai-Regular.ttf'), weight: '400'}),
  loadFont({family: LATIN_SERIF, url: staticFile('fonts/Newsreader.ttf'), weight: '200 800'}),
]);

// Re-render once the face is in, so canvas measurements use the real metrics.
export const useFontReady = () => {
  const [ready, setReady] = useState(false);
  useEffect(() => {
    void fontReady.then(() => setReady(true)).catch(console.error);
  }, []);
  return ready;
};

let ctx: CanvasRenderingContext2D | null = null;
export const advance = (text: string, size: number) => {
  ctx = ctx ?? document.createElement('canvas').getContext('2d');
  if (!ctx) return 0;
  ctx.font = `${SERIF_WEIGHT} ${size}px "${SERIF}"`;
  return ctx.measureText(text).width;
};
