// Shiki + shiki-magic-move: code that morphs from linear search into binary search. Shiki colours tokens with a
// TextMate grammar (the same engine VS Code uses), so colours match an editor exactly. magic-move's syncTokenKeys
// gives tokens that survive the edit the same key; here every token's position is computed from t (no CSS
// transitions, which run on the wall clock): kept tokens slide, removed ones fade out, new ones fade in.
import { createHighlighterCore } from 'shiki/core';
import { createJavaScriptRegexEngine } from 'shiki/engine/javascript';
import python from 'shiki/langs/python.mjs';
import theme from 'shiki/themes/vitesse-light.mjs';
import { codeToKeyedTokens, syncTokenKeys } from 'shiki-magic-move/core';
import { seg, inOutCubic, outCubic, mix } from '/tools/motion.js';
const A = `def find(words, target):
    for i in range(len(words)):
        if words[i] == target:
            return i
    return -1`;
const B = `def find(words, target):
    lo, hi = 0, len(words) - 1
    while lo <= hi:
        i = (lo + hi) // 2
        if words[i] == target:
            return i
        if words[i] < target: lo = i + 1
        else: hi = i - 1
    return -1`;
const FS = 46, LH = 72, X0 = 150, Y0 = 290;
const st = document.getElementById('stage');
st.innerHTML = `<style>#card{position:absolute;left:96px;top:200px;width:1728px;height:800px;border-radius:28px;background:#ffffff;box-shadow:0 10px 0 rgba(27,31,42,.08)}
.tk{position:absolute;white-space:pre;font:500 ${FS}px "JetBrains Mono";line-height:${LH}px;font-variant-ligatures:none}
#hd{position:absolute;left:96px;top:70px;font:800 72px Inter;color:#1B1F2A}#hd span{transition:none}</style>
<div id="card"></div><div id="hd">From one-by-one to <span id="b" style="color:#3B82F6">halving</span></div>`;
let items = [];
window.studioReady = (async () => {
  await document.fonts.load(`500 ${FS}px "JetBrains Mono"`); await document.fonts.ready;   // canvas measureText needs the face loaded
  const hl = await createHighlighterCore({ themes: [theme], langs: [python], engine: createJavaScriptRegexEngine() });
  const opts = { lang: 'python', theme: 'vitesse-light' };
  const { from, to } = syncTokenKeys(codeToKeyedTokens(hl, A, opts), codeToKeyedTokens(hl, B, opts));
  const ctx = document.createElement('canvas').getContext('2d'); ctx.font = `500 ${FS}px "JetBrains Mono"`;
  const cw = ctx.measureText('M').width;
  const place = (info) => { const m = new Map(); let col = 0, line = 0;
    for (const tk of info.tokens) { if (tk.content === '\n') { line++; col = 0; continue; }
      m.set(tk.key, { x: X0 + col * cw, y: Y0 + line * LH, tk }); col += tk.content.length; } return m; };
  const pa = place(from), pb = place(to), keys = new Set([...pa.keys(), ...pb.keys()]);
  for (const k of keys) { const a = pa.get(k), b = pb.get(k), tk = (b || a).tk; if (!tk.content.trim() && !(a && b)) continue;
    const e = document.createElement('span'); e.className = 'tk'; e.textContent = tk.content; e.style.color = tk.color || '#1B1F2A';
    if (tk.fontStyle & 1) e.style.fontStyle = 'italic'; st.appendChild(e); items.push({ e, a, b }); }
  return true;
})();
window.studio = { duration: 8, fps: 30, seek(t) {
  const move = inOutCubic(seg(t, 2.0, 3.6)), fadeOut = outCubic(seg(t, 1.6, 2.3)), fadeIn = outCubic(seg(t, 3.2, 4.0));
  for (const { e, a, b } of items) {
    if (a && b) { e.style.opacity = 1; e.style.transform = `translate(${mix(a.x, b.x, move)}px, ${mix(a.y, b.y, move)}px)`; }
    else if (a) { e.style.opacity = 1 - fadeOut; e.style.transform = `translate(${a.x}px, ${a.y - 14 * fadeOut}px)`; }
    else { e.style.opacity = fadeIn; e.style.transform = `translate(${b.x}px, ${b.y + 14 * (1 - fadeIn)}px)`; }
  }
  document.getElementById('b').style.opacity = outCubic(seg(t, 4.2, 4.8));
} };
