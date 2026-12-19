// vector.js: browser side of a vector_asset (see studio/VECTOR-SYNC.md, schemas/vector_asset.v1.json).
// The page loads the derived files (art.svg for VectorCraft, art.lottie.json for AniCraft) and refers to the art
// only by anchor ids (SVG id attributes / AniCraft layer names). The person edits the master in the editor and runs
// `vector_bridge.py sync`; the derived files change, the page does not.
//
//   import { loadVectorAsset, exportSvgFrame } from '/samples/kit/vector.js';
//   const asset = await loadVectorAsset('/assets/vector/demo_title/', host);   // host = a DOM element
//   asset.byId('book').setAttribute('opacity', ...);                            // vectorcraft anchors
//   asset.lottie.goToAndStop(frame, true);                                      // anicraft (window.lottie must be loaded)

async function json(url) {
  const r = await fetch(url, { cache: 'no-store' });
  if (!r.ok) throw new Error('vector asset: ' + url + ' ' + r.status);
  return r.json();
}

export async function loadVectorAsset(base, host) {
  if (!base.endsWith('/')) base += '/';
  const man = await json(base + 'asset.json');
  if (man.editor === 'vectorcraft') {
    const r = await fetch(base + (man.browser?.svg || 'art.svg'), { cache: 'no-store' });
    if (!r.ok) throw new Error('vector asset svg missing: ' + base);
    host.innerHTML = await r.text();
    const svg = host.querySelector('svg');
    const byId = (id) => {
      const el = svg && svg.querySelector('#' + (window.CSS && CSS.escape ? CSS.escape(id) : id));
      if (!el) throw new Error('anchor not in asset ' + man.id + ': ' + id);
      return el;
    };
    return { manifest: man, kind: 'svg', svg, byId, anchors: man.anchors || [] };
  }
  // anicraft: a Lottie played by lottie-web; anchors are layer names (lottie layer 'nm').
  if (!window.lottie) throw new Error('load lottie-web before loadVectorAsset (anicraft asset)');
  const path = base + (man.browser?.lottie || 'art.lottie.json');
  const lottie = window.lottie.loadAnimation({
    container: host, renderer: 'svg', loop: false, autoplay: false, path,
  });
  await new Promise((res) => { lottie.addEventListener('DOMLoaded', res); });
  return {
    manifest: man, kind: 'lottie', lottie, anchors: man.anchors || [],
    duration: lottie.getDuration(false), fps: lottie.frameRate, totalFrames: lottie.totalFrames,
    seek: (frame) => lottie.goToAndStop(frame, true),
  };
}

// Reverse-first handoff: take the live SVG of a page (computed styles inlined) so VectorCraft can open it.
export function exportSvgFrame(svgEl) {
  const PROPS = ['fill', 'stroke', 'stroke-width', 'stroke-dasharray', 'stroke-linecap', 'stroke-linejoin',
    'opacity', 'fill-opacity', 'stroke-opacity', 'font-family', 'font-size', 'font-weight', 'text-anchor',
    'display', 'visibility'];
  const clone = svgEl.cloneNode(true);
  const srcAll = [svgEl, ...svgEl.querySelectorAll('*')];
  const dstAll = [clone, ...clone.querySelectorAll('*')];
  srcAll.forEach((b, i) => {
    const a = dstAll[i];
    if (!a || a.nodeType !== 1) return;
    const cs = getComputedStyle(b);
    for (const k of PROPS) {
      const v = cs[k];
      if (v) a.setAttribute(k, v);
    }
  });
  return new XMLSerializer().serializeToString(clone);
}
