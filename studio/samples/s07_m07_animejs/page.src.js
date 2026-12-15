// Sample s07 (M07 anime.js): e01-04 "Attempt one: check every cell". One paused anime.js timeline, built from the
// sample timeline (word times), seeked frame by frame: the pointer walk, the counter, the verdict, the sorted wave,
// and "order" struck out on "threw it away".
import { createTimeline, stagger } from 'animejs';
import { loadTimeline, register, seg, outCubic, inOutCubic, clamp, fmt } from '../kit/kit.js';
const VALUES = [3, 8, 12, 17, 21, 26, 30, 35, 41, 47, 52, 58, 63, 70, 77, 85];
const $ = (id) => document.getElementById(id);
window.studioReady = (async () => {
  const T = await loadTimeline(); const E = T.ev; const STEP = T.params.step;
  const ms = (s) => Math.round(s * 1000);
  const row = $('row');
  VALUES.forEach((v, i) => row.insertAdjacentHTML('beforeend', `<div class="cell" style="left:${i * 108}px"><span class="v">${v}</span><span class="idx">${i}</span></div>`));
  const cells = [...row.children];
  const st = { n: 0, items: 1000, checks: 1000, cam: 0 };
  const tl = createTimeline({ autoplay: false, defaults: { ease: 'outCubic' } });
  tl.add(['#t1', '#t2'], { opacity: [0, 1], translateY: [24, 0], duration: 500, delay: stagger(140) }, ms(E.title - 0.4));
  tl.add(cells, { opacity: [0, 1], translateY: [40, 0], duration: 450, delay: stagger(30) }, ms(E.title));
  tl.add('#ptr', { opacity: [0, 1], duration: 250 }, ms(E.walk - 0.5));
  tl.add('#cntWrap', { opacity: [0, 1], duration: 300 }, ms(E.walk - 0.4));
  for (let i = 0; i <= 12; i++) {
    const at = ms(E.walk + i * STEP);
    if (i) tl.add('#ptr', { translateX: i * 108, duration: ms(STEP * 0.7), ease: 'inOutCubic' }, at - ms(STEP * 0.7));
    tl.add(cells[i], { scale: [1, 1.14, 1], duration: 300 }, at);
    if (i < 12) tl.add(cells[i], { backgroundColor: '#DCD5C7', color: '#8C8577', borderColor: '#8C8577', duration: 200 }, at + 200);
    else tl.add(cells[i], { backgroundColor: '#2EC4B6', color: '#FFFFFF', duration: 250 }, at + 60);
    tl.add(st, { n: i + 1, duration: 120, ease: 'linear' }, at);
  }
  tl.add('#badge', { opacity: [0, 1], translateX: [40, 0], duration: 450 }, ms(E.unsorted - 0.5));
  tl.add('#badge', { opacity: 0, duration: 300 }, ms(E.thousand - 0.3));
  tl.add('#verdict', { opacity: [0, 1], translateY: [30, 0], duration: 450 }, ms(E.thousand - 0.2));
  tl.add(st, { checks: [1000, 1000], duration: 10 }, ms(E.thousand2));
  tl.add(st, { items: [1000, 1000000], checks: [1000, 1000000], duration: ms(E.million2 - E.million + 0.4), ease: 'inOutCubic' }, ms(E.million - 0.1));
  tl.add(['#cntWrap', '#verdict', '#ptr'], { opacity: 0, duration: 350 }, ms(E.notice - 0.3));
  // sorted: a wave of amber along the numbers, an arrow drawn under the row
  tl.add(cells.map((c) => c.querySelector('.v')), { color: ['#1B1F2A', '#E0A100', '#1B1F2A'], scale: [1, 1.25, 1], duration: 600, delay: stagger(70) }, ms(E.notice + 0.2));
  tl.add(cells, { backgroundColor: '#FFFBF2', color: '#1B1F2A', borderColor: '#1B1F2A', duration: 400 }, ms(E.notice));
  tl.add('#sortedTag', { opacity: [0, 1], translateY: [16, 0], duration: 400 }, ms(E.sorted2 - 0.2));
  tl.add('#sortedTag', { opacity: 0, duration: 300 }, ms(E.ignored - 0.1));
  tl.add(['#t1', '#t2', '#ignoredTag'], { opacity: 0, duration: 350 }, ms(E.threw - 0.75));
  tl.add('#ignoredTag', { opacity: [0, 1], translateY: [16, 0], duration: 400 }, ms(E.ignored + 0.2));
  tl.add('#phrase', { opacity: [0, 1], translateY: [30, 0], duration: 500 }, ms(E.order - 0.45));
  tl.add('#ord', { color: ['#1B1F2A', '#E0A100'], textShadow: ['0 0 0 rgba(245,183,49,0)', '0 0 34px rgba(245,183,49,.9)'], duration: 450 }, ms(E.order - 0.05));
  tl.add('#ord', { color: '#8C8577', textShadow: '0 0 0 rgba(245,183,49,0)', duration: 300 }, ms(E.threw + 0.3));
  tl.add(st, { cam: [0, 1], duration: ms(2.2), ease: 'inOutCubic' }, ms(E.threw - 0.6));
  const sp = $('sp'); const L = sp.getTotalLength(); sp.style.strokeDasharray = L;
  const ap = $('ap'); const AL = ap.getTotalLength(); ap.style.strokeDasharray = AL;
  ['#ptr', '#cntWrap', '#badge', '#verdict', '#sortedTag', '#ignoredTag', '#phrase', '#arrow', '#t1', '#t2'].forEach((s) => (document.querySelector(s).style.opacity = 0));
  function seek(t) {
    tl.seek(ms(t));
    $('count').textContent = Math.round(st.n);
    const items = Math.round(st.items), checks = Math.round(st.checks);
    $('vItems').textContent = items <= 1000 ? '1,000 pages' : `${fmt(items)} items`;
    $('vChecks').textContent = fmt(checks);
    const a = outCubic(seg(t, E.notice + 0.3, E.notice + 1.3));
    $('arrow').style.opacity = t < E.ignored ? a : Math.max(0.25, 1 - seg(t, E.ignored, E.ignored + 0.5) * 0.75);
    ap.style.strokeDashoffset = (1 - a) * AL; $('ah').style.opacity = seg(t, E.notice + 1.1, E.notice + 1.3);
    sp.style.strokeDashoffset = (1 - inOutCubic(seg(t, E.threw, E.threw + 0.35))) * L;
    const c = st.cam;   // a gentle push toward the struck-out phrase (camera key at 22 s in the script)
    $("cam").style.transform = `translate(${-c * 58}px, ${-c * 60}px) scale(${1 + c * 0.06})`;
  }
  register(T.duration, seek);
  await document.fonts.ready; seek(0); return true;
})().catch((e) => String(e && e.stack || e));
