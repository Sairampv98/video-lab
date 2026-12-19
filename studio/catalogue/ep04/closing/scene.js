// e04-19 (37.8 s): queues everywhere — printer queue, typing buffer, waiting page; end card → linked lists.
import { seg, outCubic, mix } from '/tools/motion.js';

const st = document.getElementById('stage');
st.innerHTML = `
<div id="title">Once you see it, it's everywhere.</div>

<div class="card" id="printer">
  <div class="chead">🖨 &nbsp;Printer queue</div>
  <div class="job"><span>Lab report.pdf</span><span id="j1">printing…</span></div>
  <div class="job"><span>Timetable.xlsx</span><span>waiting</span></div>
  <div class="job" style="border-bottom:none"><span>Photo 041.jpg</span><span>waiting</span></div>
  <div class="progress"><i id="pbar"></i></div>
</div>

<div class="card" id="typing">
  <div class="chead">Typing while the app is busy</div>
  <div id="typefield"><span id="typed"></span><span class="cursor" id="cur"></span></div>
  <div id="busy">app frozen for a moment… the keys still come out in the right order</div>
</div>

<div class="card" id="queuepage">
  <div style="font:700 30px Inter;color:#4A5262;letter-spacing:.12em">BIG TICKET SALE</div>
  <div id="queuebig">You are in a queue</div>
  <div id="queuesub"><span id="ahead">12,408</span> people ahead of you</div>
  <div class="progress" style="margin-top:34px"><i id="qbar" style="background:#2EC4B6"></i></div>
</div>

<div id="endcard">
  <div id="eyebrow">NEXT TIME · EPISODE 5</div>
  <div id="line1">A line with no chairs at all</div>
  <div id="line2">What if each person only remembers who is standing behind them?</div>
  <div id="linked">the linked list</div>
  <div id="credits">Voice: Qwen3-TTS · Music: ACE-Step 1.5 · SFX: MOSS SoundEffect v2</div>
  <div id="ep">DSA from first principles · Episode 4</div>
</div>`;

const title = document.getElementById('title');
const printer = document.getElementById('printer'), typing = document.getElementById('typing'), queuepage = document.getElementById('queuepage');
const pbar = document.getElementById('pbar'), typed = document.getElementById('typed'), ahead = document.getElementById('ahead'), qbar = document.getElementById('qbar');
const endcard = document.getElementById('endcard');
const eyebrow = document.getElementById('eyebrow'), line1 = document.getElementById('line1'), line2 = document.getElementById('line2'), linked = document.getElementById('linked');
const credits = document.getElementById('credits'), ep = document.getElementById('ep');
const WORD = 'hello';
function seek(t) {
  title.style.opacity = outCubic(seg(t, 0.1, 0.7));
  // card visibility windows
  const pin = outCubic(seg(t, 2.75, 3.2)) * (1 - outCubic(seg(t, 7.95, 8.35)));
  const tin = outCubic(seg(t, 8.45, 8.9)) * (1 - outCubic(seg(t, 10.45, 10.85)));
  const qin = outCubic(seg(t, 10.8, 11.25)) * (1 - outCubic(seg(t, 12.5, 12.9)));
  printer.style.opacity = pin; printer.style.transform = `translateY(${(1 - outCubic(seg(t, 2.75, 3.2))) * 22}px)`;
  typing.style.opacity = tin; typing.style.transform = `translateY(${(1 - outCubic(seg(t, 8.45, 8.9))) * 22}px)`;
  queuepage.style.opacity = qin; queuepage.style.transform = `translateY(${(1 - outCubic(seg(t, 10.8, 11.25))) * 22}px)`;
  pbar.style.width = (outCubic(seg(t, 3.2, 7.6)) * 100) + '%';
  // typing letters: keys go in one by one, the field keeps only the finished ones
  const n = t < 8.7 ? 0 : Math.min(WORD.length, Math.floor(mix(0, WORD.length + 0.99, seg(t, 8.6, 10.2))));
  typed.textContent = WORD.slice(0, n);
  const typedNow = n;
  ahead.textContent = (12408 - Math.floor(outCubic(seg(t, 10.9, 12.4)) * 1500)).toLocaleString('en-US');
  qbar.style.width = (outCubic(seg(t, 10.9, 12.4)) * 100) + '%';
  // end card
  const ein = outCubic(seg(t, 12.85, 13.45));
  endcard.style.opacity = ein;
  const p1 = outCubic(seg(t, 13.0, 13.7));
  eyebrow.style.opacity = p1 * 0.95; line1.style.opacity = p1; line1.style.transform = `translateY(${mix(26, 0, p1)}px)`;
  const p2 = outCubic(seg(t, 16.3, 17.0));
  line2.style.opacity = p2; line2.style.transform = `translateY(${mix(22, 0, p2)}px)`;
  const p3 = outCubic(seg(t, 23.15, 23.85));
  linked.style.opacity = p3; linked.style.transform = `scale(${mix(0.92, 1, p3)})`; linked.style.transformOrigin = '0 50%';
  const p4 = outCubic(seg(t, 24.3, 24.9));
  credits.style.opacity = p4 * 0.95; ep.style.opacity = p4 * 0.95;
}
window.studio = { duration: 37.8, fps: 30, seek };
window.studioReady = document.fonts.ready.then(() => { seek(0); return true; });
