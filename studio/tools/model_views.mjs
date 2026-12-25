// A model from four sides (front, 3/4, side, above) in its colours and in grey with a raking light, to compare a
// sheet3d build with the model its pictures came from (projects/cc0_sample, projects/cc0_zoo).
//
//   node tools/model_views.mjs MODEL.glb --out OUT.png [--facing x|z] [--head] [--clip talk --at 0.5] [--shapes jawOpen=0.6,mouthSmileLeft=1]
//
// --facing: the way the model faces; sheet3d's builds face +X (the default), glTF models in general +Z.
// --head: the head only (the top 14% of the height), from the front, 3/4, side and from below, for faces.
// --hand: the model's left hand (the part furthest out to its left), from the front, from outside, from behind and from below;
//   --centre X,Y,Z (as printed) keeps the same framing for another build.
// --clip / --at: pose the model at that share of one of its clips first (the talk clip opens the jaw).
// --shapes: face shapes by name, on every mesh that has them; those that no mesh has are named in the output.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { P, STUDIO } from './paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const argv = process.argv.slice(2);
const opt = (n, d) => (argv.includes(n) ? argv[argv.indexOf(n) + 1] : d);
const glb = path.resolve(argv[0] || '');
const out = path.resolve(opt('--out', 'views.png'));
const facing = opt('--facing', 'x');
const head = argv.includes('--head');
const hand = argv.includes('--hand');
const centre = opt('--centre', '');
const clip = opt('--clip', '');
const at = Number(opt('--at', '0.5'));
const shapes = Object.fromEntries(opt('--shapes', '').split(',').filter(Boolean).map((s) => [s.split('=')[0], Number(s.split('=')[1] ?? 1)]));
if (!argv[0] || !fs.existsSync(glb) || !['x', 'z'].includes(facing)) {
  console.log('usage: node tools/model_views.mjs MODEL.glb --out OUT.png [--facing x|z] [--head | --hand] [--clip NAME --at 0.5] [--shapes NAME=VALUE,...]');
  process.exit(2);
}
const html = `<!doctype html><html><body style="margin:0">
<script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js","three/addons/":"/node_modules/three/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three'; import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const r = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true}); r.setSize(1600, 800); r.setScissorTest(true);
document.body.append(r.domElement);
const sc = new THREE.Scene(); sc.background = new THREE.Color(0xe8eaee); sc.add(new THREE.HemisphereLight(0xffffff, 0x888888, 1.2));
const dl = new THREE.DirectionalLight(0xffffff, 2.2); sc.add(dl); sc.add(dl.target);
const g = await new GLTFLoader().loadAsync('/model.glb'); sc.add(g.scene);
if (${JSON.stringify(clip)}) { const a = g.animations.find(x => x.name === ${JSON.stringify(clip)});
  if (a) { const mx = new THREE.AnimationMixer(g.scene); mx.clipAction(a).play(); mx.setTime(${at} * a.duration); } }
const want = ${JSON.stringify(shapes)}, had = new Set();
g.scene.traverse(o => { if (o.isMesh && o.morphTargetDictionary) for (const k in want) if (k in o.morphTargetDictionary) {
  o.morphTargetInfluences[o.morphTargetDictionary[k]] = want[k]; had.add(k); } });
window.missing = Object.keys(want).filter(k => !had.has(k)).join(', ');
g.scene.updateMatrixWorld(true);
const box = new THREE.Box3().setFromObject(g.scene, true), top = box.max.y, h = top - box.min.y;
let c, m;
const Lf0 = ${JSON.stringify(facing)} === 'x' ? new THREE.Vector3(0, 0, -1) : new THREE.Vector3(1, 0, 0);
if (${hand}) {
  // the part furthest out to the model's left: the left hand of a figure with its arms out or down
  const v = new THREE.Vector3(); let far = -Infinity; const pts = [];
  g.scene.traverse(o => { if (o.isMesh) { const p = o.geometry.attributes.position;
    for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld); const s = v.dot(Lf0);
      if (v.y < top - 0.3 * h) { pts.push(v.clone()); far = Math.max(far, s); } } } });
  const hb = new THREE.Box3(); for (const q of pts) if (q.dot(Lf0) > far - 0.09 * h) hb.expandByPoint(q);
  c = hb.getCenter(new THREE.Vector3()); m = 0.07 * h;
  if (${JSON.stringify(centre)}) c = new THREE.Vector3(...${JSON.stringify(centre)}.split(',').map(Number));
  window.centre = [c.x, c.y, c.z].map(x => x.toFixed(4)).join(',');
} else if (${head}) {
  const hb = new THREE.Box3(); const v = new THREE.Vector3();
  g.scene.traverse(o => { if (o.isMesh) { const p = o.geometry.attributes.position;
    for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld); if (v.y > top - 0.14 * h) hb.expandByPoint(v); } } });
  c = hb.getCenter(new THREE.Vector3()); m = 0.075 * h;
  if (${JSON.stringify(centre)}) c = new THREE.Vector3(...${JSON.stringify(centre)}.split(',').map(Number));      // a face under long ears
} else {
  const s = box.getSize(new THREE.Vector3()); c = box.getCenter(new THREE.Vector3()); m = 0.55 * Math.max(s.x, s.y, s.z);
}
const F = ${JSON.stringify(facing)} === 'x' ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 0, 1);
const Lf = ${JSON.stringify(facing)} === 'x' ? new THREE.Vector3(0, 0, -1) : new THREE.Vector3(1, 0, 0);
const mats = []; g.scene.traverse(o => { if (o.isMesh) mats.push([o, o.material]); });
const grey = new THREE.MeshStandardMaterial({color: 0xbbbbbb, roughness: 0.8});
const views = ${hand} ? [0, 90, 180, 'below'] : ${head} ? [0, 45, 90, 'below'] : [0, 45, 90, 'top'];
for (let row = 0; row < 2; row++) {
  for (const [o, mt] of mats) o.material = row ? grey : mt;
  views.forEach((d, k) => {
    let dir;
    if (d === 'top') dir = new THREE.Vector3(0, 1, 0);
    else if (d === 'below') dir = F.clone().add(new THREE.Vector3(0, -0.6, 0)).normalize();
    else { const a = d * Math.PI / 180; dir = F.clone().multiplyScalar(Math.cos(a)).add(Lf.clone().multiplyScalar(Math.sin(a))); }
    const span = Math.max(h, m * 4);
    const cam = new THREE.OrthographicCamera(-m, m, m, -m, 0.01, span * 40);
    cam.position.copy(c).addScaledVector(dir, span * 10); if (d === 'top') cam.up.copy(F); cam.lookAt(c);
    dl.position.copy(c).addScaledVector(dir, span * 3).add(new THREE.Vector3(0, span * 1.5, 0)).addScaledVector(Lf, span);
    dl.target.position.copy(c);
    r.setViewport(k * 400, (1 - row) * 400, 400, 400); r.setScissor(k * 400, (1 - row) * 400, 400, 400); r.render(sc, cam);
  });
}
window.done = true;
</script></body></html>`;
const server = http.createServer((req, res) => {
  const u = decodeURIComponent((req.url || '/').split('?')[0]);
  if (u === '/') { res.writeHead(200, { 'Content-Type': 'text/html' }); return res.end(html); }
  if (u === '/model.glb') { res.writeHead(200, { 'Content-Type': 'model/gltf-binary' }); return fs.createReadStream(glb).pipe(res); }
  const f = path.resolve(STUDIO, '.' + u);
  if (!f.startsWith(path.join(STUDIO, 'node_modules', 'three')) || !fs.existsSync(f)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': 'text/javascript' });
  fs.createReadStream(f).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox', '--disable-background-networking',
    '--disable-component-update', '--no-first-run'] });
let code = 0;
try {
  const page = await browser.newPage();
  await page.setViewport({ width: 1600, height: 800 });
  page.on('pageerror', (e) => { console.log('page error: ' + e); code = 1; });
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  await page.waitForFunction('window.done === true', { timeout: 240000 });
  await page.screenshot({ path: out });
  const cen = await page.evaluate('window.centre');
  const none = await page.evaluate('window.missing');
  if (none) console.log('VIEWS: no mesh has the shape ' + none);
  console.log('VIEWS wrote ' + out + (cen ? ' (centre ' + cen + ', --centre keeps it)' : ''));
} catch (e) {
  console.log('VIEWS failed: ' + e); code = 1;
} finally {
  await browser.close(); server.close();
}
process.exit(code);
