import { createHighlighterCore } from 'shiki/core';
import { createJavaScriptRegexEngine } from 'shiki/engine/javascript';
import python from 'shiki/langs/python.mjs';
import theme from 'shiki/themes/vitesse-light.mjs';
import { codeToKeyedTokens, syncTokenKeys } from 'shiki-magic-move/core';
import { loadSceneBundle, injectBaseCss, el, seg, outCubic, inOutCubic, uiEase, mix, PAL } from '../common/kit.js';

injectBaseCss({ transparent: false });
const stage = document.getElementById('stage');
const FS = 34, LH = 54;
let bundle;
let codeCard, highlightBar, chartCard, benchRows = [], ratioCallout, langPills = [], subBadge;
let itemsAB = [], itemsBC = [], stageAEl, stageBEl, stageCEl;

const SNIPPET_A = `class Node:
    def __init__(self, value, nxt=None):
        self.value = value
        self.next = nxt

class LinkedList:
    def __init__(self):
        self.head = None`;

const SNIPPET_B = `class LinkedList:
    def __init__(self):
        self.head = None

    def prepend(self, value):
        node = Node(value, self.head)
        self.head = node`;

const SNIPPET_C = `    def insert_after(self, prev, value):
        # 1. hook new node forward first
        node = Node(value, prev.next)
        # 2. then point prev to new node
        prev.next = node`;

function buildTokenMap(info, x0, y0, cw) {
  const m = new Map();
  let col = 0, line = 0;
  for (const tk of info.tokens) {
    if (tk.content === '\n') { line++; col = 0; continue; }
    m.set(tk.key, { x: x0 + col * cw, y: y0 + line * LH, tk });
    col += tk.content.length;
  }
  return m;
}

window.studioReady = (async () => {
  bundle = await loadSceneBundle('e05-12');
  await document.fonts.load(`500 ${FS}px "JetBrains Mono"`);
  await document.fonts.ready;

  el('div', { className: 'pill', text: 'CODE & REAL LAPTOP BENCHMARK · n = 100,000', style: { position: 'absolute', left: '84px', top: '58px' } }, stage);
  el('div', { text: 'From Diagrams to Real Code', style: { position: 'absolute', left: '84px', top: '114px', font: '800 54px Fraunces' } }, stage);

  codeCard = el('div', { className: 'card', style: { position: 'absolute', left: '84px', top: '205px', width: '940px', height: '775px', background: '#FFFFFF', overflow: 'hidden' } }, stage);
  highlightBar = el('div', { style: { position: 'absolute', left: '24px', width: '892px', height: `${LH}px`, borderRadius: '12px', background: 'rgba(59, 130, 246, 0.14)', border: '2px solid rgba(59, 130, 246, 0.4)' } }, codeCard);

  const hl = await createHighlighterCore({ themes: [theme], langs: [python], engine: createJavaScriptRegexEngine() });
  const opts = { lang: 'python', theme: 'vitesse-light' };
  const ctx = document.createElement('canvas').getContext('2d');
  ctx.font = `500 ${FS}px "JetBrains Mono"`;
  const cw = ctx.measureText('M').width;

  const X0 = 56, Y0 = 64;
  const kA = codeToKeyedTokens(hl, SNIPPET_A, opts);
  const kB = codeToKeyedTokens(hl, SNIPPET_B, opts);
  const kC = codeToKeyedTokens(hl, SNIPPET_C, opts);

  const ab = syncTokenKeys(kA, kB);
  stageAB(buildTokenMap(ab.from, X0, Y0, cw), buildTokenMap(ab.to, X0, Y0, cw), itemsAB);

  stageBEl = el('div', { style: { position: 'absolute', inset: 0 } }, codeCard);
  const bMap = buildTokenMap(kB, X0, Y0, cw);
  const cMap = buildTokenMap(kC, X0, Y0, cw);
  // Render static C into stageCEl and animate clean slide/morph A->B (10s) and B->C (17.2s)
  stageCEl = el('div', { style: { position: 'absolute', inset: 0 } }, codeCard);
  for (const [, v] of cMap) {
    if (!v.tk.content.trim()) continue;
    const sp = el('span', { text: v.tk.content, style: { position: 'absolute', left: `${v.x}px`, top: `${v.y + 110}px`, whiteSpace: 'pre', font: `500 ${FS}px "JetBrains Mono"`, lineHeight: `${LH}px`, color: v.tk.color || PAL.ink } }, stageCEl);
  }

  function stageAB(pa, pb, outArr) {
    stageAEl = el('div', { style: { position: 'absolute', inset: 0 } }, codeCard);
    const keys = new Set([...pa.keys(), ...pb.keys()]);
    for (const k of keys) {
      const a = pa.get(k), b = pb.get(k), tk = (b || a).tk;
      if (!tk.content.trim() && !(a && b)) continue;
      const e = el('span', { text: tk.content, style: { position: 'absolute', whiteSpace: 'pre', font: `500 ${FS}px "JetBrains Mono"`, lineHeight: `${LH}px`, color: tk.color || PAL.ink } }, stageAEl);
      outArr.push({ e, a, b });
    }
  }

  // Right-hand Benchmark Card (from ep05_data.json)
  chartCard = el('div', { className: 'card', style: { position: 'absolute', left: '1065px', top: '205px', width: '770px', height: '505px', padding: '32px 36px', background: '#FFFBF2' } }, stage);
  el('div', { style: { font: '700 18px Inter', color: PAL.low, letterSpacing: '.08em' }, text: 'MEASURED ON THIS LAPTOP · RYZEN 5 5600H' }, chartCard);
  el('div', { style: { font: '800 32px Inter', marginTop: '6px' }, text: 'Prepend Speed Comparison (lower is faster)' }, chartCard);

  const benches = (bundle.params.benchmarks || []).slice(0, 2);
  benches.forEach((b, idx) => {
    const row = el('div', { style: { marginTop: idx === 0 ? '42px' : '36px' } }, chartCard);
    el('div', { style: { display: 'flex', justifyContent: 'space-between', font: '700 24px Inter', marginBottom: '10px' },
      html: `<span>${b.label}</span><span class="mono" style="color:${idx === 0 ? '#16A34A' : PAL.high}">${b.us.toFixed(3)} us</span>` }, row);
    const track = el('div', { style: { width: '100%', height: '52px', borderRadius: '12px', background: '#EDE6D8', overflow: 'hidden', border: `2px solid ${PAL.ink}` } }, row);
    const bar = el('div', { style: { height: '100%', width: '0%', background: idx === 0 ? '#22C55E' : PAL.high } }, track);
    benchRows.push({ row, bar, targetPct: idx === 0 ? 4 : 96, idx });
  });

  ratioCallout = el('div', { style: { marginTop: '44px', padding: '18px 24px', borderRadius: '14px', background: '#1B1F2A', color: '#FFD166', font: '800 28px Inter', display: 'flex', justifyContent: 'space-between' },
    html: '<span>Pointer prepend wins cleanly</span><span>~493x faster!</span>' }, chartCard);

  // Bottom right Standard Library pills
  const langs = bundle.params.languages || ['Python: collections.deque', 'C++: std::list', 'Java: LinkedList'];
  const langColors = ['#2EC4B6', '#3B82F6', '#8B5CF6'];
  langs.forEach((ln, idx) => {
    const p = el('div', { className: 'card', style: { position: 'absolute', left: '1065px', top: `${742 + idx * 84}px`, width: '770px', padding: '16px 28px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderLeft: `10px solid ${langColors[idx]}` },
      html: `<span style="font:800 24px Inter">${ln}</span><span style="font:600 18px Inter;color:${PAL.ink2}">Production Doubly Linked</span>` }, stage);
    langPills.push({ p, idx });
  });

  subBadge = el('div', { className: 'pill', style: { position: 'absolute', left: '114px', top: '912px', background: '#DBEAFE', color: '#1E40AF', border: '2px solid #3B82F6' }, text: '2 pointer assignments -> O(1)' }, stage);
  return true;
})();

window.studio = { duration: 60.7, fps: 30, seek(rawT) {
  const t = rawT - (bundle?.head || 0);
  // 0..17s: itemsAB morphs A -> B smoothly at 10.1..11.8s
  const morphAB = inOutCubic(seg(t, 10.1, 11.8));
  const outB = 1 - outCubic(seg(t, 17.0, 17.6));
  const fadeOutA = outCubic(seg(t, 9.7, 10.4));
  const fadeInB = outCubic(seg(t, 11.2, 12.1));
  stageAEl.style.opacity = outB;
  for (const { e, a, b } of itemsAB) {
    if (a && b) {
      e.style.opacity = 1;
      e.style.transform = `translate(${mix(a.x, b.x, morphAB)}px, ${mix(a.y, b.y, morphAB)}px)`;
    } else if (a) {
      e.style.opacity = 1 - fadeOutA;
      e.style.transform = `translate(${a.x}px, ${a.y - 12 * fadeOutA}px)`;
    } else {
      e.style.opacity = fadeInB;
      e.style.transform = `translate(${b.x}px, ${b.y + 12 * (1 - fadeInB)}px)`;
    }
  }
  const pC = uiEase(seg(t, 17.4, 18.2));
  stageCEl.style.opacity = pC;
  stageCEl.style.transform = `translateY(${mix(20, 0, pC)}px)`;

  // Line spotlight synced to VO
  let lineIdx = -1;
  if (t >= 3.5 && t < 7.0) lineIdx = 1.5;
  else if (t >= 7.0 && t < 10.0) lineIdx = 6.5;
  else if (t >= 11.5 && t < 17.0) lineIdx = 4.5 + (t >= 14.2 ? 1 : 0);
  else if (t >= 18.0 && t < 24.5) lineIdx = t < 21.3 ? 4.0 : 6.0;
  if (lineIdx >= 0) {
    highlightBar.style.opacity = 1;
    highlightBar.style.top = `${64 + lineIdx * LH}px`;
  } else {
    highlightBar.style.opacity = 0;
  }

  subBadge.style.opacity = uiEase(seg(t, 18.5, 19.6));

  // Right benchmark chart starts 25.0s
  chartCard.style.opacity = uiEase(seg(t, 25.0, 26.2));
  benchRows.forEach((br) => {
    const p = inOutCubic(seg(t, 29.8 + br.idx * 4.5, 31.8 + br.idx * 4.5));
    br.row.style.opacity = outCubic(seg(t, 29.2 + br.idx * 4.2, 30.0 + br.idx * 4.2));
    br.bar.style.width = `${p * br.targetPct}%`;
  });
  ratioCallout.style.opacity = uiEase(seg(t, 38.0, 39.2));

  langPills.forEach((lp) => {
    const s = 42.5 + lp.idx * 3.8;
    const p = uiEase(seg(t, s, s + 0.7));
    lp.p.style.opacity = p;
    lp.p.style.transform = `translateX(${mix(32, 0, p)}px)`;
  });
} };
