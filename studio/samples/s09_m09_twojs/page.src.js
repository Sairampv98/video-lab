// Sample s09 (M09 Two.js): e01-16 "Complexity in plain words". Two.js keeps a vector scene graph drawn to SVG;
// seek(t) sets every shape and calls two.update() once. Halving 16 to 1 counts the steps, log2 n appears, a growth
// chart adds one bar step per doubling, two cost cards, then an array that jumps to the middle beside a chain whose
// links light one by one.
import Two from 'two.js';
import { loadTimeline, register, seg, outCubic, inOutCubic, springEase, mix, PAL, loadFonts } from '../kit/kit.js';
window.studioReady = (async () => {
  const T = await loadTimeline(); const E = T.ev; const pop = springEase(0.5, 13);
  await loadFonts();
  const two = new Two({ type: Two.Types.svg, width: 1920, height: 1080 }).appendTo(document.getElementById('stage'));
  const cam = two.makeGroup();
  const txt = (s, x, y, size, color, weight = 800, family = 'Inter', align = 'center') => { const t = two.makeText(s, x, y, { size, fill: color, weight, family, alignment: align }); cam.add(t); return t; };
  const title = txt('How many steps?', 96, 120, 76, PAL.ink, 800, 'Inter', 'left');
  // A: halving row (16 squares) and a counter
  const sq = []; for (let i = 0; i < 16; i++) { const r = two.makeRoundedRectangle(960 - 7.5 * 70 + i * 70, 330, 58, 58, 10); r.fill = PAL.low; r.noStroke(); cam.add(r); sq.push(r); }
  const nLab = txt('n = 16', 960, 430, 46, PAL.ink2, 700);
  const hLab = txt('', 960, 520, 64, PAL.ink, 800);
  const halveT = [0, 1, 2, 3].map((k) => mix(E.halve, E.left + 0.2, k / 3));
  const formula = txt('steps ≈ log₂ n', 960, 660, 96, PAL.accent, 800);
  const fSub = txt('log₂ 16 = 4', 960, 760, 50, PAL.ink2, 700, 'JetBrains Mono');
  // B: growth chart (left): n doubles, steps +1
  const CH = { x: 140, y: 600, w: 760, h: 340 };
  const axis = two.makeLine(CH.x, CH.y, CH.x + CH.w, CH.y); axis.stroke = PAL.ink; axis.linewidth = 4; cam.add(axis);
  const cTitle = txt('double the data → +1 step', CH.x, 200, 46, PAL.ink, 800, 'Inter', 'left');
  const NS = [16, 32, 64, 128, 256, 512, 1024], bars = NS.map((n, k) => { const x = CH.x + 40 + k * 104, h = (4 + k) * 30;
    const r = two.makeRectangle(x + 38, CH.y - h / 2, 76, h); r.fill = k === 0 ? PAL.ink2 : PAL.low; r.noStroke(); cam.add(r);
    const lab = txt(String(n), x + 38, CH.y + 34, 26, PAL.ink2, 600, 'JetBrains Mono'); const v = txt(String(4 + k), x + 38, CH.y - h - 24, 34, PAL.ink, 800);
    const plus = txt('+1', x + 38, CH.y - h - 62, 28, PAL.found, 800); return { r, lab, v, plus, h, at: E.double + 0.2 + k * 0.32 }; });
  const nAx = txt('n (doubling)', CH.x + CH.w / 2, CH.y + 76, 28, PAL.ink2, 600);
  // C: cost cards (right)
  const card = (y, head, body, color) => { const g = two.makeGroup(); const r = two.makeRoundedRectangle(1410, y, 800, 150, 22); r.fill = '#FFFFFF'; r.stroke = color; r.linewidth = 5;
    const a = two.makeText(head, 1040, y - 26, { size: 34, fill: color, weight: 800, family: 'Inter', alignment: 'left' });
    const b = two.makeText(body, 1040, y + 30, { size: 46, fill: PAL.ink, weight: 800, family: 'Inter', alignment: 'left' }); g.add(r, a, b); cam.add(g); return g; };
  const costs = txt('two costs', 1040, 200, 46, PAL.ink, 800, 'Inter', 'left');
  const c1 = card(320, 'COST 1', 'the list must be sorted', PAL.high), c2 = card(490, 'COST 2', 'jump straight to the middle', PAL.mid);
  // D: array vs chain (bottom)
  const AY = 800, ar = [], ch = [], links = [];
  for (let i = 0; i < 9; i++) { const r = two.makeRoundedRectangle(150 + i * 82, AY, 70, 90, 8); r.fill = PAL.cream; r.stroke = PAL.ink; r.linewidth = 4; cam.add(r); ar.push(r);
    ar.push(txt(String(i), 150 + i * 82, AY + 2, 30, PAL.ink2, 600, 'JetBrains Mono')); }
  const arLab = txt('array: numbered lockers', 96 + 20, AY - 104, 36, PAL.ink, 800, 'Inter', 'left');
  const jump = two.makeCurve(150, AY - 50, 150 + 2 * 82, AY - 78, 150 + 4 * 82, AY - 50, true); jump.noFill(); jump.stroke = PAL.found; jump.linewidth = 7; jump.cap = 'round'; cam.add(jump);
  for (let i = 0; i < 9; i++) { const c = two.makeCircle(1060 + i * 88, AY, 32); c.fill = PAL.cream; c.stroke = PAL.ink; c.linewidth = 4; cam.add(c); ch.push(c);
    if (i < 8) { const l = two.makeLine(1060 + i * 88 + 32, AY, 1060 + (i + 1) * 88 - 32, AY); l.stroke = PAL.ink; l.linewidth = 5; cam.add(l); links.push(l); } }
  const chLab = txt('chain: walk along', 1040, AY - 104, 36, PAL.ink, 800, 'Inter', 'left');
  const no = txt('✗ no jumping', 1440, AY + 88, 34, PAL.high, 800);
  const yes = txt('✓ middle in one step', 480, AY + 88, 34, '#0E7C72', 800);
  const A = (shapes, o) => [].concat(shapes).forEach((s) => (s.opacity = o));
  function seek(t) {
    const outA = seg(t, E.double - 0.5, E.double);
    title.opacity = outCubic(seg(t, E.how - 0.3, E.how + 0.2)) * (1 - seg(t, E.costs - 0.5, E.costs - 0.1));
    let h = 0; halveT.forEach((x) => { if (t >= x) h++; });
    const keep = 16 >> h;
    sq.forEach((r, i) => { const start = (16 - keep) / 2;                // the kept block stays centred
      const kept = i >= 0 && i < keep; const k0 = halveT[Math.max(0, h - 1)];
      const p = h ? outCubic(seg(t, k0, k0 + 0.3)) : 1;
      r.opacity = (outCubic(seg(t, 0.2 + i * 0.02, 0.5 + i * 0.02)) * (kept ? 1 : Math.max(0, 1 - 2 * p))) * (1 - outA);
      r.fill = keep === 1 && i === 0 ? PAL.found : PAL.low;
      r.translation.set(960 + (i - (keep - 1) / 2) * 70 * (kept ? 1 : 1) + (kept ? 0 : 0), 330); });
    nLab.value = `n = ${keep}`; nLab.opacity = seg(t, 0.4, 0.8) * (1 - outA);
    hLab.value = h ? `${h} halving${h > 1 ? 's' : ''}` : ''; hLab.opacity = (1 - outA);
    hLab.fill = h === 4 ? PAL.found : PAL.ink;
    formula.opacity = outCubic(seg(t, E.log - 0.3, E.log + 0.2)) * (1 - outA); formula.scale = 0.9 + 0.1 * outCubic(seg(t, E.log - 0.3, E.log + 0.3));
    fSub.opacity = seg(t, E.log + 0.5, E.log + 0.8) * (1 - outA);
    const cB = outCubic(seg(t, E.double - 0.2, E.double + 0.3));
    A([axis, cTitle], cB); nAx.opacity = 0;
    bars.forEach((b) => { const p = inOutCubic(seg(t, b.at, b.at + 0.45)); b.r.height = Math.max(0.01, b.h * p); b.r.translation.y = CH.y - (b.h * p) / 2;
      A([b.r, b.lab], cB * (p > 0 ? 1 : 0)); b.v.opacity = seg(t, b.at + 0.3, b.at + 0.5); b.plus.opacity = b === bars[0] ? 0 : seg(t, b.at + 0.4, b.at + 0.6) * (1 - seg(t, b.at + 1.2, b.at + 1.6)); });
    costs.opacity = outCubic(seg(t, E.costs - 0.2, E.costs + 0.2));
    [[c1, E.sorted], [c2, E.jump]].forEach(([c, a]) => { const p = seg(t, a - 0.25, a + 0.25); c.opacity = outCubic(p); c.translation.x = (1 - outCubic(p)) * 40; });
    const dA = outCubic(seg(t, E.array - 0.4, E.array)), dC = outCubic(seg(t, E.chain - 0.4, E.chain));
    A([...ar, arLab], dA); A([...ch, ...links, chLab], dC);
    const jp = inOutCubic(seg(t, E.array + 0.2, E.array + 0.8)); jump.opacity = jp > 0 ? 1 : 0; jump.ending = jp;
    ar[8].fill = jp >= 1 ? PAL.mid : PAL.cream; ar[8].scale = 1 + 0.15 * pop(seg(t, E.array + 0.8, E.array + 1.3)) * 0;
    yes.opacity = seg(t, E.array + 0.9, E.array + 1.2);
    const walk = (t - E.walk + 0.6) / 0.22;                                 // links light one by one
    ch.forEach((c, i) => { c.fill = walk >= i ? PAL.mid : PAL.cream; c.scale = 1 + 0.18 * (walk >= i && walk < i + 1 ? 1 - (walk - i) : 0); });
    links.forEach((l, i) => (l.stroke = walk >= i + 0.5 ? PAL.mid : PAL.ink));
    no.opacity = seg(t, E.walk + 0.6, E.walk + 0.9);
    const z = inOutCubic(seg(t, E.array - 1.0, E.array + 0.6)), s = 1 + 0.04 * z, cx = 960, cy = mix(540, 600, z);
    cam.scale = s; cam.translation.set(960 - cx * s, 540 - cy * s);
    two.update();
  }
  register(T.duration, seek);
  seek(0); return true;
})().catch((e) => String(e && e.stack || e));
