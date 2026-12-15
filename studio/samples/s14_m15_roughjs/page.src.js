// Sample s14 (M15 Rough.js whiteboard): e01-05 "Attempt two: jump by ten". Hand-drawn boxes and arcs (seeded wobble,
// so the strokes never jitter between frames) draw on with stroke-dashoffset; every beat is keyed to a spoken word.
import rough from 'roughjs';
import { loadTimeline, register, seg, outCubic, inOutCubic, mix, clamp } from '../kit/kit.js';
const NS = 'http://www.w3.org/2000/svg';
const INK = '#1B1F2A', RED = '#EF4444', BLUE = '#3B82F6', AMBER = '#F5B731', TEAL = '#2EC4B6', PURPLE = '#8B5CF6', INK2 = '#4A5262';
window.studioReady = (async () => {
  const T = await loadTimeline(); const E = T.ev; const P = T.params;
  const svg = document.getElementById('svg');
  const cam = document.createElementNS(NS, 'g'); svg.appendChild(cam);
  const rc = rough.svg(svg);
  const strokes = [], labels = [], fades = [];
  const add = (node, t0, t1, parent = cam) => { parent.appendChild(node); const paths = [...node.querySelectorAll('path')];
    paths.forEach((p) => { const L = p.getTotalLength(); p.dataset.len = L; p.style.strokeDasharray = L; });
    const it = { node, paths, t0, t1 }; strokes.push(it); return it; };
  const text = (s, x, y, size, color, t0, opt = {}) => { const e = document.createElementNS(NS, 'text');
    Object.assign(e.style, { font: `${opt.weight || 700} ${size}px ${opt.font || 'Caveat'}`, fill: color });
    e.setAttribute('x', x); e.setAttribute('y', y); if (opt.anchor) e.setAttribute('text-anchor', opt.anchor); e.textContent = s;
    (opt.parent || cam).appendChild(e); const it = { e, t0, t1: opt.t1 ?? 1e9 }; labels.push(it); return it; };
  // title
  text('Attempt two: jump by ten', 96, 132, 70, INK, E.title - 0.3, { font: 'Inter', weight: 800, parent: svg });
  text('use the order a little', 100, 196, 56, INK2, E.title + 0.6, { parent: svg });
  // level 1: pages 1..100, the target is page 47
  const X0 = 110, W = 17, Y = 400, H = 62, TARGET = 47;
  const px = (page) => X0 + (page - 1) * W + (W - 3) / 2;
  for (let i = 0; i < 100; i++) add(rc.rectangle(X0 + i * W, Y, W - 3, H, { seed: 11 + i, roughness: 1.1, stroke: INK, strokeWidth: 1.6,
    fill: i === TARGET - 1 ? AMBER : undefined, fillStyle: 'hachure', hachureGap: 4 }), E.title + 0.2 + i * 0.008, E.title + 0.5 + i * 0.008);
  for (let k = 0; k < 10; k++) text(String(k * 10 + 1), px(k * 10 + 1), Y + H + 44, 30, INK2, E.title + 0.9, { font: 'JetBrains Mono', weight: 400, anchor: 'middle' });
  text('47', px(47), Y - 16, 34, '#B07A00', E.title + 1.0, { font: 'JetBrains Mono', anchor: 'middle', t1: E.jump - 0.2 });
  // jumps 1 -> 11 -> ... -> 51 (overshoot), then four steps back to 47
  const J = [1, 11, 21, 31, 41, 51];
  J.slice(1).forEach((p, k) => { const a = px(J[k]), b = px(p), t = E.jump + k * P.jump;
    add(rc.path(`M ${a} ${Y - 6} Q ${(a + b) / 2} ${Y - 110} ${b} ${Y - 6}`, { seed: 300 + k, stroke: BLUE, strokeWidth: 3.5, roughness: 0.8 }), t, t + P.jump * 0.9); });
  text('overshoot!', px(51) + 10, Y - 120, 60, RED, E.overshoot - 0.1, { t1: E.look - 0.2 });
  for (let k = 0; k < 4; k++) { const a = px(51 - k), b = px(50 - k), t = E.stepback + k * P.step;
    add(rc.path(`M ${a} ${Y + H + 4} Q ${(a + b) / 2} ${Y + H + 34} ${b} ${Y + H + 4}`, { seed: 400 + k, stroke: RED, strokeWidth: 3, roughness: 0.7 }), t, t + P.step * 0.9); }
  add(rc.ellipse(px(47), Y + H / 2, 46, 110, { seed: 900, stroke: TEAL, strokeWidth: 4.5, roughness: 1.4 }), E.found, E.found + 0.35);
  // the count, then "better"
  const card = document.createElementNS(NS, 'g'); cam.appendChild(card);
  text('for 1,000 pages:', 140, 620, 56, INK2, E.thousand - 0.1, { parent: card });
  text('≤ 100 jumps + 9 steps back', 140, 700, 76, INK, E.hundred - 0.1, { parent: card });
  add(rc.line(140, 722, 980, 716, { seed: 950, stroke: AMBER, strokeWidth: 6, roughness: 1.6 }), E.nine, E.nine + 0.4, card);
  text('Better.', 1080, 700, 80, TEAL, E.better - 0.05, { parent: card });
  add(rc.path('M 1290 662 L 1316 694 L 1372 618', { seed: 960, stroke: TEAL, strokeWidth: 7, roughness: 1.2 }), E.better + 0.15, E.better + 0.5, card);
  // level 2: the smaller piece (pages 41..50) lifts out of the row and is searched the same way
  const L2X = 330, L2W = 126, L2Y = 640, L2H = 96;
  const piece = add(rc.rectangle(X0 + 40 * W - 5, Y - 10, 10 * W + 7, H + 20, { seed: 1000, stroke: PURPLE, strokeWidth: 4, roughness: 1.3 }), E.look + 0.2, E.look + 0.6);
  add(rc.line(X0 + 40 * W - 5, Y + H + 10, L2X, L2Y - 8, { seed: 1001, stroke: PURPLE, strokeWidth: 2.5, roughness: 1.0 }), E.piece - 0.2, E.piece + 0.3);
  add(rc.line(X0 + 50 * W + 2, Y + H + 10, L2X + 10 * L2W, L2Y - 8, { seed: 1002, stroke: PURPLE, strokeWidth: 2.5, roughness: 1.0 }), E.piece - 0.2, E.piece + 0.3);
  for (let i = 0; i < 10; i++) add(rc.rectangle(L2X + i * L2W, L2Y, L2W - 12, L2H, { seed: 1100 + i, roughness: 1.2, stroke: INK, strokeWidth: 2.4,
    fill: 41 + i === TARGET ? AMBER : undefined, fillStyle: 'hachure', hachureGap: 7 }), E.piece + i * 0.04, E.piece + 0.3 + i * 0.04);
  for (let i = 0; i < 10; i++) text(String(41 + i), L2X + i * L2W + (L2W - 12) / 2, L2Y + 62, 40, INK, E.piece + 0.3 + i * 0.04, { font: 'Inter', weight: 700, anchor: 'middle' });
  text('the smaller piece', L2X, L2Y + L2H + 64, 54, PURPLE, E.smaller - 0.1);
  text('Why stop at one level?', 1880, 250, 76, PURPLE, E.why - 0.1, { anchor: 'end', parent: svg });
  // "and again": jumps inside the piece (by 3), then an even smaller piece
  const c2 = (p) => L2X + (p - 41) * L2W + (L2W - 12) / 2;
  [[41, 44], [44, 47]].forEach(([a, b], k) => add(rc.path(`M ${c2(a)} ${L2Y - 6} Q ${(c2(a) + c2(b)) / 2} ${L2Y - 90} ${c2(b)} ${L2Y - 6}`,
    { seed: 1200 + k, stroke: BLUE, strokeWidth: 4, roughness: 0.8 }), E.again + k * 0.4, E.again + k * 0.4 + 0.36));
  add(rc.rectangle(c2(46) - 58, L2Y - 8, 3 * L2W - 6, L2H + 16, { seed: 1300, stroke: PURPLE, strokeWidth: 4, roughness: 1.4 }), E.again2 - 0.1, E.again2 + 0.3);
  text('and again', c2(46) + 2 * L2W + 30, L2Y + L2H + 64, 54, PURPLE, E.again2);
  function seek(t) {
    for (const it of strokes) { const p = outCubic(seg(t, it.t0, it.t1)); it.node.style.opacity = p > 0 ? 1 : 0;
      it.paths.forEach((path) => { path.style.strokeDashoffset = (1 - p) * path.dataset.len; }); }
    for (const l of labels) { const p = outCubic(seg(t, l.t0, l.t0 + 0.35)) * (1 - seg(t, l.t1, l.t1 + 0.3));
      l.e.style.opacity = p; l.e.setAttribute('transform', `translate(0 ${mix(14, 0, p)})`); }
    card.style.opacity = 1 - seg(t, E.look - 0.3, E.look + 0.1);
    // camera: push in on the jumps (script: 1.6x), back out for the count, gentle push on the piece at the end
    const z = inOutCubic(seg(t, E.jump - 0.8, E.jump + 0.4)) * (1 - inOutCubic(seg(t, E.thousand - 0.9, E.thousand + 0.1)));
    const z2 = inOutCubic(seg(t, E.again - 0.6, E.again + 1.2));
    const s = 1 + 0.6 * z + 0.07 * z2, cx = mix(960, 760, z), cy = mix(540, 430, z) + 70 * z2;
    cam.setAttribute('transform', `translate(${960 - cx * s} ${540 - cy * s}) scale(${s})`);
  }
  register(T.duration, seek);
  await document.fonts.ready; seek(0); return true;
})().catch((e) => String(e && e.stack || e));
