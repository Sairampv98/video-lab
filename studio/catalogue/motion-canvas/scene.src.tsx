/** @jsxImportSource @motion-canvas/2d/lib */
// Motion Canvas: Episode 1 "three questions find 63", written the Motion Canvas way: a generator function that
// yields animations in order (yield* node.prop(value, seconds)), with flex layout and signals.
// We do not use the Vite editor. Like the library's own Renderer.ts, we build a PlaybackManager and a Stage,
// then seek(t) = playback.seek(frame) + stage.render(): the generator is replayed up to that frame, which makes
// every frame a pure function of its number. Going backwards resets and replays from frame 0.
import { makeScene2D, Rect, Txt, Layout, Line } from '@motion-canvas/2d';
import { all, chain, createRef, createRefArray, waitFor, easeInOutCubic, easeOutBack, Vector2, Logger, PlaybackManager,
  PlaybackStatus, PlaybackState, Stage, SharedWebGLContext } from '@motion-canvas/core';
// not re-exported from the package root, so import it from its file (as Renderer.ts does)
import { ReadOnlyTimeEvents } from '@motion-canvas/core/lib/scenes/timeEvents';
import { loadFonts } from '/tools/motion.js';

const VALUES = [3, 8, 12, 17, 21, 26, 30, 35, 41, 47, 52, 58, 63, 70, 77, 85];
const CELL = 104, X0 = -7.5 * CELL;
const cx = (i: number) => X0 + i * CELL;
const PAL = { paper: '#F7F3EA', ink: '#1B1F2A', ink2: '#4A5262', cream: '#FFFBF2', low: '#3B82F6', high: '#EF4444', mid: '#F5B731', out: '#C9C3B6', found: '#2EC4B6' };

const scene = makeScene2D(function* (view) {
  const cells = createRefArray<Rect>();
  const bar = createRef<Rect>(), mid = createRef<Layout>(), q = createRef<Txt>(), title = createRef<Txt>();
  view.fill(PAL.paper);
  view.add(<Txt ref={title} y={-400} fontFamily="Inter" fontWeight={800} fontSize={64} fill={PAL.ink} text="Four looks find 63" opacity={0} />);
  view.add(<Layout y={0}>{VALUES.map((v, i) =>
    <Rect ref={cells} x={cx(i)} width={92} height={92} radius={14} fill={PAL.cream} stroke={PAL.ink} lineWidth={4} scale={0}>
      <Txt fontFamily="Inter" fontWeight={800} fontSize={36} fill={PAL.ink} text={String(v)} />
      <Txt y={78} fontFamily="JetBrains Mono" fontSize={22} fill={PAL.ink2} text={String(i)} />
    </Rect>)}</Layout>);
  view.add(<Rect ref={bar} y={120} x={0} width={16 * CELL - 12} height={14} radius={7} fill={PAL.low} opacity={0.85} />);
  view.add(<Layout ref={mid} y={-120} x={cx(7)} layout direction="column" alignItems="center" opacity={0}>
    <Txt fontFamily="Inter" fontWeight={800} fontSize={34} fill="#B07D10" text="mid" />
    <Line points={[[0, 0], [0, 40]]} stroke={PAL.mid} lineWidth={10} endArrow arrowSize={22} />
  </Layout>);
  view.add(<Txt ref={q} y={300} fontFamily="Inter" fontWeight={600} fontSize={42} fill={PAL.ink2} text="" />);

  yield* all(title().opacity(1, 0.5), ...cells.map((c, i) => chain(waitFor(i * 0.03), c.scale(1, 0.45, easeOutBack))));
  // [low, high, mid, question] for each comparison, from the real algorithm
  const steps: [number, number, number, string][] = [[0, 15, 7, 'Is 63 bigger than 35? Yes: drop 0 to 7'],
    [8, 15, 11, 'Bigger than 58? Yes: drop 8 to 11'], [12, 15, 13, 'Bigger than 70? No: drop 13 to 15'], [12, 12, 12, '63. Found in 4 looks, not 13']];
  for (const [lo, hi, m, text] of steps) {
    yield* all(mid().x(cx(m), 0.5, easeInOutCubic), mid().opacity(1, 0.3), cells[m].fill(PAL.mid, 0.3), q().text(text, 0.4));
    yield* waitFor(0.5);
    const [nlo, nhi] = m === 12 ? [12, 12] : VALUES[m] < 63 ? [m + 1, hi] : [lo, m - 1];
    yield* all(
      ...cells.map((c, i) => (i < nlo || i > nhi) ? all(c.fill(PAL.out, 0.4), c.y(36, 0.4), c.opacity(0.55, 0.4)) : c.fill(i === 12 && m === 12 ? PAL.found : PAL.cream, 0.4)),
      bar().width((nhi - nlo + 1) * CELL - 12, 0.5, easeInOutCubic), bar().x((cx(nlo) + cx(nhi)) / 2, 0.5, easeInOutCubic),
    );
  }
  yield* all(cells[12].scale(1.25, 0.4, easeOutBack), bar().fill(PAL.found, 0.4));
  yield* waitFor(0.8);
});

// ---- headless driver (mirrors core/src/app/Renderer.ts) ----
const logger = new Logger();
const playback = new PlaybackManager();
const status = new PlaybackStatus(playback);
const size = new Vector2(1920, 1080);
const s = new scene.klass({ ...scene, name: 'find63', meta: scene.meta.clone(), logger, playback: status, size, resolutionScale: 1,
  timeEventsClass: ReadOnlyTimeEvents, sharedWebGLContext: new SharedWebGLContext(logger), experimentalFeatures: false } as any);
playback.setup([s]);
playback.fps = 30;
const stage = new Stage();
stage.configure({ size, resolutionScale: 1, background: PAL.paper, colorSpace: 'srgb' });
document.getElementById('stage')!.appendChild(stage.finalBuffer);
async function seek(t: number) {
  const f = Math.round(t * 30);
  if (f < playback.frame) await playback.reset();
  await playback.seek(f);
  await stage.render(playback.currentScene, playback.previousScene);
}
(window as any).studioReady = (async () => {
  await loadFonts();
  playback.state = PlaybackState.Rendering;
  await playback.recalculate();          // runs the generator once to learn the duration
  await playback.reset();
  (window as any).studio = { duration: playback.duration / 30, fps: 30, seek, canvas: stage.finalBuffer };
  await seek(0);
  return true;
})();
