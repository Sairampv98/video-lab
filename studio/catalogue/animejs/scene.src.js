// anime.js: Episode 1 "Attempt one: read every page". A pointer walks the sorted array one cell at a time
// looking for 63; each checked cell flashes, then greys out; a counter climbs to 13 checks.
// Determinism: the timeline is built paused (autoplay:false) and seek(t) calls tl.seek(ms).
import { createTimeline, stagger } from 'animejs';
const VALUES = [3, 8, 12, 17, 21, 26, 30, 35, 41, 47, 52, 58, 63, 70, 77, 85];
const stage = document.getElementById('stage');
stage.innerHTML = `
<div style="position:absolute;left:120px;top:110px;font:800 64px Inter;letter-spacing:-.02em">Attempt one: <span style="color:var(--high)">check every cell</span></div>
<div style="position:absolute;left:120px;top:200px;font:400 34px Inter;color:var(--ink2)">Looking for <b style="color:var(--ink)">63</b> in a sorted list of 16</div>
<div id="row" style="position:absolute;left:120px;top:470px;width:1680px;height:105px"></div>
<div id="ptr" style="position:absolute;left:120px;top:360px;width:105px;text-align:center;font:700 30px Inter;color:var(--low)">check<div style="margin:6px auto 0;width:0;height:0;border-left:22px solid transparent;border-right:22px solid transparent;border-top:34px solid var(--low)"></div></div>
<div style="position:absolute;left:120px;top:760px;font:600 40px Inter;color:var(--ink2)">checks so far</div>
<div id="count" class="tnum" style="position:absolute;left:120px;top:810px;font:800 140px Inter;color:var(--ink)">0</div>
<div id="note" style="position:absolute;left:760px;top:850px;font:600 44px Inter;color:var(--high);opacity:0">1,000,000 items? Up to 1,000,000 checks.</div>`;
const row = document.getElementById('row');
VALUES.forEach((v, i) => {
  const c = document.createElement('div');
  c.className = 'cell';
  c.style.cssText = `position:absolute;left:${i * 105}px;top:0;width:95px;height:95px;border-radius:14px;background:var(--cream);border:4px solid var(--ink);box-sizing:border-box;display:flex;align-items:center;justify-content:center;font:700 38px Inter`;
  c.innerHTML = `${v}<span style="position:absolute;bottom:-46px;font:400 24px 'JetBrains Mono';color:var(--ink2)">${i}</span>`;
  row.appendChild(c);
});
const cells = [...row.children];
const counter = { n: 0 };
const tl = createTimeline({ autoplay: false, defaults: { ease: 'outCubic' } });
tl.add(cells, { opacity: [0, 1], translateY: [40, 0], duration: 500, delay: stagger(35) }, 0);
const STEP = 420, START = 900;
for (let i = 0; i <= 12; i++) {
  const at = START + i * STEP;
  tl.add('#ptr', { translateX: i * 105, duration: 260, ease: 'inOutQuad' }, at - 260 + (i === 0 ? 260 : 0));
  tl.add(cells[i], { scale: [1, 1.12, 1], duration: 300 }, at);
  if (i < 12) tl.add(cells[i], { backgroundColor: '#C9C3B6', color: '#7A7F8A', duration: 200 }, at + 220);
  else tl.add(cells[i], { backgroundColor: '#2EC4B6', duration: 250 }, at + 100);
  tl.add(counter, { n: i + 1, duration: 200, ease: 'linear', modifier: Math.round, onUpdate: () => (document.getElementById('count').textContent = Math.round(counter.n)) }, at);
}
tl.add('#note', { opacity: [0, 1], translateY: [20, 0], duration: 600 }, START + 13 * STEP + 200);
window.studio = { duration: 8, fps: 30, seek: (t) => { tl.seek(t * 1000); document.getElementById('count').textContent = Math.round(counter.n); } };
window.studioReady = document.fonts.ready.then(() => true);
