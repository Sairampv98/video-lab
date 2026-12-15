// Sample s15 (M17 paper atlas): e01-12 opening, "Jump to 1946 ... Philadelphia". d3-geo re-projects Natural Earth
// 1:110m countries (public domain) every frame, so the zoom from the world to the US east coast is a real projection
// change, not a bitmap scale. Atlas look: ivory paper, engraved water lines (the coast stroked four times, widening and
// fading), graticule, grain. A pin drops on Philadelphia; the card names the Moore School, Mauchly and ENIAC.
import * as d3 from 'd3';
import world from '../../assets/third_party/natural-earth/ne_110m_admin_0_countries.json';
import { loadTimeline, register, seg, outCubic, inOutCubic, smoother, springEase, mix, logLerp, rng } from '../kit/kit.js';
const W = 1920, H = 1080, PHL = [-75.165, 39.952];
const CITIES = [['New York', -74.006, 40.713], ['Washington', -77.037, 38.907], ['Boston', -71.06, 42.36], ['Pittsburgh', -79.996, 40.44]];
window.studioReady = (async () => {
  const T = await loadTimeline(); const E = T.ev; const pop = springEase(0.45, 12);
  const proj = d3.geoNaturalEarth1().rotate([75, 0]); const path = d3.geoPath(proj);
  proj.fitExtent([[100, 140], [1820, 940]], { type: 'Sphere' }); const S0 = proj.scale(), T0 = proj.translate(), P0 = proj(PHL);
  const S1 = 5200, AT = [700, 600];                               // final scale; where Philadelphia sits at the end
  const svg = d3.select('#stage').append('svg').attr('width', W).attr('height', H);
  const defs = svg.append('defs');
  defs.append('filter').attr('id', 'grain').html('<feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="7"/><feColorMatrix values="0 0 0 0 .5  0 0 0 0 .42  0 0 0 0 .3  0 0 0 .10 0"/>');
  defs.append('radialGradient').attr('id', 'vig').html('<stop offset="55%" stop-color="#3B2A14" stop-opacity="0"/><stop offset="100%" stop-color="#3B2A14" stop-opacity=".22"/>');
  defs.append('filter').attr('id', 'shadow').html('<feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#2B2118" flood-opacity=".22"/>');
  svg.append('rect').attr('width', W).attr('height', H).attr('fill', '#F2EAD8');
  const sphere = svg.append('path').attr('fill', '#DCE8E6').attr('stroke', '#9DB4BA').attr('stroke-width', 1.5);
  const grat = svg.append('path').attr('fill', 'none').attr('stroke', '#BFD0CF').attr('stroke-width', 0.9);
  const land = { type: 'FeatureCollection', features: world.features };
  const water = [4, 3, 2, 1].map((k) => svg.append('path').attr('fill', 'none').attr('stroke', '#7FA3A8').attr('stroke-opacity', 0.07 + 0.05 * (4 - k)).attr('stroke-width', k * 9).attr('stroke-linejoin', 'round'));
  const countries = svg.append('g').selectAll('path').data(world.features).join('path').attr('stroke', '#8C7A5B').attr('stroke-width', 0.9).attr('stroke-linejoin', 'round')
    .attr('fill', (d) => (d.properties.NAME === 'United States of America' ? '#E8D9B5' : '#E6DFCC'));
  const cityG = svg.append('g');
  const cities = CITIES.map(([n, lo, la]) => ({ lo, la, dot: cityG.append('circle').attr('r', 7).attr('fill', '#5B4A33'),
    lab: cityG.append('text').text(n).style('font', 'italic 600 30px Fraunces').attr('fill', '#5B4A33') }));
  const rings = [0, 1, 2].map(() => svg.append('circle').attr('fill', 'none').attr('stroke', '#C0392B').attr('stroke-width', 4));
  const pin = svg.append('g');
  pin.append('path').attr('d', 'M0 0 C -6 -18 -26 -30 -26 -52 A 26 26 0 1 1 26 -52 C 26 -30 6 -18 0 0 Z').attr('fill', '#C0392B').attr('stroke', '#FFF8E8').attr('stroke-width', 4);
  pin.append('circle').attr('cy', -52).attr('r', 9).attr('fill', '#FFF8E8');
  const phl = svg.append('text').text('Philadelphia').style('font', '800 52px Fraunces').attr('fill', '#2B2118');
  // scale bar (500 km), compass
  const bar = svg.append('g').attr('transform', 'translate(110 930)');
  const barLine = bar.append('rect').attr('height', 10).attr('fill', '#2B2118'); const barTxt = bar.append('text').attr('y', -14).style('font', '600 28px Inter').attr('fill', '#2B2118');
  const year = svg.append('text').attr('x', 96).attr('y', 250).style('font', '700 210px Fraunces').attr('fill', '#2B2118').text('1946');
  const sub = svg.append('text').attr('x', 104).attr('y', 320).style('font', '600 40px Inter').attr('fill', '#5B4A33').text('a lecture series');
  // the card (right)
  const card = svg.append('g').attr('filter', 'url(#shadow)');
  card.append('rect').attr('x', 1150).attr('y', 330).attr('width', 670).attr('height', 560).attr('rx', 18).attr('fill', '#FFFBF2').attr('stroke', '#D8CCB2').attr('stroke-width', 2);
  const ct = (s, y, font, fill) => card.append('text').attr('x', 1190).attr('y', y).style('font', font).attr('fill', fill).text(s);
  const cA = ct('MOORE SCHOOL LECTURES', 392, '700 28px Inter', '#B07A00'), cB = ct('Moore School of', 452, '800 44px Fraunces', '#2B2118'),
    cB2 = ct('Electrical Engineering', 504, '800 44px Fraunces', '#2B2118'), cC = ct('John Mauchly', 590, '800 48px Inter', '#2B2118'),
    cD = ct('one of the designers of ENIAC', 638, '500 32px Inter', '#5B4A33');
  // ENIAC: a row of panels with blinking neon lights
  const eniac = card.append('g'); const R = rng(4); const lights = [];
  for (let u = 0; u < 7; u++) { eniac.append('rect').attr('x', 1190 + u * 84).attr('y', 670).attr('width', 72).attr('height', 120).attr('rx', 4).attr('fill', '#3A3328');
    for (let r = 0; r < 5; r++) for (let c = 0; c < 4; c++) lights.push({ el: eniac.append('circle').attr('cx', 1203 + u * 84 + c * 15).attr('cy', 688 + r * 22).attr('r', 4.5), ph: R() * 6.28, sp: 2 + R() * 7 }); }
  const cE = ct('first known mention of binary search', 846, 'italic 600 32px Fraunces', '#C0392B');
  svg.append('rect').attr('width', W).attr('height', H).attr('fill', 'url(#vig)');
  svg.append('rect').attr('width', W).attr('height', H).attr('filter', 'url(#grain)');
  const show = (sel, a, d = 0.35, y = 16) => { const p = outCubic(seg(T.t, a, a + d)); sel.attr('opacity', p).attr('transform', `translate(0 ${(1 - p) * y})`); return p; };
  function seek(t) {
    T.t = t;
    const z = smoother(seg(t, E.jump - 0.3, E.philadelphia + 0.2));
    const s = logLerp(S0, S1, z); proj.scale(s).translate([0, 0]); const p = proj(PHL);
    const at = [mix(P0[0], AT[0], z), mix(P0[1], AT[1], z)]; proj.translate([at[0] - p[0], at[1] - p[1]]);
    sphere.attr('d', path({ type: 'Sphere' })); grat.attr('d', path(z > 0.5 ? d3.geoGraticule().step([5, 5])() : d3.geoGraticule10()));
    const ld = path(land); water.forEach((w) => w.attr('d', ld)); countries.attr('d', path);
    cities.forEach((c) => { const [x, y] = proj([c.lo, c.la]); const o = seg(z, 0.75, 1); c.dot.attr('cx', x).attr('cy', y).attr('opacity', o);
      const left = c.lo < -76; c.lab.attr('x', left ? x - 14 : x + 14).attr('y', c.la < 39.5 ? y + 34 : y - 12).attr('text-anchor', left ? 'end' : 'start').attr('opacity', o); });
    const drop = seg(t, E.philadelphia - 0.15, E.philadelphia + 0.45), [px, py] = proj(PHL);
    pin.attr('transform', `translate(${px} ${py - (1 - outCubic(drop)) * 220}) scale(${0.6 + 0.4 * pop(drop)})`).attr('opacity', drop > 0 ? 1 : 0);
    rings.forEach((r, i) => { const q = ((t - E.philadelphia - 0.4) / 1.8 - i / 3); const f = q - Math.floor(q);
      r.attr('cx', px).attr('cy', py).attr('r', 12 + f * 90).attr('opacity', t > E.philadelphia + 0.4 ? (1 - f) * 0.7 : 0); });
    phl.attr('x', px + 40).attr('y', py + 64); show(phl, E.philadelphia + 0.2);
    // 500 km bar: 500 km is 500/6371 rad of arc; NaturalEarth1 near 40N stretches x by ~0.85 per unit scale
    const kmPx = (s / 6371) * 0.86; barLine.attr('width', 500 * kmPx); barTxt.text('500 km'); bar.attr('opacity', seg(z, 0.6, 1));
    show(year, E.y1946 - 0.2, 0.45, 30); show(sub, E.lecture - 0.2);
    year.attr('opacity', +year.attr('opacity') * (1 - 0.0));
    const cp = show(card, E.moore - 0.4, 0.45, 24);
    show(cA, E.lecture - 0.3); cB.attr('opacity', cp); cB2.attr('opacity', cp);
    show(cC, E.mauchly - 0.2); show(cD, E.designers - 0.2); show(eniac, E.eniac - 0.25); show(cE, E.mention - 0.1);
    lights.forEach((l) => l.el.attr('fill', Math.sin(t * l.sp + l.ph) > 0.2 ? '#FFB347' : '#6B5B45'));
  }
  register(T.duration, seek);
  await document.fonts.ready; seek(0); return true;
})().catch((e) => String(e && e.stack || e));
