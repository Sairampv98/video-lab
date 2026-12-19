import { loadSceneBundle, injectBaseCss, el, seg, uiEase, outCubic, mix, PAL } from '../common/kit.js';

injectBaseCss({ transparent: true });
const stage = document.getElementById('stage');
let bundle, rightCards = [], treePill, endCard;

window.studioReady = (async () => {
  bundle = await loadSceneBundle('e05-14');
  const apps = [
    { t: 6.5, title: 'Image Editor Undo', desc: 'Instant edit chain rewind & forward splice', col: '#3B82F6' },
    { t: 9.8, title: 'Git Commit History', desc: 'Each commit stores pointer to parent commit', col: '#8B5CF6' },
    { t: 13.5, title: 'LRU Cache (Ep 2 + Ep 5)', desc: 'Hash table + doubly-linked list -> O(1) promote', col: '#2EC4B6' },
  ];
  apps.forEach((a, i) => {
    const c = el('div', { className: 'glass-card', style: { position: 'absolute', left: '1220px', top: `${120 + i * 255}px`, width: '620px', padding: '28px 34px', borderLeft: `12px solid ${a.col}` },
      html: `<div style="font:800 32px Inter">${a.title}</div><div style="font:500 22px Inter;color:${PAL.ink2};margin-top:10px;line-height:1.4">${a.desc}</div>` }, stage);
    rightCards.push({ c, t0: a.t });
  });

  treePill = el('div', { className: 'glass-card', style: { position: 'absolute', left: '96px', top: '48px', padding: '20px 32px', background: 'rgba(27,31,42,0.92)', color: '#FFFBF2' },
    html: `<span style="font:700 20px Inter;color:#FFD166;letter-spacing:.1em;margin-right:16px">WHAT IF TWO LINKS PER NODE?</span><span style="font:800 28px Inter">1 track -> Railway switches -> Binary Trees!</span>` }, stage);

  endCard = el('div', { className: 'glass-card', style: { position: 'absolute', right: '72px', bottom: '68px', width: '780px', padding: '32px 38px', background: 'rgba(15, 20, 32, 0.94)', borderColor: '#FFD166', color: '#FFFBF2' },
    html: `<div style="font:700 18px Inter;color:#2EC4B6;letter-spacing:.12em">NEXT EPISODE · CHAPTER 06</div>
      <div class="serif" style="font:900 44px Fraunces;margin-top:6px">Trees & Recursion</div>
      <div style="font:500 20px Inter;color:#CBD5E1;margin-top:10px">When one coach gets both left and right outgoing switches, we climb off the straight track.</div>
      <div style="margin-top:20px;padding-top:16px;border-top:1px solid #334155;font:500 15px Inter;color:#94A3B8">
        Rendered locally: Godot 4.8 (MIT) · Manim · Kokoro · Rough.js · Shiki · d3-geo · Music & SFX procedural numpy/scipy
      </div>` }, stage);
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
  const pTreeOut = 1 - outCubic(seg(t, 44.2, 45.0));
  treePill.style.opacity = Math.min(pTree, pTreeOut);

  const pEnd = uiEase(seg(t, 45.0, 46.2));
  endCard.style.opacity = pEnd;
  endCard.style.transform = `translateY(${mix(24, 0, pEnd)}px)`;
} };
