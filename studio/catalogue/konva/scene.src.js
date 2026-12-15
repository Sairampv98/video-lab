// Konva: Episode 2 "the name becomes the token". Name tags leave the hash machine and hang on hook
// (sum of letters) mod 10. ASHA collides with SAI on hook 9 and hangs underneath (chaining).
// Konva is a scene graph on Canvas 2D: we build nodes once, and seek(t) only sets their attributes
// and calls layer.draw() synchronously. No Konva.Animation or Tween (those run on the wall clock).
import Konva from 'konva';
import { keys, smoother, outCubic, springEase, seg, PAL, loadFonts } from '/tools/motion.js';
const stage = new Konva.Stage({ container: 'stage', width: 1920, height: 1080 });
const layer = new Konva.Layer(); stage.add(layer);
layer.add(new Konva.Rect({ width: 1920, height: 1080, fill: PAL.paper }));
layer.add(new Konva.Text({ x: 120, y: 80, text: 'A name becomes its own token', fontFamily: 'Inter', fontStyle: '800', fontSize: 64, fill: PAL.ink }));
const hookX = (i) => 520 + i * 135, HOOK_Y = 360;
layer.add(new Konva.Rect({ x: 440, y: HOOK_Y - 60, width: 1400, height: 34, cornerRadius: 8, fill: '#8B6B4A' }));
for (let i = 0; i < 10; i++) {
  layer.add(new Konva.Line({ points: [hookX(i), HOOK_Y - 30, hookX(i), HOOK_Y + 10, hookX(i) + 18, HOOK_Y + 22], stroke: PAL.slate, strokeWidth: 9, lineCap: 'round', lineJoin: 'round' }));
  layer.add(new Konva.Text({ x: hookX(i) - 20, y: HOOK_Y - 120, width: 40, align: 'center', text: String(i), fontFamily: 'JetBrains Mono', fontStyle: '700', fontSize: 40, fill: PAL.ink2 }));
}
// the hash machine
layer.add(new Konva.Rect({ x: 110, y: 560, width: 260, height: 300, cornerRadius: 26, fill: PAL.hash, stroke: PAL.ink, strokeWidth: 6 }));
layer.add(new Konva.Text({ x: 110, y: 600, width: 260, align: 'center', text: 'hash', fontFamily: 'Inter', fontStyle: '800', fontSize: 52, fill: PAL.cream }));
const readout = new Konva.Text({ x: 110, y: 690, width: 260, align: 'center', text: '', fontFamily: 'JetBrains Mono', fontStyle: '700', fontSize: 30, fill: PAL.ink, lineHeight: 1.4 });
layer.add(readout);
const sumOf = (s) => [...s].reduce((a, ch) => a + ch.charCodeAt(0) - 64, 0);
const NAMES = ['SAI', 'RAVI', 'ANU', 'MEERA', 'DEV', 'ASHA'];
const COLORS = [PAL.low, PAL.window, PAL.mid, PAL.accent, PAL.found, PAL.high];
const tags = NAMES.map((n, i) => {
  const g = new Konva.Group({ x: 240, y: 700, opacity: 0 });
  g.add(new Konva.Line({ points: [0, -40, 0, 0], stroke: PAL.ink, strokeWidth: 4 }));
  g.add(new Konva.Rect({ x: -62, y: 0, width: 124, height: 64, cornerRadius: 12, fill: COLORS[i], stroke: PAL.ink, strokeWidth: 5 }));
  g.add(new Konva.Text({ x: -62, y: 16, width: 124, align: 'center', text: n, fontFamily: 'Inter', fontStyle: '800', fontSize: 30, fill: PAL.cream }));
  layer.add(g); return g;
});
const flash = new Konva.Circle({ x: hookX(9), y: HOOK_Y - 100, radius: 42, stroke: PAL.high, strokeWidth: 7, opacity: 0 });
layer.add(flash);
const note = new Konva.Text({ x: 520, y: 940, width: 1300, text: '', fontFamily: 'Inter', fontStyle: '700', fontSize: 42, fill: PAL.high });
layer.add(note);
const pop = springEase(0.45, 13);
function seek(t) {
  let shown = '';
  NAMES.forEach((n, i) => {
    const t0 = 0.4 + i * 1.15, s = sumOf(n), h = s % 10;
    const p = outCubic(seg(t, t0 + 0.45, t0 + 1.05));
    const tx = hookX(h), ty = HOOK_Y + 62 + (n === 'ASHA' ? 120 : 0);
    tags[i].opacity(seg(t, t0, t0 + 0.2));
    tags[i].x(240 + (tx - 240) * p);
    tags[i].y(700 + (ty - 700) * p - Math.sin(Math.PI * p) * 220);     // an arc: up, over, down
    tags[i].rotation((1 - pop(seg(t, t0 + 1.0, t0 + 1.6))) * 12 * Math.sin(t * 9));
    if (t >= t0 && t < t0 + 1.1) shown = `${n}\n${s}\n-> ${h}`;
  });
  readout.text(shown);
  const c = seg(t, 6.6, 6.9) * (1 - seg(t, 7.6, 7.9));
  flash.opacity(0.9 * c);
  note.text(t > 6.7 ? 'ASHA also sums to 29: a collision. It hangs below SAI (chaining).' : '');
  layer.draw();
}
window.studio = { duration: 8.5, fps: 30, seek, canvas: layer.getCanvas()._canvas };
window.studioReady = loadFonts();
