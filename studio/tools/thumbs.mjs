// thumbs.mjs — draw the thumbnail designs of a render spec, or a picture of one finished SVG.
//
//   node tools/thumbs.mjs --spec <render_spec.json> --out-dir DIR [--out-root OUT]
//        writes DIR/<design>.svg (layered, the editor's file) and DIR/<design>.png (1280x720), and DIR/report.json
//   node tools/thumbs.mjs --svg <art.svg> --png <out.png> [--out-root OUT]
//        a picture of one SVG exactly as it is (a design edited by hand)
//
// Both files must sit under the folder served at /out/ (default STUDIO_OUT, or --out-root). The page is
// tools/story/thumbs.html; tools/thumbnail.py calls this script.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';
import { P } from './paths.mjs';

const STUDIO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const argv = process.argv.slice(2);
const opt = (n, d) => (argv.includes(n) ? argv[argv.indexOf(n) + 1] : d);
const OUT = path.resolve(opt('--out-root', P('STUDIO_OUT')));
const specFile = opt('--spec'), svgFile = opt('--svg');
if (!specFile && !svgFile) { console.log('need --spec or --svg'); process.exit(1); }
const W = 1280, H = 720;

const roots = [['/out/', OUT + '/'], ['/', STUDIO + '/']];
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json',
  '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.glb': 'model/gltf-binary',
  '.woff2': 'font/woff2', '.otf': 'font/otf', '.ttf': 'font/ttf' };
const server = http.createServer((req, res) => {
  const u = decodeURIComponent((req.url || '/').split('?')[0]);
  if (u === '/favicon.ico') { res.writeHead(204); return res.end(); }
  for (const [prefix, dir] of roots) {
    if (!u.startsWith(prefix)) continue;
    const full = path.resolve(dir, u.slice(prefix.length));
    if (!full.startsWith(path.resolve(dir)) || !fs.existsSync(full) || fs.statSync(full).isDirectory()) break;
    res.writeHead(200, { 'Content-Type': types[path.extname(full).toLowerCase()] || 'application/octet-stream' });
    return fs.createReadStream(full).pipe(res);
  }
  res.writeHead(404); res.end('not found ' + u);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;
const url = (f) => {
  const rel = path.relative(OUT, path.resolve(f));
  if (rel.startsWith('..')) { console.log(`not under the served folder ${OUT}: ${f}`); process.exit(1); }
  return '/out/' + rel.split(path.sep).join('/');
};

// three.js needs WebGL: SwiftShader, the CPU path, as everywhere in this studio on Linux
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-rasterization', '--no-sandbox', '--hide-scrollbars',
    '--mute-audio', '--font-render-hinting=none', `--window-size=${W},${H}`, '--disable-background-networking',
    '--disable-component-update', '--no-first-run', '--disable-sync'] });
let code = 0;
try {
  const page = await browser.newPage();
  let errors = 0;
  page.on('console', (m) => { if (m.type() === 'error') { errors++; console.log('console.error:', m.text().slice(0, 300)); } });
  page.on('pageerror', (e) => { errors++; console.log('pageerror:', String(e).slice(0, 300)); });
  await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
  const query = specFile ? `spec=${encodeURIComponent(url(specFile))}` : `svg=${encodeURIComponent(url(svgFile))}`;
  await page.goto(`http://127.0.0.1:${port}/tools/story/thumbs.html?${query}`, { waitUntil: 'load', timeout: 120000 });
  const ok = await page.evaluate(() => Promise.resolve(window.thumbsReady));
  if (ok !== true) throw new Error('page not ready: ' + ok);
  const shot = async (file) => {
    await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
    await page.screenshot({ path: file, type: 'png', clip: { x: 0, y: 0, width: W, height: H } });
  };
  if (svgFile) {
    await shot(opt('--png'));
    console.log(JSON.stringify({ png: opt('--png') }));
  } else {
    const dir = opt('--out-dir'); fs.mkdirSync(dir, { recursive: true });
    const designs = await page.evaluate(() => window.thumbs.designs);
    for (const d of designs) {
      const svg = await page.evaluate((id) => window.thumbs.svg(id), d.id);
      fs.writeFileSync(path.join(dir, d.id + '.svg'), svg);
      await page.evaluate((id) => window.thumbs.show(id), d.id);
      await shot(path.join(dir, d.id + '.png'));
      d.svg_bytes = Buffer.byteLength(svg);
    }
    fs.writeFileSync(path.join(dir, 'report.json'), JSON.stringify({ designs, js_errors: errors }, null, 1) + '\n');
    console.log(JSON.stringify({ designs: designs.map((d) => d.id), js_errors: errors }));
  }
} catch (e) {
  console.log(String(e && e.stack || e)); code = 2;
} finally {
  await browser.close(); server.close();
}
process.exit(code);
