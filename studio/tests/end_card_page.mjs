// For tests/test_neon_and_lettering.py: opens catalogue/brush-end-card/scene.html in headless Chrome and, for each brush
// stroke, counts the ink pixels in its box just before it starts and just after it ends; prints one line "CARD {json}".
//   node tests/end_card_page.mjs [query]
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { P } from '../tools/paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const STUDIO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const page_file = path.join(STUDIO, 'catalogue', 'brush-end-card', 'scene.html');
const server = http.createServer((req, res) => { res.writeHead(200, { 'Content-Type': 'text/html' }); fs.createReadStream(page_file).pipe(res); });
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true, args: ['--no-sandbox', '--no-first-run'] });
const out = { errors: [] };
try {
  const page = await browser.newPage();
  page.on('pageerror', (e) => out.errors.push(String(e)));
  await page.goto(`http://127.0.0.1:${server.address().port}/?${process.argv[2] || ''}`);
  await page.evaluate(() => window.studioReady);
  Object.assign(out, await page.evaluate(() => {
    const g = window.studio.canvas.getContext('2d');
    const ink = (b) => { const d = g.getImageData(b[0], b[1], b[2] - b[0], b[3] - b[1]).data; let n = 0;
      for (let i = 0; i < d.length; i += 4) if (d[i] + d[i + 1] + d[i + 2] < 200) n++; return n; };
    const S = window.studio.strokes;
    const rows = S.map((s) => { window.studio.seek(Math.max(0, s.start - 0.01)); const before = ink(s.box);
      window.studio.seek(s.end + 0.01); const after = ink(s.box); return { start: s.start, end: s.end, before, after }; });
    window.studio.seek(0); const blank = ink([0, 0, 1920, 1080]);
    window.studio.seek(window.studio.duration - 0.01); const full = ink([0, 0, 1920, 1080]);
    const sealSeen = (() => { const d = g.getImageData(0, 0, 1920, 1080).data; let n = 0;
      for (let i = 0; i < d.length; i += 4) if (d[i] > 150 && d[i + 1] < 80 && d[i + 2] < 80) n++; return n; })();
    return { strokes: rows, blank, full, seal_px: sealSeen, seal_t: window.studio.seal_t, duration: window.studio.duration };
  }));
} catch (e) { out.errors.push(String(e)); } finally { await browser.close(); server.close(); }
console.log('CARD ' + JSON.stringify(out));
