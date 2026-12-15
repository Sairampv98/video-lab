// Sample s12 (M12 kinetic type): e01-17 closing. Type carries the scene: RiseLine titles, a commit strip that halves,
// a terminal typed on the beat, MarkPhrase on "sorted", scattered words for "random order", and the end card.
import { loadTimeline, register, seg, outCubic, inOutCubic, springEase, mix, rng, fmt } from '../kit/kit.js';
import { riseLine, markPhrase } from '../kit/cinetic.js';
const stage = document.getElementById('stage');
const div = (css, html = '') => { const d = document.createElement('div'); d.className = 'ab'; d.style.cssText = css; d.innerHTML = html; stage.appendChild(d); return d; };
window.studioReady = (async () => {
  const T = await loadTimeline(); const E = T.ev; const pop = springEase(0.5, 14);
  // 1. far beyond lists
  const l0 = riseLine(stage, 'you will use this', 300, E.you - 0.1, { size: 54, weight: 600, born: '#8B5CF6', color: '#4A5262', out: E.program - 0.4 });
  const l1 = riseLine(stage, 'far beyond lists', 400, E.far - 0.2, { size: 130, weight: 800, out: E.program - 0.4 });
  // 2. a thousand commits between "worked" and "broken"; test the middle, keep the bad half, again
  const strip = div('left:160px;top:470px;width:1600px;height:70px');
  const N = 100; for (let i = 0; i < N; i++) strip.insertAdjacentHTML('beforeend', `<i style="position:absolute;left:${i * 16}px;top:0;width:11px;height:70px;border-radius:3px;background:#C9C1B1"></i>`);
  const ticks = [...strip.children];
  const good = div('left:110px;top:330px;font:700 44px Inter;color:#0E7C72', 'worked<br><span style="font:500 30px Inter;color:#4A5262">last month</span>');
  const bad = div('left:1660px;top:330px;font:700 44px Inter;color:#C62828;text-align:right;width:220px', 'broken<br><span style="font:500 30px Inter;color:#4A5262">today</span>');
  const thousand = div('left:0;width:1920px;top:600px;text-align:center;font:700 52px Inter', '1,000 changes in between');
  const probe = div('left:0;top:400px;width:4px;height:210px;background:#F5B731;border-radius:2px;box-shadow:0 0 18px #F5B731');
  const probeLab = div('left:0;top:350px;font:700 36px Inter;color:#B07A00;white-space:nowrap', 'test the middle');
  const tests = div('left:0;width:1920px;top:690px;text-align:center;font:800 96px Inter;letter-spacing:-.02em', '');
  // ranges of the strip being searched: [lo, hi) in ticks, the guilty change is 71
  const steps = [[0, 100], [50, 100], [50, 75], [62, 75], [68, 75], [68, 71], [69, 71], [70, 71]];
  const tStep = (k) => E.middle + k * ((E.half - E.middle + 1.2) / 2.2);
  // 3. terminal
  const term = div('left:330px;top:210px;width:1260px', `<div class="term"><div class="bar"><i style="background:#EF4444"></i><i style="background:#F5B731"></i><i style="background:#2EC4B6"></i></div><pre id="tp"></pre></div>`);
  const LINES = ['$ git bisect start', '$ git bisect bad', '$ git bisect good v1.0', 'Bisecting: 499 revisions left to test', '$ git bisect bad', 'Bisecting: 249 revisions left to test'];
  const stampG = div('left:1260px;top:640px;transform:rotate(-8deg);color:#0E7C72;border-color:#2EC4B6', 'GOOD'); stampG.className += ' stamp';
  const stampB = div('left:1460px;top:610px;transform:rotate(6deg);color:#C62828;border-color:#EF4444', 'BAD'); stampB.className += ' stamp';
  // 4. remember the cost
  const l4 = riseLine(stage, 'cost 1: the list must be sorted', 430, E.remember - 0.1, { size: 92, weight: 800, out: E.what - 0.4 });
  const m4 = markPhrase(l4, 6, 6, E.sorted);
  // 5. random order: words scatter, then "instantly?"
  const R = rng(9); const scat = 'things arrive all day in random order'.split(' ').map((w, i) => ({ el: div(`left:0;top:0;font:700 ${54 + R() * 30}px Inter;color:${['#3B82F6', '#EF4444', '#F5B731', '#8B5CF6', '#2EC4B6', '#1B1F2A'][i % 6]}`, w),
    x: 180 + R() * 1400, y: 200 + R() * 420, r: (R() - 0.5) * 40, t: E.what + i * 0.38 }));
  const inst = riseLine(stage, 'instantly?', 700, E.instantly - 0.15, { size: 120, weight: 800, born: '#8B5CF6', out: E.next - 0.4 });
  // 6. end card
  const nxt = div('left:120px;top:250px;font:700 34px Inter;letter-spacing:.28em;color:#B07A00', 'NEXT · EPISODE 2');
  const nt = riseLine(stage, 'The coat check problem', 300, E.next + 0.3, { size: 92, weight: 600, font: 'Fraunces', align: 'left', x: 110, width: 1100, born: '#F97316' });
  const card = div('left:120px;top:460px;width:860px;height:330px;border-radius:26px;background:#1B1F2A;box-shadow:0 24px 60px rgba(27,31,42,.25);overflow:hidden',
    `<div style="position:absolute;left:40px;top:40px;font:600 34px Inter;color:#E9E2D4">a crowded wedding, a coat-check counter</div>
     <div style="position:absolute;left:40px;bottom:40px;display:flex;gap:14px">${Array.from({ length: 10 }, (_, i) => `<div style="width:62px;height:120px;border-radius:10px;background:${i % 3 ? '#3A4558' : '#F97316'};opacity:.9"></div>`).join('')}</div>`);
  const credit = div('left:120px;top:880px;font:500 30px Inter;color:#4A5262', 'Music: Powered by Stability AI · Voice: Kokoro');
  function seek(t) {
    l0.update(t); l1.update(t);
    const s2 = outCubic(seg(t, E.program - 0.3, E.program + 0.2)) * (1 - seg(t, E.git - 0.5, E.git - 0.1));
    [strip, good, bad, thousand].forEach((e) => (e.style.opacity = s2));
    good.style.opacity = s2 * seg(t, E.worked - 0.2, E.worked + 0.2); bad.style.opacity = s2 * seg(t, E.broken - 0.2, E.broken + 0.2);
    thousand.style.opacity = s2 * seg(t, E.thousand - 0.2, E.thousand + 0.2) * (1 - seg(t, E.middle - 0.3, E.middle));
    let k = 0; for (let j = 0; j < steps.length; j++) if (t >= tStep(j)) k = j;
    const [lo, hi] = t >= tStep(1) ? steps[k] : [0, 100];
    ticks.forEach((tk, i) => { const inside = i >= lo && i < hi; tk.style.background = t > tStep(7) && i === 70 ? '#EF4444' : inside ? (t > E.middle - 0.2 ? '#3A4558' : '#C9C1B1') : '#E3DCCD';
      tk.style.transform = i === 70 && t > tStep(7) ? `scaleY(${1 + 0.3 * pop(seg(t, tStep(7), tStep(7) + 0.5))})` : ''; });
    const mid = Math.floor((lo + hi) / 2), px = 160 + mid * 16 + 4;
    const pv = t > E.middle - 0.2 && t < E.git - 0.2;
    probe.style.opacity = pv ? s2 : 0; probe.style.left = px + 'px'; probeLab.style.left = (px - 120) + 'px';
    probeLab.style.opacity = pv ? s2 * (1 - seg(t, E.half + 0.5, E.half + 0.9)) : 0;
    const nTests = Math.min(10, Math.max(0, Math.round(mix(0, 10, seg(t, E.middle, E.ten + 0.4)))));
    tests.innerHTML = t > E.about - 0.2 ? `1,000 changes → <span style="color:#3B82F6">~${nTests} tests</span>` : '';
    tests.style.opacity = s2 * outCubic(seg(t, E.about - 0.2, E.about + 0.2));
    // terminal: typed on "git bisect", stamps on the good/bad lines
    const ta = outCubic(seg(t, E.git - 0.3, E.git + 0.2)) * (1 - seg(t, E.remember - 0.35, E.remember - 0.05));
    term.style.opacity = ta; term.style.transform = `translateY(${(1 - ta) * 30}px)`;
    const chars = Math.floor(Math.max(0, t - E.git + 0.1) * 75); let left = chars, out = '';
    for (const L of LINES) { if (left <= 0) break; const s = L.slice(0, left); left -= L.length + 4;
      out += (s.startsWith('$') ? `<span style="color:#2EC4B6">$</span>${s.slice(1)}` : `<span style="color:#7D8597">${s}</span>`) + '\n'; }
    document.getElementById('tp').innerHTML = out + (Math.floor(t * 2) % 2 ? '▌' : '');
    [[stampG, E.git + 1.0], [stampB, E.git + 1.45]].forEach(([el, a]) => { const p = seg(t, a, a + 0.25);
      el.style.opacity = p * ta; el.style.scale = 1.6 - 0.6 * outCubic(p); });
    l4.update(t); m4.update(t);
    scat.forEach((w) => { const p = outCubic(seg(t, w.t, w.t + 0.5)), q = seg(t, E.instantly - 0.4, E.instantly);
      w.el.style.opacity = p * (1 - q * 0.75) * (1 - seg(t, E.next - 0.4, E.next));
      w.el.style.transform = `translate(${w.x + (1 - p) * (R() * 0 + 80)}px, ${w.y - q * 60}px) rotate(${w.r * (1 - 0.3 * q)}deg)`; });
    inst.update(t);
    const e = outCubic(seg(t, E.next - 0.1, E.next + 0.4)); nxt.style.opacity = e; nt.update(t);
    card.style.opacity = outCubic(seg(t, E.wedding - 0.6, E.wedding)); card.style.transform = `translateY(${(1 - outCubic(seg(t, E.wedding - 0.6, E.wedding + 0.2))) * 40}px)`;
    credit.style.opacity = seg(t, E.next + 0.6, E.next + 1.2);
  }
  register(T.duration, seek);
  await document.fonts.ready; seek(0); return true;
})().catch((e) => String(e && e.stack || e));
