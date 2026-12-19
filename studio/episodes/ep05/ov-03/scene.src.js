import { loadSceneBundle, injectBaseCss, el, seg, uiEase, outCubic, mix, PAL } from '../common/kit.js';

injectBaseCss({ transparent: true });
const stage = document.getElementById('stage');
let bundle, topRowCards = [], footPill;

window.studioReady = (async () => {
  bundle = await loadSceneBundle('e05-03');
  const cardsInfo = [
    { t: 18.8, title: 'Undo History', sub: 'Branch & splice mid-edit chains in text/image tools', col: '#3B82F6', tag: 'EDIT TREE' },
    { t: 24.2, title: 'Playlist Drag', sub: 'Drop a track straight into position #3 cleanly', col: '#2EC4B6', tag: 'REORDER' },
    { t: 29.0, title: 'OS Free Blocks', sub: 'Link scattered open memory chunks as apps come & go', col: '#8B5CF6', tag: 'ALLOCATOR' },
  ];
  cardsInfo.forEach((c, idx) => {
    const node = el('div', { className: 'glass-card', style: { position: 'absolute', left: `${84 + idx * 590}px`, top: '54px', width: '550px', padding: '22px 28px', borderTop: `8px solid ${c.col}` },
      html: `<div style="font:700 17px Inter;color:${c.col};letter-spacing:.08em">${c.tag}</div>
        <div style="font:800 32px Inter;margin-top:6px">${c.title}</div>
        <div style="font:500 21px Inter;color:${PAL.ink2};margin-top:8px;line-height:1.35">${c.sub}</div>` }, stage);
    topRowCards.push({ node, t0: c.t });
  });

  footPill = el('div', { className: 'glass-card', style: { position: 'absolute', right: '72px', bottom: '64px', padding: '18px 28px', background: 'rgba(27,31,42,0.92)', color: '#FFFBF2', font: '700 24px Inter' },
    text: 'Goal: Insert anywhere without moving neighbors + grow without pre-reserving 1 giant block' }, stage);

  return true;
})();

window.studio = { duration: 58.2, fps: 30, seek(rawT) {
  const t = rawT - (bundle?.head || 0);
  const fadeAllOut = 1 - outCubic(seg(t, 35.0, 35.8));
  topRowCards.forEach((c) => {
    const pIn = uiEase(seg(t, c.t0, c.t0 + 0.65));
    c.node.style.opacity = Math.min(pIn, fadeAllOut);
    c.node.style.transform = `translateY(${mix(22, 0, pIn)}px)`;
  });
  const pf = uiEase(seg(t, 44.8, 45.8));
  const pfOut = 1 - outCubic(seg(t, 55.8, 56.8));
  footPill.style.opacity = Math.min(pf, pfOut);
} };
