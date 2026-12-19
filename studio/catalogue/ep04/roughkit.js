// Small shared helper for the Episode 4 Rough.js whiteboard pages (SVG + draw-on strokes + fading labels).
import rough from 'roughjs';
import { seg, outCubic, mix } from '/tools/motion.js';
export const NS = 'http://www.w3.org/2000/svg';
export const INK = '#1B1F2A', INK2 = '#4A5262', PAPER = '#F7F3EA', RED = '#EF4444', BLUE = '#3B82F6', GREEN = '#2EC4B6',
  AMBER = '#F5B731', ACCENT = '#8B5CF6', WOOD = '#8C5A3C', CREAM = '#FFFBF2';

export function board() {
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('width', 1920); svg.setAttribute('height', 1080);
  document.getElementById('stage').appendChild(svg);
  const rc = rough.svg(svg);
  const items = [], labels = [];
  function add(node, t0, t1) {
    svg.appendChild(node);
    const paths = [...node.querySelectorAll('path')];
    paths.forEach((p) => { const L = p.getTotalLength(); p.dataset.len = L; p.style.strokeDasharray = L; });
    items.push({ node, paths, t0, t1 });
    return node;
  }
  function text(s, x, y, size, color, t0, font = 'Caveat', weight = 700, extra = {}) {
    const e = document.createElementNS(NS, 'text');
    Object.assign(e.style, { font: `${weight} ${size}px ${font}`, fill: color });
    if (extra.anchor) e.setAttribute('text-anchor', extra.anchor);
    e.setAttribute('x', x); e.setAttribute('y', y); e.textContent = s; svg.appendChild(e);
    labels.push({ e, t0, dur: extra.dur || 0.4, rise: extra.rise == null ? 14 : extra.rise });
    return e;
  }
  function seek(t) {
    for (const it of items) {
      const p = outCubic(seg(t, it.t0, it.t1));
      it.node.style.opacity = p > 0 ? 1 : 0;
      it.paths.forEach((path) => { path.style.strokeDashoffset = (1 - p) * path.dataset.len; });
    }
    for (const l of labels) {
      const p = outCubic(seg(t, l.t0, l.t0 + l.dur));
      l.e.style.opacity = p;
      l.e.setAttribute('transform', `translate(0 ${mix(l.rise, 0, p)})`);
    }
  }
  return { svg, rc, add, text, items, labels, seek };
}
