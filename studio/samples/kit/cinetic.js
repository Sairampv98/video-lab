// cinetic patterns (RiseLine, MarkPhrase) from catalogue/cinetic, in seconds instead of frames, with an exit.
// RiseLine: words rise from behind their own baseline mask on an exponential out (14 frames, 3 frames apart),
// born in a colour that cools to ink. MarkPhrase: a flat highlight sweeps behind words in 12 frames.
const expo = (k) => (p) => (1 - Math.exp(-k * p)) / (1 - Math.exp(-k));
const rise = expo(3);
const inOut = (p) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2);
const c01 = (x) => Math.max(0, Math.min(1, x));
export function mixHex(a, b, t) { const pa = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16)), pb = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
  return `rgb(${pa.map((v, i) => Math.round(v + (pb[i] - v) * t)).join(',')})`; }
export function riseLine(parent, text, y, at, opts = {}) {
  const { gap = 0.1, dur = 0.47, born = '#3B82F6', color = '#1B1F2A', size = 112, weight = 700, font = 'Inter', out = 1e9, align = 'center', x = 0, width = 1920 } = opts;
  const el = document.createElement('div');
  el.style.cssText = `position:absolute;left:${x}px;width:${width}px;top:${y}px;text-align:${align};font:${weight} ${size}px ${font};letter-spacing:-.02em;line-height:1.25;white-space:nowrap`;
  const words = text.split(' ').map((w) => { const m = document.createElement('span'); m.style.cssText = 'display:inline-block;overflow:hidden;vertical-align:bottom;padding:0 .12em;margin:0 -.12em';
    const s = document.createElement('span'); s.style.cssText = 'display:inline-block;will-change:transform'; s.textContent = w; m.appendChild(s); el.appendChild(m); el.append(' '); return s; });
  parent.appendChild(el);
  return { el, words, update(t) {
    words.forEach((w, i) => { const p = c01((t - at - i * gap) / dur); w.style.transform = `translateY(${(1 - rise(p)) * 110}%)`;
      w.style.color = mixHex(born, color, c01((t - at - i * gap - dur + 0.13) / 0.33)); });
    el.style.opacity = 1 - c01((t - out) / 0.3); } };
}
export function markPhrase(line, from, to, at, color = '#F5B731', dur = 0.4) {
  const hl = document.createElement('div'); hl.style.cssText = `position:absolute;background:${color};z-index:-1;border-radius:6px`;
  line.el.style.zIndex = 1; line.el.prepend(hl);
  return { update(t) {
    const a = line.words[from].parentElement.getBoundingClientRect(), b = line.words[to].parentElement.getBoundingClientRect();
    const box = line.el.getBoundingClientRect(), h = a.height * 0.78, pad = 10;
    const p = inOut(c01((t - at) / dur));
    hl.style.left = a.left - box.left - pad + 'px'; hl.style.top = (a.top - box.top) + (a.height - h) / 2 + 'px';
    hl.style.height = h + 'px'; hl.style.width = ((b.right - a.left) + 2 * pad) * p + 'px'; } };
}
