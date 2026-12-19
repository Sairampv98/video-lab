import rough from 'roughjs';
import { loadSceneBundle, injectBaseCss, svgEl, seg, outCubic, inOutCubic, uiEase, mix, PAL, COACH_COLORS } from '../common/kit.js';

injectBaseCss({ transparent: false });
const stage = document.getElementById('stage');
const NS = 'http://www.w3.org/2000/svg';
const svg = document.createElementNS(NS, 'svg');
svg.setAttribute('width', 1920);
svg.setAttribute('height', 1080);
stage.appendChild(svg);
const rc = rough.svg(svg);

function addPath(node) {
  svg.appendChild(node);
  const paths = [...node.querySelectorAll('path')];
  paths.forEach((p) => { const L = p.getTotalLength(); p.dataset.len = L; p.style.strokeDasharray = L; });
  return { node, paths };
}
function drawProg(item, p) {
  p = Math.max(0, Math.min(1, p));
  item.node.style.opacity = p > 0.005 ? 1 : 0;
  item.paths.forEach((path) => { path.style.strokeDashoffset = (1 - p) * path.dataset.len; });
}
function textEl(s, x, y, size, color = PAL.ink, font = 'Inter', weight = 800, anchor = 'start') {
  const e = svgEl('text', { x, y, 'text-anchor': anchor, text: s }, svg);
  Object.assign(e.style, { font: `${weight} ${size}px ${font}`, fill: color });
  return e;
}

let bundle;
// Interactive animated objects
const arrTracks = [], arrBoxes = [], arrShunts = [];
const spTracks = [], spExtra = [];
let dinBox, dinArrow, dinBadge, jamBanner, crossLine1, crossLine2, punchText, subText, counterText;
let newYardGroup, header1, header2;

window.studioReady = (async () => {
  bundle = await loadSceneBundle('e05-04');
  // Header 1
  header1 = textEl('Attempt 1: Pack coaches in numbered slots [0, 1, 2, 3]', 96, 118, 56, PAL.ink, 'Inter', 800);

  // Attempt 1 Array tracks (8 visible tracks + "..." + 10,000 coach hint)
  const Y1 = 235, BW = 168, BH = 104, GAP = 20, X0 = 96;
  for (let i = 0; i < 8; i++) {
    const x = X0 + i * (BW + GAP);
    arrTracks.push(addPath(rc.rectangle(x, Y1, BW, BH, { seed: 10 + i, stroke: '#94A3B8', strokeWidth: 2, roughness: 1.0 })));
    const idxLbl = textEl(`[${i}]`, x + BW / 2, Y1 + BH + 36, 26, PAL.ink2, '"JetBrains Mono"', 700, 'middle');
    arrTracks.push({ node: idxLbl, paths: [], isText: true });
  }
  const dots = textEl('··· 10,000 coaches', X0 + 8 * (BW + GAP) + 6, Y1 + 65, 32, PAL.ink2, 'Caveat', 700);
  arrTracks.push({ node: dots, paths: [], isText: true });

  // Coaches in array
  const names = ['Mail', 'Sleeper', 'Guard', 'Parcel', 'Express'];
  for (let i = 0; i < names.length; i++) {
    const g = svgEl('g', {}, svg);
    const col = COACH_COLORS[names[i]] || PAL.low;
    const box = rc.rectangle(0, 0, BW - 14, BH - 14, { seed: 50 + i, stroke: PAL.ink, strokeWidth: 3, fill: col, fillStyle: 'hachure', hachureGap: 6, hachureAngle: -35, roughness: 1.2 });
    const bg = svgEl('rect', { x: 4, y: 4, width: BW - 22, height: BH - 22, rx: 10, fill: col, opacity: 0.22 }, g);
    g.appendChild(box);
    const t = svgEl('text', { x: (BW - 14) / 2, y: (BH - 14) / 2 + 10, 'text-anchor': 'middle', text: names[i] }, g);
    Object.assign(t.style, { font: '800 30px Inter', fill: PAL.ink });
    arrBoxes.push({ g, baseX: X0 + i * (BW + GAP) + 7, baseY: Y1 + 7, idx: i });
  }

  // Dining dropping from above onto slot [1]
  dinBox = svgEl('g', {}, svg);
  svgEl('rect', { x: 4, y: 4, width: BW - 22, height: BH - 22, rx: 10, fill: COACH_COLORS.Dining, opacity: 0.30 }, dinBox);
  dinBox.appendChild(rc.rectangle(0, 0, BW - 14, BH - 14, { seed: 88, stroke: PAL.ink, strokeWidth: 3.5, fill: COACH_COLORS.Dining, fillStyle: 'solid', roughness: 1.1 }));
  const dt = svgEl('text', { x: (BW - 14) / 2, y: (BH - 14) / 2 + 10, 'text-anchor': 'middle', text: 'Dining' }, dinBox);
  Object.assign(dt.style, { font: '800 30px Inter', fill: '#0F172A' });

  dinArrow = addPath(rc.path(`M ${X0 + 1 * (BW + GAP) + BW / 2} 148 L ${X0 + 1 * (BW + GAP) + BW / 2} 226`, { seed: 91, stroke: COACH_COLORS.Dining, strokeWidth: 5, roughness: 0.9 }));
  for (let i = 1; i <= 5; i++) {
    const ax0 = X0 + i * (BW + GAP) + BW * 0.45;
    const ax1 = X0 + (i + 1) * (BW + GAP) + BW * 0.45;
    arrShunts.push(addPath(rc.path(`M ${ax0} ${Y1 - 12} Q ${(ax0 + ax1) / 2} ${Y1 - 56} ${ax1} ${Y1 - 12}`, { seed: 120 + i, stroke: PAL.high, strokeWidth: 3.5, roughness: 0.9 })));
  }

  counterText = textEl('Shunts: 10,000 moves!', 1320, 412, 42, PAL.high, 'Caveat', 700);
  jamBanner = textEl('1 tiny middle edit = yard-wide traffic jam', 96, 418, 42, PAL.high, 'Caveat', 700);
  crossLine1 = addPath(rc.line(82, 295, 1820, 275, { seed: 201, stroke: PAL.high, strokeWidth: 7, roughness: 1.4 }));

  // Attempt 2 Sparse Gaps row (slots 0..12 fit cleanly inside 1920px)
  const Y2 = 585, SW = 114, SH = 86, SG = 18;
  header2 = textEl('Attempt 2: Leave buffer gaps [0, 4, 8, 12...]', 96, 535, 52, PAL.ink, 'Inter', 800);
  const sparseNames = { 0: 'Mail', 4: 'Sleeper', 8: 'Guard', 12: 'Parcel' };
  for (let i = 0; i <= 12; i++) {
    const x = X0 + i * (SW + SG);
    const r = addPath(rc.rectangle(x, Y2, SW, SH, { seed: 300 + i, stroke: '#94A3B8', strokeWidth: 2, roughness: 1.0 }));
    spTracks.push({ r, i, x, y: Y2 });
    const l = textEl(`${i}`, x + SW / 2, Y2 + SH + 32, 22, PAL.ink2, '"JetBrains Mono"', 700, 'middle');
    spTracks.push({ node: l, paths: [], isText: true });
    if (sparseNames[i]) {
      const col = COACH_COLORS[sparseNames[i]] || PAL.low;
      const g = svgEl('g', {}, svg);
      svgEl('rect', { x: x + 6, y: Y2 + 6, width: SW - 12, height: SH - 12, rx: 8, fill: col, opacity: 0.25 }, g);
      g.appendChild(rc.rectangle(x + 6, Y2 + 6, SW - 12, SH - 12, { seed: 350 + i, stroke: PAL.ink, strokeWidth: 2.5, roughness: 1.0 }));
      const tx = svgEl('text', { x: x + SW / 2, y: Y2 + SH / 2 + 8, 'text-anchor': 'middle', text: sparseNames[i] }, g);
      Object.assign(tx.style, { font: '700 22px Inter', fill: PAL.ink });
      spTracks.push({ node: g, paths: [], isCoach: true });
    }
  }
  // Clustered fills in slots 1, 2, 3 showing local congestion while slots 5..11 stay empty
  ['Baggage', 'Dining', 'VIP'].forEach((nm, k) => {
    const x = X0 + (1 + k) * (SW + SG);
    const g = svgEl('g', {}, svg);
    svgEl('rect', { x: x + 6, y: Y2 + 6, width: SW - 12, height: SH - 12, rx: 8, fill: PAL.mid, opacity: 0.32 }, g);
    g.appendChild(rc.rectangle(x + 6, Y2 + 6, SW - 12, SH - 12, { seed: 420 + k, stroke: PAL.high, strokeWidth: 2.5, roughness: 1.0 }));
    const tx = svgEl('text', { x: x + SW / 2, y: Y2 + SH / 2 + 8, 'text-anchor': 'middle', text: nm }, g);
    Object.assign(tx.style, { font: '700 21px Inter', fill: PAL.ink });
    spExtra.push({ g, k });
  });

  newYardGroup = addPath(rc.path(`M 360 725 Q 920 795 1480 732`, { seed: 505, stroke: PAL.high, strokeWidth: 4, roughness: 1.1 }));
  subText = textEl('Section jams while right yard sits empty -> Still must rent & copy whole new 2x yard!', 96, 795, 38, PAL.high, 'Caveat', 700);
  crossLine2 = addPath(rc.line(82, 635, 1820, 615, { seed: 509, stroke: PAL.high, strokeWidth: 7, roughness: 1.4 }));

  punchText = textEl('Order  !=  Adjacency', 960, 965, 84, PAL.ink, 'Fraunces', 800, 'middle');
  return true;
})();

window.studio = { duration: 62.1, fps: 30, seek(rawT) {
  const t = rawT - (bundle?.head || 0);
  const pH1 = outCubic(seg(t, 0.0, 0.6));
  header1.style.opacity = pH1;

  // Attempt 1 tracks & coaches
  arrTracks.forEach((it, idx) => {
    const p = outCubic(seg(t, 0.4 + idx * 0.05, 0.9 + idx * 0.05));
    if (it.isText) it.node.style.opacity = p;
    else drawProg(it, p);
  });

  const shuntP = inOutCubic(seg(t, 11.2, 16.5));
  const BW = 168, GAP = 20;
  arrBoxes.forEach((b) => {
    const pIn = outCubic(seg(t, 1.5 + b.idx * 0.35, 2.1 + b.idx * 0.35));
    const dx = b.idx >= 1 ? shuntP * (BW + GAP) : 0;
    b.g.style.opacity = pIn;
    b.g.setAttribute('transform', `translate(${b.baseX + dx}, ${b.baseY})`);
  });

  // Dining drop onto [1] at 8.6..12.0s
  const dinDrop = outCubic(seg(t, 8.6, 11.6));
  const dinVis = outCubic(seg(t, 7.6, 8.3));
  dinBox.style.opacity = dinVis;
  dinBox.setAttribute('transform', `translate(${96 + 1 * (BW + GAP) + 7}, ${mix(105, 242, dinDrop)})`);
  drawProg(dinArrow, seg(t, 8.3, 9.2) * (1 - seg(t, 11.0, 12.0)));

  arrShunts.forEach((sh, i) => drawProg(sh, outCubic(seg(t, 11.5 + i * 0.85, 12.4 + i * 0.85))));
  const cntP = seg(t, 17.5, 24.5);
  const cntNum = Math.round(mix(3, 10000, inOutCubic(cntP)));
  counterText.textContent = `Moved: ${cntNum.toLocaleString()} coaches`;
  counterText.style.opacity = outCubic(seg(t, 16.5, 17.3));
  jamBanner.style.opacity = outCubic(seg(t, 25.8, 26.6));
  drawProg(crossLine1, outCubic(seg(t, 52.8, 53.6)));

  // Attempt 2 Sparse tracks (starts at 29.5s)
  header2.style.opacity = outCubic(seg(t, 29.5, 30.2));
  spTracks.forEach((it, idx) => {
    const p = outCubic(seg(t, 30.0 + idx * 0.04, 30.5 + idx * 0.04));
    if (it.r) drawProg(it.r, p);
    else it.node.style.opacity = p;
  });
  spExtra.forEach((it, k) => {
    it.g.style.opacity = outCubic(seg(t, 37.0 + k * 1.4, 37.8 + k * 1.4));
  });
  drawProg(newYardGroup, outCubic(seg(t, 44.5, 46.2)));
  subText.style.opacity = outCubic(seg(t, 39.6, 40.5));
  drawProg(crossLine2, outCubic(seg(t, 53.3, 54.1)));

  // Punchline (54.2..62.1s)
  const pp = uiEase(seg(t, 54.2, 55.3));
  punchText.style.opacity = pp;
  punchText.setAttribute('transform', `translate(0, ${mix(24, 0, pp)})`);
} };
