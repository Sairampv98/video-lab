// "finn-fern-3d" look (dark cinematic 3D cutaway, glowing CRT pill title, world-anchored callout tags, slow dolly),
// rebuilt in three.js (MIT). The finn skill has no licence, so it is a design reference only; it also fetches Esri
// night imagery and archival photos, which we do not use. Story (Episode 2): the coat check room as a cutaway.
// Ten numbered hooks; a name's letters are added up and the remainder picks the hook. Labels are projected from
// world points (worldToScreen) and drawn in a 2D canvas over the WebGL frame, so the clip is one canvas grab.
import * as THREE from 'three';
import { seg, outCubic, inOutCubic, smoother, mix } from '/tools/motion.js';
const W = 1920, H = 1080;
const gl = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); gl.setSize(W, H); gl.setPixelRatio(1);
gl.outputColorSpace = THREE.SRGBColorSpace; gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.35;
gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene(); scene.background = new THREE.Color('#05070D'); scene.fog = new THREE.Fog('#05070D', 9, 22);
const cam = new THREE.PerspectiveCamera(32, W / H, 0.1, 60);
const M = (c, r = 0.8, m = 0, e) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m, emissive: e || 0x000000 });
const box = (w, h, d, mat, x, y, z) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); b.position.set(x, y, z); b.castShadow = b.receiveShadow = true; scene.add(b); return b; };
box(12, 0.2, 6, M('#1A2233'), 0, -0.1, 0);                          // floor slab (cut edge shows)
box(12, 4.5, 0.2, M('#141B2B'), 0, 2.25, -3);                       // back wall
box(0.2, 4.5, 6, M('#10161F'), -6, 2.25, 0);                        // side wall, cut away on the right
box(12.2, 0.25, 6.2, M('#2B3A55', 0.5, 0.3), 0, -0.32, 0);          // cut-edge trim
const counter = box(7, 1.1, 0.8, M('#3A2F2A', 0.6), 0, 0.55, 1.6); box(7.2, 0.08, 1, M('#C9A86A', 0.3, 0.6), 0, 1.14, 1.6);
const hooks = [];
for (let i = 0; i < 10; i++) { const x = -4.5 + i; const hook = new THREE.Mesh(new THREE.TorusGeometry(0.12, 0.03, 12, 24, Math.PI), M('#C9A86A', 0.25, 0.9));
  hook.position.set(x, 2.6, -2.8); hook.rotation.z = Math.PI; scene.add(hook); box(0.06, 0.35, 0.06, M('#C9A86A', 0.25, 0.9), x, 2.85, -2.85);
  const tag = box(0.36, 0.24, 0.02, M('#E8E2D0', 0.6, 0, 0x111111), x, 3.25, -2.86); hooks.push(new THREE.Vector3(x, 2.5, -2.7)); }
const bagMat = [M('#2EC4B6', 0.7), M('#F97316', 0.7), M('#8B5CF6', 0.7)];
const bags = [[9, 0], [0, 1], [1, 2]].map(([h, m]) => { const b = box(0.55, 0.7, 0.3, bagMat[m], -4.5 + h, 2.05, -2.6); b.visible = false; return { b, h }; });
const key = new THREE.SpotLight(0xffd9a0, 420, 24, 0.55, 0.6, 1.5); key.position.set(3, 6, 4); key.target.position.set(0, 2, -2.5); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); scene.add(key, key.target);
const rim = new THREE.DirectionalLight(0x6fa8ff, 1.6); rim.position.set(-6, 3, -4); scene.add(rim, new THREE.AmbientLight(0x223355, 0.6), new THREE.HemisphereLight(0x8fb4ff, 0x201810, 0.9));
box(9.6, 0.05, 0.05, M('#FFD9A0', 0.5, 0, 0xFFC070), 0, 3.6, -2.85);   // warm practical strip over the hooks
const out = document.createElement('canvas'); out.width = W; out.height = H; document.getElementById('stage').appendChild(out); const g = out.getContext('2d');
const toScreen = (v) => { const p = v.clone().project(cam); return [(p.x * 0.5 + 0.5) * W, (-p.y * 0.5 + 0.5) * H]; };
const names = [['ASHA', 9, '#2EC4B6', 'A+S+H+A = 1+19+8+1 = 29'], ['RAVI', 0, '#F97316', 'R+A+V+I = 18+1+22+9 = 50'], ['DEV', 1, '#8B5CF6', 'D+E+V = 4+5+22 = 31']];
function pill(text, a) { if (a <= 0) return; g.save(); g.globalAlpha = a; g.font = '700 46px "JetBrains Mono"'; const w = g.measureText(text).width + 90;
  g.shadowColor = 'rgba(255,255,255,.8)'; g.shadowBlur = 40; g.fillStyle = '#F4F7FF'; g.beginPath(); g.roundRect(960 - w / 2, 470, w, 110, 55); g.fill();
  g.shadowBlur = 0; g.fillStyle = '#0B0F1A'; g.textAlign = 'center'; g.fillText(text, 960, 542); g.restore(); }
function tag(v, label, sub, color, a, dir, rise = 90) { if (a <= 0) return; const [x, y] = toScreen(v); g.save(); g.globalAlpha = a;
  const bx = dir > 0 ? x + 40 : x - 40 - 420;                      // box to the right or the left of its leader
  g.strokeStyle = color; g.lineWidth = 3; g.beginPath(); g.moveTo(x, y); g.lineTo(x, y - rise); g.lineTo(x + 40 * dir, y - rise); g.stroke();   // up, then across: leaders never cross
  g.fillStyle = color; g.beginPath(); g.arc(x, y, 7, 0, 7); g.fill();
  g.fillStyle = 'rgba(8,12,22,.85)'; g.beginPath(); const by = y - rise;
  g.roundRect(bx, by - 38, 420, sub ? 96 : 64, 10); g.fill();
  g.fillStyle = '#FFFFFF'; g.font = '800 34px Inter'; g.fillText(label, bx + 18, by + 6);
  if (sub) { g.fillStyle = '#9FB3D1'; g.font = '500 24px "JetBrains Mono"'; g.fillText(sub, bx + 18, by + 42); } g.restore(); }
window.studioReady = (async () => { for (const f of ['800 52px Inter', '800 34px Inter', '700 40px Inter', '700 46px "JetBrains Mono"', '500 24px "JetBrains Mono"']) await document.fonts.load(f); return true; })();   // canvas text needs the faces loaded first
window.studio = { duration: 9, fps: 30, canvas: out, seek(t) {
  const p = smoother(seg(t, 0, 9));
  cam.position.set(mix(7.5, 0.6, p), mix(5.2, 2.9, p), mix(13, 8.2, p)); cam.lookAt(0, mix(1.5, 2.3, p), mix(-1, -2.5, p));
  bags.forEach(({ b }, i) => { const t0 = 3.0 + i * 1.6; b.visible = t >= t0; const q = outCubic(seg(t, t0, t0 + 0.5)); b.position.y = mix(3.2, 2.05, q); });
  gl.render(scene, cam); g.drawImage(gl.domElement, 0, 0);
  const v = g.createRadialGradient(960, 540, 400, 960, 540, 1150); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.55)'); g.fillStyle = v; g.fillRect(0, 0, W, H);
  pill('THE COAT CHECK PROBLEM', outCubic(seg(t, 0.2, 0.7)) * (1 - seg(t, 2.2, 2.6)));
  names.forEach(([n, h, c, sub], i) => { const t0 = 3.2 + i * 1.6; tag(hooks[h], `${n} → hook ${h}`, sub, c, outCubic(seg(t, t0, t0 + 0.4)), h === 9 ? -1 : 1, h === 0 ? 230 : 90); });
  g.fillStyle = `rgba(255,255,255,${outCubic(seg(t, 7.8, 8.3))})`; g.font = '700 40px Inter'; g.fillText('Sum of letters, remainder after dividing by 10', 96, 1010);
} };
