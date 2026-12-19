import { loadSceneBundle, injectBaseCss, el, seg, uiEase, outCubic, mix, PAL } from '../common/kit.js';

injectBaseCss({ transparent: true });
const stage = document.getElementById('stage');
let bundle, titleCard, barLine;

window.studioReady = (async () => {
  bundle = await loadSceneBundle('e05-02');
  titleCard = el('div', { className: 'glass-card', style: { position: 'absolute', left: '96px', bottom: '84px', padding: '38px 52px', background: 'rgba(27, 31, 42, 0.92)', borderColor: '#FFD166', color: '#FFFBF2', minWidth: '1040px' },
    html: `<div style="font:700 24px Inter;color:#FFD166;letter-spacing:.14em">${bundle.params.subtitle || 'EPISODE 05 · LINKED LISTS'}</div>
      <div class="serif" style="font:900 72px Fraunces;margin-top:10px;line-height:1.05">${bundle.params.title || 'The train with no numbered slots'}</div>` }, stage);
  barLine = el('div', { style: { marginTop: '20px', height: '6px', width: '0%', borderRadius: '3px', background: '#2EC4B6' } }, titleCard);
  return true;
})();

window.studio = { duration: 10.1, fps: 30, seek(rawT) {
  const t = rawT - (bundle?.head || 0);
  const pIn = uiEase(seg(t, 0.1, 0.9));
  const pOut = 1 - outCubic(seg(t, 8.2, 9.0));
  titleCard.style.opacity = Math.min(pIn, pOut);
  titleCard.style.transform = `translateY(${mix(28, 0, pIn)}px)`;
  barLine.style.width = `${uiEase(seg(t, 1.5, 4.0)) * 100}%`;
} };
