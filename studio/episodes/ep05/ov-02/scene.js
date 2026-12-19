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

// episodes/ep05/ov-02/scene.src.js
injectBaseCss({ transparent: true });
var stage = document.getElementById("stage");
var bundle;
var titleCard;
var barLine;
window.studioReady = (async () => {
  bundle = await loadSceneBundle("e05-02");
  titleCard = el("div", {
    className: "glass-card",
    style: { position: "absolute", left: "96px", bottom: "84px", padding: "38px 52px", background: "rgba(27, 31, 42, 0.92)", borderColor: "#FFD166", color: "#FFFBF2", minWidth: "1040px" },
    html: `<div style="font:700 24px Inter;color:#FFD166;letter-spacing:.14em">${bundle.params.subtitle || "EPISODE 05 \xB7 LINKED LISTS"}</div>
      <div class="serif" style="font:900 72px Fraunces;margin-top:10px;line-height:1.05">${bundle.params.title || "The train with no numbered slots"}</div>`
  }, stage);
  barLine = el("div", { style: { marginTop: "20px", height: "6px", width: "0%", borderRadius: "3px", background: "#2EC4B6" } }, titleCard);
  return true;
})();
window.studio = { duration: 10.1, fps: 30, seek(rawT) {
  const t = rawT - (bundle?.head || 0);
  const pIn = uiEase(seg(t, 0.1, 0.9));
  const pOut = 1 - outCubic(seg(t, 8.2, 9));
  titleCard.style.opacity = Math.min(pIn, pOut);
  titleCard.style.transform = `translateY(${mix(28, 0, pIn)}px)`;
  barLine.style.width = `${uiEase(seg(t, 1.5, 4)) * 100}%`;
} };
