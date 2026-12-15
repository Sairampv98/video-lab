// Rough.js whiteboard: Episode 1, attempt two (jump ten pages at a time, overshoot, step back).
// Rough.js draws hand-drawn shapes with random wobble; a fixed `seed` per shape makes the wobble identical every frame.
// Strokes "draw on" by animating stroke-dashoffset from the path length to 0.
import rough from 'roughjs';
import { seg, outCubic, inOutCubic, mix } from '/tools/motion.js';
const NS = 'http://www.w3.org/2000/svg';
const svg = document.createElementNS(NS, 'svg'); svg.setAttribute('width', 1920); svg.setAttribute('height', 1080);
document.getElementById('stage').appendChild(svg);
const rc = rough.svg(svg);
const INK = '#1B1F2A', RED = '#EF4444', BLUE = '#3B82F6', AMBER = '#F5B731';
const add = (node, t0, t1) => { svg.appendChild(node); const paths = [...node.querySelectorAll('path')];
  paths.forEach((p) => { const L = p.getTotalLength(); p.dataset.len = L; p.style.strokeDasharray = L; });
  return { node, paths, t0, t1 }; };
const text = (s, x, y, size, color, t0, font = 'Caveat', weight = 700) => { const e = document.createElementNS(NS, 'text');
  Object.assign(e.style, { font: `${weight} ${size}px ${font}`, fill: color }); e.setAttribute('x', x); e.setAttribute('y', y); e.textContent = s; svg.appendChild(e);
  return { e, t0 }; };
const items = [], labels = [];
labels.push(text('Attempt two: jump ten pages at a time', 96, 130, 72, INK, 0, 'Inter', 800));
const X0 = 110, W = 17, GAP = 0;            // 100 boxes = pages 1..100, target page 47
for (let i = 0; i < 100; i++) items.push(add(rc.rectangle(X0 + i * W, 520, W - 3, 60, { seed: 11 + i, roughness: 1.1, stroke: INK, strokeWidth: 1.6, fill: i === 46 ? AMBER : undefined, fillStyle: 'hachure', hachureGap: 4 }), 0.2 + i * 0.006, 0.5 + i * 0.006));
const jumps = [0, 10, 20, 30, 40, 50];       // jump from page 1 to 11, 21 ... 51 (overshoot 47)
jumps.slice(1).forEach((p, k) => { const a = X0 + jumps[k] * W + 8, b = X0 + p * W + 8;
  items.push(add(rc.path(`M ${a} 505 Q ${(a + b) / 2} ${400} ${b} 505`, { seed: 300 + k, stroke: BLUE, strokeWidth: 3, roughness: 0.8 }), 1.6 + k * 0.55, 2.0 + k * 0.55)); });
labels.push(text('overshoot!', X0 + 50 * W - 40, 380, 56, RED, 4.5));
for (let k = 0; k < 4; k++) { const a = X0 + (50 - k) * W + 8, b = X0 + (49 - k) * W + 8;
  items.push(add(rc.path(`M ${a} 600 Q ${(a + b) / 2} ${640} ${b} 600`, { seed: 400 + k, stroke: RED, strokeWidth: 3, roughness: 0.8 }), 5.0 + k * 0.35, 5.3 + k * 0.35)); }
labels.push(text('5 jumps + 4 steps back = 9 looks, not 47', 96, 760, 64, INK, 6.6));
labels.push(text('Why stop at one level?', 96, 880, 64, '#8B5CF6', 7.6));
items.push(add(rc.ellipse(X0 + 46.5 * W, 550, 70, 110, { seed: 900, stroke: '#2EC4B6', strokeWidth: 4, roughness: 1.4 }), 6.2, 6.6));
window.studioReady = (async () => { await document.fonts.ready; return true; })();
window.studio = { duration: 9, fps: 30, seek(t) {
  for (const it of items) { const p = outCubic(seg(t, it.t0, it.t1)); it.node.style.opacity = p > 0 ? 1 : 0;
    it.paths.forEach((path) => { path.style.strokeDashoffset = (1 - p) * path.dataset.len; }); }
  for (const l of labels) { const p = outCubic(seg(t, l.t0, l.t0 + 0.4)); l.e.style.opacity = p; l.e.setAttribute('transform', `translate(0 ${mix(16, 0, p)})`); }
} };
