import { seg, outCubic, inOutCubic, uiEase, settle, mix, clamp, PAL, loadFonts } from '/tools/motion.js';

export { seg, outCubic, inOutCubic, uiEase, settle, mix, clamp, PAL, loadFonts };

export const COACH_COLORS = {
  Mail: '#d97706',
  Sleeper: '#3b82f6',
  Guard: '#8b5cf6',
  Dining: '#2ec4b6',
  Parcel: '#e4572e',
  Baggage: '#10b981',
  Express: '#ec4899',
};

export async function loadSceneBundle(sceneId) {
  await loadFonts();
  const res = await fetch('/episodes/ep05/data/ep05_data.json');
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
    totalDur: +(head + scene.duration_s + tail).toFixed(4),
  };
}

export function injectBaseCss({ transparent = false } = {}) {
  const s = document.createElement('style');
  s.textContent = `
    *, *::before, *::after { box-sizing: border-box; }
    html, body, #stage {
      width: 1920px; height: 1080px; margin: 0; padding: 0; overflow: hidden;
      background: ${transparent ? 'transparent' : PAL.paper} !important;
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

export function el(tag, attrs = {}, parent = null) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === 'style') Object.assign(node.style, v);
    else if (k === 'text') node.textContent = v;
    else if (k === 'html') node.innerHTML = v;
    else if (k === 'className') node.className = v;
    else node.setAttribute(k, v);
  }
  if (parent) parent.appendChild(node);
  return node;
}

export function svgEl(tag, attrs = {}, parent = null) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === 'style') Object.assign(node.style, v);
    else if (k === 'text') node.textContent = v;
    else node.setAttribute(k, String(v));
  }
  if (parent) parent.appendChild(node);
  return node;
}

export function popStyle(node, t, t0, t1 = null, yOffset = 18) {
  const pIn = uiEase(seg(t, t0, t0 + 0.35));
  const pOut = t1 != null ? 1 - outCubic(seg(t, t1 - 0.25, t1)) : 1;
  const op = Math.min(pIn, pOut);
  node.style.opacity = op;
  node.style.transform = `translateY(${mix(yOffset, 0, pIn)}px) scale(${mix(0.96, 1, pIn)})`;
}
