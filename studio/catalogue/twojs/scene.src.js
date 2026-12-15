// Two.js: Episode 3 "two stacks read 2 + 3 x 4". Tokens leave the expression one by one: numbers drop onto the
// number stack, operators onto the operator stack; at the end x pops with 4 and 3 to make 12, then + makes 14.
// Two.js keeps a scene graph and draws it with SVG; seek(t) sets every shape's position, then two.update() draws
// once, synchronously. We never call two.play(), so Two's own clock never runs.
import Two from 'two.js';
import { keys, outCubic, smoother, seg, PAL, loadFonts } from '/tools/motion.js';
const two = new Two({ type: Two.Types.svg, width: 1920, height: 1080 }).appendTo(document.getElementById('stage'));
const T = (s, x, y, size, color, weight = 800, family = 'Inter') => { const t = two.makeText(s, x, y, { size, fill: color, weight, family }); return t; };
T('Two stacks read it left to right', 960, 110, 62, PAL.ink);
T('2 + 3 × 4', 960, 190, 44, '#B8B0A0', 700, 'JetBrains Mono');   // the whole expression stays visible, faint
const ex = ['2', '+', '3', '×', '4'];
const EX_X = (i) => 700 + i * 130, EX_Y = 300;
// the two stacks: open-topped boxes
const box = (x, label, color) => { const r = two.makePath(x - 120, 470, x - 120, 900, x + 120, 900, x + 120, 470, true); r.noFill(); r.stroke = PAL.ink; r.linewidth = 8; r.closed = false;
  T(label, x, 960, 36, color, 700); };
const NX = 620, OX = 1300;
box(NX, 'numbers', PAL.low); box(OX, 'operators', PAL.hash);
const slotY = (k) => 850 - k * 96;
function token(s, color) { const g = two.makeGroup(); const r = two.makeRoundedRectangle(0, 0, 200, 80, 16); r.fill = color; r.stroke = PAL.ink; r.linewidth = 5;
  const t = T(s, 0, 4, 52, PAL.cream, 800, 'JetBrains Mono'); g.add(r, t); return g; }
// keyframes [t, x, y] for every token, written out from the algorithm's moves
const toks = {
  n2: { g: token('2', PAL.low), k: [[0, EX_X(0), EX_Y], [1.0, EX_X(0), EX_Y], [1.6, NX, slotY(0)], [7.0, NX, slotY(0)], [7.6, 960, 560], [9, 960, 560]] },
  plus: { g: token('+', PAL.hash), k: [[0, EX_X(1), EX_Y], [1.8, EX_X(1), EX_Y], [2.4, OX, slotY(0)], [7.0, OX, slotY(0)], [7.6, 960, 660], [9, 960, 660]] },
  n3: { g: token('3', PAL.low), k: [[0, EX_X(2), EX_Y], [2.6, EX_X(2), EX_Y], [3.2, NX, slotY(1)], [5.2, NX, slotY(1)], [5.8, 960, 560], [6.6, 960, 560]] },
  times: { g: token('×', PAL.hash), k: [[0, EX_X(3), EX_Y], [3.4, EX_X(3), EX_Y], [4.0, OX, slotY(1)], [5.2, OX, slotY(1)], [5.8, 960, 660], [6.6, 960, 660]] },
  n4: { g: token('4', PAL.low), k: [[0, EX_X(4), EX_Y], [4.2, EX_X(4), EX_Y], [4.8, NX, slotY(2)], [5.2, NX, slotY(2)], [5.8, 960, 760], [6.6, 960, 760]] },
  n12: { g: token('12', PAL.accent), k: [[0, 960, 660], [6.6, 960, 660], [7.0, NX, slotY(1)], [7.6, 960, 760], [9, 960, 760]] },
  n14: { g: token('14', PAL.found), k: [[0, 960, 660], [8.4, 960, 660], [9.0, NX, slotY(0)], [11, NX, slotY(0)]] },
};
const vis = { n3: [0, 6.6], times: [0, 6.6], n4: [0, 6.6], n12: [6.5, 8.4], n14: [8.3, 99], n2: [0, 8.4], plus: [0, 8.4] };
const note = T('', 960, 1030, 40, PAL.ink2, 600);
const NOTES = [[0, ''], [1.0, 'a number: push it on the number stack'], [1.8, 'an operator: push it on the operator stack'],
  [3.4, '× binds tighter than the + below it, so × waits on top'], [5.2, 'end of input: pop × with 4 and 3'], [6.6, '3 x 4 = 12 goes back on the stack'],
  [7.0, 'pop + with 12 and 2'], [8.4, '2 + 12 = 14. Not 20.']];
function at(k, t) { let i = 0; while (i < k.length - 2 && t >= k[i + 1][0]) i++;
  const [t0, x0, y0] = k[i], [t1, x1, y1] = k[i + 1]; const p = outCubic(seg(t, t0, t1));
  return [x0 + (x1 - x0) * p, y0 + (y1 - y0) * p - Math.sin(Math.PI * p) * (Math.abs(x1 - x0) > 50 ? 90 : 0)]; }
function seek(t) {
  for (const [name, o] of Object.entries(toks)) { const [x, y] = at(o.k, t); o.g.translation.set(x, y);
    const [a, b] = vis[name]; o.g.opacity = Math.min(seg(t, a, a + 0.15), 1 - seg(t, b - 0.15, b)) || (a === 0 && t < b - 0.15 ? 1 : 0); }
  note.value = NOTES.filter(([s]) => t >= s).pop()[1];
  two.update();
}
window.studio = { duration: 10.5, fps: 30, seek };
window.studioReady = loadFonts().then(() => { seek(0); return true; });
