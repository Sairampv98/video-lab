// Builds all episode scenes and writes them as GLB files.
import { exportGLB, resetMaterials } from './common.mjs';
import { buildEp01 } from './ep01.mjs';
import { buildEp02 } from './ep02.mjs';
import { buildEp03 } from './ep03.mjs';

const out = process.argv[2] || '.';
const jobs = [
  ['ep01_binary_search.glb', buildEp01],
  ['ep02_hash_table.glb', buildEp02],
  ['ep03_stack.glb', buildEp03],
];
for (const [file, build] of jobs) {
  resetMaterials();
  const scene = build();
  const path = `${out}/${file}`;
  await exportGLB(scene, path);
  console.log('wrote', path);
}
