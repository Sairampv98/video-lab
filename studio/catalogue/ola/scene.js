// Ola: Episode 1 "linear vs binary, as the list grows". Two counters chase new targets every second.
// Ola only knows the wall clock (new Date()), so tools/vclock.js replaces the clock: time moves only
// when seek(t) calls vclock.advanceTo(ms). Ola's trick: when a target changes mid-flight it keeps the
// current speed (a cubic curve with a matching start velocity), so the numbers never jerk.
import Ola from '/vendor/ola/ola.js';      // the ES module source from the cloned repo; npm ships only a UMD ola.min.js
import { loadFonts } from '/tools/motion.js';
const stage = document.getElementById('stage');
stage.innerHTML = `
<div style="position:absolute;left:120px;top:100px;font:800 64px Inter;letter-spacing:-.02em">How many checks to find one item?</div>
<div style="position:absolute;left:120px;top:250px;font:600 40px Inter;color:var(--ink2)">items in the list</div>
<div id="n" class="tnum" style="position:absolute;left:120px;top:300px;font:800 110px Inter">0</div>
<div style="position:absolute;left:120px;top:520px;width:780px;height:420px;border-radius:28px;background:#FDE8E8"></div>
<div style="position:absolute;left:170px;top:560px;font:700 44px Inter;color:var(--high)">check every item</div>
<div id="lin" class="tnum" style="position:absolute;left:170px;top:670px;font:800 104px Inter;color:var(--high)">0</div>
<div style="position:absolute;left:1000px;top:520px;width:780px;height:420px;border-radius:28px;background:#E3EEFE"></div>
<div style="position:absolute;left:1050px;top:560px;font:700 44px Inter;color:var(--low)">halve each time</div>
<div id="bin" class="tnum" style="position:absolute;left:1050px;top:670px;font:800 104px Inter;color:var(--low)">0</div>`;
const c = Ola({ n: 0, lin: 0, bin: 0 }, 0.9);           // 0.9 s to reach each new target
const steps = [10, 1000, 100000, 1000000, 1000000000];
steps.forEach((n, i) => setTimeout(() => { c.n = n; c.lin = n; c.bin = Math.ceil(Math.log2(n + 1)); }, 400 + i * 1300));
const fmt = (x) => Math.round(x).toLocaleString('en-US');
function seek(t) {
  vclock.advanceTo(t * 1000);
  document.getElementById('n').textContent = fmt(c.n);
  document.getElementById('lin').textContent = fmt(c.lin);
  document.getElementById('bin').textContent = fmt(c.bin);
}
window.studio = { duration: 8, fps: 30, seek, forwardOnly: true };
window.studioReady = loadFonts();
