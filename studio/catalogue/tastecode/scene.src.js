// End card using the motion grammar read from tastecode's web UI: one step curve, cubic-bezier(0.2, 0.8, 0.2, 1)
// (uiEase in tools/motion.js), short staggered steps, generous radius and quiet colour. The card holds 12 s so
// YouTube end-screen elements fit in the two empty slots on the right.
import { seg, uiEase, mix } from '/tools/motion.js';
const st = document.getElementById('stage');
st.innerHTML = `<style>
.card{position:absolute;border-radius:28px;background:#FFFBF2;box-shadow:0 8px 0 rgba(27,31,42,.10)}
#next{left:96px;top:150px;width:900px;height:620px;overflow:hidden;background:#1B1F2A;color:#F7F3EA}
#next .k{position:absolute;left:56px;top:56px;font:600 34px Inter;color:#F5B731;letter-spacing:.06em}
#next .t{position:absolute;left:56px;top:120px;font:800 84px Inter;line-height:1.02;letter-spacing:-.02em}
#next .s{position:absolute;left:56px;bottom:56px;font:500 36px Inter;color:#C9C1B1}
.slot{width:640px;height:360px;border:4px dashed #C9C1B1;background:transparent;box-shadow:none;font:600 30px Inter;color:#8C8577;display:flex;align-items:center;justify-content:center}
#s1{left:1184px;top:150px} #s2{left:1184px;top:560px}
#credit{position:absolute;left:96px;top:860px;font:500 30px Inter;color:#4A5262;line-height:1.5}
#chan{position:absolute;left:96px;top:64px;font:800 40px Inter;color:#1B1F2A}
.hook{position:absolute;bottom:-20px;width:70px;height:120px;border:8px solid #F5B731;border-top:none;border-radius:0 0 40px 40px}
</style>
<div id="chan">DSA from first principles</div>
<div class="card" id="next"><div class="k">NEXT EPISODE</div><div class="t">The coat check<br>problem</div><div class="s">Find any bag in one step</div></div>
<div class="card slot" id="s1">end-screen video slot</div><div class="card slot" id="s2">subscribe slot</div>
<div id="credit">Music: Powered by Stability AI · Voice: Kokoro (Apache-2.0)<br>Made with open-source tools: Godot, Natron, three.js, Manim</div>`;
const parts = ['chan', 'next', 's1', 's2', 'credit'].map((id, i) => ({ e: document.getElementById(id), t0: 0.2 + i * 0.12 }));
const hooks = [...Array(6)].map((_, i) => { const h = document.createElement('div'); h.className = 'hook'; h.style.left = (560 + i * 56) + 'px'; document.getElementById('next').appendChild(h); return h; });
window.studioReady = (async () => { await document.fonts.ready; return true; })();
window.studio = { duration: 6, fps: 30, seek(t) {
  for (const { e, t0 } of parts) { const p = uiEase(seg(t, t0, t0 + 0.5)); e.style.opacity = p; e.style.transform = `translateY(${mix(24, 0, p)}px)`; }
  hooks.forEach((h, i) => { const p = uiEase(seg(t, 1.0 + i * 0.08, 1.5 + i * 0.08)); h.style.transform = `translateY(${mix(140, 0, p)}px)`; });
} };
