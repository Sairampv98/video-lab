// lottie-web plays anim.json (made by make_anim.py from timeline.json). autoplay off; seek(t) = goToAndStop(frame, true).
import lottie from '/node_modules/lottie-web/build/player/esm/lottie.min.js';
import { loadFonts } from '/tools/motion.js';
window.studioReady = (async () => {
  const data = await (await fetch('./anim.json')).json();
  await loadFonts();
  const anim = lottie.loadAnimation({ container: document.getElementById('stage'), renderer: 'svg', loop: false, autoplay: false, animationData: data });
  await new Promise((r) => anim.addEventListener('DOMLoaded', r));
  window.studio = { duration: data.op / data.fr, fps: data.fr, seek: (t) => anim.goToAndStop(Math.min(t * data.fr, data.op - 1), true) };
  return true;
})();
