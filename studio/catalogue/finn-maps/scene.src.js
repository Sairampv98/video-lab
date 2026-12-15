// "finn-maps" look (3D spinning globe in space, glowing coastlines, pulsing badge), rebuilt with three.js (MIT) and
// Natural Earth land (public domain) drawn into an equirectangular canvas texture with d3-geo. The finn skill is 9:16
// and uses Esri imagery; this is 16:9 for the channel and uses no imagery. Story (Episode 1 aside): a ring narrows on
// one place the way binary search narrows a range. Composite: WebGL frame, then labels drawn in a 2D canvas on top.
import * as THREE from 'three';
import * as d3 from 'd3';
import land from '../../assets/third_party/natural-earth/ne_110m_land.json';
import { seg, outCubic, inOutCubic, smoother, mix } from '/tools/motion.js';
const W = 1920, H = 1080;
const tex = document.createElement('canvas'); tex.width = 4096; tex.height = 2048; const tg = tex.getContext('2d');
const eq = d3.geoEquirectangular().fitSize([4096, 2048], { type: 'Sphere' }), gp = d3.geoPath(eq, tg);
tg.fillStyle = '#0B2A4A'; tg.fillRect(0, 0, 4096, 2048);
tg.strokeStyle = 'rgba(120,180,255,.10)'; tg.lineWidth = 2; tg.beginPath(); gp(d3.geoGraticule10()); tg.stroke();
tg.fillStyle = '#2F5D50'; tg.beginPath(); gp(land); tg.fill();
tg.shadowColor = '#7FF3FF'; tg.shadowBlur = 18; tg.strokeStyle = '#9FF6FF'; tg.lineWidth = 3; tg.beginPath(); gp(land); tg.stroke();
const gl = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); gl.setSize(W, H); gl.setPixelRatio(1);
gl.outputColorSpace = THREE.SRGBColorSpace; gl.toneMapping = THREE.ACESFilmicToneMapping;
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(30, W / H, 0.1, 100);
const t3 = new THREE.CanvasTexture(tex); t3.colorSpace = THREE.SRGBColorSpace; t3.anisotropy = 8;
const globe = new THREE.Mesh(new THREE.SphereGeometry(1, 128, 96), new THREE.MeshStandardMaterial({ map: t3, roughness: 0.85, metalness: 0 }));
scene.add(globe);
const atmo = new THREE.Mesh(new THREE.SphereGeometry(1.06, 96, 64), new THREE.ShaderMaterial({ transparent: true, side: THREE.BackSide, depthWrite: false,
  vertexShader: 'varying vec3 n; void main(){ n = normalize(normalMatrix * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
  fragmentShader: 'varying vec3 n; void main(){ float i = pow(0.75 - dot(n, vec3(0.,0.,1.)), 3.); gl_FragColor = vec4(0.35,0.75,1.,1.) * i; }' }));
scene.add(atmo);
const sun = new THREE.DirectionalLight(0xffffff, 2.6); sun.position.set(-3, 2, 4); scene.add(sun, new THREE.AmbientLight(0x406080, 0.6));
let s0 = 3; const rnd = () => ((s0 = (s0 * 16807) % 2147483647) / 2147483647);
const sp = new Float32Array(3000 * 3); for (let i = 0; i < sp.length; i++) sp[i] = (rnd() - 0.5) * 80;
const stars = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(sp, 3)), new THREE.PointsMaterial({ size: 0.08, color: 0xbfd8ff }));
scene.add(stars);
const out = document.createElement('canvas'); out.width = W; out.height = H; document.getElementById('stage').appendChild(out); const g = out.getContext('2d');
const TARGET = [36.8, -1.3];                                     // Nairobi (lon, lat)
const ll2v = (lon, lat) => { const p = (90 - lat) * Math.PI / 180, th = (lon + 180) * Math.PI / 180;
  return new THREE.Vector3(-Math.sin(p) * Math.cos(th), Math.cos(p), Math.sin(p) * Math.sin(th)); };   // matches SphereGeometry UVs
window.studioReady = (async () => { for (const f of ['800 52px Inter', '700 40px Inter', '600 32px "JetBrains Mono"']) await document.fonts.load(f); return true; })();   // canvas text needs the faces loaded first
window.studio = { duration: 9, fps: 30, canvas: out, seek(t) {
  const p = smoother(seg(t, 0.5, 6.0));
  const spin = mix(-2.2, 0, p);                                  // rotate the globe so the target turns to face the camera
  const v = ll2v(...TARGET); const face = Math.atan2(v.x, v.z);
  globe.rotation.y = -face + spin; globe.rotation.x = mix(0.25, (TARGET[1] * Math.PI) / 180, p); atmo.rotation.copy(globe.rotation);
  const dist = mix(5.2, 2.15, inOutCubic(seg(t, 2.5, 7.0)));
  cam.position.set(0, 0, dist); cam.lookAt(0, 0, 0); stars.rotation.y = t * 0.01;
  gl.render(scene, cam);
  g.drawImage(gl.domElement, 0, 0);
  const wp = v.clone().applyEuler(globe.rotation).project(cam), sx = (wp.x * 0.5 + 0.5) * W, sy = (-wp.y * 0.5 + 0.5) * H;
  const a = outCubic(seg(t, 5.6, 6.2));
  // narrowing rings: each one half the radius of the one before, like the range in binary search
  for (let i = 0; i < 5; i++) { const ri = 360 / 2 ** i, on = seg(t, 5.8 + i * 0.35, 6.1 + i * 0.35);
    g.strokeStyle = `rgba(255,92,92,${on * (i === 4 ? 1 : 0.55)})`; g.lineWidth = i === 4 ? 6 : 3; g.beginPath(); g.arc(sx, sy, ri, 0, 7); g.stroke(); }
  const pulse = 1 + 0.25 * Math.sin(t * 8); g.fillStyle = `rgba(255,92,92,${a})`; g.beginPath(); g.arc(sx, sy, 10 * pulse, 0, 7); g.fill();
  g.globalAlpha = a; g.fillStyle = 'rgba(5,10,20,.8)'; g.beginPath(); g.roundRect(sx + 44, sy - 96, 300, 116, 12); g.fill();
  g.fillStyle = '#FFFFFF'; g.font = '800 52px Inter'; g.fillText('NAIROBI', sx + 60, sy - 40);
  g.font = '600 32px "JetBrains Mono"'; g.fillStyle = '#9FF6FF'; g.fillText('1.3°S  36.8°E', sx + 60, sy + 4); g.globalAlpha = 1;
  g.fillStyle = '#FFFFFF'; g.font = '800 64px Inter'; g.globalAlpha = outCubic(seg(t, 0.2, 0.8)); g.fillText('Halve the search area, again and again', 96, 120); g.globalAlpha = 1;
} };
