// "finn-kurzgesagt" look, rebuilt in our own Canvas 2D code (the finn skill has no licence, so it is a design reference
// only, and it relies on AI-generated plates, which we do not use). Grammar taken from it: deep violet ground, flat
// saturated shapes with a rim highlight and a long soft shadow, a continuous log-space zoom (logLerp) instead of cuts,
// and a cyan leader callout that stays fixed in screen space. Story: one word, then its page, then 2,500 pages.
import { seg, inOutCubic, outCubic, smoother, logLerp, mix } from '/tools/motion.js';
const c = document.createElement('canvas'); c.width = 1920; c.height = 1080; document.getElementById('stage').appendChild(c);
const g = c.getContext('2d');
let s0 = 7; const rnd = () => ((s0 = (s0 * 16807) % 2147483647) / 2147483647);       // seeded random: same every frame
const lines = [...Array(26)].map(() => 0.45 + rnd() * 0.5);
const PAGE_W = 10, PAGE_H = 14, GAP = 1.2, NX = 100, NY = 25;  // 100 x 25 = 2,500 pages of 400 words = 1,000,000 words
const stars = [...Array(140)].map(() => [rnd() * 1920, rnd() * 1080, rnd() * 1.8 + 0.4, rnd()]);
const rr = (x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); };
function page(x, y, s, detail, hi) {                         // one page at world (x, y), s px per unit
  const w = PAGE_W * s, h = PAGE_H * s;
  if (detail > 0.05) { g.fillStyle = 'rgba(10,4,40,.35)'; rr(x + 0.5 * s, y + 0.7 * s, w, h, 0.5 * s); g.fill(); }   // long soft shadow
  g.fillStyle = hi ? '#FFF3D6' : '#F1E9FF'; rr(x, y, w, h, 0.5 * s); g.fill();
  if (detail > 0.05) { g.fillStyle = `rgba(255,255,255,${0.6 * detail})`; rr(x, y, w, 0.25 * s, 0.25 * s); g.fill(); }  // rim light
  if (detail > 0.02) { g.globalAlpha = Math.min(1, detail * 3);
    lines.forEach((L, i) => { g.fillStyle = i === 3 && hi ? '#FF9F43' : '#B6A6E8'; rr(x + 0.8 * s, y + (1.0 + i * 0.48) * s, (PAGE_W - 1.6) * L * s, 0.26 * s, 0.13 * s); g.fill(); });
    g.globalAlpha = 1; }
}
window.studioReady = (async () => { for (const f of ['800 72px Inter', '500 30px Inter']) await document.fonts.load(f); await document.fonts.ready; return true; })();   // canvas text needs the faces loaded first
window.studio = { duration: 9, fps: 30, canvas: c, seek(t) {
  const bg = g.createRadialGradient(960, 420, 100, 960, 540, 1200); bg.addColorStop(0, '#3A2378'); bg.addColorStop(1, '#140C3A');
  g.fillStyle = bg; g.fillRect(0, 0, 1920, 1080);
  for (const [x, y, r, ph] of stars) { g.fillStyle = `rgba(220,210,255,${0.25 + 0.35 * Math.sin(t * 2 + ph * 6) ** 2})`; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
  const p = smoother(seg(t, 1.2, 7.2));
  const s = logLerp(260, 1.55, p);                            // px per world unit: from one word filling the screen to all pages
  const fx = mix(0.8 + 3.0, (NX * (PAGE_W + GAP)) / 2, p), fy = mix(1.0 + 3 * 0.48, (NY * (PAGE_H + GAP)) / 2 + 2, p);   // camera focus in world units
  const X = (wx) => 960 + (wx - fx) * s, Y = (wy) => 540 + (wy - fy) * s;
  const detail = Math.min(1, s / 25);
  const i0 = 0;                                              // our page sits at the grid's top-left corner, index (0, 0)
  for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
    const wx = i * (PAGE_W + GAP), wy = j * (PAGE_H + GAP), x = X(wx), y = Y(wy);
    if (x > 1920 || y > 1080 || x + PAGE_W * s < 0 || y + PAGE_H * s < 0) continue;
    page(x, y, s, detail, i === i0 && j === 0);
  }
  // the word card, ZEBRA, on line 4 of our page
  const cx = X(0.8), cy = Y(1.0 + 3 * 0.48);
  if (s > 8) { g.save(); g.globalAlpha = Math.min(1, (s - 8) / 30);
    g.fillStyle = '#FF9F43'; rr(cx, cy - 0.2 * s, 6.2 * s, 0.7 * s, 0.2 * s); g.fill();
    g.fillStyle = '#1B1446'; g.font = `800 ${0.5 * s}px Inter`; g.fillText('zebra', cx + 0.25 * s, cy + 0.33 * s);
    g.font = `500 ${0.3 * s}px Inter`; g.fillText('a striped horse of Africa', cx + 2.2 * s, cy + 0.3 * s); g.restore(); }
  // screen-space leader callout to the word, kurzgesagt cyan
  const k = outCubic(seg(t, 0.3, 0.9)) * (1 - seg(t, 6.6, 7.2));
  const tx = cx + 0.4 * Math.max(s, 2), ty = cy;
  g.strokeStyle = `rgba(63,215,242,${k})`; g.lineWidth = 4; g.beginPath(); g.moveTo(tx, ty); g.lineTo(tx + 120, ty - 160); g.lineTo(tx + 420, ty - 160); g.stroke();
  g.fillStyle = `rgba(63,215,242,${k})`; g.beginPath(); g.arc(tx, ty, 9, 0, 7); g.fill();
  g.fillStyle = `rgba(20,12,58,${0.85 * k})`; g.beginPath(); g.roundRect(tx + 118, ty - 232, 300, 66, 12); g.fill();
  g.fillStyle = `rgba(63,215,242,${k})`; g.font = '800 44px Inter'; g.fillText('YOUR WORD', tx + 134, ty - 182);
  // counter
  const words = Math.round(logLerp(1, 1000000, p));
  g.fillStyle = 'rgba(20,12,58,.85)'; g.beginPath(); g.roundRect(1824 - 640, 920, 670, 110, 20); g.fill();
  g.fillStyle = '#FFFFFF'; g.font = '800 72px Inter'; g.textAlign = 'right';
  g.fillText(words.toLocaleString('en-US') + (words === 1 ? ' word' : ' words'), 1824, 1000); g.textAlign = 'left';
  const q = outCubic(seg(t, 7.4, 8.0)); g.fillStyle = `rgba(255,159,67,${q})`; g.font = '800 64px Inter'; g.fillText('Find yours in 20 looks.', 96, 1000);
} };
