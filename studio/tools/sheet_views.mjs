// Character-sheet pictures of a 3D model (decision 17): front, back, both sides and the four 45-degree views, on plain
// white, in the A-pose CHARACTER_SHEET_PROMPT asks for, named as the models stage finds them (<id>_front.png ...).
// Used to make the CC0 sample (projects/cc0_sample) from a CC0 model, so the face, bone, layer and Blender steps can be
// tried without anyone's own pictures. Any GLB with a skeleton works; a model with no skeleton keeps its own pose.
//
//   node tools/sheet_views.mjs MODEL.glb --out DIR --id NAME [--arms 50] [--views front,back,left,right,a45,a-45,a135,a-135]
//        [--facing z|x]        a sheet3d build faces x; --views also takes top (the head toward the picture's top edge)
//        [--down 0,8,16]       degrees the camera looks down from; NAME_<view>_d8.png and so on for those over 0
//        [--stride 20]         a step: the right thigh turned back by that many degrees and the left forward as far, so both
//                              feet are as high: the back one on its toes, the front one on its heel
//
// --arms lowers the upper arms from a T-pose by that many degrees (0 keeps the model's own pose). The model faces +Z,
// as glTF models do; "left" is the character's own left side, facing the picture's left edge.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { P } from './paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const STUDIO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const argv = process.argv.slice(2);
const opt = (n, d) => (argv.includes(n) ? argv[argv.indexOf(n) + 1] : d);
const glb = path.resolve(argv[0] || '');
const outdir = path.resolve(opt('--out', '.'));
const id = opt('--id', path.basename(glb, '.glb'));
const drop = Number(opt('--arms', '50'));
const views = opt('--views', 'front,back,left,right,a45,a-45,a135,a-135').split(',');
const downs = opt('--down', '0').split(',').map(Number);
const stride = Number(opt('--stride', '0'));
const AZ = { front: 0, back: 180, left: 90, right: -90, a45: 45, 'a-45': -45, a135: 135, 'a-135': -135, top: 'top' };
for (const v of views) if (/^y-?\d+(\.\d+)?$/.test(v)) AZ[v] = Number(v.slice(1));      // y20: any angle round the vertical, in degrees
const facing = opt('--facing', 'z');        // the way the model faces: z (most glTF models) or x (sheet3d's builds)
if (!argv[0] || !fs.existsSync(glb) || !fs.statSync(glb).isFile() || views.some((v) => !(v in AZ))) {
  console.log('usage: node tools/sheet_views.mjs MODEL.glb --out DIR --id NAME [--arms 50] [--views ' + Object.keys(AZ).join(',') + ']');
  process.exit(2);
}
const html = `<!doctype html><html><body style="margin:0;background:#fff">
<script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js","three/addons/":"/node_modules/three/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three'; import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const S = 1024, r = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true}); r.setSize(S, S);
r.outputColorSpace = THREE.SRGBColorSpace; document.body.append(r.domElement);
const sc = new THREE.Scene(); sc.background = new THREE.Color(0xffffff);
sc.add(new THREE.HemisphereLight(0xffffff, 0xb8b8b8, 2.2));      // soft, even light: no cast shadows, no floor
const g = await new GLTFLoader().loadAsync('/model.glb'); sc.add(g.scene);
const DROP = ${drop} * Math.PI / 180;
g.scene.updateMatrixWorld(true);
g.scene.traverse(o => { if (!o.isBone || !DROP) return; const n = o.name.toLowerCase();
  const side = /^(upperarm_l|upper_arm_l|upperarm\\.l|upper_arm\\.l|leftarm|arm_1_l)$/.test(n) ? 1
    : /^(upperarm_r|upper_arm_r|upperarm\\.r|upper_arm\\.r|rightarm|arm_1_r)$/.test(n) ? -1 : 0;
  if (!side) return;
  const pw = new THREE.Quaternion(); o.parent.getWorldQuaternion(pw);
  const w = new THREE.Quaternion(); o.getWorldQuaternion(w);
  const nw = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -side * DROP).multiply(w);
  o.quaternion.copy(pw.invert().multiply(nw)); o.updateMatrixWorld(true); });
g.scene.updateMatrixWorld(true);
// --stride (cloud batch 39): the legs slant, the right foot set back, the left forward; the model faces +Z, so a
// turn about the world's X axis swings a leg back (positive) or forward (negative)
const STRIDE = ${stride} * Math.PI / 180;
g.scene.traverse(o => { if (!o.isBone || !STRIDE) return; const n = o.name.toLowerCase();
  const turn = /^(thigh_r|upperleg_r|upper_leg_r|thigh\\.r|rightupleg|leg_1_r)$/.test(n) ? STRIDE
    : /^(thigh_l|upperleg_l|upper_leg_l|thigh\\.l|leftupleg|leg_1_l)$/.test(n) ? -STRIDE : 0;
  if (!turn) return;
  const pw = new THREE.Quaternion(); o.parent.getWorldQuaternion(pw);
  const w = new THREE.Quaternion(); o.getWorldQuaternion(w);
  const nw = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), turn).multiply(w);
  o.quaternion.copy(pw.invert().multiply(nw)); o.updateMatrixWorld(true); });
g.scene.updateMatrixWorld(true);
const box = new THREE.Box3().setFromObject(g.scene, true), h = box.max.y - box.min.y, c = box.getCenter(new THREE.Vector3());
// the character fills 85% of the picture: of its height, or of the widest it can look from any side (a long animal, a
// bird with its wings out), whichever is more
const wide = Math.hypot(box.max.x - box.min.x, box.max.z - box.min.z);
const half = Math.max(h, wide) / 0.85 / 2, dist = Math.max(h, wide) * 4;
const key = new THREE.DirectionalLight(0xffffff, 0.8); sc.add(key);
window.shoot = (az, down = 0) => { const F = ${facing === 'x' ? 'Math.PI / 2' : '0'}, a = (az === 'top' ? 0 : az * Math.PI / 180) + F;
  const cam = new THREE.OrthographicCamera(-half, half, half, -half, 0.01, dist * 3);
  if (az === 'top') { cam.up.set(Math.sin(F), 0, Math.cos(F)); cam.position.set(c.x, c.y + dist, c.z); }
  else { const e = down * Math.PI / 180; cam.position.set(c.x + Math.sin(a) * Math.cos(e) * dist, c.y + Math.sin(e) * dist, c.z + Math.cos(a) * Math.cos(e) * dist); }
  cam.lookAt(c.x, c.y, c.z);
  key.position.copy(cam.position).add(new THREE.Vector3(0, h, 0));
  r.render(sc, cam); return r.domElement.toDataURL('image/png'); };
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
  await page.setViewport({ width: 1024, height: 1024 });
  page.on('pageerror', (e) => { console.log('page error: ' + e); code = 1; });
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  await page.waitForFunction('window.done === true', { timeout: 240000 });
  fs.mkdirSync(outdir, { recursive: true });
  for (const v of views) for (const down of v === 'top' ? [0] : downs) {
    const d = await page.evaluate((az, down) => window.shoot(az, down), AZ[v], down);
    const f = path.join(outdir, `${id}_${v}${down ? '_d' + down : ''}.png`);
    fs.writeFileSync(f, Buffer.from(d.split(',')[1], 'base64'));
    console.log('SHEET wrote ' + f);
  }
} catch (e) {
  console.log('SHEET failed: ' + e); code = 1;
} finally {
  await browser.close(); server.close();
}
process.exit(code);
