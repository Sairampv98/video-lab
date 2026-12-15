// "finn-vox-maps" Mode B look (ivory printed-atlas paper, fine borders, word-by-word kinetic caption), rebuilt with
// d3-geo (ISC) and Natural Earth 1:110m countries (public domain). The finn skill pulls Esri tiles and Wikimedia
// photos; we use neither. Story (Episode 1 aside): binary search on a map. Each yes/no question keeps half of the
// remaining countries: east or west of a line, then north or south. 177 countries need at most 8 questions.
import * as d3 from 'd3';
import world from '../../assets/third_party/natural-earth/ne_110m_admin_0_countries.json';
import { seg, outCubic, inOutCubic, mix } from '/tools/motion.js';
const W = 1920, H = 1080;
const proj = d3.geoNaturalEarth1().fitExtent([[120, 150], [1800, 900]], { type: 'Sphere' });
const path = d3.geoPath(proj);
const feats = world.features.map((f) => ({ f, c: d3.geoCentroid(f), name: f.properties.NAME }));
const target = feats.find((d) => d.name === 'Kenya');
// questions: alternate splits at the median centroid of what is left (a true halving)
const qs = []; let live = feats.slice();
for (let k = 0; k < 4; k++) { const axis = k % 2 ? 1 : 0, sorted = live.map((d) => d.c[axis]).sort((a, b) => a - b), med = sorted[Math.floor(sorted.length / 2)];
  const keepHigh = target.c[axis] >= med; const next = live.filter((d) => (d.c[axis] >= med) === keepHigh);
  qs.push({ axis, med, keepHigh, before: live, after: next }); live = next; }
const svg = d3.select('#stage').append('svg').attr('width', W).attr('height', H);
const defs = svg.append('defs');
defs.append('filter').attr('id', 'paper').html('<feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 .55  0 0 0 0 .45  0 0 0 0 .3  0 0 0 .09 0"/>');
svg.append('rect').attr('width', W).attr('height', H).attr('fill', '#F2EAD8');
svg.append('path').attr('d', path({ type: 'Sphere' })).attr('fill', '#E3EEF0').attr('stroke', '#9DB4BA').attr('stroke-width', 1.5);
svg.append('path').attr('d', path(d3.geoGraticule10())).attr('fill', 'none').attr('stroke', '#C9D8DB').attr('stroke-width', 0.8);
const land = svg.append('g').selectAll('path').data(feats).join('path').attr('d', (d) => path(d.f)).attr('stroke', '#8C7A5B').attr('stroke-width', 0.7);
const line = svg.append('path').attr('stroke', '#C0392B').attr('stroke-width', 4).attr('stroke-dasharray', '14 10').attr('fill', 'none');
const pin = svg.append('circle').attr('r', 12).attr('fill', '#C0392B').attr('stroke', '#FFF8E8').attr('stroke-width', 4);
svg.append('rect').attr('width', W).attr('height', H).attr('filter', 'url(#paper)');   // grain over everything
const head = svg.append('text').attr('x', 96).attr('y', 110).style('font', '800 60px Fraunces').attr('fill', '#2B2118');
const words = 'Is it east of the line? North of it? Each answer halves the map.'.split(' ');
const cap = svg.append('text').attr('x', 960).attr('y', 1010).attr('text-anchor', 'middle').style('font', '700 46px Inter');
const spans = words.map((w) => cap.append('tspan').text(w + ' '));
const Q0 = 1.0, QD = 1.6;                                         // question k runs from Q0 + k*QD
window.studioReady = (async () => { await document.fonts.ready; return true; })();
window.studio = { duration: 9, fps: 30, seek(t) {
  const k = Math.min(3, Math.max(0, Math.floor((t - Q0) / QD))), lt = t - Q0 - k * QD, q = qs[k];
  const draw = outCubic(seg(lt, 0, 0.5)), fade = inOutCubic(seg(lt, 0.7, 1.3));
  const beforeSet = new Set((t < Q0 ? feats : q.before).map((d) => d.name)), afterSet = new Set(q.after.map((d) => d.name));
  land.attr('fill', (d) => { const inB = beforeSet.has(d.name), inA = afterSet.has(d.name) || t < Q0;
    const a = inB ? (inA ? 1 : 1 - fade) : 0; return d3.interpolateRgb('#E6DCC6', d.name === 'Kenya' && t > 7.4 ? '#E0A458' : '#D9C79F')(a); });
  if (t >= Q0) { const pts = q.axis === 0 ? d3.range(-85, 86, 5).map((la) => proj([q.med, la])) : d3.range(-180, 181, 5).map((lo) => proj([lo, q.med]));
    const n = Math.max(2, Math.round(pts.length * draw)); line.attr('d', d3.line()(pts.slice(0, n))).attr('opacity', 1 - seg(lt, 1.3, 1.6)); }
  else line.attr('d', null);
  head.text(t < Q0 ? 'Find one country: 177 to choose from' : `Question ${k + 1}: ${q.axis ? (q.keepHigh ? 'north' : 'south') : (q.keepHigh ? 'east' : 'west')} · ${q.after.length} left`);
  const [px, py] = proj(target.c); const pp = outCubic(seg(t, 7.4, 7.9)); pin.attr('cx', px).attr('cy', py).attr('opacity', pp).attr('r', 12 + 8 * (1 - pp));
  const wi = Math.floor(seg(t, 0.2, 6.5) * words.length);       // word-by-word highlight, as if synced to the voice
  spans.forEach((s, i) => s.attr('fill', i < wi ? '#2B2118' : '#B9AC93').attr('font-weight', i === wi - 1 ? 900 : 700));
} };
