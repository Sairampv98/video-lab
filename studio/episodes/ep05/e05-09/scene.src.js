import rough from 'roughjs';
import { loadSceneBundle, injectBaseCss, el, svgEl, seg, outCubic, inOutCubic, uiEase, mix, PAL } from '../common/kit.js';

injectBaseCss({ transparent: false });
const stage = document.getElementById('stage');
const NS = 'http://www.w3.org/2000/svg';
const svg = document.createElementNS(NS, 'svg');
svg.setAttribute('width', 1920); svg.setAttribute('height', 1080);
stage.appendChild(svg);
const rc = rough.svg(svg);

function addR(node) {
  svg.appendChild(node);
  const paths = [...node.querySelectorAll('path')];
  paths.forEach((p) => { const L = p.getTotalLength(); p.dataset.len = L; p.style.strokeDasharray = L; });
  return { node, paths };
}
function drawR(item, p) {
  p = Math.max(0, Math.min(1, p));
  item.node.style.opacity = p > 0.005 ? 1 : 0;
  item.paths.forEach((path) => { path.style.strokeDashoffset = (1 - p) * path.dataset.len; });
}

let bundle;
let topBadge, titleEl, randArc, cardBox, treeNodes = [], iplBox, iplCells = [], johnniacRack, theoremCard, turingBadge;
let peopleCards = [], arrayBurst;

window.studioReady = (async () => {
  bundle = await loadSceneBundle('e05-09');
  topBadge = el('div', { className: 'pill', text: `1955–1956 · SANTA MONICA (RAND)  <->  PITTSBURGH (CARNEGIE TECH)`, style: { position: 'absolute', left: '96px', top: '64px' } }, stage);
  titleEl = el('div', { text: 'IPL & the Birth of General Linked Lists', style: { position: 'absolute', left: '96px', top: '124px', font: '800 58px Fraunces' } }, stage);

  // Coast-to-coast Rough.js arc across stylized US map box
  randArc = addR(rc.path('M 190 365 Q 520 220 845 315', { seed: 12, stroke: PAL.high, strokeWidth: 4.5, roughness: 1.1 }));
  const cityA = el('div', { className: 'card', style: { position: 'absolute', left: '96px', top: '235px', padding: '14px 22px', font: '700 24px Inter', background: '#FEF3C7' }, text: 'RAND Corp · Santa Monica' }, stage);
  const cityB = el('div', { className: 'card', style: { position: 'absolute', left: '660px', top: '235px', padding: '14px 22px', font: '700 24px Inter', background: '#DBEAFE' }, text: 'Carnegie Tech · Pittsburgh' }, stage);
  peopleCards.push(cityA, cityB);

  // Three creators strip (clean spacing left of Logic Theorist tree)
  const names = bundle.params.names || ['Allen Newell', 'Cliff Shaw', 'Herbert A. Simon'];
  names.forEach((n, idx) => {
    const c = el('div', { className: 'card', style: { position: 'absolute', left: `${96 + idx * 304}px`, top: '420px', width: '286px', padding: '18px 20px', background: PAL.cream } }, stage);
    c.innerHTML = `<div style="font:700 16px Inter;color:${PAL.low};letter-spacing:.08em">CO-CREATOR</div><div style="font:800 26px Inter;margin-top:6px">${n}</div>`;
    peopleCards.push(c);
  });

  // Logic Theorist branching proof tree (right side top)
  const treeCoords = [
    [1420, 235, 'Axiom'],
    [1250, 355, 'Branch A'], [1590, 355, 'Branch B'],
    [1160, 480, 'Sub A1'], [1340, 480, 'Pruned'], [1590, 480, 'Theorem!'],
  ];
  const edges = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5]];
  edges.forEach(([a, b], k) => {
    treeNodes.push({ kind: 'edge', r: addR(rc.line(treeCoords[a][0], treeCoords[a][1] + 28, treeCoords[b][0], treeCoords[b][1] - 28, { seed: 60 + k, stroke: k === 3 ? PAL.high : PAL.ink, strokeWidth: 3.5, roughness: 1.0 })), k });
  });
  treeCoords.forEach(([x, y, txt], k) => {
    const g = svgEl('g', {}, svg);
    g.appendChild(rc.ellipse(x, y, 148, 58, { seed: 80 + k, stroke: PAL.ink, strokeWidth: 2.5, fill: k === 5 ? '#BBF7D0' : (k === 4 ? '#FEE2E2' : '#FFFBF2'), fillStyle: 'solid', roughness: 1.0 }));
    const t = svgEl('text', { x, y: y + 8, 'text-anchor': 'middle', text: txt }, g);
    Object.assign(t.style, { font: '700 22px Inter', fill: PAL.ink });
    treeNodes.push({ kind: 'node', g, k });
  });
  arrayBurst = el('div', { className: 'card', style: { position: 'absolute', left: '1080px', top: '535px', width: '740px', padding: '16px 24px', background: '#FEE2E2', borderColor: PAL.high, font: '800 26px Caveat', color: '#991B1B' },
    text: 'Fixed array: overflows when a proof tree branches unexpectedly!' }, stage);

  // IPL Paired-Cell diagram (bottom left 39..53s, SVG placed inside iplBox so cells render cleanly ON TOP!)
  iplBox = el('div', { className: 'card', style: { position: 'absolute', left: '96px', top: '615px', width: '920px', height: '380px', padding: '26px 32px', background: '#FFFBF2' } }, stage);
  iplBox.innerHTML = `<div style="font:700 20px Inter;color:${PAL.low};letter-spacing:.08em">IPL / IPL-II LIST CELL (1955–1956)</div><div style="font:800 32px Inter;margin-top:6px">Each cell stores: data symbol + link to next cell</div>`;
  const iplSvg = svgEl('svg', { width: 856, height: 220, style: { marginTop: '24px' } }, iplBox);
  const rcIpl = rough.svg(iplSvg);
  for (let i = 0; i < 3; i++) {
    const cx = 18 + i * 282, cy = 110;
    const g = svgEl('g', { transform: `translate(${cx}, ${cy})` }, iplSvg);
    g.appendChild(rcIpl.rectangle(0, -48, 210, 96, { seed: 220 + i, stroke: PAL.ink, strokeWidth: 3, fill: '#EFF6FF', fillStyle: 'solid', roughness: 1.0 }));
    svgEl('line', { x1: 112, y1: -48, x2: 112, y2: 48, stroke: PAL.ink, 'stroke-width': 2.5 }, g);
    const l1 = svgEl('text', { x: 56, y: 10, 'text-anchor': 'middle', text: ['DATA', 'RULE', 'QED'][i] }, g);
    Object.assign(l1.style, { font: '800 24px "JetBrains Mono"', fill: PAL.ink });
    const l2 = svgEl('text', { x: 161, y: 10, 'text-anchor': 'middle', text: i < 2 ? 'link ->' : '0' }, g);
    Object.assign(l2.style, { font: '700 22px "JetBrains Mono"', fill: i < 2 ? PAL.low : PAL.high });
    if (i < 2) g.appendChild(rcIpl.line(210, 0, 282, 0, { seed: 240 + i, stroke: PAL.low, strokeWidth: 4, roughness: 0.9 }));
    iplCells.push({ g, i });
  }

  // JOHNNIAC & Milestone + Turing badge (bottom right 53..76.7s)
  cardBox = el('div', { className: 'card', style: { position: 'absolute', left: '1080px', top: '615px', width: '740px', height: '380px', padding: '26px 32px', background: '#1B1F2A', color: '#FFFBF2' } }, stage);
  cardBox.innerHTML = `<div style="font:700 20px Inter;color:#FFD166;letter-spacing:.08em">FROM INDEX CARDS TO SILICON & VACUUM TUBES</div>
    <div style="font:800 32px Fraunces;margin-top:8px">RAND JOHNNIAC · IPL-II</div>`;
  johnniacRack = el('div', { style: { display: 'flex', gap: '12px', marginTop: '22px' } }, cardBox);
  for (let i = 0; i < 12; i++) {
    el('div', { style: { width: '36px', height: '64px', borderRadius: '8px', background: '#2B3345', border: '2px solid #475569', display: 'flex', alignItems: 'center', justifyContent: 'center' },
      html: `<div style="width:14px;height:14px;border-radius:50%;background:${i % 3 === 0 ? '#F59E0B' : '#38BDF8'}"></div>` }, johnniacRack);
  }
  theoremCard = el('div', { style: { marginTop: '24px', padding: '16px 22px', borderRadius: '14px', background: '#0F172A', border: '2px solid #22C55E', font: '800 28px Inter', color: '#4ADE80' },
    text: bundle.params.milestone || 'Logic Theorist: 38 of first 52 theorems' }, cardBox);
  turingBadge = el('div', { className: 'pill', style: { position: 'absolute', left: '1395px', top: '920px', background: '#F5B731', color: '#1B1F2A', fontSize: '24px' },
    text: '1975 ACM Turing Award' }, stage);

  return true;
})();

window.studio = { duration: 77.2, fps: 30, seek(rawT) {
  const t = rawT - (bundle?.head || 0);
  const p0 = uiEase(seg(t, 0.0, 0.7));
  topBadge.style.opacity = p0;
  titleEl.style.opacity = p0;

  drawR(randArc, outCubic(seg(t, 2.0, 4.2)));
  peopleCards.forEach((c, idx) => {
    const start = idx < 2 ? 2.5 + idx * 1.4 : 10.5 + (idx - 2) * 1.0;
    const p = uiEase(seg(t, start, start + 0.6));
    c.style.opacity = p;
    c.style.transform = `translateY(${mix(16, 0, p)}px)`;
  });

  treeNodes.forEach((it) => {
    if (it.kind === 'edge') drawR(it.r, outCubic(seg(t, 16.0 + it.k * 1.2, 17.0 + it.k * 1.2)));
    else it.g.style.opacity = outCubic(seg(t, 15.5 + it.k * 1.1, 16.4 + it.k * 1.1));
  });
  arrayBurst.style.opacity = uiEase(seg(t, 34.5, 36.2));

  iplBox.style.opacity = uiEase(seg(t, 39.0, 40.2));
  iplCells.forEach((c) => {
    const p = outCubic(seg(t, 41.0 + c.i * 1.5, 42.2 + c.i * 1.5));
    c.g.style.opacity = p;
  });

  cardBox.style.opacity = uiEase(seg(t, 53.0, 54.4));
  johnniacRack.style.opacity = outCubic(seg(t, 56.5, 58.0));
  const pThm = uiEase(seg(t, 61.5, 63.0));
  theoremCard.style.opacity = pThm;
  const pTur = uiEase(seg(t, 68.5, 69.8));
  turingBadge.style.opacity = pTur;
  turingBadge.style.transform = `scale(${mix(0.85, 1.0, pTur)})`;
} };
