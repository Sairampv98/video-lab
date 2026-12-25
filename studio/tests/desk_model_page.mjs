// For tests/test_desk_model.py: runs the review desk's own modelView (copied out of tools/review_desk/desk.html as it
// stands) on one GLB in headless Chrome, uses the panel beside the 3D view as a person would, and prints one JSON line.
//
//   node tests/desk_model_page.mjs MODEL.glb [--hide PART] [--clip NAME] [--shapes NAME,NAME] [--shot PICTURE.png]
//
// It reports: the parts, clips and face shapes the panel lists; how many pixels changed when PART was unticked; how far
// the bones moved while NAME played and whether they went back on Stop; how far the points moved with the sliders at 1.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { P } from '../tools/paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const STUDIO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const argv = process.argv.slice(2);
const opt = (n, d) => (argv.includes(n) ? argv[argv.indexOf(n) + 1] : d);
const glb = path.resolve(argv[0]);
const desk = fs.readFileSync(path.join(STUDIO, 'tools', 'review_desk', 'desk.html'), 'utf8');
const from = desk.indexOf('async function modelView(');
const to = desk.indexOf('\nfunction ', from);
const view = desk.slice(from, to);
const escLine = desk.split('\n').find((l) => l.startsWith('const esc ='));
const html = `<!doctype html><html><body style="margin:0;background:#222">
<script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script>
<style>.pane canvas{width:100%;height:62vh;display:block}</style>
<div class="pane" id="p" style="width:900px"></div>
<script type="module">
${escLine}
${view}
await modelView(document.getElementById('p'), '/model.glb');
const c = document.querySelector('canvas');
while (!c.model) await new Promise((r) => setTimeout(r, 50));
await new Promise((r) => setTimeout(r, 300));
window.ready = true;
</script></body></html>`;

const server = http.createServer((req, res) => {
  const u = decodeURIComponent((req.url || '/').split('?')[0]);
  if (u === '/') { res.writeHead(200, { 'Content-Type': 'text/html' }); return res.end(html); }
  if (u === '/model.glb') { res.writeHead(200, { 'Content-Type': 'model/gltf-binary' }); return fs.createReadStream(glb).pipe(res); }
  const f = path.resolve(STUDIO, 'node_modules', '.' + u);
  if (!u.startsWith('/three/') || !f.startsWith(path.join(STUDIO, 'node_modules', 'three')) || !fs.existsSync(f)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': 'text/javascript' });
  fs.createReadStream(f).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox', '--disable-background-networking',
    '--disable-component-update', '--no-first-run'] });
const out = { errors: [] };
try {
  const page = await browser.newPage();
  await page.setViewport({ width: 1200, height: 800 });
  page.on('pageerror', (e) => out.errors.push(String(e)));
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  await page.waitForFunction('window.ready === true', { timeout: 120000 });
  Object.assign(out, await page.evaluate(() => ({
    parts: [...document.querySelectorAll('[data-part]')].map((e) => e.dataset.part),
    clips: [...document.querySelectorAll('.model-clip option')].map((e) => e.textContent),
    shapes: [...document.querySelectorAll('[data-shape]')].map((e) => e.dataset.shape),
    boxes: [...document.querySelectorAll('.model-side b')].map((e) => e.textContent),
  })));
  // helpers inside the page: the picture's pixels, the bones' places and the drawn points' places, all as they are now
  await page.evaluate(() => {
    const c = document.querySelector('canvas');
    const frame = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    window.pixels = async () => { await frame(); const t = document.createElement('canvas'); t.width = c.width; t.height = c.height;
      const g = t.getContext('2d'); g.drawImage(c, 0, 0); return g.getImageData(0, 0, t.width, t.height).data; };
    window.changed = (a, b) => { let n = 0; for (let i = 0; i < a.length; i += 4) if (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) > 24) n++; return n; };
    window.bones = () => { const v = []; c.model.scene.updateMatrixWorld(true);
      c.model.scene.traverse((o) => { if (o.isBone) { const p = o.getWorldPosition(o.position.clone()); v.push([p.x, p.y, p.z]); } }); return v; };
    window.points = () => { const v = []; c.model.scene.updateMatrixWorld(true);
      c.model.scene.traverse((o) => { if (!o.isMesh) return; const q = o.position.clone();
        for (let i = 0; i < o.geometry.attributes.position.count; i++) { o.getVertexPosition(i, q); o.localToWorld(q); v.push([q.x, q.y, q.z]); } }); return v; };
    window.far = (a, b) => Math.max(0, ...a.map((p, i) => Math.hypot(p[0] - b[i][0], p[1] - b[i][1], p[2] - b[i][2])));
    window.frame = frame;
  });
  const hide = opt('--hide');
  if (hide) out.hidden = await page.evaluate(async (name) => {
    const box = [...document.querySelectorAll('[data-part]')].find((e) => e.dataset.part === name);
    const before = await pixels(); box.click(); const after = await pixels();
    let shown = null; document.querySelector('canvas').model.scene.traverse((o) => { if (o.name === name && shown === null) shown = o.visible; });
    box.click(); const again = await pixels();
    return { changed: changed(before, after), back: changed(before, again), visible: shown, total: before.length / 4 };
  }, hide);
  const clip = opt('--clip');
  if (clip) out.played = await page.evaluate(async (name) => {
    const sel = document.querySelector('.model-clip'); const rest = bones();
    sel.value = [...sel.options].find((o) => o.textContent === name).value; sel.dispatchEvent(new Event('change'));
    document.querySelector('.model-play').click(); const seen = [];
    for (let k = 0; k < 6; k++) { await new Promise((r) => setTimeout(r, 150)); await frame(); seen.push(bones()); }
    const moved = far(rest, seen[0]), between = Math.max(...seen.slice(1).map((s, i) => far(seen[i], s)));
    document.querySelector('.model-stop').click(); await frame(); await frame();
    return { moved, between, after_stop: far(rest, bones()) };
  }, clip);
  const shapes = opt('--shapes');
  if (shapes) out.shaped = await page.evaluate(async (names) => {
    const rest = points();
    for (const n of names) { const s = [...document.querySelectorAll('[data-shape]')].find((e) => e.dataset.shape === n); s.value = '1'; s.dispatchEvent(new Event('input')); }
    await frame(); const now = points();
    const moved = rest.map((p, i) => Math.hypot(p[0] - now[i][0], p[1] - now[i][1], p[2] - now[i][2]));
    return { moved: moved.filter((d) => d > 1e-4).length, most: Math.max(...moved), down: Math.min(...rest.map((p, i) => now[i][1] - p[1])) };
  }, shapes.split(','));
  if (opt('--shot')) await page.screenshot({ path: opt('--shot') });
} catch (e) {
  out.errors.push('harness: ' + e);
} finally {
  await browser.close(); server.close();
}
console.log('DESK ' + JSON.stringify(out));
