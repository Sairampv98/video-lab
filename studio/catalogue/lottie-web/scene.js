// lottie-web: plays hash_machine.json (made by make_lottie.py) in the SVG renderer.
// Determinism: autoplay off; seek(t) calls goToAndStop(frame, true), which redraws that frame synchronously.
// studioReady is set synchronously (no top-level await), because the capture reads it right after page load.
import lottie from '/node_modules/lottie-web/build/player/esm/lottie.min.js';
import { loadFonts } from '/tools/motion.js';
window.studioReady = (async () => {
  const data = await (await fetch('./hash_machine.json')).json();
  await loadFonts();
  const anim = lottie.loadAnimation({ container: document.getElementById('stage'), renderer: 'svg', loop: false, autoplay: false, animationData: data });
  await new Promise((r) => anim.addEventListener('DOMLoaded', r));
  window.studio = { duration: data.op / data.fr, fps: data.fr, seek: (t) => anim.goToAndStop(Math.min(t * data.fr, data.op - 1), true) };
  return true;
})();
