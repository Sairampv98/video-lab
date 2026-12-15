// d3 for data motion: scales map data to pixels, line generators turn points into SVG paths, and d3.interpolate
// blends between states. d3's own transitions run on a wall-clock timer, so here every value is computed from t:
// the n line and the log2 n line draw on, then the y axis rescales so the log line can be read.
import * as d3 from 'd3';
import { seg, outCubic, inOutCubic } from '/tools/motion.js';
const W = 1920, H = 1080, M = { l: 200, r: 160, t: 200, b: 170 };
const svg = d3.select('#stage').append('svg').attr('width', W).attr('height', H);
svg.append('text').attr('x', 96).attr('y', 120).style('font', '800 64px Inter').attr('fill', '#1B1F2A').text('Checks needed as the list grows');
const N = d3.range(1, 1001, 5);
const x = d3.scaleLinear().domain([0, 1000]).range([M.l, W - M.r]);
const y = d3.scaleLinear().range([H - M.b, M.t]);
const gx = svg.append('g').attr('transform', `translate(0,${H - M.b})`), gy = svg.append('g').attr('transform', `translate(${M.l},0)`);
svg.append('clipPath').attr('id', 'plot').append('rect').attr('x', M.l).attr('y', M.t - 10).attr('width', W - M.l - M.r + 10).attr('height', H - M.t - M.b + 10);
const lin = svg.append('path').attr('clip-path', 'url(#plot)').attr('fill', 'none').attr('stroke', '#EF4444').attr('stroke-width', 6);
const lg = svg.append('path').attr('fill', 'none').attr('stroke', '#3B82F6').attr('stroke-width', 6);
const lab1 = svg.append('text').style('font', '700 40px Inter').attr('fill', '#EF4444').text('check every item: n');
const lab2 = svg.append('text').style('font', '700 40px Inter').attr('fill', '#3B82F6').text('halve each time: log₂ n');
const style = (g) => g.selectAll('text').style('font', '500 28px "JetBrains Mono"').attr('fill', '#4A5262');
const partial = (fn, p) => d3.line().x((n) => x(n)).y((n) => y(fn(n))).curve(d3.curveMonotoneX)(N.slice(0, Math.max(2, Math.round(N.length * p))));
window.studioReady = (async () => { await document.fonts.ready; return true; })();
window.studio = { duration: 9, fps: 30, seek(t) {
  const zoom = inOutCubic(seg(t, 5.2, 6.6));                        // rescale y from 0..1000 to 0..12
  y.domain([0, d3.interpolateNumber(1000, 12)(zoom)]);
  gx.call(d3.axisBottom(x).ticks(5)).call(style); gy.call(d3.axisLeft(y).ticks(6)).call(style);
  const p1 = outCubic(seg(t, 0.6, 2.6)), p2 = outCubic(seg(t, 2.8, 4.6));
  lin.attr('d', partial((n) => n, p1)).attr('opacity', 1 - 0.7 * zoom);
  lg.attr('d', partial((n) => Math.log2(n), p2));
  lab1.attr('x', x(Math.min(560, y.domain()[1] * 0.9)) + 30).attr('y', Math.max(M.t + 40, y(Math.min(560, y.domain()[1] * 0.9)) - 10)).attr('opacity', p1 * (1 - 0.7 * zoom));
  lab2.attr('x', x(560)).attr('y', y(Math.log2(560)) - 60).attr('opacity', p2);
} };
