// TweenJS (CreateJS): Episode 3 "push and pop". Plates printed with brackets drop onto a spring-loaded stack
// (push), the top one lifts off (pop), then a new one lands. Each plate is a plain object tweened by a chain:
// Tween.get(obj).wait().to().to()... Determinism: tweens are created paused; seek(t) calls setPosition(ms) on
// every tween, then Canvas 2D draws the objects. No Ticker, no wall clock.
import { loadFonts } from '/tools/motion.js';
const { Tween, Ease } = createjs;
const cv = document.getElementById('c'), g = cv.getContext('2d');
const PLATE_H = 46, BASE_Y = 900, X = 760;
const plates = [
  { label: '(', color: '#3B82F6', y: -100, x: X, rot: 0, a: 1 },
  { label: '[', color: '#F5B731', y: -100, x: X, rot: 0, a: 1 },
  { label: '{', color: '#22C55E', y: -100, x: X, rot: 0, a: 1 },
  { label: '[', color: '#EF4444', y: -100, x: X, rot: 0, a: 1 },
];
const slot = (k) => BASE_Y - (k + 1) * PLATE_H;            // y of the k-th plate from the bottom
const spring = { squash: 0 };
const tweens = [];
const T = (o) => { const tw = Tween.get(o, { paused: true }); tweens.push(tw); return tw; };
// push, push, push: each falls with a bounce, the spring squashes a little more each time
T(plates[0]).wait(300).to({ y: slot(0) }, 650, Ease.bounceOut);
T(plates[1]).wait(1100).to({ y: slot(1) }, 650, Ease.bounceOut);
T(plates[2]).wait(1900).to({ y: slot(2) }, 650, Ease.bounceOut)
  // pop: the top plate lifts off, drifts right and fades (the newest item leaves first)
  .wait(1250).to({ y: 330, x: X + 760, rot: 0.25 }, 700, Ease.cubicInOut).to({ a: 0 }, 250);
T(plates[3]).wait(4800).to({ y: slot(2) }, 650, Ease.bounceOut);
T(spring).wait(300).to({ squash: 1 }, 650, Ease.backOut).wait(150).to({ squash: 2 }, 650, Ease.backOut).wait(150)
  .to({ squash: 3 }, 650, Ease.backOut).wait(1250).to({ squash: 2 }, 600, Ease.cubicOut).wait(1100).to({ squash: 3 }, 650, Ease.backOut);
const labelAt = [[0, ''], [300, 'push ('], [1100, 'push ['], [1900, 'push {'], [3800, 'pop: the last in leaves first'], [4800, 'push [']];
function draw(ms) {
  g.fillStyle = '#F7F3EA'; g.fillRect(0, 0, 1920, 1080);
  g.fillStyle = '#1B1F2A'; g.font = '800 64px Inter'; g.fillText('A stack: last in, first out', 120, 150);
  g.font = '600 46px Inter'; g.fillStyle = '#4A5262';
  g.fillText(labelAt.filter(([t]) => ms >= t).pop()[1], 1120, 860);
  // tube and spring
  const top = BASE_Y - 8 * spring.squash;
  g.strokeStyle = '#3A4558'; g.lineWidth = 8;
  for (let k = 0; k < 9; k++) { const y0 = 1040 - (k / 9) * (1040 - top), y1 = 1040 - ((k + 0.5) / 9) * (1040 - top);
    g.beginPath(); g.moveTo(X - 150, y0); g.lineTo(X + 150, y1); g.stroke(); }
  g.fillStyle = '#3A4558'; g.fillRect(X - 200, top - 10, 400, 14);
  g.strokeStyle = '#1B1F2A'; g.lineWidth = 6; g.strokeRect(X - 230, 560, 460, 490);
  for (const p of plates) {
    if (p.y < -60 || p.a <= 0) continue;
    g.save(); g.globalAlpha = p.a; g.translate(p.x, p.y - 8 * spring.squash + 8 * 3 * 0); g.rotate(p.rot);
    g.fillStyle = p.color; g.strokeStyle = '#1B1F2A'; g.lineWidth = 5;
    g.beginPath(); g.roundRect(-190, -PLATE_H / 2 + 4, 380, PLATE_H - 6, 18); g.fill(); g.stroke();
    g.fillStyle = '#FFFBF2'; g.font = '700 40px "JetBrains Mono"'; g.textAlign = 'center'; g.fillText(p.label, 0, 14); g.textAlign = 'left';
    g.restore();
  }
}
function seek(t) { const ms = t * 1000; for (const tw of tweens) tw.setPosition(ms); draw(ms); }
window.studio = { duration: 7, fps: 30, seek, canvas: cv };
window.studioReady = loadFonts();
