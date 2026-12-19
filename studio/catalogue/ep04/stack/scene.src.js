// e04-04 (22.4 s): Attempt one — the stack from last episode hands back the newest item; that is the line-cutter.
import { board, INK, INK2, RED, BLUE, AMBER, ACCENT, CREAM } from '../roughkit.js';

const B = board();
const { rc, add, text, seek } = B;
text('Attempt one: a stack', 96, 118, 72, INK, 0.1, 'Inter', 800);
text('from last episode, with a push and a pop', 96, 176, 42, INK2, 0.5, 'Caveat', 700);

// the table and five plates: bottom to top = order of arrival
const CXT = 560, BASE = 880;
add(rc.rectangle(CXT - 280, BASE, 560, 22, { seed: 21, roughness: 1.1, stroke: INK, strokeWidth: 4, fill: '#D9CFBE', fillStyle: 'solid' }), 0.5, 1.0);
const names = ['Anil', 'Bhavna', 'Chetan', 'Divya', 'Esha'];
const plateY = (i) => BASE - 34 - i * 66;
const tDrop = [4.25, 4.95, 5.65, 6.35, 7.05];
for (let i = 0; i < 5; i++) {
  const cy = plateY(i);
  add(rc.ellipse(CXT, cy, 480, 62, { seed: 100 + i, roughness: 1.2, stroke: INK, strokeWidth: 4, fill: CREAM, fillStyle: 'solid' }), tDrop[i], tDrop[i] + 0.45);
  text(names[i], CXT, cy + 12, 40, INK, tDrop[i] + 0.25, 'Inter', 700, { anchor: 'middle' });
}
// push/pop arrows on the right of the plates
add(rc.path(`M ${CXT + 330} ${plateY(0) + 40} Q ${CXT + 360} ${plateY(2)} ${CXT + 330} ${plateY(4) - 20}`, { seed: 301, stroke: BLUE, strokeWidth: 5, roughness: 0.9 }), 4.3, 5.0);
text('push', CXT + 380, plateY(2) + 20, 52, BLUE, 4.7, 'Caveat', 700);
add(rc.path(`M ${CXT - 330} ${plateY(4) - 20} Q ${CXT - 360} ${plateY(2)} ${CXT - 330} ${plateY(0) + 40}`, { seed: 302, stroke: AMBER, strokeWidth: 5, roughness: 0.9 }), 9.9, 10.6);
text('pop', CXT - 470, plateY(2) + 20, 52, '#B47A00', 10.3, 'Caveat', 700);

// right-hand explanation
text('last in, first out', 1090, 340, 56, INK, 7.4, 'Inter', 700);
text('the last plate in', 1090, 420, 48, INK2, 11.2, 'Caveat', 700);
text('is the first plate out', 1090, 478, 48, INK2, 11.6, 'Caveat', 700);
// an arrow to the top plate (the newest)
add(rc.path('M 1080 560 C 980 560 900 560 820 560', { seed: 401, stroke: RED, strokeWidth: 5, roughness: 0.8 }), 11.1, 11.7);
add(rc.path('M 848 532 L 812 560 L 848 588', { seed: 402, stroke: RED, strokeWidth: 5, roughness: 0.8 }), 11.5, 11.9);
text('the newest item = who walked in last', 1090, 548, 40, RED, 11.7, 'Caveat', 700, { dur: 0.5 });

// red cross over the stack and the verdict
add(rc.line(CXT - 250, plateY(4) - 46, CXT + 250, plateY(0) + 42, { seed: 501, stroke: RED, strokeWidth: 10, roughness: 0.7 }), 17.5, 18.2);
add(rc.line(CXT + 250, plateY(4) - 46, CXT - 250, plateY(0) + 42, { seed: 502, stroke: RED, strokeWidth: 10, roughness: 0.7 }), 17.8, 18.5);
text('a stack IS the line-cutter', 1040, 680, 52, RED, 17.7, 'Inter', 800, { dur: 0.5, rise: 20 });
text('newest first ≠ first come, first served', 1040, 750, 44, INK2, 18.4, 'Caveat', 700);

window.studio = { duration: 22.4, fps: 30, seek };
window.studioReady = document.fonts.ready.then(() => { seek(0); return true; });
