// episodes/ep05/common/kit.js
import { seg, outCubic, inOutCubic, uiEase, settle, mix, clamp, PAL, loadFonts } from "/tools/motion.js";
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

// episodes/ep05/ov-01/scene.src.js
injectBaseCss({ transparent: true });
var stage = document.getElementById("stage");
var bundle;
var topPill;
var problemCard;
var solutionCard;
window.studioReady = (async () => {
  bundle = await loadSceneBundle("e05-01");
  topPill = el("div", { className: "pill", text: "PLATFORM 1 \xB7 O(1) vs O(n)", style: { position: "absolute", right: "72px", top: "48px", fontSize: "22px" } }, stage);
  problemCard = el("div", {
    className: "glass-card",
    style: { position: "absolute", right: "72px", bottom: "72px", width: "580px", padding: "24px 30px" },
    html: `<div style="font:700 18px Inter;color:#D97706;letter-spacing:.08em">THE CHALLENGE</div>
      <div style="font:800 32px Inter;margin-top:6px">Insert Dining behind Engine?</div>
      <div style="font:600 22px Inter;color:${PAL.ink2};margin-top:8px">Without shifting every coach down the track.</div>`
  }, stage);
  solutionCard = el("div", {
    className: "glass-card",
    style: { position: "absolute", right: "72px", bottom: "72px", width: "610px", padding: "24px 30px", borderColor: "#0F766E", background: "rgba(240, 253, 250, 0.95)" },
    html: `<div style="font:700 18px Inter;color:#0F766E;letter-spacing:.08em">POINTER REWIRE \xB7 O(1)</div>
      <div style="font:800 32px Inter;margin-top:6px">Uncouple 1 link -> Snap 2 couplings shut</div>
      <div style="font:600 22px Inter;color:#115E59;margin-top:8px">Zero coaches dragged. Memory order lives in links.</div>`
  }, stage);
  return true;
})();
window.studio = { duration: 51.8, fps: 30, seek(rawT) {
  const t = rawT - (bundle?.head || 0);
  topPill.style.opacity = uiEase(seg(t, 1, 1.8));
  const p1In = uiEase(seg(t, 15, 15.7));
  const p1Out = 1 - outCubic(seg(t, 28.5, 29.3));
  problemCard.style.opacity = Math.min(p1In, p1Out);
  problemCard.style.transform = `translateY(${mix(20, 0, p1In)}px)`;
  const p2In = uiEase(seg(t, 29.6, 30.4));
  const p2Out = 1 - outCubic(seg(t, 48, 49));
  solutionCard.style.opacity = Math.min(p2In, p2Out);
  solutionCard.style.transform = `translateY(${mix(20, 0, p2In)}px)`;
} };
