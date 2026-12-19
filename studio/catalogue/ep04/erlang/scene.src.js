// e04-12 (65.4 s): Erlang, the Copenhagen telephone exchange (1908), random calls, 1909/1917, the erlang (1946).
import { board, INK, INK2, RED, BLUE, AMBER, ACCENT, CREAM, WOOD, GREEN } from '../roughkit.js';
import { seg, outCubic, mix } from '/tools/motion.js';

const { rc, add, text, seek } = board();
text('The maths of lines comes from the telephone', 96, 112, 64, INK, 0.1, 'Inter', 800);

// ---- switchboard sketch on the left ----
add(rc.rectangle(120, 320, 540, 430, { seed: 11, roughness: 1.0, stroke: INK, strokeWidth: 5, fill: '#E8D9C0', fillStyle: 'solid' }), 0.9, 1.7);
text('switchboard · Copenhagen', 150, 296, 44, INK2, 1.5, 'Caveat', 700);
const sockets = [];
for (let r = 0; r < 2; r++) for (let c = 0; c < 5; c++) {
  const x = 190 + c * 98, y = 430 + r * 150;
  add(rc.circle(x, y, 46, { seed: 100 + r * 10 + c, roughness: 1.0, stroke: INK, strokeWidth: 4, fill: CREAM, fillStyle: 'solid' }), 1.5 + c * 0.06 + r * 0.08, 1.9 + c * 0.06 + r * 0.08);
  sockets.push([x, y]);
}
const cords = [[0, 1.9, 2.6], [4, 19.6, 20.5], [7, 32.1, 33.0], [2, 48.7, 49.6]];
for (const [si, t0, t1] of cords) {
  const [x, y] = sockets[si];
  const ex = x + (si % 2 ? 70 : -50), ey = 770;
  add(rc.path(`M ${x} ${y + 22} C ${x - 50} ${y + 150} ${ex + 40} ${ey - 90} ${ex} ${ey}`, { seed: 200 + si, stroke: '#B23A2B', strokeWidth: 7, roughness: 0.9 }), t0, t1);
  add(rc.circle(x, y + 26, 26, { seed: 220 + si, roughness: 0.8, stroke: INK, strokeWidth: 3, fill: '#D9CFBE', fillStyle: 'solid' }), t0, t0 + 0.4);
}
text('Agner Krarup Erlang', 120, 840, 52, INK, 4.5, 'Inter', 700);
text('joined the company and ran its new laboratory in 1908', 120, 900, 40, INK2, 8.4, 'Caveat', 700);

// ---- timeline ----
add(rc.line(890, 360, 1800, 360, { seed: 31, stroke: INK, strokeWidth: 4, roughness: 0.7 }), 2.8, 3.6);
const marks = [['1908', 960, 4.2], ['1909', 1225, 32.0], ['1917', 1490, 40.5], ['1946', 1730, 55.4]];
const markEls = [];
for (let i = 0; i < marks.length; i++) {
  const [yr, x, tOn] = marks[i];
  add(rc.circle(x, 360, 22, { seed: 300 + i, roughness: 0.8, stroke: INK, strokeWidth: 3, fill: '#D9CFBE', fillStyle: 'solid' }), 3.2 + i * 0.08, 3.5 + i * 0.08);
  const el = text(yr, x, 322, 44, '#8C8577', 3.4 + i * 0.08, 'Inter', 800, { anchor: 'middle' });
  markEls.push({ el, x, tOn });
}
// highlight circle that jumps to the active date
const ring = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
ring.setAttribute('cy', 360); ring.setAttribute('r', 32); ring.setAttribute('fill', 'none');
ring.setAttribute('stroke', AMBER); ring.setAttribute('stroke-width', 7);
document.querySelector('#stage svg').appendChild(ring);

// ---- notes line by line ----
const notes = [
  [4.4, '1908 · Erlang joins the Copenhagen Telephone Company'],
  [19.4, 'calls arrive whenever people feel like calling'],
  [32.0, '1909 · random calls still follow a predictable pattern'],
  [40.5, '1917 · formulas for lost calls and waiting time'],
  [48.6, 'used by telephone companies, including the British Post Office'],
  [55.4, '1946 · the unit of telephone traffic is named the erlang'],
];
const noteEls = notes.map(([t0, s], i) => text(s, 880, 500 + i * 62, 33, i === 1 ? INK2 : INK, t0, 'Inter', 600));

const baseSeek = seek;
window.studio = { duration: 65.4, fps: 30, seek(t) {
  baseSeek(t);
  // highlight the most recent mark and its note
  let cur = -1;
  for (let i = 0; i < markEls.length; i++) if (t >= markEls[i].tOn) cur = i;
  markEls.forEach((m, i) => { m.el.style.fill = i === cur ? '#1B1F2A' : '#8C8577'; });
  if (cur >= 0) {
    const prevX = cur > 0 ? markEls[cur - 1].x : markEls[0].x;
    const x = mix(prevX, markEls[cur].x, outCubic(seg(t, markEls[cur].tOn - 0.2, markEls[cur].tOn + 0.3)));
    ring.setAttribute('cx', x);
    ring.style.opacity = 0.5 + 0.5 * Math.sin((t - markEls[cur].tOn) * 3.0);
  } else ring.style.opacity = 0;
  // current note gets amber underline emphasis
  let ni = -1;
  for (let i = 0; i < notes.length; i++) if (t >= notes[i][0]) ni = i;
  noteEls.forEach((e, i) => { e.style.fontWeight = i === ni ? 700 : 400; e.style.fill = i === ni ? '#1B1F2A' : '#4A5262'; });
} };
window.studioReady = document.fonts.ready.then(() => { seek(0); return true; });
