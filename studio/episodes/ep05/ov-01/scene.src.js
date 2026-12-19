import { loadSceneBundle, injectBaseCss, el, seg, uiEase, outCubic, mix, PAL } from '../common/kit.js';

injectBaseCss({ transparent: true });
const stage = document.getElementById('stage');
let bundle, topPill, problemCard, solutionCard;

window.studioReady = (async () => {
  bundle = await loadSceneBundle('e05-01');
  topPill = el('div', { className: 'pill', text: 'PLATFORM 1 · O(1) vs O(n)', style: { position: 'absolute', right: '72px', top: '48px', fontSize: '22px' } }, stage);
  problemCard = el('div', { className: 'glass-card', style: { position: 'absolute', right: '72px', bottom: '72px', width: '580px', padding: '24px 30px' },
    html: `<div style="font:700 18px Inter;color:#D97706;letter-spacing:.08em">THE CHALLENGE</div>
      <div style="font:800 32px Inter;margin-top:6px">Insert Dining behind Engine?</div>
      <div style="font:600 22px Inter;color:${PAL.ink2};margin-top:8px">Without shifting every coach down the track.</div>` }, stage);
  solutionCard = el('div', { className: 'glass-card', style: { position: 'absolute', right: '72px', bottom: '72px', width: '610px', padding: '24px 30px', borderColor: '#0F766E', background: 'rgba(240, 253, 250, 0.95)' },
    html: `<div style="font:700 18px Inter;color:#0F766E;letter-spacing:.08em">POINTER REWIRE · O(1)</div>
      <div style="font:800 32px Inter;margin-top:6px">Uncouple 1 link -> Snap 2 couplings shut</div>
      <div style="font:600 22px Inter;color:#115E59;margin-top:8px">Zero coaches dragged. Memory order lives in links.</div>` }, stage);
  return true;
})();

window.studio = { duration: 51.8, fps: 30, seek(rawT) {
  const t = rawT - (bundle?.head || 0);
  topPill.style.opacity = uiEase(seg(t, 1.0, 1.8));
  const p1In = uiEase(seg(t, 15.0, 15.7));
  const p1Out = 1 - outCubic(seg(t, 28.5, 29.3));
  problemCard.style.opacity = Math.min(p1In, p1Out);
  problemCard.style.transform = `translateY(${mix(20, 0, p1In)}px)`;

  const p2In = uiEase(seg(t, 29.6, 30.4));
  const p2Out = 1 - outCubic(seg(t, 48.0, 49.0));
  solutionCard.style.opacity = Math.min(p2In, p2Out);
  solutionCard.style.transform = `translateY(${mix(20, 0, p2In)}px)`;
} };
