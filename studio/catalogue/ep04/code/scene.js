// e04-17 (39.9 s): RingQueue code, Python collections.deque, list.pop(0) warning, timing, Java / C++.
import { seg, outCubic, mix } from '/tools/motion.js';

const st = document.getElementById('stage');
st.innerHTML = `
<div id="hdr">The code: <span>RingQueue</span> and collections.deque</div>
<div id="codecard"><div id="code"></div></div>
<div id="right">
  <div class="card" id="c1"><div class="h">Python · collections.deque</div>
    <pre><span style="color:#7D8597">from collections import deque</span>
line = deque([<span class="str">"Asha"</span>, <span class="str">"Ravi"</span>])
<span id="lappend" class="row" style="display:inline-block;border-radius:6px;padding:0 6px">line.append(<span class="str">"Meena"</span>)</span>
<span id="lpop" class="row" style="display:inline-block;border-radius:6px;padding:0 6px">line.popleft()</span></pre>
  </div>
  <div class="card" id="c2"><div class="h" style="color:#EF4444">Don't do this</div>
    <pre style="color:#FFB4B4">list.pop(0)  <span style="color:#7D8597"># O(n): everyone shifts</span></pre>
  </div>
  <div class="card" id="c3"><div class="h">Timed on this laptop · 100,000 items</div>
    <div class="lbl"><span>list.pop(0)</span><span class="val">≈ 31 µs</span></div>
    <div class="bar" id="bar1" style="background:linear-gradient(90deg,#EF4444,#F5B731);width:0"></div>
    <div class="lbl"><span>deque.popleft</span><span class="val" style="color:#2EC4B6">≈ 0.04 µs</span></div>
    <div class="bar" id="bar2" style="background:#2EC4B6;width:0"></div>
  </div>
  <div class="card" id="c4">
    <div id="lang1"><b>Java</b> · ArrayDeque — offer() / poll()</div>
    <div id="lang2"><b>C++</b> · std::queue</div>
  </div>
</div>`;

const lines = [
  '<span class="kw">class</span> <span class="fn">RingQueue</span>:',
  '    <span class="kw">def</span> <span class="fn">__init__</span>(self, chairs):',
  '        self.chairs = [<span class="kw">None</span>] * chairs   <span class="cm"># the waiting room</span>',
  '        self.head = <span class="num">0</span>                    <span class="cm"># now serving</span>',
  '        self.count = <span class="num">0</span>                   <span class="cm"># how many are waiting</span>',
  '',
  '    <span class="kw">def</span> <span class="fn">join</span>(self, person):        <span class="cm"># enqueue, at the back</span>',
  '        <span class="kw">if</span> self.count == <span class="fn">len</span>(self.chairs):',
  '            <span class="kw">raise</span> <span class="fn">OverflowError</span>(<span class="str">"waiting room full"</span>)',
  '        tail = (self.head + self.count) % <span class="fn">len</span>(self.chairs)',
  '        self.chairs[tail] = person',
  '        self.count += <span class="num">1</span>',
  '',
  '    <span class="kw">def</span> <span class="fn">serve</span>(self):              <span class="cm"># dequeue, from the front</span>',
  '        <span class="kw">if</span> self.count == <span class="num">0</span>:',
  '            <span class="kw">raise</span> <span class="fn">IndexError</span>(<span class="str">"nobody waiting"</span>)',
  '        person = self.chairs[self.head]',
  '        self.chairs[self.head] = <span class="kw">None</span>',
  '        self.head = (self.head + <span class="num">1</span>) % <span class="fn">len</span>(self.chairs)',
  '        self.count -= <span class="num">1</span>',
  '        <span class="kw">return</span> person',
];
const codeDiv = document.getElementById('code');
const hi = document.createElement('div'); hi.className = 'ln'; hi.id = 'hilite'; codeDiv.appendChild(hi);
lines.forEach((s, i) => {
  const row = document.createElement('div'); row.className = 'row';
  row.style.height = '38px'; row.innerHTML = s || '&nbsp;'; codeDiv.appendChild(row);
});

const c1 = document.getElementById('c1'), c2 = document.getElementById('c2'), c3 = document.getElementById('c3'), c4 = document.getElementById('c4');
const lapp = document.getElementById('lappend'), lpop = document.getElementById('lpop');
const bar1 = document.getElementById('bar1'), bar2 = document.getElementById('bar2');
const lang1 = document.getElementById('lang1'), lang2 = document.getElementById('lang2');

function seek(t) {
  const hiOn = outCubic(seg(t, 0.3, 0.8));
  // highlight block follows the group being talked about
  let y = 0, op = 0;
  if (t >= 0.2 && t < 2.28) { y = 0 * 38; op = hiOn * 0.6; }
  else if (t >= 2.28 && t < 6.0) { y = 6 * 38; op = 1; }
  else if (t >= 6.0 && t < 9.67) { y = 13 * 38; op = 1; }
  else if (t >= 9.67 && t < 13.14) { y = 13 * 38; op = 0.5; }
  hi.style.top = (y - 2) + 'px'; hi.style.opacity = op;
  // right cards
  const p1 = outCubic(seg(t, 2.28, 2.75));
  c1.style.opacity = p1; c1.style.transform = `translateY(${mix(18, 0, p1)}px)`;
  lapp.style.background = t >= 4.2 && t < 6.5 ? 'rgba(46,196,182,.24)' : 'transparent';
  lpop.style.background = t >= 6.5 && t < 9.67 ? 'rgba(46,196,182,.24)' : 'transparent';
  const p2 = outCubic(seg(t, 9.67, 10.1));
  c2.style.opacity = p2; c2.style.transform = `translateY(${mix(18, 0, p2)}px)`;
  const p3 = outCubic(seg(t, 15.9, 16.35));
  c3.style.opacity = p3; c3.style.transform = `translateY(${mix(18, 0, p3)}px)`;
  bar1.style.width = (mix(0, 560, outCubic(seg(t, 16.2, 17.0)))) + 'px';
  bar2.style.width = (mix(0, 14, outCubic(seg(t, 17.4, 18.0)))) + 'px';
  const p4 = outCubic(seg(t, 26.7, 27.2));
  c4.style.opacity = p4; c4.style.transform = `translateY(${mix(18, 0, p4)}px)`;
  lang1.style.opacity = outCubic(seg(t, 26.8, 27.3));
  lang2.style.opacity = outCubic(seg(t, 31.9, 32.3));
}
window.studio = { duration: 35.5, fps: 30, seek };
window.studioReady = document.fonts.ready.then(() => { seek(0); return true; });
