/** @jsxImportSource @motion-canvas/2d/lib */
// Sample s05 (M05 Motion Canvas): e01-14 "search for 50, which is not there". A generator yields animations in order;
// every beat waits for its spoken word (until(t) with t from timeline.json), so picture follows the voice.
// Headless driver as in catalogue/motion-canvas: PlaybackManager + Stage, seek(t) replays the generator to that frame.
import { makeScene2D, Rect, Txt, Layout, Line } from '@motion-canvas/2d';
import { all, chain, createRef, createRefArray, waitFor, useTime, easeInOutCubic, easeOutBack, easeOutCubic, Vector2, Logger, PlaybackManager,
  PlaybackStatus, PlaybackState, Stage, SharedWebGLContext } from '@motion-canvas/core';
import { ReadOnlyTimeEvents } from '@motion-canvas/core/lib/scenes/timeEvents';
import { loadFonts } from '/tools/motion.js';
import { loadTimeline } from '../kit/kit.js';
const VALUES = [3, 8, 12, 17, 21, 26, 30, 35, 41, 47, 52, 58, 63, 70, 77, 85];
const CELL = 104, X0 = -7.5 * CELL, ROWY = -120;
const cx = (i: number) => X0 + i * CELL;
const PAL = { paper: '#F7F3EA', ink: '#1B1F2A', ink2: '#4A5262', cream: '#FFFBF2', low: '#3B82F6', high: '#EF4444', mid: '#F5B731', out: '#C9C3B6', found: '#2EC4B6', accent: '#8B5CF6' };
let E: any = {};
function* until(t: number) { const now = useTime(); if (t > now + 1e-3) yield* waitFor(t - now); }
const scene = makeScene2D(function* (view) {
  const cells = createRefArray<Rect>(), rows = createRefArray<Txt>();
  const title = createRef<Txt>(), bar = createRef<Rect>(), mid = createRef<Layout>(), lowP = createRef<Layout>(), highP = createRef<Layout>();
  const verdict = createRef<Txt>(), ghost = createRef<Rect>(), ins = createRef<Txt>(), table = createRef<Layout>();
  view.fill(PAL.paper);
  view.add(<Txt ref={title} x={-864} y={-430} offset={[-1, 0]} fontFamily="Inter" fontWeight={800} fontSize={68} fill={PAL.ink} text="find 50" opacity={0} />);
  view.add(<Layout y={ROWY}>{VALUES.map((v, i) =>
    <Rect ref={cells} x={cx(i)} width={92} height={92} radius={14} fill={PAL.cream} stroke={PAL.ink} lineWidth={4} scale={0}>
      <Txt fontFamily="Inter" fontWeight={800} fontSize={36} fill={PAL.ink} text={String(v)} />
      <Txt y={-74} fontFamily="JetBrains Mono" fontSize={24} fill={PAL.ink2} text={String(i)} />
    </Rect>)}</Layout>);
  view.add(<Rect ref={ghost} x={(cx(9) + cx(10)) / 2} y={ROWY - 260} width={92} height={92} radius={14} fill={'#FFFFFF00'} stroke={PAL.accent} lineWidth={5} lineDash={[14, 10]} opacity={0}>
    <Txt fontFamily="Inter" fontWeight={800} fontSize={36} fill={PAL.accent} text="50" /></Rect>);
  view.add(<Rect ref={bar} y={ROWY + 66} width={16 * CELL - 12} height={12} radius={6} fill={PAL.low} opacity={0} />);
  view.add(<Layout ref={mid} y={ROWY - 160} x={cx(7)} layout direction="column" alignItems="center" opacity={0}>
    <Txt fontFamily="Inter" fontWeight={800} fontSize={32} fill="#B07D10" text="mid" />
    <Line points={[[0, 0], [0, 36]]} stroke={PAL.mid} lineWidth={10} endArrow arrowSize={20} /></Layout>);
  const ptr = (ref: any, label: string, color: string, x: number) => <Layout ref={ref} y={ROWY + 130} x={x} layout direction="column" alignItems="center" opacity={0}>
    <Line points={[[0, 36], [0, 0]]} stroke={color} lineWidth={10} endArrow arrowSize={20} />
    <Txt fontFamily="Inter" fontWeight={800} fontSize={32} fill={color} text={label} /></Layout>;
  view.add(ptr(lowP, 'low', PAL.low, cx(0))); view.add(ptr(highP, 'high', PAL.high, cx(15)));
  view.add(<Layout ref={table} x={-560} y={210} layout direction="column" gap={4} opacity={0}>
    <Txt fontFamily="JetBrains Mono" fontWeight={700} fontSize={30} fill={PAL.ink2} text={'low  high  mid  a[mid]'.replace(/ /g, '\u00a0')} />
    {[0, 1, 2, 3].map(() => <Txt ref={rows} fontFamily="JetBrains Mono" fontSize={30} fill={PAL.ink} text="" />)}</Layout>);
  view.add(<Txt ref={verdict} x={380} y={250} fontFamily="Inter" fontWeight={800} fontSize={54} fill={PAL.high} text="low > high → not found" opacity={0} />);
  view.add(<Txt ref={ins} x={380} y={330} fontFamily="Inter" fontWeight={700} fontSize={44} fill={PAL.accent} text="50 would go at index 10" opacity={0} />);

  yield* all(title().opacity(1, 0.5), ...cells.map((c, i) => chain(waitFor(i * 0.03), c.scale(1, 0.45, easeOutBack))));
  yield* until(E.find - 0.2);
  yield* all(lowP().opacity(1, 0.3), highP().opacity(1, 0.3), bar().opacity(0.85, 0.3), table().opacity(1, 0.4));
  // [mid, new low, new high, 'vs'] from the real algorithm for 50
  const steps: [number, number, number, string][] = [[7, 8, 15, '< 50'], [11, 8, 10, '> 50'], [9, 10, 10, '< 50'], [10, 10, 9, '> 50']];
  let lo = 0, hi = 15;
  for (let k = 0; k < 4; k++) {
    const [m, nlo, nhi, vs] = steps[k];
    yield* until(E['s' + (k + 1)] - 0.1);
    yield* all(mid().x(cx(m), 0.5, easeInOutCubic), mid().opacity(1, 0.3), cells[m].fill(PAL.mid, 0.3),
      // non-breaking spaces: the text layout collapses runs of normal spaces, which broke the columns
      rows[k].text(`${String(lo).padStart(3)}  ${String(hi).padStart(4)}  ${String(m).padStart(3)}  ${String(VALUES[m]).padStart(6)}  ${vs}`.replace(/ /g, '\u00a0'), 0.4));
    yield* until(E['b' + (k + 1)] - 0.15);
    // when both pointers land on one cell, each arrow sits on its own half of it so the labels never overlap
    const same = nlo === nhi ? 46 : 0;
    yield* all(
      ...cells.map((c, i) => (i < nlo || i > nhi) && !(i < lo || i > hi) ? all(c.fill(PAL.out, 0.4), c.y(40, 0.4), c.opacity(0.5, 0.4)) : c.fill(PAL.cream, 0.4)),
      lowP().x(cx(nlo) - same, 0.5, easeInOutCubic), highP().x(cx(nhi) + same, 0.5, easeInOutCubic),
      bar().width(Math.max(0, (nhi - nlo + 1) * CELL - 12), 0.5, easeInOutCubic), bar().x((cx(nlo) + cx(Math.max(nlo, nhi))) / 2, 0.5, easeInOutCubic));
    lo = nlo; hi = nhi;
  }
  // low passes high: the two pointers swap sides with a small hop
  yield* until(E.passed - 0.2);
  yield* all(mid().opacity(0, 0.3), lowP().y(ROWY + 110, 0.25).to(ROWY + 130, 0.25), highP().y(ROWY + 150, 0.25).to(ROWY + 130, 0.25), bar().fill(PAL.high, 0.3));
  yield* until(E.empty - 0.2);
  yield* all(verdict().opacity(1, 0.4), verdict().scale(1.08, 0.2).to(1, 0.2), bar().width(0, 0.4));
  // bonus: low stopped at 10, where 50 belongs. Open a gap and drop a ghost cell in.
  yield* until(E.bonus - 0.1);
  yield* all(...cells.map((c, i) => all(c.opacity(1, 0.5), c.y(0, 0.5), c.fill(PAL.cream, 0.5))), verdict().opacity(0.35, 0.5));
  yield* until(E.insert - 0.6);
  yield* all(...cells.map((c, i) => c.x(cx(i) + (i >= 10 ? CELL / 2 : -CELL / 2), 0.6, easeInOutCubic)), lowP().x(cx(10) - CELL / 2, 0.6), highP().x(cx(9) - CELL / 2, 0.6), highP().opacity(0.3, 0.6),
    ghost().opacity(1, 0.3), ghost().y(ROWY, 0.7, easeOutBack), ins().opacity(1, 0.4));
  yield* waitFor(1.0);
});
const logger = new Logger(), playback = new PlaybackManager(), status = new PlaybackStatus(playback), size = new Vector2(1920, 1080);
const s = new scene.klass({ ...scene, name: 'find50', meta: scene.meta.clone(), logger, playback: status, size, resolutionScale: 1,
  timeEventsClass: ReadOnlyTimeEvents, sharedWebGLContext: new SharedWebGLContext(logger), experimentalFeatures: false } as any);
playback.setup([s]); playback.fps = 30;
const stage = new Stage();
stage.configure({ size, resolutionScale: 1, background: PAL.paper, colorSpace: 'srgb' });
document.getElementById('stage')!.appendChild(stage.finalBuffer);
async function seek(t: number) { const f = Math.round(t * 30); if (f < playback.frame) await playback.reset(); await playback.seek(f); await stage.render(playback.currentScene, playback.previousScene); }
(window as any).studioReady = (async () => {
  const T: any = await loadTimeline(); E = T.ev;
  await loadFonts();
  playback.state = PlaybackState.Rendering; await playback.recalculate(); await playback.reset();
  (window as any).studio = { duration: T.duration, fps: 30, seek, canvas: stage.finalBuffer };
  await seek(0); return true;
})();
