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

// episodes/ep05/ov-14/scene.src.js
injectBaseCss({ transparent: true });
var stage = document.getElementById("stage");
var bundle;
var rightCards = [];
var treePill;
var endCard;
window.studioReady = (async () => {
  bundle = await loadSceneBundle("e05-14");
  const apps = [
    { t: 6.5, title: "Image Editor Undo", desc: "Instant edit chain rewind & forward splice", col: "#3B82F6" },
    { t: 9.8, title: "Git Commit History", desc: "Each commit stores pointer to parent commit", col: "#8B5CF6" },
    { t: 13.5, title: "LRU Cache (Ep 2 + Ep 5)", desc: "Hash table + doubly-linked list -> O(1) promote", col: "#2EC4B6" }
  ];
  apps.forEach((a, i) => {
    const c = el("div", {
      className: "glass-card",
      style: { position: "absolute", left: "1220px", top: `${120 + i * 255}px`, width: "620px", padding: "28px 34px", borderLeft: `12px solid ${a.col}` },
      html: `<div style="font:800 32px Inter">${a.title}</div><div style="font:500 22px Inter;color:${PAL.ink2};margin-top:10px;line-height:1.4">${a.desc}</div>`
    }, stage);
    rightCards.push({ c, t0: a.t });
  });
  treePill = el("div", {
    className: "glass-card",
    style: { position: "absolute", left: "96px", top: "48px", padding: "20px 32px", background: "rgba(27,31,42,0.92)", color: "#FFFBF2" },
    html: `<span style="font:700 20px Inter;color:#FFD166;letter-spacing:.1em;margin-right:16px">WHAT IF TWO LINKS PER NODE?</span><span style="font:800 28px Inter">1 track -> Railway switches -> Binary Trees!</span>`
  }, stage);
  endCard = el("div", {
    className: "glass-card",
    style: { position: "absolute", right: "72px", bottom: "68px", width: "780px", padding: "32px 38px", background: "rgba(15, 20, 32, 0.94)", borderColor: "#FFD166", color: "#FFFBF2" },
    html: `<div style="font:700 18px Inter;color:#2EC4B6;letter-spacing:.12em">NEXT EPISODE \xB7 CHAPTER 06</div>
      <div class="serif" style="font:900 44px Fraunces;margin-top:6px">Trees & Recursion</div>
      <div style="font:500 20px Inter;color:#CBD5E1;margin-top:10px">When one coach gets both left and right outgoing switches, we climb off the straight track.</div>
      <div style="margin-top:20px;padding-top:16px;border-top:1px solid #334155;font:500 15px Inter;color:#94A3B8">
        Rendered locally: Godot 4.8 (MIT) \xB7 Manim \xB7 Kokoro \xB7 Rough.js \xB7 Shiki \xB7 d3-geo \xB7 Music & SFX procedural numpy/scipy
      </div>`
  }, stage);
  return true;
})();
window.studio = { duration: 54.2, fps: 30, seek(rawT) {
  const t = rawT - (bundle?.head || 0);
  const fadeAppsOut = 1 - outCubic(seg(t, 22.8, 23.6));
  rightCards.forEach((rc) => {
    const pIn = uiEase(seg(t, rc.t0, rc.t0 + 0.65));
    rc.c.style.opacity = Math.min(pIn, fadeAppsOut);
    rc.c.style.transform = `translateX(${mix(32, 0, pIn)}px)`;
  });
  const pTree = uiEase(seg(t, 32.4, 33.4));
  const pTreeOut = 1 - outCubic(seg(t, 44.2, 45));
  treePill.style.opacity = Math.min(pTree, pTreeOut);
  const pEnd = uiEase(seg(t, 45, 46.2));
  endCard.style.opacity = pEnd;
  endCard.style.transform = `translateY(${mix(24, 0, pEnd)}px)`;
} };
