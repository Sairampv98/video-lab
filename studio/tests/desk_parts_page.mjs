// For tests/test_asset_parts.py: opens the review desk's Parts page in headless Chrome, as a person would, and prints one
// JSON line starting with "DESK ".
//
//   node tests/desk_parts_page.mjs DESK_URL MODEL PART CLIP SHAPE,SHAPE|- [--shot PICTURES_PREFIX]
//
// It reads the list of models, opens MODEL (as the list shows its place), unticks PART and ticks it again (how many pixels
// changed, and whether the picture came back), moves the SHAPE sliders to 1 (how far the points moved), and plays CLIP
// (how far the bones moved, and whether Stop put them back). With --shot it saves the page before, without the part,
// with the shapes at 1 and while the clip plays.
import { createRequire } from 'node:module';
import { P } from '../tools/paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const argv = process.argv.slice(2);
const [url, model, part, clip, shapes] = argv;
const shot = argv.includes('--shot') ? argv[argv.indexOf('--shot') + 1] : null;
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox', '--disable-background-networking',
    '--disable-component-update', '--no-first-run'] });
const out = { errors: [] };
try {
  const page = await browser.newPage();
  await page.setViewport({ width: 1400, height: 900 });
  page.on('pageerror', (e) => out.errors.push(String(e)));
  await page.goto(url);
  await page.waitForSelector('#nav button');
  for (const b of await page.$$('#nav button')) if ((await b.evaluate((e) => e.textContent)).includes('Parts')) { await b.click(); break; }
  await page.waitForSelector('.parts-model', { timeout: 60000 });
  out.list = await page.$$eval('.parts-model', (bs) => bs.map((b) => b.dataset.model));
  out.groups = await page.$$eval('#partslist p b', (bs) => bs.map((b) => b.textContent));
  await page.$$eval('.parts-model', (bs, m) => bs.find((b) => b.dataset.model === m).click(), model);
  await page.waitForFunction(() => document.querySelector('#partsview canvas')?.model, { timeout: 120000 });
  await new Promise((r) => setTimeout(r, 400));
  Object.assign(out, await page.evaluate(() => ({
    parts: [...document.querySelectorAll('#partsview [data-part]')].map((e) => e.dataset.part),
    clips: [...document.querySelectorAll('#partsview .model-clip option')].map((e) => e.textContent),
    shapes: [...document.querySelectorAll('#partsview [data-shape]')].map((e) => e.dataset.shape),
  })));
  await page.evaluate(() => {
    const c = document.querySelector('#partsview canvas');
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
  const snap = async (name) => { if (shot) await (await page.$('#partsview')).screenshot({ path: `${shot}_${name}.png` }); };
  await snap('1_as_made');
  out.hidden = await page.evaluate(async (name) => {
    const box = [...document.querySelectorAll('#partsview [data-part]')].find((e) => e.dataset.part === name);
    const before = await pixels(); window.first = before; box.click(); const after = await pixels();
    return { changed: changed(before, after), total: before.length / 4, box: box.checked };
  }, part);
  await snap('2_without_' + part);
  out.hidden.back = await page.evaluate(async (name) => {
    const box = [...document.querySelectorAll('#partsview [data-part]')].find((e) => e.dataset.part === name);
    box.click(); const again = await pixels(); return changed(window.first, again);
  }, part);
  if (shapes !== '-') out.shaped = await page.evaluate(async (names) => {
    const rest = points();
    for (const n of names) { const s = [...document.querySelectorAll('#partsview [data-shape]')].find((e) => e.dataset.shape === n); s.value = '1'; s.dispatchEvent(new Event('input')); }
    await frame(); const now = points();
    const moved = rest.map((p, i) => Math.hypot(p[0] - now[i][0], p[1] - now[i][1], p[2] - now[i][2]));
    return { moved: moved.filter((d) => d > 1e-4).length, most: Math.max(...moved) };
  }, shapes.split(','));
  if (shapes !== '-') await snap('3_' + shapes.replace(/,/g, '_'));
  if (shapes !== '-') await page.evaluate((names) => { for (const n of names) { const s = [...document.querySelectorAll('#partsview [data-shape]')].find((e) => e.dataset.shape === n);
    s.value = '0'; s.dispatchEvent(new Event('input')); } }, shapes.split(','));
  out.played = await page.evaluate(async (name) => {
    const sel = document.querySelector('#partsview .model-clip'); const rest = bones();
    sel.value = [...sel.options].find((o) => o.textContent === name).value; sel.dispatchEvent(new Event('change'));
    document.querySelector('#partsview .model-play').click(); const seen = [];
    for (let k = 0; k < 6; k++) { await new Promise((r) => setTimeout(r, 150)); await frame(); seen.push(bones()); }
    window.walkRest = rest;
    return { moved: far(rest, seen[0]), between: Math.max(...seen.slice(1).map((s, i) => far(seen[i], s))) };
  }, clip);
  await snap('4_' + clip);
  out.played.after_stop = await page.evaluate(async () => {
    document.querySelector('#partsview .model-stop').click(); await frame(); await frame(); return far(window.walkRest, bones());
  });
} catch (e) {
  out.errors.push('harness: ' + e);
} finally {
  await browser.close();
}
console.log('DESK ' + JSON.stringify(out));
