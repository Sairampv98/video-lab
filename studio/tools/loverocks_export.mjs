// Export one rock from loverocks (github.com/wrong-nebula/loverocks, MIT) without its window (decision 18).
// loverocks only exports GLB from its studio page, so this opens the built page in the bundled Chrome (no window),
// waits for the rock, presses Export GLB and saves the download.
//
//   node tools/loverocks_export.mjs --site DIR --out rock.glb [--form 0..3] [--seed TEXT] [--weather snow] [--png still.png]
//
// DIR is a loverocks build (`npm ci && npm run build` in a clone: its dist/ folder), LOVEROCKS_SITE in studio.env.
// The page's own settings come from its address: form (0 Fjord, 1 Split boulder, ... as its Form menu lists them) and
// seed (any text; the same text gives the same rock). A rock takes 10 to 60 s on a CPU.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { P } from './paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const argv = process.argv.slice(2);
const opt = (n, d) => (argv.includes(n) ? argv[argv.indexOf(n) + 1] : d);
const site = path.resolve(opt('--site', P('LOVEROCKS_SITE', '') || ''));
const out = path.resolve(opt('--out', 'rock.glb'));
if (!fs.existsSync(path.join(site, 'index.html'))) {
  console.log(`no loverocks build at ${site}: set LOVEROCKS_SITE to its dist folder (npm ci && npm run build)`);
  process.exit(2);
}
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.wasm': 'application/wasm',
  '.jpg': 'image/jpeg', '.png': 'image/png', '.json': 'application/json', '.svg': 'image/svg+xml' };
const server = http.createServer((req, res) => {
  const u = decodeURIComponent((req.url || '/').split('?')[0]);
  const f = path.resolve(site, '.' + (u === '/' ? '/index.html' : u));
  if (!f.startsWith(site) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const q = new URLSearchParams({ form: opt('--form', '1'), seed: opt('--seed', 'video-lab') });
if (opt('--weather')) q.set('weather', opt('--weather'));
const t0 = Date.now();
const dl = fs.mkdtempSync(path.join(path.dirname(out), '.loverocks-'));
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox', '--disable-background-networking',
    '--disable-component-update', '--no-first-run'] });
let code = 0;
try {
  const page = await browser.newPage();
  await page.setViewport({ width: 1280, height: 800 });
  page.on('pageerror', (e) => console.log('pageerror:', String(e).slice(0, 300)));
  const cdp = await page.createCDPSession();
  await cdp.send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: dl });
  await page.goto(`http://127.0.0.1:${server.address().port}/?${q}`, { waitUntil: 'load', timeout: 120000 });
  await page.waitForSelector('#glb:not([disabled])', { timeout: 900000 });
  if (opt('--png')) await page.screenshot({ path: path.resolve(opt('--png')) });
  await page.click('#glb');
  let got = null;
  for (let i = 0; i < 1200 && !got; i++) {
    await new Promise((r) => setTimeout(r, 250));
    got = fs.readdirSync(dl).find((f) => f.endsWith('.glb'));
  }
  if (!got) throw new Error('no GLB came out of Export GLB');
  fs.copyFileSync(path.join(dl, got), out);
  console.log(`LOVEROCKS ${q} -> ${out} (${(fs.statSync(out).size / 1e6).toFixed(1)} MB) in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
} catch (e) {
  console.log('LOVEROCKS failed:', String(e).slice(0, 400));
  code = 1;
} finally {
  await browser.close();
  server.close();
  fs.rmSync(dl, { recursive: true, force: true });
}
process.exit(code);
