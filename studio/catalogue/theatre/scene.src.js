// Theatre.js core (Apache-2.0) plays keyframes saved as JSON. Normally the JSON comes from Theatre Studio's timeline
// editor (AGPL, a tool we do not ship); here it is written by hand with kf(). Each keyframe has a position (s), a
// value and bezier handles [lx, ly, rx, ry] for the curve to the next keyframe. seek(t) sets
// sheet.sequence.position = t and reads obj.value synchronously, so render is deterministic.
// Scene: Episode 3's plate stack. Push 3 plates, pop 1; the keyframe lanes are drawn under the stage.
import { getProject, types } from '@theatre/core';
const EASE = [0.5, 0.5, 0.2, 1], LIN = [0, 0, 1, 1];   // handle pairs: [rx, ry] of the left kf, [lx, ly] of the right kf
let n = 0; const kf = (position, value, h = EASE) => ({ id: 'k' + n++, position, value, connectedRight: true, type: 'bezier', handles: [h[0], h[1], h[2], h[3]] });
const lanes = {
  p1: { y: [kf(0.4, -700), kf(1.2, 0)], r: [kf(0.4, -12), kf(1.2, 0)] },
  p2: { y: [kf(1.6, -752), kf(2.4, -52)], r: [kf(1.6, 10), kf(2.4, 0)] },
  p3: { y: [kf(2.8, -804), kf(3.6, -104)], r: [kf(2.8, -8), kf(3.6, 0)] },
  p3x: { x: [kf(4.6, 0), kf(5.6, 620)], y: [kf(4.6, -104), kf(5.0, -220), kf(5.6, -60)] },
};
const tracks = {}; let tid = 0;
for (const [obj, props] of Object.entries({ p1: lanes.p1, p2: lanes.p2, p3: { y: [...lanes.p3.y, ...lanes.p3x.y], r: lanes.p3.r, x: lanes.p3x.x } })) {
  tracks[obj] = { trackData: {}, trackIdByPropPath: {} };
  for (const [prop, keyframes] of Object.entries(props)) { const id = 't' + tid++;
    tracks[obj].trackData[id] = { type: 'BasicKeyframedTrack', __debugName: `${obj}:["${prop}"]`, keyframes };
    tracks[obj].trackIdByPropPath[`["${prop}"]`] = id; }
}
const state = { sheetsById: { Stack: { staticOverrides: { byObject: {} }, sequence: { type: 'PositionalSequence', length: 7, subUnitsPerUnit: 30, tracksByObject: tracks } } }, definitionVersion: '0.4.0', revisionHistory: [] };
const project = getProject('dsa-ep03', { state }); const sheet = project.sheet('Stack');
const objs = ['p1', 'p2', 'p3'].map((k) => sheet.object(k, { x: types.number(0), y: types.number(0), r: types.number(0) }));
const st = document.getElementById('stage');
st.innerHTML = `<style>.plate{position:absolute;left:760px;width:400px;height:46px;border-radius:50%;border:5px solid #1B1F2A}
#base{position:absolute;left:700px;top:640px;width:520px;height:26px;border-radius:13px;background:#3A4558}
#hd{position:absolute;left:96px;top:70px;font:800 72px Inter;color:#1B1F2A}#sub{position:absolute;left:96px;top:160px;font:500 38px Inter;color:#4A5262}
#tl{position:absolute;left:96px;top:760px;width:1728px;height:250px;border-radius:24px;background:#1B1F2A}
.ln{position:absolute;left:250px;height:2px;width:1430px;background:#3A4558}.lb{position:absolute;left:30px;font:500 28px "JetBrains Mono";color:#C9C1B1}
.k{position:absolute;width:18px;height:18px;margin:-9px 0 0 -9px;transform:rotate(45deg);background:#F5B731}#ph{position:absolute;top:20px;width:3px;height:210px;background:#EF4444}
#out{position:absolute;left:1430px;top:590px;font:700 40px Inter;color:#EF4444}</style>
<div id="hd">Last in, first out</div><div id="sub">Keyframes from JSON, played by Theatre.js</div><div id="base"></div><div id="out">pop()</div><div id="tl"><div id="ph"></div></div>`;
const colors = ['#2EC4B6', '#3B82F6', '#F5B731'];
const plates = objs.map((_, i) => { const e = document.createElement('div'); e.className = 'plate'; e.style.background = colors[i]; st.appendChild(e); return e; });
const tl = document.getElementById('tl'), X = (s) => 250 + (s / 7) * 1430;
[['p1.y', lanes.p1.y], ['p2.y', lanes.p2.y], ['p3.y', [...lanes.p3.y, ...lanes.p3x.y]], ['p3.x', lanes.p3x.x]].forEach(([name, ks], row) => {
  const y = 45 + row * 52; tl.insertAdjacentHTML('beforeend', `<div class="lb" style="top:${y - 18}px">${name}</div><div class="ln" style="top:${y}px"></div>`);
  ks.forEach((k) => tl.insertAdjacentHTML('beforeend', `<div class="k" style="left:${X(k.position)}px;top:${y}px"></div>`)); });
window.studioReady = (async () => { await project.ready; await document.fonts.ready; return true; })();
window.studio = { duration: 7, fps: 30, seek(t) {
  sheet.sequence.position = t;
  objs.forEach((o, i) => { const v = o.value;                      // y is a pixel offset from the bottom slot
    plates[i].style.top = (580 + v.y) + 'px'; plates[i].style.transform = `translate(${v.x}px,0) rotate(${v.r}deg)`; });
  document.getElementById('ph').style.left = X(t) + 'px';
  document.getElementById('out').style.opacity = Math.min(1, Math.max(0, (t - 5.0) / 0.4));
} };
