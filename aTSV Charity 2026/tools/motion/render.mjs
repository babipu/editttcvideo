import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';
import path from 'node:path';
const browserExecutable = '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
const mode = process.argv[2] || 'test';
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts')});
const composition = await selectComposition({serveUrl, id: 'Overlay', browserExecutable});
if (mode === 'test') {
  for (const s of [1, 5, 8, 13, 210]) {
    await renderStill({serveUrl, composition, frame: s * 25, output: `test/f${s}.png`, imageFormat: 'png', browserExecutable});
  }
  console.log('stills ok');
} else {
  let last = 0;
  await renderMedia({serveUrl, composition, codec: 'prores', proResProfile: '4444', pixelFormat: 'yuva444p10le',
    imageFormat: 'png', outputLocation: process.argv[3], browserExecutable, concurrency: 4,
    onProgress: ({progress}) => { if (progress - last > 0.1) { last = progress; console.log((progress*100).toFixed(0)+'%'); } }});
  console.log('render ok');
}
