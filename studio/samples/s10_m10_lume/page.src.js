// Sample s10 (M10 Lume CSS3D): e01-12, 1946 to "it stayed tricky". Five real HTML cards placed in 3D by
// <lume-element3d> (Lume writes CSS matrix3d transforms), receding left to right; the camera (the root's position)
// travels the row and each card lifts toward the viewer when the voice reaches it. tools/vclock.js drives Lume's
// requestAnimationFrame from seek(t), so frames are exact.
import * as LUME from 'lume';
import { loadTimeline, seg, outCubic, inOutCubic, smoother, springEase, mix } from '../kit/kit.js';
LUME.defineElements();
const CARDS = [
  { yr: '1946', h: 'Moore School Lectures', p: ['John Mauchly, co-designer of ENIAC', 'first known mention of binary search in computing'] },
  { yr: '1946–60', h: 'Only some lengths', p: ['the published versions worked only for n = 2<sup>k</sup> − 1'], seq: [1, 3, 7, 15, 31] },
  { yr: '1960', h: 'Derrick Henry Lehmer', p: ['a version that works for any length'], k: 'n = 1, 2, 3, 4 … ✓' },
  { yr: '1962', h: 'Hermann Bottenbruch', p: ['written in ALGOL 60', 'one comparison per step'], k: 'if a[mid] &lt; x' },
  { yr: 'still', h: 'And it stayed tricky', p: ['programmers kept getting it wrong'], k: '?' },
];
const X = (k) => (k - 2) * 520, Z = (k) => -k * 150;
window.studioReady = (async () => {
  const T = await loadTimeline(); const E = T.ev; const pop = springEase(0.5, 11);
  const root = document.getElementById('root'), row = document.getElementById('row');
  const els = CARDS.map((c, k) => { const e = document.createElement('lume-element3d'); e.setAttribute('size', '440 560'); e.setAttribute('mount-point', '0.5 0.5');
    e.innerHTML = `<div class="card"><div class="yr">${c.yr}</div><h3>${c.h}</h3>${c.p.map((x) => `<p>${x}</p>`).join('')}
      ${c.seq ? `<div class="seq">${c.seq.map((n) => `<div><i style="height:${8 + n * 4}px"></i><b>${n}</b></div>`).join('')}</div>` : ''}${c.k ? `<div class="k" style="margin-top:12px">${c.k}</div>` : ''}</div>`;
    row.appendChild(e); return e; });
  const at = [E.c1, E.c2, E.c3, E.c4, E.c5];
  const seqEls = [...els[1].querySelectorAll('.seq div')], seqT = [E.n1, E.n3, E.n7, E.n15, E.n31];
  const rail = document.getElementById('rail'); const YRS = ['1946', '1960', '1962', '…'];
  [0, 2, 3, 4].forEach((k, i) => rail.insertAdjacentHTML('beforeend', `<div class="tick" style="left:${(k / 4) * 100}%">${YRS[i]}</div>`));
  const dot = document.getElementById('dot');
  // lines reveal on their words (card 1) or in a short stagger after the card lifts
  const reveals = []; els.forEach((e, k) => { const parts = [...e.querySelectorAll('h3, p, .k')];
    const times = k === 0 ? [E.moore, E.mauchly, E.mention] : parts.map((_, i) => at[k] + 0.25 + i * 0.5);
    parts.forEach((el, i) => reveals.push({ el, t0: times[Math.min(i, times.length - 1)] })); });
  async function seek(t) {
    let cur = 0; at.forEach((a, k) => { if (t >= a - 0.6) cur = k; });
    // camera: glide between cards (in_out_cubic over 1.2 s), a slow drift always
    let camX = X(0), camZ = Z(0);
    for (let k = 1; k < 5; k++) { const p = inOutCubic(seg(t, at[k] - 1.0, at[k] + 0.2)); camX = mix(camX, X(k), p); camZ = mix(camZ, Z(k), p); }
    const strange = seg(t, E.strange - 0.2, E.strange + 0.6) * (1 - seg(t, E.c2 - 0.4, E.c2 + 0.4));
    // the row slides under a fixed pivot, so the focused card always sits at the pivot: same size, same height
    row.setAttribute('position', `${-camX - 60 + t * 2} 0 ${-camZ - 120}`);
    root.setAttribute('position', '0 -30 0');
    root.setAttribute('rotation', `${4 + 3 * strange} ${-16 + 10 * strange} ${-3 * strange}`);
    els.forEach((e, k) => { const a = at[k], show = outCubic(seg(t, a - 1.4, a - 0.6)), lift = pop(seg(t, a - 0.2, a + 0.6)), done = k < 4 ? seg(t, at[k + 1] - 0.8, at[k + 1]) : 0;
      const live = lift * (1 - done);
      e.setAttribute('position', `${X(k)} ${40 * (1 - show)} ${Z(k) + 140 * live}`);
      e.setAttribute('rotation', `0 ${18 * (1 - live) + (k === 0 && t < at[0] ? 0 : 0)} 0`);
      e.setAttribute('opacity', String(k === 0 ? outCubic(seg(t, 0, 0.6)) * (1 - 0.45 * done) : Math.max(0.0, show) * (1 - 0.45 * done) * (t < a + 0.6 ? 1 : 1)));
      e.firstElementChild.classList.toggle('live', live > 0.5); });
    reveals.forEach(({ el, t0 }) => { const p = outCubic(seg(t, t0 - 0.15, t0 + 0.3)); el.style.opacity = p; el.style.transform = `translateY(${(1 - p) * 12}px)`; });
    const z0 = inOutCubic(seg(t, at[0], at[1] - 1.2)) * (1 - seg(t, at[1] - 1.0, at[1]));
    root.setAttribute('scale', `${1 + 0.12 * z0} ${1 + 0.12 * z0} 1`);
    seqEls.forEach((d, i) => { const p = seg(t, seqT[i] - 0.05, seqT[i] + 0.25); d.style.opacity = 0.15 + 0.85 * p; d.style.transform = `translateY(${(1 - outCubic(p)) * 14}px)`; });
    document.getElementById('strange').style.opacity = strange;
    document.getElementById('strange').style.transform = `rotate(${-3 * strange}deg)`;
    const r = mix(0, 4, seg(t, at[0], at[4])) / 4; let rp = 0; [0, 2, 3, 4].forEach((k) => { if (t >= at[k]) rp = k / 4; });
    const rpPrev = rp; dot.style.left = `calc(${rpPrev * 100}% - 12px)`;
    await Promise.resolve(); vclock.advanceTo(t * 1000 + 16.7);
  }
  window.studio = { duration: T.duration, fps: T.fps || 30, seek, forwardOnly: true };
  await customElements.whenDefined('lume-scene'); await document.fonts.ready; vclock.advanceTo(100); return true;
})().catch((e) => String(e && e.stack || e));
