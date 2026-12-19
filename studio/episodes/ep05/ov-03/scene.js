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

// episodes/ep05/ov-03/scene.src.js
injectBaseCss({ transparent: true });
var stage = document.getElementById("stage");
var bundle;
var topRowCards = [];
var footPill;
window.studioReady = (async () => {
  bundle = await loadSceneBundle("e05-03");
  const cardsInfo = [
    { t: 18.8, title: "Undo History", sub: "Branch & splice mid-edit chains in text/image tools", col: "#3B82F6", tag: "EDIT TREE" },
    { t: 24.2, title: "Playlist Drag", sub: "Drop a track straight into position #3 cleanly", col: "#2EC4B6", tag: "REORDER" },
    { t: 29, title: "OS Free Blocks", sub: "Link scattered open memory chunks as apps come & go", col: "#8B5CF6", tag: "ALLOCATOR" }
  ];
  cardsInfo.forEach((c, idx) => {
    const node = el("div", {
      className: "glass-card",
      style: { position: "absolute", left: `${84 + idx * 590}px`, top: "54px", width: "550px", padding: "22px 28px", borderTop: `8px solid ${c.col}` },
      html: `<div style="font:700 17px Inter;color:${c.col};letter-spacing:.08em">${c.tag}</div>
        <div style="font:800 32px Inter;margin-top:6px">${c.title}</div>
        <div style="font:500 21px Inter;color:${PAL.ink2};margin-top:8px;line-height:1.35">${c.sub}</div>`
    }, stage);
    topRowCards.push({ node, t0: c.t });
  });
  footPill = el("div", {
    className: "glass-card",
    style: { position: "absolute", right: "72px", bottom: "64px", padding: "18px 28px", background: "rgba(27,31,42,0.92)", color: "#FFFBF2", font: "700 24px Inter" },
    text: "Goal: Insert anywhere without moving neighbors + grow without pre-reserving 1 giant block"
  }, stage);
  return true;
})();
window.studio = { duration: 58.2, fps: 30, seek(rawT) {
  const t = rawT - (bundle?.head || 0);
  const fadeAllOut = 1 - outCubic(seg(t, 35, 35.8));
  topRowCards.forEach((c) => {
    const pIn = uiEase(seg(t, c.t0, c.t0 + 0.65));
    c.node.style.opacity = Math.min(pIn, fadeAllOut);
    c.node.style.transform = `translateY(${mix(22, 0, pIn)}px)`;
  });
  const pf = uiEase(seg(t, 44.8, 45.8));
  const pfOut = 1 - outCubic(seg(t, 55.8, 56.8));
  footPill.style.opacity = Math.min(pf, pfOut);
} };
