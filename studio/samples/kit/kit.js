// kit.js: shared helpers for the phase-2 sample pages (seek pages captured by tools/capture.mjs).
// Each page reads ./timeline.json (written by samples/run.py audio stage): the sample's duration, the word times
// of the voice-over and the named events, so every visual beat lands on the word that names it.
export * from '/tools/motion.js';
import { clamp } from '/tools/motion.js';

export async function loadTimeline() {
  const r = await fetch('./timeline.json', { cache: 'no-store' });
  if (!r.ok) throw new Error('timeline.json missing: run samples/run.py <id> --stages audio');
  const tl = await r.json();
  tl.ev = tl.events;
  // tl.w('quokka') -> start of the first matching spoken word; tl.w('12', 2) the second match
  tl.w = (word, n = 1, scene) => {
    const want = word.toLowerCase().replace(/[^\w]/g, '');
    const hits = tl.words.filter((x) => x.w.toLowerCase().replace(/[^\w]/g, '') === want && (!scene || x.scene === scene));
    if (hits.length < n) throw new Error('word not in voice-over: ' + word + '#' + n);
    return hits[n - 1].start;
  };
  tl.s = (i) => tl.sentences[i].start;
  tl.se = (i) => tl.sentences[i].end;
  return tl;
}

// register the page with the capture harness
export function register(duration, seek, extra = {}) {
  window.studio = { duration, fps: 30, seek, ...extra };
}

// a fade-in/out envelope: 0 before a, up over din, hold, down over dout ending at b
export const env = (t, a, b, din = 0.3, dout = 0.3) => Math.min(clamp((t - a) / din), clamp((b - t) / dout));

// split text into spans for word-by-word reveals; returns the span elements
export function words(el, text, cls = 'kw') {
  el.innerHTML = text.split(' ').map((w) => `<span class="${cls}" style="display:inline-block;white-space:pre">${w} </span>`).join('');
  return [...el.querySelectorAll('.' + cls)];
}

export const fmt = (n) => Math.round(n).toLocaleString('en-US');
