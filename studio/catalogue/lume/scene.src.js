// Lume: Episode 1 "halve the pile" with real 3D HTML elements. Each cell is an HTML card (real text, CSS styling)
// placed and rotated in 3D by a <lume-element3d>; Lume turns position/rotation attributes into CSS 3D matrices.
// (A first try used <lume-box> WebGL meshes with lights and shadows: see NOTES.md for why we dropped it.)
// Lume redraws in requestAnimationFrame. tools/vclock.js replaces that clock, so seek(t) sets attributes,
// lets Lume's reactive updates run (a microtask), then advances virtual time by one frame to trigger the draw.
import * as LUME from 'lume';
import { outCubic, smoother, seg, springEase } from '/tools/motion.js';
LUME.defineElements();
const VALUES = [3, 8, 12, 17, 21, 26, 30, 35, 41, 47, 52, 58, 63, 70, 77, 85];
const STEPS = [[0, 15], [8, 15], [12, 15], [12, 12]];   // low, high after each comparison while finding 63
const STEP_AT = [1.0, 3.0, 5.0, 7.0];
const root = document.getElementById('root');
const cellX = (i) => (i - 7.5) * 110;
const boxes = VALUES.map((v, i) => {
  const b = document.createElement('lume-element3d');
  b.setAttribute('size', '96 120'); b.setAttribute('mount-point', '0.5 1');   // rotates about its centre: lift it by half its height so it clears the floor
  b.innerHTML = `<div class="card"><b>${v}</b><i>${i}</i></div>`;
  root.appendChild(b); return b;
});
const pop = springEase(0.5, 12);
const STAND = -62;   // degrees a live card leans up toward the camera; 0 = flat on the floor
function seek(t) {
  let k = STEP_AT.filter((s) => t >= s).length - 1;           // which comparison we are past
  boxes.forEach((b, i) => {
    let drop = 0, lift = 0, cls = 'card';
    for (let s = 0; s < STEPS.length; s++) {
      const [lo, hi] = STEPS[s];
      if (i < lo || i > hi) { const p = smoother(seg(t, STEP_AT[s], STEP_AT[s] + 0.7)); drop = Math.max(drop, p); }
    }
    if (i === 12) lift = pop(seg(t, 7.2, 8.0));
    if (drop > 0.5) cls = 'card out';
    if (i === 12 && t >= 7.2) cls = 'card found';
    b.firstElementChild.className = cls;
    // standing cards lean toward the camera; dropped ones fall flat onto the floor
    b.setAttribute('position', `${cellX(i)} 60 ${56 * (1 - drop) + lift * 70}`);
    b.setAttribute('rotation', `${STAND * (1 - drop)} 0 0`);
    b.setAttribute('opacity', String(1 - 0.35 * drop));
  });
  const swing = -8 + 8 * smoother(seg(t, 0, 8.5));
  root.setAttribute('rotation', `${38 + 8 * smoother(seg(t, 6.5, 8.5))} ${swing} 0`);
  return Promise.resolve().then(() => vclock.advanceTo(t * 1000 + 16.7));
}
window.studio = { duration: 9, fps: 30, seek, forwardOnly: true };
window.studioReady = customElements.whenDefined('lume-scene').then(() => document.fonts.ready).then(() => new Promise((r) => { vclock.advanceTo(100); r(true); }));
