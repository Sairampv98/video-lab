import { loadSceneBundle, injectBaseCss, el, svgEl, seg, outCubic, inOutCubic, uiEase, mix, PAL } from '../common/kit.js';

injectBaseCss({ transparent: false });
const stage = document.getElementById('stage');
let bundle;
let topCard, arrStat, listStat, ratioBadge, cacheCard, cpuSvg, hitCells = [], missHops = [], taxCard, bottomBadge;

window.studioReady = (async () => {
  bundle = await loadSceneBundle('e05-13');
  el('div', { className: 'pill', text: 'HARDWARE REALITY CHECK · WHY ARRAYS STILL WIN', style: { position: 'absolute', left: '84px', top: '54px' } }, stage);
  el('div', { text: 'Random Access vs CPU Cache Lines', style: { position: 'absolute', left: '84px', top: '110px', font: '800 54px Fraunces' } }, stage);

  // Top split panel: arr[50000] vs walk(50000)
  topCard = el('div', { style: { position: 'absolute', left: '84px', top: '198px', width: '1752px', height: '215px', display: 'flex', gap: '28px' } }, stage);
  arrStat = el('div', { className: 'card', style: { flex: '1', padding: '26px 32px', background: '#DCFCE7', borderColor: '#16A34A' },
    html: `<div style="font:700 20px Inter;color:#166534;letter-spacing:.08em">ARRAY INDEX · O(1) ARITHMETIC</div>
      <div class="mono" style="font:800 38px JetBrains Mono;margin-top:10px">arr[50000]  ->  base + 50,000 × 8</div>
      <div style="font:800 34px Inter;color:#15803D;margin-top:12px">0.025 us  (instant jump)</div>` }, topCard);
  listStat = el('div', { className: 'card', style: { flex: '1', padding: '26px 32px', background: '#FEE2E2', borderColor: PAL.high },
    html: `<div style="font:700 20px Inter;color:#991B1B;letter-spacing:.08em">LINKED LIST · O(n) POINTER WALK</div>
      <div class="mono" style="font:800 36px JetBrains Mono;margin-top:10px">head -> next -> next ··· ×50,000</div>
      <div style="font:800 34px Inter;color:#B91C1C;margin-top:12px">1,179.1 us  (45,000× slower!)</div>` }, topCard);

  ratioBadge = el('div', { className: 'pill', style: { position: 'absolute', left: '780px', top: '390px', background: '#EF4444', fontSize: '24px' }, text: '45,000× SLOWER ON LOOKUP' }, stage);

  // Middle hardware panel: 64-byte CPU Cache Line SVG simulation
  cacheCard = el('div', { className: 'card', style: { position: 'absolute', left: '84px', top: '455px', width: '1120px', height: '465px', padding: '24px 30px', background: '#FFFFFF' } }, stage);
  el('div', { style: { font: '700 20px Inter', color: PAL.low, letterSpacing: '.08em' }, text: 'INSIDE THE CPU · 64-BYTE CACHE LINE PREFETCH' }, cacheCard);
  cpuSvg = svgEl('svg', { width: 1060, height: 380, style: { marginTop: '12px' } }, cacheCard);

  // Left sub-lane: Array (8 elements inside 1 blue 64B bracket)
  const arrLabel = svgEl('text', { x: 16, y: 38, text: 'Array: 1 RAM fetch loads 8 neighbors -> ZERO misses' }, cpuSvg);
  Object.assign(arrLabel.style, { font: '800 24px Inter', fill: '#15803D' });
  svgEl('rect', { x: 16, y: 58, width: 832, height: 92, rx: 14, fill: '#DCFCE7', stroke: '#16A34A', 'stroke-width': 3 }, cpuSvg);
  svgEl('text', { x: 866, y: 112, text: '64 B line' }, cpuSvg).setAttribute('style', 'font:700 22px "JetBrains Mono";fill:#15803D');
  for (let i = 0; i < 8; i++) {
    const cx = 28 + i * 102;
    const r = svgEl('rect', { x: cx, y: 72, width: 92, height: 64, rx: 10, fill: '#FFFFFF', stroke: PAL.ink, 'stroke-width': 2 }, cpuSvg);
    const tx = svgEl('text', { x: cx + 46, y: 113, 'text-anchor': 'middle', text: `[${i}]` }, cpuSvg);
    Object.assign(tx.style, { font: '700 22px "JetBrains Mono"', fill: PAL.ink });
    hitCells.push({ r, i });
  }

  // Right/bottom sub-lane: draw dashed hop edges FIRST under scattered nodes
  const listLabel = svgEl('text', { x: 16, y: 208, text: 'Linked List: nodes scattered -> Cache Miss every single hop!' }, cpuSvg);
  Object.assign(listLabel.style, { font: '800 24px Inter', fill: '#B91C1C' });
  const edgesG = svgEl('g', {}, cpuSvg);
  const nodesG = svgEl('g', {}, cpuSvg);
  const scatterX = [28, 340, 710, 180, 560, 880];
  scatterX.forEach((sx, i) => {
    const ry = i % 2 === 0 ? 235 : 310;
    if (i > 0) {
      const px = scatterX[i - 1] + 60, py = ((i - 1) % 2 === 0 ? 235 : 310) + 26;
      const line = svgEl('line', { x1: px, y1: py, x2: sx + 60, y2: ry + 26, stroke: PAL.high, 'stroke-width': 3.5, 'stroke-dasharray': '8 6' }, edgesG);
      missHops.push({ line, i });
    }
    svgEl('rect', { x: sx, y: ry, width: 120, height: 52, rx: 10, fill: '#FEE2E2', stroke: PAL.high, 'stroke-width': 2.5 }, nodesG);
    const tx = svgEl('text', { x: sx + 60, y: ry + 34, 'text-anchor': 'middle', text: `node ${i}` }, nodesG);
    Object.assign(tx.style, { font: '700 18px "JetBrains Mono"', fill: '#7F1D1D' });
  });

  // Right bottom: Pointer Tax (+8 bytes per link)
  taxCard = el('div', { className: 'card', style: { position: 'absolute', left: '1240px', top: '455px', width: '596px', height: '465px', padding: '28px 32px', background: '#1B1F2A', color: '#FFFBF2' } }, stage);
  taxCard.innerHTML = `<div style="font:700 20px Inter;color:#F5B731;letter-spacing:.08em">MEMORY OVERHEAD · 64-BIT POINTER TAX</div>
    <div style="font:800 32px Inter;margin-top:8px">Every node pays +8 bytes per link</div>
    <div style="margin-top:28px;border:2px solid #475569;border-radius:16px;overflow:hidden;display:flex;height:96px">
      <div style="flex:1;background:#2563EB;display:flex;flex-direction:column;justify-content:center;align-items:center">
        <div style="font:700 16px Inter;color:#DBEAFE">8 BYTES</div><div style="font:800 24px Inter">value</div>
      </div>
      <div style="flex:1;background:#DC2626;display:flex;flex-direction:column;justify-content:center;align-items:center">
        <div style="font:700 16px Inter;color:#FEE2E2">+8 BYTES TAX</div><div style="font:800 24px Inter">next*</div>
      </div>
    </div>
    <div style="margin-top:28px;font:600 22px Inter;color:#CBD5E1;line-height:1.5">
      • Doubly linked = <strong style="color:#FFD166">+16 bytes</strong> overhead per item<br/>
      • Poor spatial locality hurts L1/L2 cache hit rate
    </div>`;

  bottomBadge = el('div', { className: 'card', style: { position: 'absolute', left: '84px', top: '946px', width: '1752px', padding: '20px 32px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: '#FEF3C7' },
    html: '<span style="font:800 28px Inter">Engineering Rule:</span><span style="font:700 26px Inter;color:#1B1F2A">Arrays win by default — use linked nodes only when you already hold a pointer at the edit spot.</span>' }, stage);

  return true;
})();

window.studio = { duration: 72.1, fps: 30, seek(rawT) {
  const t = rawT - (bundle?.head || 0);
  arrStat.style.opacity = uiEase(seg(t, 5.5, 6.5));
  listStat.style.opacity = uiEase(seg(t, 15.0, 16.2));
  const pRatio = uiEase(seg(t, 24.5, 25.5));
  ratioBadge.style.opacity = pRatio;
  ratioBadge.style.transform = `scale(${mix(0.85, 1, pRatio)})`;

  cacheCard.style.opacity = uiEase(seg(t, 28.0, 29.5));
  hitCells.forEach((c) => {
    const active = seg(t, 37.5 + c.i * 0.65, 38.0 + c.i * 0.65);
    c.r.setAttribute('fill', active > 0.5 ? '#86EFAC' : '#FFFFFF');
  });
  missHops.forEach((h) => {
    h.line.style.opacity = outCubic(seg(t, 44.5 + h.i * 1.1, 45.2 + h.i * 1.1));
  });

  taxCard.style.opacity = uiEase(seg(t, 52.3, 53.6));
  taxCard.style.transform = `translateY(${mix(20, 0, uiEase(seg(t, 52.3, 53.6)))}px)`;
  bottomBadge.style.opacity = uiEase(seg(t, 59.0, 60.4));
} };
