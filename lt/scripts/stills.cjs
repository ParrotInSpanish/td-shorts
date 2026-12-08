// Bundle the engine once, then render many stills with one browser (fast checks before a render).
//   NODE_PATH=<engine>/node_modules node stills.cjs <engine-dir> <list.txt> <out-dir> [concurrency]
// list.txt lines: "<slug> <name> <frame>"
const fs = require('fs');
const path = require('path');
const {bundle} = require('@remotion/bundler');
const {renderStill, selectComposition, openBrowser} = require('@remotion/renderer');

(async () => {
  const [engine, list, out, conc = '3'] = process.argv.slice(2);
  fs.mkdirSync(out, {recursive: true});
  const jobs = fs.readFileSync(list, 'utf8').trim().split('\n').filter(Boolean).map((l) => l.split(' '));
  const serveUrl = await bundle({entryPoint: path.join(engine, 'src/index.ts'), publicDir: path.join(engine, 'public')});
  const browser = await openBrowser('chrome');
  const comps = {};
  for (const slug of new Set(jobs.map((j) => j[0]))) comps[slug] = await selectComposition({serveUrl, id: `edit-${slug}`, puppeteerInstance: browser});
  let i = 0;
  let fail = 0;
  const worker = async () => {
    while (i < jobs.length) {
      const [slug, name, frame] = jobs[i++];
      try {
        await renderStill({composition: comps[slug], serveUrl, frame: Math.min(Number(frame), comps[slug].durationInFrames - 1), output: path.join(out, `${name}.png`), puppeteerInstance: browser});
      } catch (e) {
        fail++;
        console.log('FAIL', name, String(e).slice(0, 200));
      }
    }
  };
  await Promise.all(Array.from({length: Number(conc)}, worker));
  await browser.close({silent: true});
  // the bundle is a full copy of public/ (GBs): never leave it behind
  if (path.basename(serveUrl).startsWith('remotion-webpack-bundle-')) fs.rmSync(serveUrl, {recursive: true, force: true});
  console.log(`done ${jobs.length - fail}/${jobs.length}`);
  process.exit(0);
})();
