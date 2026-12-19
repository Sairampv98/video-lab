import * as d3 from 'd3';
import world from '../../../assets/third_party/natural-earth/ne_110m_admin_0_countries.json';
import { loadSceneBundle, injectBaseCss, svgEl, seg, outCubic, inOutCubic, uiEase, mix, PAL } from '../common/kit.js';

injectBaseCss({ transparent: false });
const stage = document.getElementById('stage');
const W = 1920, H = 1080;
let bundle;
let mapG, pinG, pinRing, chainCard, quoteBox, timelineItems = [];
let proj, pathGen, landPaths, spherePath, gridPath;

window.studioReady = (async () => {
  bundle = await loadSceneBundle('e05-08');
  const svg = d3.select('#stage').append('svg').attr('width', W).attr('height', H);
  const defs = svg.append('defs');
  defs.append('filter').attr('id', 'paper')
    .html('<feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="7"/><feColorMatrix values="0 0 0 0 .55  0 0 0 0 .45  0 0 0 0 .3  0 0 0 .08 0"/>');

  svg.append('rect').attr('width', W).attr('height', H).attr('fill', '#F2EAD8');
  mapG = svg.append('g');
  spherePath = mapG.append('path').attr('fill', '#E3EEF0').attr('stroke', '#9DB4BA').attr('stroke-width', 1.8);
  gridPath = mapG.append('path').attr('fill', 'none').attr('stroke', '#C9D8DB').attr('stroke-width', 0.9);
  landPaths = mapG.selectAll('.land').data(world.features).join('path')
    .attr('class', 'land')
    .attr('fill', (d) => d.properties.NAME === 'United States of America' ? '#DFC99B' : '#E6DCC6')
    .attr('stroke', '#8C7A5B').attr('stroke-width', 0.8);

  pinG = svg.append('g');
  pinRing = pinG.append('circle').attr('r', 18).attr('fill', 'none').attr('stroke', '#C0392B').attr('stroke-width', 4);
  pinG.append('circle').attr('r', 11).attr('fill', '#C0392B').attr('stroke', '#FFF8E8').attr('stroke-width', 4);
  const pinTag = pinG.append('g').attr('transform', 'translate(22, -16)');
  pinTag.append('rect').attr('width', 330).attr('height', 50).attr('rx', 10).attr('fill', PAL.ink);
  pinTag.append('text').attr('x', 16).attr('y', 33).style('font', '700 24px Inter').attr('fill', '#FFF8E8').text(bundle.params.pin_label || 'IBM New York · Jan 1953');

  // Subtle paper texture over map
  svg.append('rect').attr('width', W).attr('height', H).attr('filter', 'url(#paper)').style('pointer-events', 'none');

  // Title banner
  svg.append('rect').attr('x', 84).attr('y', 64).attr('width', 760).attr('height', 120).attr('rx', 20).attr('fill', 'rgba(255,251,242,0.92)').attr('stroke', PAL.ink).attr('stroke-width', 2.5);
  svg.append('text').attr('x', 114).attr('y', 114).style('font', '700 20px Inter').attr('fill', '#C0392B').text('HISTORY OF THE DATA STRUCTURE · PART I');
  svg.append('text').attr('x', 114).attr('y', 162).style('font', '800 42px Fraunces').attr('fill', PAL.ink).text('1953: Luhn’s Chained Buckets');

  // Right-hand Hash Chaining illustration card
  chainCard = svg.append('g').attr('transform', 'translate(1070, 110)');
  chainCard.append('rect').attr('width', 760).attr('height', 560).attr('rx', 24).attr('fill', 'rgba(255,251,242,0.95)').attr('stroke', PAL.ink).attr('stroke-width', 3);
  chainCard.append('text').attr('x', 36).attr('y', 56).style('font', '800 32px Inter').attr('fill', PAL.ink).text('Hash Collision -> Overflow Chain');

  const rows = [
    { b: '[2]', items: [{ v: '412', c: '#3B82F6' }] },
    { b: '[3]', items: [] },
    { b: '[4]', items: [{ v: '188', c: '#F59E0B' }, { v: '504', c: '#2EC4B6' }, { v: '917', c: '#8B5CF6' }] },
    { b: '[5]', items: [{ v: '731', c: '#EF4444' }] },
  ];
  rows.forEach((row, ri) => {
    const ry = 115 + ri * 104;
    chainCard.append('rect').attr('x', 36).attr('y', ry).attr('width', 88).attr('height', 68).attr('rx', 12).attr('fill', '#1B1F2A');
    chainCard.append('text').attr('x', 80).attr('y', ry + 43).attr('text-anchor', 'middle').style('font', '700 26px "JetBrains Mono"').attr('fill', '#FFFBF2').text(row.b);
    let px = 165;
    row.items.forEach((it, ii) => {
      const nodeG = chainCard.append('g').attr('class', `cnode cnode-${ri}-${ii}`);
      nodeG.append('line').attr('x1', px - 41).attr('y1', ry + 34).attr('x2', px - 4).attr('y2', ry + 34).attr('stroke', '#3B82F6').attr('stroke-width', 4);
      nodeG.append('rect').attr('x', px).attr('y', ry + 4).attr('width', 132).attr('height', 60).attr('rx', 12).attr('fill', it.c + '26').attr('stroke', PAL.ink).attr('stroke-width', 2.5);
      nodeG.append('text').attr('x', px + 44).attr('y', ry + 43).attr('text-anchor', 'middle').style('font', '800 24px "JetBrains Mono"').attr('fill', PAL.ink).text(it.v);
      nodeG.append('line').attr('x1', px + 88).attr('y1', ry + 4).attr('x2', px + 88).attr('y2', ry + 64).attr('stroke', PAL.ink).attr('stroke-width', 2);
      nodeG.append('circle').attr('cx', px + 110).attr('cy', ry + 34).attr('r', 6).attr('fill', '#3B82F6');
      px += 174;
    });
    if (row.items.length > 0) {
      const ng = chainCard.append('g').attr('class', `cnull-${ri}`);
      ng.append('text').attr('x', px - 20).attr('y', ry + 42).style('font', '700 20px "JetBrains Mono"').attr('fill', PAL.high).text('-> NULL');
    }
  });

  // Historical quote footer + timeline
  quoteBox = svg.append('g').attr('transform', 'translate(1070, 705)');
  quoteBox.append('rect').attr('width', 760).attr('height', 155).attr('rx', 20).attr('fill', '#1B1F2A');
  quoteBox.append('text').attr('x', 32).attr('y', 56).style('font', '700 22px Fraunces').attr('fill', '#FFD166').text(bundle.params.quote || 'Hans Peter Luhn (Jan 1953)');
  quoteBox.append('text').attr('x', 32).attr('y', 105).style('font', '500 21px Inter').attr('fill', '#E2E8F0').text('Internal IBM memo: chain colliding search items by next address');

  // 3-milestone timeline bar at bottom (fades in with milestones)
  const tG = svg.append('g').attr('class', 'timeline-bar').attr('transform', 'translate(84, 920)').attr('opacity', 0);
  tG.append('rect').attr('width', 1746).attr('height', 96).attr('rx', 18).attr('fill', 'rgba(255,251,242,0.94)').attr('stroke', PAL.ink).attr('stroke-width', 2.5);
  (bundle.params.timeline || []).forEach((label, idx) => {
    const g = tG.append('g').attr('transform', `translate(${60 + idx * 570}, 58)`);
    g.append('circle').attr('cx', 0).attr('cy', -8).attr('r', 12).attr('fill', idx === 0 ? '#C0392B' : '#94A3B8');
    g.append('text').attr('x', 24).attr('y', 0).style('font', `${idx === 0 ? 800 : 600} 26px Inter`).attr('fill', idx === 0 ? PAL.ink : PAL.ink2).text(label);
    timelineItems.push(g);
  });

  proj = d3.geoNaturalEarth1();
  pathGen = d3.geoPath(proj);
  return true;
})();

window.studio = { duration: 32.3, fps: 30, seek(rawT) {
  const t = rawT - (bundle?.head || 0);
  // Smooth camera flight from world view -> US East Coast / NY ([-73.9, 40.8])
  const zoom = inOutCubic(seg(t, 0.5, 9.0));
  const scale = mix(340, 1420, zoom);
  const rotLon = mix(20, 74, zoom);
  const rotLat = mix(-20, -40, zoom);
  proj.scale(scale).translate([mix(960, 560, zoom), mix(540, 540, zoom)]).rotate([rotLon, rotLat, 0]);
  spherePath.attr('d', pathGen({ type: 'Sphere' }));
  gridPath.attr('d', pathGen(d3.geoGraticule10()));
  landPaths.attr('d', (d) => pathGen(d));

  const [nx, ny] = proj(bundle.params.map_center || [-73.9, 40.8]);
  const pPin = outCubic(seg(t, 6.2, 7.6));
  pinG.attr('transform', `translate(${nx}, ${ny}) scale(${mix(0.4, 1, pPin)})`).attr('opacity', pPin);
  const pulse = (t * 1.4) % 1;
  pinRing.attr('r', 14 + pulse * 26).attr('opacity', (1 - pulse) * 0.7 * pPin);

  chainCard.attr('opacity', uiEase(seg(t, 8.8, 10.2)));
  d3.select('.cnode-2-0').attr('opacity', outCubic(seg(t, 10.5, 11.5)));
  d3.select('.cnode-2-1').attr('opacity', outCubic(seg(t, 13.0, 14.0)));
  d3.select('.cnode-2-2').attr('opacity', outCubic(seg(t, 15.5, 16.5)));
  d3.select('.cnull-2').attr('opacity', outCubic(seg(t, 16.8, 17.6)));
  quoteBox.attr('opacity', uiEase(seg(t, 18.0, 19.2)));
  d3.select('.timeline-bar').attr('opacity', uiEase(seg(t, 20.6, 21.6)));
  timelineItems.forEach((g, idx) => g.attr('opacity', outCubic(seg(t, 21.5 + idx * 1.2, 22.4 + idx * 1.2))));
} };
