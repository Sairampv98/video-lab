// Episode 4 hook (e04-01, 11.2 s): a calm 2D reservation line; a black figure walks in and steps in at the front.
import { seg, outCubic, smooth, mix, clamp } from '/tools/motion.js';

const st = document.getElementById('stage');
const COLORS = ['#e4572e', '#17bebb', '#ffc914', '#76b041', '#8e6cbf', '#2e86de', '#f08a4b', '#e84a8a', '#4c9f70', '#c2b280'];
st.innerHTML = `
<div style="position:absolute;inset:0;background:radial-gradient(1200px 700px at 30% 20%, #FBF8F1 0%, #F7F3EA 55%, #EFE7D8 100%)"></div>
<div class="eyebrow">EPISODE 4 · QUEUES</div>
<div id="title">The railway ticket counter line</div>
<div id="sub">queues · first in, first served</div>
<div id="board"><small>NOW SERVING</small>47</div>
<div id="counter"><div class="top"></div><div class="sign">RESERVATIONS</div><div class="glass"></div><div class="clerk"></div></div>
<div id="tag1" class="pill">9:00 am · reservation counter</div>
<div id="tag2" class="pill">20 people in the line</div>
<div id="callout" class="pill">someone steps in at the front</div>
<div id="hairline"></div>`;
const title = document.getElementById('title'), sub = document.getElementById('sub');
const tag1 = document.getElementById('tag1'), tag2 = document.getElementById('tag2'), callout = document.getElementById('callout');
const counter = document.getElementById('counter'), board = document.getElementById('board');

const people = [];
for (let i = 0; i < 20; i++) {
  const el = document.createElement('div'); el.className = 'person';
  el.innerHTML = `<div class="head"></div><div class="body" style="background:${COLORS[i % COLORS.length]}"></div>`;
  st.appendChild(el); people.push(el);
}
const cutter = document.createElement('div'); cutter.className = 'person';
cutter.innerHTML = `<div class="head" style="background:#c68b59"></div><div class="body" style="background:#22262e"></div>`;
st.appendChild(cutter);

const BASE_X = 556, GAP = 62, BASE_Y = 806;
const cutterPath = (t) => {
  const p1 = seg(t, 4.3, 6.6), p2 = seg(t, 6.6, 8.5);
  const a = [1880, 610], b = [930, 560], c = [522, 752];
  let x = p1 < 1 ? mix(a[0], b[0], smooth(p1)) : mix(b[0], c[0], smooth(p2));
  let y = p1 < 1 ? mix(a[1], b[1], smooth(p1)) : mix(b[1], c[1], smooth(p2));
  const moving = (t > 4.3 && t < 8.5);
  if (moving) y += Math.abs(Math.sin((t - 4.3) * 9)) * 7;
  return [x, y];
};

function seek(t) {
  const tt = outCubic(seg(t, 0.15, 0.8));
  title.style.opacity = tt; title.style.transform = `translateY(${mix(26, 0, tt)}px)`;
  sub.style.opacity = outCubic(seg(t, 9.2, 9.7));
  const ca = outCubic(seg(t, 0.25, 0.75));
  counter.style.opacity = ca; counter.style.transform = `translateY(${mix(24, 0, ca)}px)`;
  board.style.opacity = ca; board.style.transform = `translateY(${mix(24, 0, ca)}px)`;
  const t1 = outCubic(seg(t, 0.75, 1.1));
  tag1.style.opacity = t1;
  const t2 = outCubic(seg(t, 3.35, 3.85));
  tag2.style.opacity = t2; tag2.style.transform = `translateY(${mix(16, 0, t2)}px)`;
  for (let i = 0; i < 20; i++) {
    const el = people[i];
    const a = outCubic(seg(t, 0.35 + i * 0.035, 0.85 + i * 0.035));
    const sway = Math.sin(t * 1.6 + i * 0.5) * 1.4;
    let px = BASE_X + i * GAP;
    // the front of the line budges back a little when the cutter arrives
    if (i < 3) px += outCubic(seg(t, 8.45, 8.95)) * (10 - i * 3);
    el.style.opacity = a;
    el.style.left = (px + sway) + 'px';
    el.style.top = BASE_Y + 'px';
    el.style.transform = `translateY(${mix(26, 0, a)}px)`;
  }
  const ca2 = outCubic(seg(t, 4.15, 4.55));
  const [cx, cy] = cutterPath(t);
  cutter.style.opacity = ca2;
  cutter.style.left = cx + 'px'; cutter.style.top = cy + 'px';
  cutter.style.transform = `rotate(${seg(t, 6.6, 8.5) > 0 && seg(t, 6.6, 8.5) < 1 ? mix(-4, 8, seg(t, 6.6, 8.5)) : 0}deg)`;
  const co = outCubic(seg(t, 8.55, 9.05));
  callout.style.opacity = co; callout.style.transform = `translateY(${mix(14, 0, co)}px)`;
  const hl = document.getElementById('hairline');
  hl.style.opacity = co; hl.style.left = '552px'; hl.style.top = '700px'; hl.style.width = '0px';
}

window.studio = { duration: 11.2, fps: 30, seek };
window.studioReady = Promise.resolve(true);
