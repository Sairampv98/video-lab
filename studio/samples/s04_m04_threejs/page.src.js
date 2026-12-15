// Sample s04 (M04 three.js toon): e01-03 "the problem, stated plainly". The Episode 1 GLB array, cel-shaded
// (MeshToonMaterial with a 3-band gradient map) with ink outlines (OutlineEffect); 400 more cells are merged into one
// mesh so the sorted row runs into the fog. Low dolly along the row, then a rise to show it never ends.
// Text is drawn on a 2D canvas over the WebGL frame, so the captured canvas holds both.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OutlineEffect } from 'three/addons/effects/OutlineEffect.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { loadTimeline, register, seg, outCubic, inOutCubic, smoother, springEase, mix, mixArr, logLerp, lensToFovY, PAL, loadFonts, fmt } from '../kit/kit.js';
const W = 1920, H = 1080;
window.studioReady = (async () => {
  const T = await loadTimeline(); const E = T.ev; const pop = springEase(0.45, 12);
  await loadFonts(); await document.fonts.load("700 30px 'JetBrains Mono'");
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1); renderer.setSize(W, H); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  const scene = new THREE.Scene(); scene.background = new THREE.Color(PAL.paper); scene.fog = new THREE.Fog(PAL.paper, 14, 60);
  const grad = new THREE.DataTexture(new Uint8Array([90, 170, 255]), 3, 1, THREE.RedFormat); grad.minFilter = grad.magFilter = THREE.NearestFilter; grad.needsUpdate = true;
  const toon = (hex) => new THREE.MeshToonMaterial({ color: new THREE.Color(hex), gradientMap: grad });
  scene.add(new THREE.HemisphereLight(0xffffff, 0xd9cfbf, 1.4));
  const sun = new THREE.DirectionalLight(0xffffff, 2.2); sun.position.set(-6, 14, 9); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -16, right: 30, top: 10, bottom: -10, near: 1, far: 60 }); sun.shadow.bias = -0.0004; scene.add(sun, sun.target);
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(400, 80), new THREE.ShadowMaterial({ color: 0x6b5d48, opacity: 0.22 }));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
  const camera = new THREE.PerspectiveCamera(35, W / H, 0.1, 300);
  const effect = new OutlineEffect(renderer, { defaultThickness: 0.004, defaultColor: new THREE.Color(PAL.ink).toArray() });
  const gltf = await new GLTFLoader().loadAsync('/assets/glb/ep01_binary_search.glb'); scene.add(gltf.scene);
  const hide = /^(Dictionary|NumberLine|Tablet|GuessMarker|Cell_Ghost|Val_Ghost|Book_|Wedge_|Ptr_|RangeBar)/;
  gltf.scene.traverse((o) => { if (hide.test(o.name)) o.visible = false; if (!o.isMesh) return; o.castShadow = o.receiveShadow = true;
    const n = o.name + '|' + (o.parent?.name || ''); o.material = toon(/Val_|Idx_|Label/.test(n) ? PAL.ink : PAL.cream); });
  // the row goes on: 400 more cells merged into one mesh (one draw call, outlines still work)
  const box = new THREE.BoxGeometry(0.9, 0.9, 0.9); const parts = [];
  for (let i = 16; i < 420; i++) { const g = box.clone(); g.translate(-7.5 + i, 0.45, 0); parts.push(g); }
  const more = new THREE.Mesh(mergeGeometries(parts), toon(PAL.cream)); more.castShadow = more.receiveShadow = true; scene.add(more);
  const cell12 = gltf.scene.getObjectByName('Cell_12');
  // 2D output canvas: WebGL frame + text
  const out = document.createElement('canvas'); out.width = W; out.height = H; document.getElementById('stage').appendChild(out); const g = out.getContext('2d');
  // camera keys [t, pos, look, lens]
  const K = [[0, [-13, 3.4, 8.2], [-5, 0.5, 0], 32], [E.long - 0.3, [-12.5, 3.0, 7.6], [-4.5, 0.5, 0], 32], [E.question - 0.6, [0.5, 1.7, 5.2], [6.5, 0.45, 0], 34],
             [E.person - 0.2, [3.0, 1.9, 5.6], [8, 0.5, 0], 34], [E.billion + 0.8, [8, 7.5, 11], [34, 0, 0], 28], [T.duration, [10, 7.9, 11.4], [38, 0, 0], 28]];
  const camAt = (t) => { let i = 0; while (i < K.length - 2 && t > K[i + 1][0]) i++; const [t0, p0, l0, f0] = K[i], [t1, p1, l1, f1] = K[i + 1];
    const p = inOutCubic(seg(t, t0, t1)); return [mixArr(p0, p1, p), mixArr(l0, l1, p), mix(f0, f1, p)]; };
  const card = (x, y, w, h, fill, stroke) => { g.save(); g.shadowColor = 'rgba(27,31,42,.18)'; g.shadowOffsetY = 6; g.shadowBlur = 0; g.fillStyle = fill; g.beginPath(); g.roundRect(x, y, w, h, 20); g.fill(); g.restore();
    if (stroke) { g.lineWidth = 4; g.strokeStyle = stroke; g.beginPath(); g.roundRect(x, y, w, h, 20); g.stroke(); } };
  const text = (s, x, y, font, color, a = 1, align = 'left') => { g.globalAlpha = a; g.font = font; g.fillStyle = color; g.textAlign = align; g.fillText(s, x, y); g.globalAlpha = 1; };
  const env = (t, a, b, d = 0.3) => outCubic(seg(t, a - d, a)) * (1 - seg(t, b - d, b));
  const v3 = new THREE.Vector3();
  function seek(t) {
    const [p, l, lens] = camAt(t); camera.position.set(...p); camera.lookAt(...l); camera.fov = lensToFovY(lens); camera.updateProjectionMatrix();
    sun.position.set(p[0] - 6, 14, 9); sun.target.position.set(p[0], 0, 0);
    // the cell we ask about rises a little and turns amber on "is this thing in the list"
    const q = pop(seg(t, E.thing - 0.2, E.thing + 0.6)) * (1 - seg(t, E.person - 0.6, E.person));
    if (cell12) { cell12.position.y = 0.45 * q; cell12.traverse((o) => { if (o.isMesh && !/Val_|Idx_/.test(o.name)) o.material.color.set(q > 0.05 ? PAL.mid : PAL.cream); }); }
    effect.render(scene, camera);
    g.clearRect(0, 0, W, H); g.drawImage(renderer.domElement, 0, 0);
    // title, then cards in the clear band under it (the near cells fill the lower frame)
    text('The problem, stated plainly', 96, 130, '800 64px Inter', PAL.ink, env(t, E.problem, E.long + 1.5));
    const a1 = env(t, E.long + 0.2, E.dictionary - 0.1); if (a1) { card(96, 170, 520, 110, '#FFFBF2', PAL.ink); text('a long, sorted list', 130, 242, '800 46px Inter', PAL.ink, a1); }
    const a2 = env(t, E.dictionary, E.contacts - 0.2); if (a2) { card(96, 170, 720, 110, '#FFFBF2', PAL.ink); text('dictionary: A → Z', 130, 242, '800 46px Inter', PAL.ink, a2); }
    const ex = [['contacts', 'Ana · Ben · Chloe …', E.contacts], ['account numbers', '1002 · 1017 · 1043 …', E.account], ['high scores', '9,850 · 9,410 · 8,990 …', E.high]];
    ex.forEach(([h, s, a], i) => { const k = outCubic(seg(t, a - 0.2, a + 0.2)) * (1 - seg(t, E.question - 0.4, E.question)); if (!k) return;
      const x = 96 + i * 580, y = 160 - (1 - k) * 30; g.globalAlpha = k; card(x, y, 540, 140, '#FFFBF2', PAL.ink); g.globalAlpha = 1;
      text(h, x + 30, y + 58, '800 42px Inter', PAL.low, k); text(s, x + 30, y + 108, "500 32px 'JetBrains Mono'", PAL.ink2, k); });
    const a4 = env(t, E.question, E.person - 0.2); if (a4) { card(96, 170, 820, 110, PAL.ink); text('Is it here?', 130, 242, '800 50px Inter', PAL.paper, a4);
      text('Where?', 470, 242, '800 50px Inter', PAL.mid, a4 * seg(t, E.where - 0.2, E.where + 0.1)); }
    // counter: pages, then entries rolling up to a billion, then "per second"
    const c1 = outCubic(seg(t, E.person - 0.2, E.person + 0.2)) * (1 - seg(t, E.fast - 0.5, E.fast - 0.1));
    if (c1) { const roll = inOutCubic(seg(t, E.billion - 0.6, E.billion + 0.9)); const n = Math.round(logLerp(1000, 1e9, roll));
      card(1080, 120, 744, 190, '#FFFBF2', PAL.ink);
      text(fmt(roll > 0.999 ? 1e9 : roll ? Math.round(n / 10 ** Math.max(0, Math.floor(Math.log10(n)) - 2)) * 10 ** Math.max(0, Math.floor(Math.log10(n)) - 2) : 1000), 1120, 225, '800 84px Inter', roll > 0.999 ? PAL.high : PAL.ink, c1);
      text(roll > 0.5 ? 'entries in a computer list' : 'pages in a dictionary', 1122, 282, '600 34px Inter', PAL.ink2, c1);
      const ps = seg(t, E.thousands - 0.2, E.thousands + 0.2); if (ps) { card(1080, 330, 744, 90, PAL.ink); text('asked thousands of times a second', 1112, 390, '700 36px Inter', PAL.paper, c1 * ps); } }
    const f = outCubic(seg(t, E.fast - 0.3, E.fast + 0.2)); if (f) { g.globalAlpha = f; card(560, 400, 800, 200, PAL.ink); g.globalAlpha = 1;
      text('fast really matters', 960, 525, '800 72px Inter', PAL.paper, f, 'center'); }
  }
  register(T.duration, seek, { canvas: out });
  seek(0); return true;
})().catch((e) => String(e && e.stack || e));
