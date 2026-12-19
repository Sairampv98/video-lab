// e04-11 (25.8 s): "queue" = tail (French), Latin cauda; 1837 Carlyle bread lines of Paris.
import { board, INK, INK2, RED, BLUE, AMBER, ACCENT, CREAM, WOOD, GREEN } from '../roughkit.js';

const { rc, add, text, seek } = board();
text('The word itself is a picture', 96, 112, 72, INK, 0.1, 'Inter', 800);

// the tail: a big curl on the left
add(rc.path('M 210 340 C 110 430 120 610 300 636 C 470 660 560 520 690 500 C 790 485 830 420 900 404', { seed: 11, stroke: WOOD, strokeWidth: 18, roughness: 1.0 }), 2.45, 4.6);
add(rc.path('M 900 404 C 890 372 860 352 832 352', { seed: 12, stroke: WOOD, strokeWidth: 18, roughness: 0.8 }), 4.3, 4.7);
text('queue (French) = tail', 180, 268, 62, WOOD, 2.9, 'Caveat', 700);
text('Latin: cauda', 180, 330, 50, INK2, 4.9, 'Caveat', 700);

// a line of people after the tail
const COLS = ['#e4572e', '#17bebb', '#ffc914', '#76b041', '#8e6cbf', '#2e86de'];
for (let i = 0; i < 6; i++) {
  const x = 1010 + i * 92, y = 470 + (i % 2) * 14;
  add(rc.circle(x, y, 66, { seed: 50 + i, roughness: 1.0, stroke: INK, strokeWidth: 4, fill: COLS[i], fillStyle: 'solid' }), 5.0 + i * 0.22, 5.5 + i * 0.22);
}
text('a line of people', 1040, 590, 56, INK, 5.4, 'Caveat', 700);

// the quote card (Carlyle, 1837)
add(rc.rectangle(1180, 190, 650, 250, { seed: 71, roughness: 1.1, stroke: INK, strokeWidth: 4, fill: '#FFFBF2', fillStyle: 'solid' }), 9.6, 10.4);
text('"the bakers\' shops have got', 1218, 266, 40, INK, 10.0, 'Caveat', 700);
text('their Queues, or Tails"', 1218, 326, 48, INK, 10.4, 'Caveat', 700);
text('Thomas Carlyle, The French Revolution', 1218, 386, 28, INK2, 10.9, 'Inter', 600);
text('1837', 1218, 424, 30, INK2, 11.2, 'Inter', 700);

// timeline 1837 ... 1961
add(rc.line(150, 890, 1770, 890, { seed: 81, stroke: INK, strokeWidth: 4, roughness: 0.8 }), 7.2, 8.2);
const dates = [['1837', 210], ['1908', 470], ['1909', 700], ['1917', 930], ['1946', 1160], ['1953', 1420], ['1961', 1670]];
dates.forEach(([d, x], i) => {
  const hot = i === 0;
  add(rc.circle(x, 890, hot ? 26 : 16, { seed: 90 + i, roughness: 0.8, stroke: INK, strokeWidth: 3, fill: hot ? AMBER : '#8C8577', fillStyle: 'solid' }), 7.8 + i * 0.06, 8.1 + i * 0.06);
  text(d, x, 846, 38, hot ? INK : '#8C8577', 8.0 + i * 0.06, 'Inter', hot ? 800 : 600, { anchor: 'middle' });
});

// amber ring that pulses on 1837
const ring = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
ring.setAttribute('cx', 210); ring.setAttribute('cy', 890); ring.setAttribute('r', 34);
ring.setAttribute('fill', 'none'); ring.setAttribute('stroke', AMBER); ring.setAttribute('stroke-width', 6);
document.querySelector('#stage svg').appendChild(ring);

const baseSeek = seek;
window.studio = { duration: 25.8, fps: 30, seek(t) {
  baseSeek(t);
  const on = t >= 8.6;
  ring.style.opacity = on ? 0.55 + 0.45 * Math.sin((t - 8.6) * 3.2) : 0;
} };
window.studioReady = document.fonts.ready.then(() => { seek(0); return true; });
