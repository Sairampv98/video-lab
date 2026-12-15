// Shifty: Episode 1 "double the data, add one step". Two numbers tween together: the list size n climbs
// from 1,000 to 1,000,000,000 (on a log scale), and the number of binary-search steps, log2(n), climbs 10 -> 30.
// Determinism: shifty's pure interpolate(from, to, position, easing) gives the state for any time.
// (Tweenable.seek() on a paused tween did not land on the end state: at the end it calls stop(true),
// which does nothing unless the tween is playing, so the last frames kept a stale value.)
import { interpolate } from 'shifty';
const stage = document.getElementById('stage');
stage.innerHTML = `
<div style="position:absolute;left:120px;top:100px;font:800 64px Inter;letter-spacing:-.02em">Double the data, <span style="color:var(--low)">add one step</span></div>
<div style="position:absolute;left:160px;top:330px;font:600 40px Inter;color:var(--ink2)">items in the list</div>
<div id="n" class="tnum" style="position:absolute;left:160px;top:390px;font:800 112px Inter">1,000</div>
<div style="position:absolute;left:160px;top:640px;font:600 40px Inter;color:var(--ink2)">steps to find any one</div>
<div id="s" class="tnum" style="position:absolute;left:160px;top:690px;font:800 150px Inter;color:var(--low)">10</div>
<svg id="g" width="700" height="520" style="position:absolute;left:1120px;top:330px"></svg>`;
const g = document.getElementById('g');
const fmt = (x) => Math.round(x).toLocaleString('en-US');
function draw(e) {             // a tiny chart: steps vs log10(n), filled up to the current point
  const pts = []; for (let k = 3; k <= e + 1e-9; k += 0.05) pts.push([((k - 3) / 6) * 640 + 30, 480 - ((k * Math.log2(10) - 9) / 21) * 420]);
  g.innerHTML = `<line x1="30" y1="480" x2="690" y2="480" stroke="#1B1F2A" stroke-width="4"/><line x1="30" y1="480" x2="30" y2="30" stroke="#1B1F2A" stroke-width="4"/>
  <polyline points="${pts.map((p) => p.join(',')).join(' ')}" fill="none" stroke="#3B82F6" stroke-width="10" stroke-linecap="round"/>
  ${pts.length ? `<circle cx="${pts[pts.length - 1][0]}" cy="${pts[pts.length - 1][1]}" r="16" fill="#3B82F6"/>` : ''}
  <text x="360" y="515" font-family="Inter" font-size="26" fill="#4A5262" text-anchor="middle">items, each tick x10</text>`;
}
function seek(t) {
  const pos = Math.max(0, Math.min(1, (t - 0.8) / 6));
  const e = interpolate({ e: 3 }, { e: 9 }, pos, 'easeInOutSine').e, n = Math.pow(10, e);
  document.getElementById('n').textContent = fmt(n);
  document.getElementById('s').textContent = Math.round(Math.log2(n));
  draw(e);
}
window.studio = { duration: 8, fps: 30, seek };
window.studioReady = document.fonts.ready.then(() => true);
