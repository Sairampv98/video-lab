// Motion (motion.dev, vanilla JS): Episode 1 "the halving table". Guess a number from 1 to 100:
// each answer keeps half, so the rows 100, 50, 25, 13, 7, 4, 2, 1 spring in and the bar shrinks by half.
// Determinism: one paused sequence; seek(t) sets controls.time (seconds).
import { animate } from 'motion';
const ROWS = [100, 50, 25, 13, 7, 4, 2, 1];
const stage = document.getElementById('stage');
stage.innerHTML = `
<div style="position:absolute;left:120px;top:90px;font:800 64px Inter;letter-spacing:-.02em">Each answer throws away <span style="color:var(--window)">half</span></div>
<div style="position:absolute;left:120px;top:180px;font:400 34px Inter;color:var(--ink2)">I'm thinking of a number from 1 to 100. You may only ask "higher or lower?"</div>
<div id="rows" style="position:absolute;left:120px;top:270px"></div>
<div id="total" style="position:absolute;left:1340px;top:560px;font:800 120px Inter;opacity:0;color:var(--ink)">7<div style="font:600 40px Inter;color:var(--ink2)">questions, always</div></div>`;
const box = document.getElementById('rows');
ROWS.forEach((n, i) => {
  const r = document.createElement('div');
  r.style.cssText = `position:absolute;top:${i * 88}px;left:0;height:72px;display:flex;align-items:center;gap:26px;opacity:0`;
  r.innerHTML = `<div class="tnum" style="width:150px;text-align:right;font:800 52px Inter">${n}</div>
    <div class="bar" style="height:46px;width:${(1000 * n) / 100}px;border-radius:10px;background:${i === 7 ? 'var(--found)' : 'var(--window)'};transform-origin:left center"></div>
    <div style="font:600 28px Inter;color:var(--ink2);white-space:nowrap">${i === 0 ? 'start' : i === 7 ? 'found it' : 'answer ' + i}</div>`;
  box.appendChild(r);
});
const rows = [...box.children];
const spring = { type: 'spring', stiffness: 260, damping: 20 };
const seq = [];
rows.forEach((r, i) => {
  seq.push([r, { opacity: [0, 1], x: [-60, 0] }, { ...spring, at: 0.4 + i * 0.75 }]);
  seq.push([r.querySelector('.bar'), { scaleX: [0, 1] }, { ...spring, at: 0.5 + i * 0.75 }]);
});
seq.push(['#total', { opacity: [0, 1], scale: [0.8, 1] }, { ...spring, at: 6.6 }]);
const controls = animate(seq);
controls.pause();
window.studio = { duration: 8, fps: 30, seek: (t) => { controls.time = t; } };
window.studioReady = document.fonts.ready.then(() => true);
