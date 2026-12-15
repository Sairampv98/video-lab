// Sample s08 (M08 Konva): e01-07 "The halving table". Konva is a scene graph on Canvas 2D: nodes are built once and
// seek(t) only sets their attributes and calls layer.draw(). 100 tiles stand for 1..100; on every spoken number the
// discarded half falls away (deterministic projectile motion, no physics engine), then a growth table shows that
// doubling the range adds one question.
import Konva from 'konva';
import { loadTimeline, register, seg, outCubic, inOutCubic, springEase, mix, rng, PAL, loadFonts, fmt } from '../kit/kit.js';
window.studioReady = (async () => {
  const T = await loadTimeline(); const E = T.ev;
  await loadFonts();
  const stage = new Konva.Stage({ container: 'stage', width: 1920, height: 1080 });
  const layer = new Konva.Layer(); stage.add(layer);
  const bg = new Konva.Rect({ width: 1920, height: 1080, fillLinearGradientStartPoint: { x: 0, y: 0 }, fillLinearGradientEndPoint: { x: 0, y: 1080 },
    fillLinearGradientColorStops: [0, '#FBF8F1', 1, '#EDE6D8'] });
  layer.add(bg);
  const txt = (o) => { const n = new Konva.Text({ fontFamily: 'Inter', fontStyle: '800', fill: PAL.ink, ...o }); layer.add(n); return n; };
  const title = txt({ x: 96, y: 80, text: 'So keep halving', fontSize: 68 });
  const sub = txt({ x: 98, y: 166, text: 'one higher-or-lower question each time', fontSize: 36, fontStyle: '500', fill: PAL.ink2 });
  // 100 tiles; the secret is 63 (as in the worked example), so the kept range follows the answers
  const X0 = 160, TW = 16, Y0 = 290;
  const tiles = [];
  for (let i = 0; i < 100; i++) { const r = new Konva.Rect({ x: X0 + i * TW, y: Y0, width: TW - 3, height: 56, cornerRadius: 3, fill: PAL.cream, stroke: PAL.ink, strokeWidth: 2 });
    layer.add(r); tiles.push(r); }
  const nums = ['100', '50', '25', '13', '7', '4', '2', '1'];
  const times = nums.map((n, k) => T.w(n, 1));            // each number as it is spoken
  // ranges after each answer (secret 63): [lo, hi] inclusive, 1-based
  const ranges = [[1, 100], [51, 100], [51, 75], [63, 75], [63, 69], [63, 66], [63, 64], [63, 63]];
  const dropAt = new Array(100).fill(Infinity);
  ranges.forEach(([lo, hi], k) => { for (let i = 1; i <= 100; i++) if ((i < lo || i > hi) && dropAt[i - 1] === Infinity) dropAt[i - 1] = times[k]; });
  const R = rng(5); const fly = tiles.map(() => ({ vx: (R() - 0.5) * 260, vy: -120 - R() * 200, rot: (R() - 0.5) * 540 }));
  // the chain of numbers under the tiles
  const chain = []; let cx = 160;
  nums.forEach((n, k) => { const t = txt({ x: cx, y: 380, text: n, fontSize: 54, fontStyle: '700', fill: k === 7 ? PAL.found : PAL.ink }); chain.push(t);
    cx += t.width() + 22; if (k < 7) { const a = txt({ x: cx, y: 384, text: '→', fontSize: 48, fontStyle: '400', fill: PAL.ink2 }); chain.push(a); a.k = k; cx += a.width() + 22; } t.k = k; });
  // question counter
  const qLab = txt({ x: 160, y: 520, text: 'questions', fontSize: 40, fontStyle: '600', fill: PAL.ink2 });
  const qNum = txt({ x: 156, y: 566, text: '0', fontSize: 170, fontStyle: '800' });
  const win = txt({ x: 420, y: 640, text: 'and you always win', fontSize: 52, fontStyle: '700', fill: PAL.found });
  // the growth table: range -> questions, bars to scale (24 px per question)
  const rows = [['100', 7, 'w:100'], ['200', 8, E.double], ['1,000', 10, E.thousand], ['1,000,000', 20, E.million], ['1,000,000,000', 30, E.billion]];
  const head = txt({ x: 380, y: 470, width: 560, align: 'right', text: 'range of numbers', fontSize: 34, fontStyle: '600', fill: PAL.ink2 });
  const head2 = txt({ x: 980, y: 470, text: 'questions needed', fontSize: 34, fontStyle: '600', fill: PAL.ink2 });
  const R2 = rows.map(([lab, q], k) => { const y = 530 + k * 78;
    const l = txt({ x: 380, y, width: 560, align: 'right', text: lab, fontSize: 50, fontStyle: '700' });
    const b = new Konva.Rect({ x: 980, y: y + 4, width: 0, height: 50, cornerRadius: 8, fill: k === 0 ? PAL.ink2 : PAL.low }); layer.add(b);
    const n = txt({ x: 990, y, text: String(q), fontSize: 50, fontStyle: '800' });
    const plus = txt({ x: 0, y: y + 2, text: '+1', fontSize: 40, fontStyle: '800', fill: PAL.found });
    return { l, b, n, plus, q, t: k === 0 ? E.surprising + 0.4 : rows[k][2] }; });
  const pop = springEase(0.5, 14);
  function seek(t) {
    const tIn = outCubic(seg(t, E.title - 0.3, E.title + 0.3));
    title.opacity(tIn); sub.opacity(tIn * (1 - seg(t, E.surprising - 0.3, E.surprising)));
    tiles.forEach((r, i) => {
      const d = dropAt[i], a = seg(t, 0.1 + i * 0.004, 0.4 + i * 0.004);
      if (t < d) { r.setAttrs({ x: X0 + i * TW, y: Y0 + (1 - outCubic(a)) * 30, opacity: a, rotation: 0, fill: i === 62 && t > times[7] ? PAL.found : PAL.cream }); return; }
      const u = t - d, f = fly[i];
      r.setAttrs({ x: X0 + i * TW + f.vx * u, y: Y0 + f.vy * u + 0.5 * 2600 * u * u, rotation: f.rot * u, opacity: Math.max(0, 1 - u * 1.6), fill: PAL.out });
    });
    const out = seg(t, E.surprising - 0.2, E.surprising + 0.4);
    tiles[62].setAttrs({ scaleX: 1 + 0.5 * pop(seg(t, times[7], times[7] + 0.5)) * (1 - out), scaleY: 1 + 0.5 * pop(seg(t, times[7], times[7] + 0.5)) * (1 - out),
      offsetX: 0, shadowColor: PAL.found, shadowBlur: 24 * seg(t, times[7], times[7] + 0.3), opacity: 1 - out });
    chain.forEach((n) => { const k = n.k, p = outCubic(seg(t, times[k] - 0.05, times[k] + 0.25)); n.opacity(p * (1 - 0.6 * out)); n.y((n.text() === '→' ? 384 : 380) + (1 - p) * 20); });
    const asked = times.filter((x) => t >= x + 0.05).length - 1;
    qNum.text(String(Math.max(0, asked))); qNum.fill(asked >= 7 ? PAL.found : PAL.ink);
    const qa = seg(t, times[1] - 0.3, times[1]) * (1 - out); qLab.opacity(qa); qNum.opacity(qa);
    win.opacity(outCubic(seg(t, E.win - 0.2, E.win + 0.2)) * (1 - out)); win.x(420 + (1 - outCubic(seg(t, E.win - 0.2, E.win + 0.3))) * 30);
    const ho = outCubic(seg(t, E.surprising + 0.1, E.surprising + 0.5)); head.opacity(ho); head2.opacity(ho);
    R2.forEach((r, k) => { const p = seg(t, r.t - 0.1, r.t + 0.6), pe = outCubic(p);
      r.l.opacity(pe); r.n.opacity(pe); r.b.width(r.q * 24 * inOutCubic(p)); r.n.x(990 + r.q * 24 * inOutCubic(p));
      r.plus.x(1010 + r.q * 24 + r.n.width()); r.plus.opacity(k === 1 ? outCubic(seg(t, r.t + 0.5, r.t + 0.8)) : 0);
      r.b.fill(k === 0 ? PAL.ink2 : t > E.billion + 0.8 && k === 4 ? PAL.found : PAL.low); });
    layer.draw();
  }
  register(T.duration, seek, { canvas: layer.getCanvas()._canvas });
  seek(0); return true;
})().catch((e) => String(e && e.stack || e));
