// e04-13 (22.6 s): Kendall's A/S/c notation — arrivals, service, counters; our hall has c = 1.
import { board, INK, INK2, RED, BLUE, AMBER, ACCENT, CREAM, WOOD, GREEN } from '../roughkit.js';

const { rc, add, text, seek } = board();
text("Kendall's short code for a line", 96, 104, 64, INK, 0.1, 'Inter', 800);
text('1953 · David Kendall, British mathematician', 96, 168, 46, INK2, 1.9, 'Caveat', 700);

// A / S / c
text('A', 340, 330, 200, INK, 4.8, 'Inter', 800);
text('/', 620, 320, 160, INK2, 6.0, 'Inter', 600);
text('S', 890, 330, 200, INK, 7.0, 'Inter', 800);
text('/', 1170, 320, 160, INK2, 8.0, 'Inter', 600);
text('c', 1430, 330, 200, INK, 9.0, 'Inter', 800);

// A: people arrive (arrow + dots)
add(rc.path('M 190 600 L 520 600', { seed: 11, stroke: BLUE, strokeWidth: 7, roughness: 0.7 }), 9.8, 10.4);
add(rc.path('M 490 572 L 526 600 L 490 628', { seed: 12, stroke: BLUE, strokeWidth: 7, roughness: 0.7 }), 10.2, 10.5);
for (let i = 0; i < 4; i++) add(rc.circle(190 + i * 78, 540, 40, { seed: 20 + i, roughness: 0.9, stroke: INK, strokeWidth: 3, fill: AMBER, fillStyle: 'solid' }), 9.6 + i * 0.12, 10.0 + i * 0.12);
text('how people arrive', 220, 690, 46, INK, 10.0, 'Caveat', 700);

// S: service clock
add(rc.circle(920, 590, 170, { seed: 31, roughness: 1.0, stroke: INK, strokeWidth: 5, fill: CREAM, fillStyle: 'solid' }), 11.9, 12.5);
add(rc.line(920, 590, 920, 518, { seed: 32, stroke: INK, strokeWidth: 6, roughness: 0.5 }), 12.2, 12.5);
add(rc.line(920, 590, 976, 622, { seed: 33, stroke: RED, strokeWidth: 6, roughness: 0.5 }), 12.4, 12.7);
text('how long each is served', 790, 730, 46, INK, 12.3, 'Caveat', 700);

// c: number of counters
for (let i = 0; i < 3; i++) {
  const x = 1340 + i * 130;
  const open = i === 0;
  add(rc.rectangle(x, 520, 100, 130, { seed: 40 + i, roughness: 0.9, stroke: INK, strokeWidth: 4, fill: open ? '#CDEFD3' : '#E0D8C8', fillStyle: 'solid' }), 14.2 + i * 0.15, 14.6 + i * 0.15);
  add(rc.line(x + 16, 520, x + 84, 520, { seed: 50 + i, stroke: INK, strokeWidth: 6, roughness: 0.4 }), 14.4 + i * 0.15, 14.7 + i * 0.15);
}
text('how many counters are open', 1260, 730, 46, INK, 14.5, 'Caveat', 700);

// bottom: our hall = one counter
add(rc.rectangle(420, 810, 1080, 180, { seed: 61, roughness: 1.0, stroke: INK, strokeWidth: 4, fill: '#FFFBF2', fillStyle: 'solid' }), 17.6, 18.4);
add(rc.rectangle(470, 860, 150, 78, { seed: 62, roughness: 0.8, stroke: WOOD, strokeWidth: 4, fill: '#D9C2A6', fillStyle: 'solid' }), 17.9, 18.4);
text('our railway hall: one counter', 700, 892, 44, INK, 18.0, 'Inter', 700);
text('c = 1  →  a single-server queue', 700, 952, 48, '#1E7A45', 18.5, 'Caveat', 700);

// gentle pulse on the A/S/c letters when named
window.studio = { duration: 22.6, fps: 30, seek };
window.studioReady = document.fonts.ready.then(() => { seek(0); return true; });
