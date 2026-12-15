// three.js toon pass over the Episode 1 GLB: "find 63" with cel shading, ink outlines and a spline camera.
// Everything visible is a pure function of t, so capture.mjs can seek to any frame in any order.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OutlineEffect } from 'three/addons/effects/OutlineEffect.js';
import { PAL, keys, smoother, springEase, splinePath, lensToFovY, seg, mix } from '/tools/motion.js';

const q = new URLSearchParams(location.search);
const W = +q.get('w') || 1920, H = +q.get('h') || 1080;
const DURATION = 8, FPS = 30;
const cellX = (i) => -7.5 + i;
const STEPS = [[0, 7, 15], [8, 11, 15], [12, 13, 15], [12, 12, 12]];   // low, mid, high
const STEP_AT = [0.8, 3.0, 4.6, 6.0];

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(PAL.paper);
scene.fog = new THREE.Fog(PAL.paper, 22, 48);                 // far things melt into the paper

// Toon shading = quantised light. A 3-texel gradient map turns N.L into three flat bands.
const bands = new Uint8Array([90, 170, 255]);
const grad = new THREE.DataTexture(bands, 3, 1, THREE.RedFormat);
grad.minFilter = grad.magFilter = THREE.NearestFilter; grad.needsUpdate = true;
const toon = (hex) => new THREE.MeshToonMaterial({ color: new THREE.Color(hex), gradientMap: grad });

scene.add(new THREE.HemisphereLight(0xffffff, 0xd9cfbf, 1.4));
const sun = new THREE.DirectionalLight(0xffffff, 2.2);
sun.position.set(-6, 14, 9); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -14, right: 14, top: 10, bottom: -10, near: 1, far: 40 }); sun.shadow.bias = -0.0004;
scene.add(sun);
const ground = new THREE.Mesh(new THREE.PlaneGeometry(80, 60), new THREE.ShadowMaterial({ color: 0x6b5d48, opacity: 0.22 }));
ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);

const camera = new THREE.PerspectiveCamera(40, W / H, 0.1, 200);
const effect = new OutlineEffect(renderer, { defaultThickness: 0.004, defaultColor: new THREE.Color(PAL.ink).toArray() });

// Camera flight: a Catmull-Rom spline through 4 points, travelled with smoother easing; look-at and lens keyed.
const path = splinePath([[-7, 5.2, 11.5], [-4, 3.1, 8.6], [2, 2.6, 7.4], [cellX(12) - 1.8, 2.5, 6.0]]);
const camKeys = { look: [[0, [-1, 0.6, 0]], [3, [1, 0.7, 0]], [6.2, [cellX(12), 1.1, 0]], [8, [cellX(12), 1.25, 0]]],
                  lens: [[0, 30], [4, 32], [8, 40]] };

let objs = {};
async function setup() {
  const gltf = await new GLTFLoader().loadAsync('/assets/glb/ep01_binary_search.glb');
  scene.add(gltf.scene);
  const hide = /^(Dictionary|NumberLine|Tablet|GuessMarker|Cell_Ghost|Val_Ghost|Book_|Wedge_)/;
  gltf.scene.traverse((o) => {
    if (hide.test(o.name)) o.visible = false;
    if (!o.isMesh) return;
    o.castShadow = o.receiveShadow = true;
    const n = o.name + '|' + (o.parent?.name || '');
    let c = PAL.cream;
    if (/Val_|Idx_|Label/.test(n)) c = PAL.ink;
    else if (/Ptr_Low/.test(n)) c = PAL.low; else if (/Ptr_High/.test(n)) c = PAL.high; else if (/Ptr_Mid/.test(n)) c = PAL.mid;
    else if (/RangeBar/.test(n)) c = PAL.window;
    o.material = toon(c);
  });
  for (const n of ['Ptr_Low', 'Ptr_Mid', 'Ptr_High', 'RangeBar']) objs[n] = gltf.scene.getObjectByName(n);
  for (let i = 0; i < 16; i++) objs['Cell_' + i] = gltf.scene.getObjectByName('Cell_' + String(i).padStart(2, '0'));
  objs.base = new Map(); gltf.scene.traverse((o) => objs.base.set(o, { p: o.position.clone(), s: o.scale.clone() }));
  objs.cellMats = [...Array(16)].map((_, i) => { const m = []; objs['Cell_' + i].traverse((o) => o.isMesh && !/Val_|Idx_/.test(o.name) && m.push(o.material)); return m; });
  return true;
}

const pop = springEase(0.35, 14);
function ptrIndex(t, w) { let v = STEPS[0][w]; for (let k = 1; k < 4; k++) v = mix(v, STEPS[k][w], smoother(seg(t, STEP_AT[k] - 0.45, STEP_AT[k]))); return v; }
const cream = new THREE.Color(PAL.cream), slate = new THREE.Color(PAL.slate), teal = new THREE.Color(PAL.found);

function seek(t) {
  const step = STEP_AT.filter((s) => t >= s).length - 1;
  const lo = ptrIndex(t, 0), mi = ptrIndex(t, 1), hi = ptrIndex(t, 2);
  const lift = 0.35 * pop(seg(t, STEP_AT[3], STEP_AT[3] + 0.9));   // pointers ride up with the found cell
  for (const [n, x] of [['Ptr_Low', lo], ['Ptr_High', hi], ['Ptr_Mid', mi]]) {
    const o = objs[n], b = objs.base.get(o);
    o.position.set(b.p.x + (cellX(x) - cellX(n === 'Ptr_Low' ? 0 : n === 'Ptr_High' ? 15 : 7)), b.p.y + lift, b.p.z);
  }
  objs.Ptr_Mid.visible = t > STEP_AT[0] - 0.2;
  objs.Ptr_Mid.scale.setScalar(Math.max(0.001, pop(seg(t, STEP_AT[0] - 0.2, STEP_AT[0] + 0.5))));
  const rb = objs.RangeBar, rbb = objs.base.get(rb);       // range bar spans the live cells
  rb.scale.set(rbb.s.x * (hi - lo + 1) / 16, rbb.s.y, rbb.s.z); rb.position.x = rbb.p.x + cellX((lo + hi) / 2);
  for (let i = 0; i < 16; i++) {
    let dropAt = -1; for (let k = 1; k < 4; k++) if (dropAt < 0 && (i < STEPS[k][0] || i > STEPS[k][2])) dropAt = STEP_AT[k];
    const d = dropAt < 0 ? 0 : smoother(seg(t, dropAt, dropAt + 0.5));
    const found = i === 12 ? smoother(seg(t, STEP_AT[3], STEP_AT[3] + 0.3)) : 0;
    const o = objs['Cell_' + i], b = objs.base.get(o);
    o.position.y = b.p.y - 0.3 * d + (i === 12 ? lift : 0);
    for (const m of objs.cellMats[i]) m.color.copy(cream).lerp(slate, d * 0.85).lerp(teal, found);
  }
  const p = path(smoother(seg(t, 0, DURATION)));
  camera.position.set(...p);
  camera.lookAt(...keys(camKeys.look, t));
  camera.fov = lensToFovY(keys(camKeys.lens, t), W / H); camera.updateProjectionMatrix();
  effect.render(scene, camera);
}
window.studio = { duration: DURATION, fps: FPS, seek, canvas: renderer.domElement };
window.studioReady = setup();
