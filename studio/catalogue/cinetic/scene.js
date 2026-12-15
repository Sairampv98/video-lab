// cinetic recipes, ported from Remotion components to the studio's open seek(t) harness (no Remotion is used).
// Ported: RiseLine (words rise from behind their own baseline mask on an exponential out, 14 frames, 3 frames apart),
// MarkPhrase (a flat highlight sweeps behind a phrase in 12 frames, in-out), RollType (a line typed unevenly, then its
// last digits roll like a counter, one whole digit a frame, the last step 5 frames, with a dash on landing).
// Frame numbers below are cinetic's own; f = t * 30.
import { loadFonts, rng } from '/tools/motion.js';
const FPS = 30;
const expo = (k) => (p) => (1 - Math.exp(-k * p)) / (1 - Math.exp(-k));    // cinetic expo(3): speed keeps ~81 % a frame
const rise = expo(3);
const inOut = (p) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2);
const clamp01 = (x) => Math.max(0, Math.min(1, x));
const stage = document.getElementById('stage');

// ---- RiseLine ----
function riseLine(text, y, at, opts = {}) {
  const { gap = 3, dur = 14, born = '#3B82F6', color = '#1B1F2A', size = 112 } = opts;
  const el = document.createElement('div'); el.className = 'line'; el.style.top = y + 'px'; el.style.fontSize = size + 'px';
  const words = text.split(' ').map((w) => { const m = document.createElement('span'); m.className = 'mask';
    const s = document.createElement('span'); s.className = 'word'; s.textContent = w; m.appendChild(s); el.appendChild(m); el.append(' '); return s; });
  stage.appendChild(el);
  return { el, words, update(f) { words.forEach((w, i) => { const p = clamp01((f - at - i * gap) / dur);
    w.style.transform = `translateY(${(1 - rise(p)) * 110}%)`;
    const c = clamp01((f - at - i * gap - dur + 4) / 10);                    // 'born' colour cools to ink over 10 f
    w.style.color = mixHex(born, color, c); }); } };
}
function mixHex(a, b, t) { const pa = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16)), pb = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
  return `rgb(${pa.map((v, i) => Math.round(v + (pb[i] - v) * t)).join(',')})`; }

// ---- MarkPhrase (highlight kind) ----
function markPhrase(line, from, to, at, color = '#F5B731', ink = '#1B1F2A', dur = 12) {
  const hl = document.createElement('div'); hl.className = 'hl'; line.el.style.zIndex = 1; line.el.prepend(hl);
  return { update(f) {
    const a = line.words[from].parentElement.getBoundingClientRect(), b = line.words[to].parentElement.getBoundingClientRect();
    const box = line.el.getBoundingClientRect(), pad = 0.09 * 112;
    const p = inOut(clamp01((f - at) / dur));
    hl.style.left = a.left - box.left - pad + 'px'; hl.style.top = (a.height - 1.12 * 112 * 0.82) / 2 + 'px';
    hl.style.height = 1.12 * 112 * 0.82 + 'px'; hl.style.width = ((b.right - a.left) + 2 * pad) * p + 'px';
    for (let i = from; i <= to; i++) { const r = line.words[i].getBoundingClientRect();
      if (p > 0 && a.left - pad + (b.right - a.left + 2 * pad) * p >= r.right) line.words[i].style.color = ink; } } };
}

// ---- RollType ----
function rollType(text, from, y, at, opts = {}) {
  const { per = 1.6, rollDur = 5, size = 150, seed = 7 } = opts;
  const el = document.createElement('div'); el.className = 'line'; el.style.top = y + 'px'; el.style.fontSize = size + 'px'; el.style.fontWeight = 700;
  stage.appendChild(el);
  const R = rng(seed), times = []; let t = at;                                  // uneven typing: gaps 0.45-1.75 x per, 1.8x after a space
  for (const ch of text) { times.push(t); t += per * (0.45 + 1.3 * R()) * (ch === ' ' ? 1.8 : 1); }
  const tailStart = text.length - from.length, typedEnd = t;
  return { update(f) {
    let html = '';
    for (let i = 0; i < text.length; i++) {
      if (f < times[i]) break;
      if (i < tailStart) { html += text[i] === ' ' ? '&nbsp;' : text[i]; continue; }
      const k = i - tailStart, a = Number(from[k]), b = Number(text[i]);
      const steps = Math.abs(b - a), dir = Math.sign(b - a), start = typedEnd + 6 + k * 2;
      let d = a;
      if (steps && f >= start) { const n = f - start; d = n < steps - 1 ? a + dir * (n + 1) : (n < steps - 1 + rollDur ? b - dir : b); if (n >= steps - 1 + rollDur) d = b; }
      const landed = !steps || f >= start + steps - 1 + rollDur;
      const ghost = landed ? '' : `<span class="ghost" style="top:-1.08em">${(d + 9) % 10}</span><span class="ghost" style="top:1.08em">${(d + 1) % 10}</span>`;
      html += `<span class="roll">${ghost}${d}</span>`;
    }
    const done = f >= typedEnd + 6 + (from.length - 1) * 2 + 9 + rollDur;
    el.innerHTML = html + (done ? '<span class="dash"></span>' : '');
  } };
}

const l1 = riseLine('Find one word in a million', 330, 6);
const mark = markPhrase(l1, 4, 5, 40);
const l2 = rollType('Looks needed: 20', '14', 560, 70);
const note = riseLine('Halving does the work', 800, 150, { size: 64, born: '#22C55E', color: '#4A5262' });
function seek(t) { const f = t * FPS; l1.update(f); mark.update(f); l2.update(f); note.update(f); }
window.studio = { duration: 7.5, fps: FPS, seek };
window.studioReady = loadFonts().then(() => { seek(0); return true; });
