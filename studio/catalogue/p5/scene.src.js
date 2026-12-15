// p5.js (instance mode, noLoop): the pigeonhole principle. Eleven bags drop into ten hooks; the eleventh must share.
// p5's random() is seeded with randomSeed(), so the "random" wobble is the same on every render; draw() runs only
// when seek() calls redraw(), with the frame time held in a closure.
import p5 from 'p5';
import { seg, outCubic, inOutCubic, mix } from '/tools/motion.js';
let T = 0;
const sketch = (s) => {
  s.setup = () => { s.createCanvas(1920, 1080).parent('stage'); s.pixelDensity(1); s.noLoop(); s.textFont('Inter'); };
  s.draw = () => {
    s.randomSeed(7); s.background('#F7F3EA');
    s.fill('#1B1F2A'); s.noStroke(); s.textStyle(s.BOLD); s.textSize(72); s.text('11 bags, 10 hooks', 96, 140);
    s.textStyle(s.NORMAL); s.textSize(40); s.fill('#4A5262'); s.text('However you hang them, one hook must hold two.', 96, 210);
    for (let h = 0; h < 10; h++) { const x = 230 + h * 160; s.stroke('#3A4558'); s.strokeWeight(8); s.line(x, 360, x, 420); s.noFill(); s.arc(x + 14, 420, 28, 28, 0, s.PI);
      s.noStroke(); s.fill('#4A5262'); s.textSize(34); s.textAlign(s.CENTER); s.text(h, x, 340); s.textAlign(s.LEFT); }
    const target = [3, 7, 0, 9, 5, 1, 8, 2, 6, 4, 7];                       // 11th bag goes to hook 7 again
    for (let b = 0; b < 11; b++) {
      const t0 = 0.6 + b * 0.45, p = outCubic(seg(T, t0, t0 + 0.7)), hx = 230 + target[b] * 160;
      const second = b === 10 ? 1 : 0, sx = 160 + b * 150 + s.random(-12, 12), sy = 980;
      const x = mix(sx, hx, p), y = mix(sy, 470 + second * 130, p) - Math.sin(p * Math.PI) * 140;
      const clash = b === 10 && T > t0 + 0.7;
      s.fill(clash ? '#EF4444' : b === 10 ? '#F97316' : '#2EC4B6'); s.stroke('#1B1F2A'); s.strokeWeight(4); s.rect(x - 45, y, 90, 100, 14);
      s.noStroke(); s.fill('#FFFBF2'); s.textSize(30); s.textAlign(s.CENTER); s.text(b + 1, x, y + 62); s.textAlign(s.LEFT);
    }
    const q = outCubic(seg(T, 6.4, 7.0)); s.fill(`rgba(239,68,68,${q})`); s.textStyle(s.BOLD); s.textSize(52); s.text('pigeonhole principle', 96, 1000);
  };
};
const inst = new p5(sketch);
window.studioReady = (async () => { await document.fonts.ready; await new Promise((r) => setTimeout(r, 50)); window.studio.canvas = document.querySelector('#stage canvas'); return true; })();
window.studio = { duration: 8, fps: 30, canvas: null, seek(t) { T = t; inst.redraw(); } };
