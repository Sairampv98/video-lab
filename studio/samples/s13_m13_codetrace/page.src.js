// Sample s13 (M13 code trace): e01-15 "The code". Shiki (the VS Code TextMate engine) colours the Python with the
// studio code palette; the line the voice names lights up, a live variable panel runs a real trace (63 in 16 items),
// numbered pins mark the three details, and the overflow is an int32 odometer that wraps to a negative number.
import { createHighlighterCore } from 'shiki/core';
import { createJavaScriptRegexEngine } from 'shiki/engine/javascript';
import python from 'shiki/langs/python.mjs';
import { loadTimeline, register, seg, outCubic, inOutCubic, springEase, mix, fmt } from '../kit/kit.js';
const THEME = { name: 'studio-code', type: 'dark', colors: { 'editor.background': '#1B1F2A', 'editor.foreground': '#E6E1D6' },
  tokenColors: [{ scope: ['keyword', 'storage', 'keyword.control', 'keyword.operator.logical', 'storage.type.function'], settings: { foreground: '#A78BFA' } },
    { scope: ['string'], settings: { foreground: '#2EC4B6' } }, { scope: ['constant.numeric'], settings: { foreground: '#F5B731' } },
    { scope: ['comment'], settings: { foreground: '#7D8597', fontStyle: 'italic' } },
    { scope: ['entity.name.function', 'support.function', 'meta.function-call.generic'], settings: { foreground: '#7CC4FF' } },
    { scope: ['variable.parameter'], settings: { foreground: '#FDBA74' } }] };
const CODE = `def binary_search(items, target):
    low, high = 0, len(items) - 1
    while low <= high:
        mid = low + (high - low) // 2
        if items[mid] == target:
            return mid
        if items[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1`;
const LH = 62, $ = (id) => document.getElementById(id);
const ITEMS = [3, 8, 12, 17, 21, 26, 30, 35, 41, 47, 52, 58, 63, 70, 77, 85];
window.studioReady = (async () => {
  const T = await loadTimeline(); const E = T.ev; const pop = springEase(0.45, 12);
  await document.fonts.load("400 38px 'JetBrains Mono'"); await document.fonts.ready;
  const hlr = await createHighlighterCore({ themes: [THEME], langs: [python], engine: createJavaScriptRegexEngine() });
  const toks = hlr.codeToTokensBase(CODE, { lang: 'python', theme: 'studio-code' });
  const lines = toks.map((line, i) => { const d = document.createElement('div'); d.className = 'ln'; d.style.top = i * LH + 'px';
    d.innerHTML = `<span class="gut">${i + 1}</span>` + line.map((t) => `<span style="color:${t.color}${t.fontStyle & 1 ? ';font-style:italic' : ''}">${t.content.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</span>`).join('');
    $('code').appendChild(d); return d; });
  // the trace: (line, low, mid, high) steps for target 63, played between "same" and "three"
  const tr = []; { let low = 0, high = 15; tr.push([2, low, null, high]);
    while (low <= high) { tr.push([3, low, null, high]); const mid = low + ((high - low) >> 1); tr.push([4, low, mid, high]); tr.push([5, low, mid, high]);
      if (ITEMS[mid] === 63) { tr.push([6, low, mid, high]); break; } tr.push([7, low, mid, high]);
      if (ITEMS[mid] < 63) { low = mid + 1; tr.push([8, low, mid, high]); } else { high = mid - 1; tr.push([10, low, mid, high]); } } }
  const tA = E.same - 0.2, tB = E.three - 0.4, dt = (tB - tA) / tr.length;
  const panel = $('panel');
  panel.innerHTML = `<div id="vars">${['low', 'mid', 'high'].map((v, i) => `<div class="var"><b style="color:${['#3B82F6', '#F5B731', '#EF4444'][i]}">${v}</b><span id="v_${v}">0</span></div>`).join('')}
    <div id="langs" style="margin-top:8px">${['Python', 'Java', 'C', 'Rust', 'TypeScript'].map((l) => `<span class="chip">${l}</span>`).join('')}</div></div>
    <div id="d1" class="ab note" style="top:0;width:588px"></div><div id="d2" class="ab note" style="top:0;width:588px"></div><div id="d3" class="ab note" style="top:0;width:588px"></div>`;
  const chips = [...document.querySelectorAll('.chip')], chipT = [E.here, E.java, E.c, E.rust, E.typescript];
  $('d1').innerHTML = `<div style="font:800 40px Inter;color:#F5B731;margin-bottom:14px">1 · while low &lt;= high</div>
    <div>one item left: low = high = 12</div><div style="margin-top:10px"><span style="color:#2EC4B6">12 &lt;= 12</span> → checked ✓</div>
    <div id="d1b" style="margin-top:10px;color:#EF4444">12 &lt; 12 is false → never checked ✗</div>`;
  $('d2').innerHTML = `<div style="font:800 40px Inter;color:#F5B731;margin-bottom:14px">2 · move past mid: ±1</div>
    <div id="d2a">low = mid + 1 · high = mid - 1</div><div id="d2b" style="margin-top:14px;color:#EF4444">low = mid → low 12, high 13: mid 12 again…</div>
    <div id="spin" class="odo" style="margin-top:8px;color:#EF4444"></div>`;
  $('d3').innerHTML = `<div style="font:800 40px Inter;color:#F5B731;margin-bottom:6px">3 · an overflow-safe middle</div><div style="font:700 30px 'JetBrains Mono';color:#E6E1D6;margin-bottom:12px">mid = low + (high - low) // 2</div>
    <div id="d3a" style="color:#9AA3B5">not (low + high) // 2</div><div id="d3b" style="margin-top:10px">Java / C <b>int</b>: max 2,147,483,647</div>
    <div id="odo" class="odo" style="margin-top:6px"></div><div id="d3c" style="margin-top:10px;color:#EF4444;font:700 34px Inter;white-space:nowrap">Java's library bug, reported 2006</div>`;
  const pins = [[3, E.first], [8, E.second], [10, E.second + 0.3], [4, E.third]].map(([ln, at]) => { const p = document.createElement('div'); p.className = 'ab pin';
    p.textContent = ln === 3 ? 1 : ln === 4 ? 3 : 2; $('pins').appendChild(p); return { p, ln, at }; });
  const L8 = lines[7].innerHTML;
  function seek(t) {
    const cin = outCubic(seg(t, 0, 0.5)); $('card').style.opacity = cin;
    lines.forEach((d, i) => { const p = seg(t, E.here - 0.1 + i * 0.12, E.here + 0.15 + i * 0.12); d.style.opacity = p; d.style.transform = `translateX(${(1 - outCubic(p)) * 24}px)`; });
    // which line is lit
    let line = 0, v = [0, null, 15];
    if (t >= tA && t < tB) { const k = Math.min(tr.length - 1, Math.floor((t - tA) / dt)); line = tr[k][0]; v = tr[k].slice(1); }
    else if (t >= tB) { const k = tr.length - 1; v = tr[k].slice(1); }
    if (t >= E.first - 0.1) { line = 3; v = [12, 12, 12]; }
    if (t >= E.second - 0.1) line = t < E.second + 0.9 ? 8 : t < E.write - 0.2 ? 10 : 8;
    if (t >= E.write - 0.2) v = [12, 12, 13];
    if (t >= E.third - 0.1) line = 4;
    if (t >= E.java2 - 0.1) v = [1500000000, null, 2000000000];
    $('hl').style.opacity = line ? 1 : 0; $('hl').style.top = (line - 1) * LH + 'px';
    ['low', 'mid', 'high'].forEach((n, i) => { const val = v[i]; $('v_' + n).textContent = val === null ? '–' : val > 9999 ? fmt(val) : val;
      $('v_' + n).style.fontSize = val > 9999 ? '44px' : '64px'; });
    // line 8 turns into the bug ("low = mid") on "write"
    const bug = t >= E.write - 0.1 && t < E.third - 0.3;
    lines[7].innerHTML = bug ? `<span class="gut">8</span>            <span style="color:#E6E1D6">low </span><span style="color:#A78BFA">=</span><span style="color:#E6E1D6"> mid</span><span style="color:#EF4444;font:italic 400 30px 'JetBrains Mono'">   # no + 1</span>` : L8;
    lines[7].style.background = bug ? 'rgba(239,68,68,.16)' : '';
    chips.forEach((c, i) => { const p = seg(t, chipT[i] - 0.1, chipT[i] + 0.2); c.style.opacity = 0.25 + 0.75 * p; c.style.background = p > 0.5 && i === 0 ? '#3B82F6' : '#2A303D'; });
    const dOn = (id, a, b) => { const o = outCubic(seg(t, a, a + 0.35)) * (1 - seg(t, b - 0.3, b)); $(id).style.opacity = o; $(id).style.transform = `translateY(${(1 - o) * 20}px)`; return o; };
    $('vars').style.opacity = 1 - 0.0 * seg(t, E.first - 0.3, E.first);
    ['d1', 'd2', 'd3'].forEach((id) => ($(id).style.top = '400px'));
    $('langs').style.opacity = 1 - seg(t, E.first - 0.4, E.first);
    dOn('d1', E.first, E.second); $('d1b').style.opacity = seg(t, E.alone - 0.1, E.alone + 0.2);
    dOn('d2', E.second, E.third); $('d2b').style.opacity = seg(t, E.write - 0.1, E.write + 0.2);
    const loops = t > E.shrinking ? Math.floor((t - E.shrinking) * 14) + 1 : 0;
    $('spin').textContent = loops ? `loop ${loops}${t > E.ends ? ' … ∞' : ''}` : '';
    dOn('d3', E.third, 1e9); $('d3a').style.opacity = seg(t, E.over - 0.4, E.over); $('d3a').style.textDecoration = t > E.both ? 'none' : 'line-through';
    $('d3a').textContent = t > E.both - 0.1 ? 'Python: (low + high) // 2 is fine' : 'not (low + high) // 2';
    $('d3b').style.opacity = seg(t, E.java2 - 0.2, E.java2 + 0.2);
    // odometer: 1,500,000,000 + 2,000,000,000 = 3,500,000,000 wraps past 2,147,483,647 to -794,967,296
    const ro = seg(t, E.overflow - 0.3, E.negative + 0.3);
    const val = 1500000000 + 2000000000 * inOutCubic(ro); const wrapped = val > 2147483647 ? val - 4294967296 : val;
    $('odo').textContent = ro > 0 ? (wrapped < 0 ? '−' + fmt(Math.round(-wrapped)) : fmt(Math.round(wrapped))) : '';
    $('odo').style.color = wrapped < 0 ? '#EF4444' : '#E6E1D6';
    $('d3c').style.opacity = seg(t, E.bug - 0.4, E.bug);
    pins.forEach(({ p, ln, at }) => { const k = seg(t, at, at + 0.5); p.style.opacity = k > 0 ? 1 : 0; p.style.transform = `scale(${pop(k)})`;
      p.style.left = '78px'; p.style.top = 150 + 86 + (ln - 1) * LH + 2 + 'px'; });
    // camera: a gentle push to the code on "first", drifting down with the pins, back out for the overflow
    const z = inOutCubic(seg(t, E.first - 0.8, E.first + 0.4)) * (1 - inOutCubic(seg(t, E.java2 - 0.8, E.java2 + 0.2)));
    const s = 1 + 0.03 * z, cy = mix(540, 530, z);
    $('cam').style.transform = `translate(${960 - 960 * s}px, ${540 - cy * s}px) scale(${s})`;
  }
  register(T.duration, seek);
  seek(0); return true;
})().catch((e) => String(e && e.stack || e));
