// Shared helpers for building the episode scenes and exporting them as GLB.
import * as THREE from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { TextGeometry } from 'three/addons/geometries/TextGeometry.js';
import { FontLoader } from 'three/addons/loaders/FontLoader.js';
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';

// GLTFExporter uses the browser FileReader to turn its Blob into bytes.
if (typeof globalThis.FileReader === 'undefined') {
  globalThis.FileReader = class {
    readAsArrayBuffer(blob) {
      blob.arrayBuffer().then((buf) => { this.result = buf; this.onloadend && this.onloadend(); });
    }
    readAsDataURL(blob) {
      blob.arrayBuffer().then((buf) => {
        this.result = 'data:' + (blob.type || 'application/octet-stream') + ';base64,' + Buffer.from(buf).toString('base64');
        this.onloadend && this.onloadend();
      });
    }
  };
}

const require = createRequire(import.meta.url);
const fontPath = require.resolve('three/examples/fonts/helvetiker_bold.typeface.json');
export const FONT = new FontLoader().parse(JSON.parse(readFileSync(fontPath, 'utf8')));

export { THREE };

const matCache = new Map();
// One named material per colour role, so Blender shows readable material names.
export function mat(name, color, opts = {}) {
  const key = name;
  if (!opts.unique && matCache.has(key)) return matCache.get(key);
  const m = new THREE.MeshStandardMaterial({ color, roughness: opts.roughness ?? 0.6, metalness: opts.metalness ?? 0.0 });
  m.name = name;
  if (opts.opacity !== undefined) { m.transparent = true; m.opacity = opts.opacity; }
  if (opts.emissive) { m.emissive = new THREE.Color(opts.emissive); m.emissiveIntensity = 1; }
  if (!opts.unique) matCache.set(key, m);
  return m;
}

export function resetMaterials() { matCache.clear(); }

export function named(obj, name) { obj.name = name; return obj; }

export function group(name, children = []) {
  const g = new THREE.Group();
  g.name = name;
  for (const c of children) g.add(c);
  return g;
}

export function box(name, w, h, d, material) {
  return named(new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material), name);
}

export function cyl(name, rTop, rBottom, h, material, seg = 32, open = false) {
  return named(new THREE.Mesh(new THREE.CylinderGeometry(rTop, rBottom, h, seg, 1, open), material), name);
}

// Extruded 3D text, centred on its own origin (x and y), front face at z = depth / 2.
export function text(name, str, size, material, depth = 0.04) {
  const geo = new TextGeometry(str, { font: FONT, size, depth, curveSegments: 6, bevelEnabled: false });
  geo.computeBoundingBox();
  const bb = geo.boundingBox;
  geo.translate(-(bb.max.x + bb.min.x) / 2, -(bb.max.y + bb.min.y) / 2, -depth / 2);
  return named(new THREE.Mesh(geo, material), name);
}

// A multiplication sign built from two thin bars, since the font has no × glyph.
export function timesSign(name, size, material, depth = 0.04) {
  const g = group(name);
  const a = box(name + '_BarA', size * 0.95, size * 0.16, depth, material);
  const b = box(name + '_BarB', size * 0.95, size * 0.16, depth, material);
  a.rotation.z = Math.PI / 4; b.rotation.z = -Math.PI / 4;
  g.add(a, b);
  return g;
}

// A downward arrow whose origin is at its tip, so it can be placed right on top of a cell.
export function arrow(name, color, label, labelMat, labelY = 1.35) {
  const m = mat('Mat_' + name, color);
  const head = cyl(name + '_Head', 0, 0.22, 0.35, m);
  head.rotation.x = Math.PI; head.position.y = 0.175;
  const shaft = cyl(name + '_Shaft', 0.07, 0.07, 0.7, m);
  shaft.position.y = 0.35 + 0.35;
  const g = group(name, [head, shaft]);
  if (label) {
    const t = text(name + '_Label', label, 0.28, labelMat || m);
    t.position.y = labelY;
    g.add(t);
  }
  return g;
}

export function exportGLB(scene, path) {
  scene.updateMatrixWorld(true);
  return new Promise((resolve, reject) => {
    new GLTFExporter().parse(scene, (result) => {
      writeFileSync(path, Buffer.from(result));
      resolve(path);
    }, reject, { binary: true, onlyVisible: false });
  });
}
