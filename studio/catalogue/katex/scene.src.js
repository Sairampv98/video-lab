// KaTeX: typeset the halving bound line by line. KaTeX turns TeX into HTML+CSS synchronously (no MathJax-style async
// layout), so a frame is ready as soon as the string is rendered. Each line rises in; the key term is highlighted.
import katex from 'katex';
import { seg, outCubic, mix } from '/tools/motion.js';
const st = document.getElementById('stage');
st.innerHTML = `<style>.ln{position:absolute;left:160px;font-size:64px;color:#1B1F2A}.hd{position:absolute;left:160px;top:110px;font:800 72px Inter;color:#1B1F2A}
.hl{background:#F5B73155;border-radius:10px;padding:0 10px}.note{position:absolute;left:160px;font:600 40px Inter;color:#4A5262}</style>
<div class="hd">Why halving is the limit</div>`;
const lines = [
  ['\\text{after } k \\text{ answers: at least } \\dfrac{n}{2^{k}} \\text{ options left}', 300, 0.6],
  ['\\text{one left} \\iff \\dfrac{n}{2^{k}} \\le 1 \\iff 2^{k} \\ge n', 470, 2.4],
  ['k \\ge \\colorbox{#FBE3A6}{$\\log_2 n$}', 640, 4.2],
  ['n = 10^{6} \\quad\\Rightarrow\\quad k \\ge \\log_2 10^{6} \\approx 19.93 \\quad\\Rightarrow\\quad k = 20', 810, 6.0],
];
const els = lines.map(([tex, top, t0]) => { const d = document.createElement('div'); d.className = 'ln'; d.style.top = top + 'px';
  d.innerHTML = katex.renderToString(tex, { throwOnError: true, displayMode: false, trust: false }); st.appendChild(d); return { d, t0 }; });
const note = document.createElement('div'); note.className = 'note'; note.style.top = '960px'; note.textContent = 'Each yes/no answer can rule out at most half. Twenty answers cover a million.'; st.appendChild(note);
window.studioReady = (async () => { await document.fonts.ready; return true; })();
window.studio = { duration: 9, fps: 30, seek(t) {
  for (const { d, t0 } of els) { const p = outCubic(seg(t, t0, t0 + 0.6)); d.style.opacity = p; d.style.transform = `translateY(${mix(30, 0, p)}px)`; }
  const q = outCubic(seg(t, 7.6, 8.2)); note.style.opacity = q;
} };
