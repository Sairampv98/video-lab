// episodes/ep05/common/kit.js
import { seg, outCubic, inOutCubic, uiEase, settle, mix, clamp, PAL, loadFonts } from "/tools/motion.js";
var COACH_COLORS = {
  Mail: "#d97706",
  Sleeper: "#3b82f6",
  Guard: "#8b5cf6",
  Dining: "#2ec4b6",
  Parcel: "#e4572e",
  Baggage: "#10b981",
  Express: "#ec4899"
};
async function loadSceneBundle(sceneId) {
  await loadFonts();
  const res = await fetch("/episodes/ep05/data/ep05_data.json");
  const data = await res.json();
  const scene = data.scenes.find((s) => s.id === sceneId);
  if (!scene) throw new Error(`Missing scene: ${sceneId}`);
  const timing = data.timings[sceneId];
  const head = scene.handles_s?.head_s || 0;
  const tail = scene.handles_s?.tail_s || 0;
  return {
    scene,
    params: scene.params || {},
    timing,
    code: data.code,
    head,
    tail,
    dur: scene.duration_s,
    totalDur: +(head + scene.duration_s + tail).toFixed(4)
  };
}
function injectBaseCss({ transparent = false } = {}) {
  const s = document.createElement("style");
  s.textContent = `
    *, *::before, *::after { box-sizing: border-box; }
    html, body, #stage {
      width: 1920px; height: 1080px; margin: 0; padding: 0; overflow: hidden;
      background: ${transparent ? "transparent" : PAL.paper} !important;
      font-family: 'Inter', sans-serif; color: ${PAL.ink};
      -webkit-font-smoothing: antialiased;
    }
    #stage { position: relative; }
    .pill {
      display: inline-flex; align-items: center; gap: 10px;
      padding: 10px 22px; border-radius: 999px;
      font: 700 22px Inter; letter-spacing: 0.04em;
      background: ${PAL.ink}; color: ${PAL.cream};
      box-shadow: 0 8px 24px rgba(27,31,42,0.16);
    }
    .card {
      background: ${PAL.cream};
      border: 2.5px solid ${PAL.ink};
      border-radius: 20px;
      box-shadow: 0 10px 0 rgba(27,31,42,0.10);
    }
    .glass-card {
      background: rgba(255, 251, 242, 0.94);
      border: 2.5px solid ${PAL.ink};
      border-radius: 18px;
      box-shadow: 0 12px 30px rgba(15, 20, 32, 0.16);
    }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .hand { font-family: 'Caveat', cursive; }
    .serif { font-family: 'Fraunces', serif; }
  `;
  document.head.appendChild(s);
}
function el(tag, attrs = {}, parent = null) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "style") Object.assign(node.style, v);
    else if (k === "text") node.textContent = v;
    else if (k === "html") node.innerHTML = v;
    else if (k === "className") node.className = v;
    else node.setAttribute(k, v);
  }
  if (parent) parent.appendChild(node);
  return node;
}
function svgEl(tag, attrs = {}, parent = null) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "style") Object.assign(node.style, v);
    else if (k === "text") node.textContent = v;
    else node.setAttribute(k, String(v));
  }
  if (parent) parent.appendChild(node);
  return node;
}

// episodes/ep05/e05-07/scene.src.js
injectBaseCss({ transparent: false });
var stage = document.getElementById("stage");
var bundle;
var pill;
var titleEl;
var heroBox;
var heroNextVal;
var singlySvg;
var doublySvg;
var wallBadge;
var backArrow;
var fwdArrows = [];
var prevArrows = [];
var headBadge;
var tailBadge;
var summaryBadge;
function makeNodeSvg(parent, x, y, name, col, nextTxt, prevTxt = null) {
  const g = svgEl("g", { transform: `translate(${x}, ${y})` }, parent);
  const w = prevTxt !== null ? 360 : 280, h = 112;
  const x0 = -w / 2;
  svgEl("rect", { x: x0 + 6, y: -h / 2 + 8, width: w, height: h, rx: 16, fill: PAL.ink, opacity: 0.12 }, g);
  svgEl("rect", { x: x0, y: -h / 2, width: w, height: h, rx: 16, fill: PAL.cream, stroke: PAL.ink, "stroke-width": 3.5 }, g);
  if (prevTxt !== null) {
    svgEl("rect", { x: x0, y: -h / 2, width: 92, height: h, rx: 16, fill: "#CCFBF1", stroke: PAL.ink, "stroke-width": 3 }, g);
    const pt = svgEl("text", { x: x0 + 46, y: -6, "text-anchor": "middle", text: "prev" }, g);
    Object.assign(pt.style, { font: "700 18px Inter", fill: "#0F766E" });
    const pv = svgEl("text", { x: x0 + 46, y: 24, "text-anchor": "middle", text: prevTxt }, g);
    Object.assign(pv.style, { font: '700 20px "JetBrains Mono"', fill: "#0F766E" });
    svgEl("rect", { x: x0 + 92, y: -h / 2, width: 166, height: h, fill: col + "26", stroke: PAL.ink, "stroke-width": 3 }, g);
    const vt = svgEl("text", { x: x0 + 175, y: 11, "text-anchor": "middle", text: name }, g);
    Object.assign(vt.style, { font: "800 32px Inter", fill: PAL.ink });
    svgEl("rect", { x: x0 + 258, y: -h / 2, width: 102, height: h, rx: 16, fill: "#EFF6FF", stroke: PAL.ink, "stroke-width": 3 }, g);
    const nt = svgEl("text", { x: x0 + 309, y: -6, "text-anchor": "middle", text: "next" }, g);
    Object.assign(nt.style, { font: "700 18px Inter", fill: "#1D4ED8" });
    const nv = svgEl("text", { x: x0 + 309, y: 24, "text-anchor": "middle", text: nextTxt }, g);
    Object.assign(nv.style, { font: '700 20px "JetBrains Mono"', fill: nextTxt === "NULL" ? PAL.high : "#1D4ED8" });
  } else {
    svgEl("rect", { x: x0, y: -h / 2, width: 168, height: h, rx: 16, fill: col + "26", stroke: PAL.ink, "stroke-width": 3 }, g);
    const vt = svgEl("text", { x: x0 + 84, y: 11, "text-anchor": "middle", text: name }, g);
    Object.assign(vt.style, { font: "800 32px Inter", fill: PAL.ink });
    svgEl("rect", { x: x0 + 168, y: -h / 2, width: 112, height: h, rx: 16, fill: "#EFF6FF", stroke: PAL.ink, "stroke-width": 3 }, g);
    const nt = svgEl("text", { x: x0 + 224, y: -6, "text-anchor": "middle", text: "next" }, g);
    Object.assign(nt.style, { font: "700 18px Inter", fill: "#1D4ED8" });
    const nv = svgEl("text", { x: x0 + 224, y: 24, "text-anchor": "middle", text: nextTxt }, g);
    Object.assign(nv.style, { font: '700 20px "JetBrains Mono"', fill: nextTxt === "NULL" ? PAL.high : "#1D4ED8" });
  }
  return g;
}
window.studioReady = (async () => {
  bundle = await loadSceneBundle("e05-07");
  pill = el("div", { className: "pill", text: "CONCEPT BLUEPRINT \xB7 ANATOMY OF A LIST", style: { position: "absolute", left: "96px", top: "68px" } }, stage);
  titleEl = el("div", { text: bundle.params.title || "LINKED LIST", style: { position: "absolute", left: "96px", top: "132px", font: "900 84px Fraunces", letterSpacing: "-0.02em" } }, stage);
  heroBox = el("div", { className: "card", style: { position: "absolute", left: "540px", top: "285px", width: "840px", height: "210px", display: "flex", overflow: "hidden", background: PAL.cream } }, stage);
  el("div", {
    style: { flex: "1.15", padding: "28px 36px", background: "#FEF3C7", borderRight: `3px solid ${PAL.ink}`, display: "flex", flexDirection: "column", justifyContent: "center" },
    html: '<div style="font:700 22px Inter;color:#B45309;letter-spacing:.08em">DATA / VALUE</div><div style="font:800 52px Inter;margin-top:8px">"Sleeper"</div>'
  }, heroBox);
  heroNextVal = el("div", {
    style: { flex: "1", padding: "28px 36px", background: "#DBEAFE", display: "flex", flexDirection: "column", justifyContent: "center" },
    html: '<div style="font:700 22px Inter;color:#1D4ED8;letter-spacing:.08em">NEXT POINTER</div><div class="mono" style="font:800 44px JetBrains Mono;margin-top:8px;color:#1D4ED8">Track 2 -></div>'
  }, heroBox);
  singlySvg = svgEl("svg", { width: 1920, height: 640, style: { position: "absolute", left: 0, top: "340px" } }, stage);
  const defs = svgEl("defs", {}, singlySvg);
  defs.innerHTML = `<marker id="arrB" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto"><path d="M0,0 L12,6 L0,12 z" fill="#3B82F6"/></marker>
    <marker id="arrT" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto"><path d="M0,0 L12,6 L0,12 z" fill="#0F766E"/></marker>
    <marker id="arrR" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto"><path d="M0,0 L12,6 L0,12 z" fill="#EF4444"/></marker>`;
  makeNodeSvg(singlySvg, 360, 220, "Mail", COACH_COLORS.Mail, "Trk 7");
  makeNodeSvg(singlySvg, 920, 220, "Sleeper", COACH_COLORS.Sleeper, "Trk 2");
  makeNodeSvg(singlySvg, 1480, 220, "Guard", COACH_COLORS.Guard, "NULL");
  fwdArrows.push(svgEl("path", { d: "M 505 220 L 768 220", stroke: PAL.low, "stroke-width": 6, "marker-end": "url(#arrB)", fill: "none" }, singlySvg));
  fwdArrows.push(svgEl("path", { d: "M 1065 220 L 1328 220", stroke: PAL.low, "stroke-width": 6, "marker-end": "url(#arrB)", fill: "none" }, singlySvg));
  backArrow = svgEl("path", { d: "M 770 150 Q 640 80 512 150", stroke: PAL.high, "stroke-width": 6, "stroke-dasharray": "12 8", "marker-end": "url(#arrR)", fill: "none" }, singlySvg);
  wallBadge = el("div", {
    className: "card",
    style: { position: "absolute", left: "470px", top: "345px", padding: "14px 26px", background: "#FEE2E2", borderColor: PAL.high, color: "#991B1B", font: "800 30px Inter" },
    text: "One-way pointer: Sleeper cannot look backwards!"
  }, stage);
  doublySvg = svgEl("svg", { width: 1920, height: 640, style: { position: "absolute", left: 0, top: "340px" } }, stage);
  const ddefs = svgEl("defs", {}, doublySvg);
  ddefs.innerHTML = defs.innerHTML;
  makeNodeSvg(doublySvg, 340, 250, "Mail", COACH_COLORS.Mail, "Trk 7", "NULL");
  makeNodeSvg(doublySvg, 960, 250, "Sleeper", COACH_COLORS.Sleeper, "Trk 2", "Trk 0");
  makeNodeSvg(doublySvg, 1580, 250, "Guard", COACH_COLORS.Guard, "NULL", "Trk 7");
  svgEl("path", { d: "M 526 226 L 768 226", stroke: PAL.low, "stroke-width": 6, "marker-end": "url(#arrB)", fill: "none" }, doublySvg);
  svgEl("path", { d: "M 1146 226 L 1388 226", stroke: PAL.low, "stroke-width": 6, "marker-end": "url(#arrB)", fill: "none" }, doublySvg);
  prevArrows.push(svgEl("path", { d: "M 772 282 L 532 282", stroke: "#0F766E", "stroke-width": 6, "marker-end": "url(#arrT)", fill: "none" }, doublySvg));
  prevArrows.push(svgEl("path", { d: "M 1392 282 L 1152 282", stroke: "#0F766E", "stroke-width": 6, "marker-end": "url(#arrT)", fill: "none" }, doublySvg));
  headBadge = el("div", { className: "pill", text: "HEAD ->", style: { position: "absolute", left: "165px", top: "450px", background: "#16A34A", color: "#fff", fontSize: "24px" } }, stage);
  tailBadge = el("div", { className: "pill", text: "<- TAIL", style: { position: "absolute", left: "1625px", top: "450px", background: PAL.accent, color: "#fff", fontSize: "24px" } }, stage);
  summaryBadge = el("div", {
    className: "card",
    style: { position: "absolute", left: "96px", top: "870px", width: "1728px", padding: "26px 40px", display: "flex", justifyContent: "space-between", alignItems: "center" },
    html: `<span style="font:800 36px Inter">Doubly Linked List</span><span class="mono" style="font:700 30px JetBrains Mono;color:#0F766E">prev &lt;-&gt; value &lt;-&gt; next</span><span style="font:700 28px Inter;color:${PAL.ink2}">O(1) unlink from any node you hold</span>`
  }, stage);
  return true;
})();
window.studio = { duration: 47.6, fps: 30, seek(rawT) {
  const t = rawT - (bundle?.head || 0);
  const pIntro = uiEase(seg(t, 0, 0.5));
  pill.style.opacity = pIntro;
  titleEl.style.opacity = pIntro;
  const pHeroIn = uiEase(seg(t, 2.2, 2.9));
  const pHeroOut = 1 - outCubic(seg(t, 9.6, 10.6));
  heroBox.style.opacity = Math.min(pHeroIn, pHeroOut);
  heroBox.style.transform = `scale(${mix(0.95, 1, pHeroIn)})`;
  const pSIn = uiEase(seg(t, 10.4, 11.2));
  const pSOut = 1 - outCubic(seg(t, 25, 26));
  const sOp = Math.min(pSIn, pSOut);
  singlySvg.style.opacity = sOp;
  fwdArrows[0].style.opacity = outCubic(seg(t, 11.5, 12.3));
  fwdArrows[1].style.opacity = outCubic(seg(t, 12.6, 13.8));
  const pErr = outCubic(seg(t, 16.4, 17.3));
  backArrow.style.opacity = pErr;
  wallBadge.style.opacity = Math.min(pErr, pSOut);
  const pDIn = uiEase(seg(t, 25.8, 26.8));
  doublySvg.style.opacity = pDIn;
  prevArrows.forEach((pa, idx) => pa.style.opacity = outCubic(seg(t, 31.2 + idx * 0.6, 32.2 + idx * 0.6)));
  headBadge.style.opacity = Math.max(sOp * outCubic(seg(t, 11, 11.6)), outCubic(seg(t, 35.6, 36.4)));
  tailBadge.style.opacity = outCubic(seg(t, 38.2, 39.2));
  summaryBadge.style.opacity = uiEase(seg(t, 41.5, 42.6));
  summaryBadge.style.transform = `translateY(${mix(24, 0, uiEase(seg(t, 41.5, 42.6)))}px)`;
  titleEl.textContent = t >= 25.6 ? "DOUBLY LINKED LIST" : t >= 10.4 ? "SINGLY LINKED LIST" : bundle.params.title || "LINKED LIST";
} };
