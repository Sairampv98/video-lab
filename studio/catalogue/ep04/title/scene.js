// e04-10 (16.9 s): reveal title — QUEUE, enqueue / dequeue, first in first out, circular buffer.
import { seg, outCubic, inOutCubic, mix } from '/tools/motion.js';

const st = document.getElementById('stage');
const NS = 'http://www.w3.org/2000/svg';
st.innerHTML = `
<div id="eyebrow">THE NAME FOR THIS RULE</div>
<div id="sweep"></div>
<div id="queue">${'QUEUE'.split('').map((c) => `<span class="mask"><span class="ch">${c}</span></span>`).join('')}</div>
<div id="r1" class="row"><span class="chip" style="background:#22a06b">enqueue →</span><span>join at the back</span></div>
<div id="r2" class="row"><span class="chip" style="background:#e06d00">← dequeue</span><span>take from the front</span></div>
<div id="fifo">FIRST<span class="u"></span>IN<span class="u"></span>FIRST<span class="u"></span>OUT</div>
<div id="ringwrap"></div>
<div id="ringcap">circular buffer<small>or ring buffer</small></div>`;
const chars = [...document.querySelectorAll('#queue .ch')];
const r1 = document.getElementById('r1'), r2 = document.getElementById('r2'), fifo = document.getElementById('fifo');
const sweep = document.getElementById('sweep'), eyebrow = document.getElementById('eyebrow');
const ringwrap = document.getElementById('ringwrap'), ringcap = document.getElementById('ringcap');
const us = [...document.querySelectorAll('#fifo .u')];

// ring of 8 numbered chairs (small)
const svg = document.createElementNS(NS, 'svg'); svg.setAttribute('width', 440); svg.setAttribute('height', 440);
ringwrap.appendChild(svg);
const dots = [];
for (let i = 0; i < 8; i++) {
  const a = (i / 8) * Math.PI * 2 - Math.PI / 2;
  const x = 220 + Math.cos(a) * 170, y = 220 + Math.sin(a) * 170;
  const c = document.createElementNS(NS, 'circle'); c.setAttribute('cx', x); c.setAttribute('cy', y); c.setAttribute('r', 38);
  c.setAttribute('fill', '#264653'); svg.appendChild(c);
  const tx = document.createElementNS(NS, 'text'); tx.setAttribute('x', x); tx.setAttribute('y', y + 12); tx.setAttribute('text-anchor', 'middle');
  Object.assign(tx.style, { font: '700 32px Inter', fill: '#F1FAEE' }); tx.textContent = i; svg.appendChild(tx);
  const hl = document.createElementNS(NS, 'circle'); hl.setAttribute('cx', x); hl.setAttribute('cy', y); hl.setAttribute('r', 42);
  hl.setAttribute('fill', 'none'); hl.setAttribute('stroke', '#22a06b'); hl.setAttribute('stroke-width', 8); hl.style.opacity = 0; svg.appendChild(hl);
  dots.push({ c, tx, hl, x, y });
}
const marker = document.createElementNS(NS, 'path');
marker.setAttribute('d', 'M 220 46 L 246 78 L 194 78 Z'); marker.setAttribute('fill', '#2dc653'); svg.appendChild(marker);

function seek(t) {
  eyebrow.style.opacity = outCubic(seg(t, 0.05, 0.4));
  for (let i = 0; i < 5; i++) {
    const p = outCubic(seg(t, 0.25 + i * 0.07, 0.75 + i * 0.07));
    chars[i].style.transform = `translateY(${(1 - p) * 112}%)`;
  }
  sweep.style.width = (inOutCubic(seg(t, 0.9, 1.6)) * 600) + 'px';
  const p1 = outCubic(seg(t, 1.15, 1.6));
  r1.style.opacity = p1; r1.style.transform = `translateX(${mix(-22, 0, p1)}px)`;
  const p2 = outCubic(seg(t, 3.55, 4.05));
  r2.style.opacity = p2; r2.style.transform = `translateX(${mix(-22, 0, p2)}px)`;
  const pf = outCubic(seg(t, 6.9, 7.45));
  fifo.style.opacity = pf; fifo.style.transform = `scale(${mix(0.94, 1, pf)})`;
  for (const u of us) u.style.width = (inOutCubic(seg(t, 7.1, 7.7)) * 42) + 'px';
  const pr = outCubic(seg(t, 8.95, 9.55));
  svg.style.opacity = pr; ringcap.style.opacity = outCubic(seg(t, 9.35, 9.8));
  const spin = (t - 9.0) * 0.6;
  dots.forEach((d, i) => {
    const a = (i / 8) * Math.PI * 2 - Math.PI / 2 + spin * 0.0;
    d.c.style.transform = `scale(${1 + 0.05 * Math.max(0, Math.sin((t - 9) * 2.4 + i))})`;
    d.c.style.transformOrigin = `${d.x}px ${d.y}px`;
    d.hl.style.opacity = (i === 0) ? pr * (0.65 + 0.35 * Math.sin((t - 9) * 3)) : 0;
  });
}
window.studio = { duration: 16.9, fps: 30, seek };
window.studioReady = document.fonts.ready.then(() => { seek(0); return true; });
