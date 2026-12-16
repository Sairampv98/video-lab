"""Write NOTES.md and guide/make_images.sh for the browser-rendered catalogue tools from one data table, then build.

Usage: python -I tools/guide/browser_notes.py [tool ...] [--build]
Every tool here follows the same pipeline (a page with window.studio.seek(t), tools/make_browser_asset.py,
tools/capture.mjs), so the shared parts are written once; the facts that differ live in DATA.
The terminal picture comes from the real transcript guide/raw/render.txt; the still comes from the page's own render.
"""
import subprocess, sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[2]

COMMON_PRINCIPLE = ("**Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` "
                    "calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends "
                    "on how fast the browser is.")

DATA = {
 'animejs': dict(name='anime.js', ver='5.0.1', repo='https://github.com/juliangarnier/anime', vendor='anime', npm='animejs',
   lic='MIT (Julian Garnier)', group='2D motion (DOM/SVG tweens)', clip='linear_search.mp4', src='scene.src.js',
   title='Walk a pointer cell by cell with an anime.js timeline',
   summary='Attempt one of Episode 1 (linear search) as a paused anime.js timeline that is seeked frame by frame.',
   what='anime.js is a small JavaScript animation engine. You describe what changes (CSS properties, SVG attributes, numbers) and when, on a timeline; the library computes every in-between value.',
   how=['A timeline is a list of tweens, each with a start time, a duration and an easing. `createTimeline({autoplay: false})` builds it without starting it.',
        '`tl.seek(ms)` evaluates every tween at that time: before its start a tween holds its first value, after its end its last value, in between `from + (to - from) * ease(u)`.',
        'Because `seek` is a pure function of time, seeking frames in any order gives the same picture.'],
   scene='16 cells, a pointer that steps right every 0.45 s, a counter of checks and the red verdict "1,000,000 items? Up to 1,000,000 checks."',
   args='--stills 3.2,7.5', labels=['animejs-nogpu', 'animejs-swiftshader'],
   result='A 8 s clip of the linear search: the pointer checks 13 cells and finds 63; checked cells grey out.',
   caption='Attempt one - checked cells grey out and the counter climbs',
   went=['The first render took 1.2 to 1.5 s a frame: Chrome on the GPU path stalls when a DOM screenshot is read back. With `--disable-gpu` the same page renders at 0.06 s a frame (now the default for DOM pages).'],
   good='timelines with labels and stagger; tiny; seek is exact', bad='DOM screenshots need the GPU off; no 3D', types='pointer walks, counters, step tables, callouts'),
 'motion': dict(name='Motion', ver='15.0.2', repo='https://github.com/motiondivision/motion', vendor='motion', npm='motion',
   lic='MIT (Motion B.V.)', group='2D motion (DOM/SVG tweens)', clip='halving.mp4', src='scene.src.js',
   title='Halve a range with Motion springs and tweens',
   summary='The guess-the-number halving (100, 50, 25 ...) with Motion animations paused and driven by the frame clock.',
   what='Motion (formerly the vanilla core of Framer Motion) animates DOM, SVG and plain values with tweens or physical springs.',
   how=['`animate(element, keyframes, options)` returns controls; we pause them and set `controls.time = t` for each frame.',
        'A spring has no fixed duration: Motion solves `x\'\' = -k (x - target) - c x\'` ahead of time and samples it, so a seeked spring is still deterministic.',
        'Each answer shrinks the next bar to half; the question count is a separate number animation.'],
   scene='Bars for 100, 50, 25, 13, 7, 4, 2, 1 shrink one answer at a time, and the count "7 questions, always".',
   args='--stills 2.5,7.5', labels=['motion-nogpu'],
   result='An 8 s clip of the halving game: seven guesses, the bar halves each time.',
   caption='Each guess halves the live range',
   went=['Long labels wrapped at 1080p; fixed with `white-space: nowrap` and a measured width.'],
   good='springs, good defaults, controls API', bad='the paused-controls pattern is not documented as a renderer use', types='halving, range bars, springs on pointers'),
 'shifty': dict(name='Shifty', ver='3.0.9', repo='https://github.com/jeremyckahn/shifty', vendor='shifty', npm='shifty',
   lic='MIT (Jeremy Kahn)', group='2D motion (tween maths)', clip='double_the_data.mp4', src='scene.src.js',
   title='Double the data, add one step: pure interpolation with Shifty',
   summary='Shows that doubling n adds one halving step, using Shifty\'s pure interpolate() for every value.',
   what='Shifty is a tweening engine with a pure helper, `interpolate(from, to, position, easing)`, that returns the in-between value without any clock.',
   how=['A pure function of position needs no state: `interpolate({w: 100}, {w: 200}, 0.4, "easeInOutCubic")` always returns the same object.',
        'The scene computes each element\'s position from `t` alone, so frames can be rendered in any order.',
        'The item count grows tenfold per tick while the step count rises by about 3.3 per tick, one per doubling.'],
   scene='Items in the list count up to 1,000,000,000 while steps count up to 30, with a line chart on a log axis (each tick x10).',
   args='--stills 2,7.5', labels=['shifty-nogpu'],
   result='An 8 s clip: a billion items, 30 steps.',
   caption='Steps grow by one when the data doubles',
   went=['`Tweenable.seek()` on a paused tween kept a stale value at the end (stop(true) does nothing when not playing). Using `interpolate()` directly fixed it.',
         'Numbers overlapped at the bar ends; labels moved inside the bars.'],
   good='pure maths, tiny, any easing', bad='Tweenable state is awkward to seek', types='charts, growth curves, any value that should be a pure function of time'),
 'tweenjs': dict(name='TweenJS (CreateJS)', ver='1.0', repo='https://github.com/CreateJS/TweenJS', vendor='TweenJS', npm='(vendor build)',
   lic='MIT (gskinner.com)', group='2D canvas motion', clip='push_pop.mp4', src='scene.js',
   title='Push and pop plates on a canvas with TweenJS',
   summary='A stack of plates drawn on a canvas; TweenJS tweens are set to the frame time and the canvas is grabbed directly.',
   what='TweenJS is the tweening part of the CreateJS suite: chained tweens on any object\'s properties, built for canvas games.',
   how=['`Tween.get(plate, {paused: true}).to({y: 300}, 400, Ease.cubicOut)` records the change; `tween.setPosition(ms)` evaluates it.',
        'The page draws the plates to a 2D canvas each frame; capture reads `canvas.toDataURL` instead of a screenshot.',
        'Canvas reads are cheap on the GPU path, so canvas pages use the GPU (0.03 s a frame) and DOM pages do not.'],
   scene='Three plates pushed onto a stack, then popped from the top, with push and pop labels.',
   args='--grab canvas --stills 2.8,4.4,6.5', labels=['tweenjs-gpu', 'tweenjs-swiftshader'],
   result='A 7 s clip of push, push, push, pop.',
   caption='Last in, first out on a canvas',
   went=['The pop path crossed the "pop" label; the label now sits on the other side.'],
   good='mature, simple chaining, fast on canvas', bad='old API style; the CreateJS suite is in maintenance mode', types='many moving objects, stacks, queues'),
 'ola': dict(name='Ola', ver='1.2.2', repo='https://github.com/franciscop/ola', vendor='ola', npm='ola',
   lic='MIT (Francisco Presencia)', group='2D motion (smooth numbers)', clip='linear_vs_binary.mp4', src='scene.js',
   title='Race linear against binary search with smoothly changing numbers',
   summary='Two counters race: linear search checks climb to a million while binary search stops at 30. Ola smooths every number change.',
   what='Ola makes a number glide to its new value whenever you set it, with a smooth ease, using the clock to know how far along it is.',
   how=['Ola reads `performance.now()` itself, so on its own it would follow the wall clock and every render would differ.',
        '`tools/vclock.js` replaces `performance.now`, `Date`, `requestAnimationFrame` and `setTimeout` with a clock that only moves when the page seeks; Ola then behaves deterministically.',
        'Such pages are forward-only: to go back, capture reloads the page.'],
   scene='Two big counters, "check every item" against "halve each time", for n up to a billion.',
   args='--stills 3,7.9', labels=['ola-nogpu'],
   result='An 8 s clip where one counter runs away and the other stays small.',
   caption='The same question, two very different counts',
   went=['npm ships only `ola.min.js`, so the module import 404\'d; the page imports the readable `vendor/ola/ola.js` instead.',
         'Digits overlapped while rolling; fixed with tabular figures.'],
   good='one line per smooth number', bad='needs the fake clock; forward-only', types='counters, comparisons, scoreboards'),
 'konva': dict(name='Konva', ver='10.14.0', repo='https://github.com/konvajs/konva', vendor='konva', npm='konva',
   lic='MIT', group='2D canvas scene graph', clip='hash_hooks.mp4', src='scene.src.js',
   title='Hash names onto hooks with a Konva scene graph',
   summary='Episode 2\'s letter-sum recipe: names go through the hash box onto hooks 0 to 9, and ASHA collides with SAI. Konva shapes on a canvas, grabbed per frame.',
   what='Konva is a 2D canvas library with a scene graph: groups, shapes, text, hit detection and its own tween class.',
   how=['Shapes are objects in a tree; `layer.draw()` paints them to a canvas in order.',
        'Instead of Konva\'s own wall-clock tweens, each frame sets positions from `t` and calls `draw()` once.',
        'The canvas is read with `toDataURL` on the GPU path (0.03 s a frame).'],
   scene='Ten hooks 0 to 9 and a hash box; RAVI, DEV, MEERA, ANU and SAI land on their hooks; ASHA also sums to 29 and hangs below SAI (chaining).',
   args='--grab canvas --stills 3.0,7.5', labels=['konva-gpu', 'konva-swiftshader'],
   result='An 8.5 s clip ending on the first collision.',
   caption='A name becomes its own token - ASHA collides with SAI',
   went=['A flash on arrival hid the hook number; the flash now sits behind it.', 'A note overflowed the frame edge at 1080p; it was moved inside the safe area.'],
   good='scene graph, groups, fast canvas', bad='own tweens follow the wall clock (avoided)', types='hash tables, many labelled objects, physics-like stacking'),
 'affectui': dict(name='AffectUI', ver='main', repo='https://github.com/adfects/affectui', vendor='affectui', npm='(vendor source) + react 19.3.1',
   lic='MIT (Florian Hoeller)', group='Code walkthrough (React)', clip='code_trace.mp4', src='scene.src.jsx',
   title='Trace binary search code line by line with an AffectUI CodeBlock',
   summary='The binary search function with a highlight that follows the walk-through and live values of low, mid and high.',
   what='AffectUI is a React component library; its CodeBlock renders highlighted code. We use it as the code panel of the code beat.',
   how=['React renders the component tree for a given state; `flushSync` makes React finish rendering before the frame is grabbed.',
        'The state for frame `t` (highlighted line, variable values) is computed from `t` alone.',
        'esbuild bundles the JSX page (`--jsx=automatic`), so no React build tooling is needed.'],
   scene='Python `binary_search` on the left, low/mid/high values on the right, the three classic bugs pinned.',
   args='--stills 3.0,7.6', labels=['affectui-nogpu'],
   result='A 10.6 s clip of the code trace for find 63.',
   caption='The highlight follows the walk-through; values update beside the code',
   went=['Font ligatures turned `<=` into one glyph; ligatures are off for teaching code.', 'Label widths and the highlight theme were adjusted for 1080p.'],
   good='real React components; easy to restyle', bad='React adds weight; one render per frame', types='code beats, UI mock-ups'),
 'twojs': dict(name='Two.js', ver='0.8.26', repo='https://github.com/jonobr1/two.js', vendor='two.js', npm='two.js',
   lic='MIT (Jono Brandel)', group='2D vector', clip='two_stacks.mp4', src='scene.src.js',
   title='Evaluate 2 + 3 x 4 with two stacks drawn by Two.js',
   summary='Episode 3\'s two-stack calculator: numbers and operators stack and combine to 14.',
   what='Two.js is a renderer-agnostic 2D drawing API: the same scene renders to SVG, canvas or WebGL.',
   how=['Shapes are created once; each frame sets their translation, opacity and text from `t`, then calls `two.update()`.',
        'With the SVG renderer the output is crisp vector at any resolution; capture screenshots the page with the GPU off.'],
   scene='Two trays (numbers, operators), tiles dropping in as the expression is read, results combining.',
   args='--stills 3.6,6.8,9.5', labels=['twojs-nogpu'],
   result='A 10.5 s clip ending on 14.',
   caption='Two stacks: numbers and operators',
   went=['The multiplication sign rendered as the letter x; it now uses the real glyph from Inter.', 'A ghost of the previous expression stayed visible; it fades out now.'],
   good='one API for SVG and canvas; simple', bad='no built-in timeline', types='geometric diagrams, stacks, trees'),
 'lume': dict(name='Lume', ver='0.3.0-alpha.46', repo='https://github.com/lume/lume', vendor='lume', npm='lume',
   lic='MIT (LUME authors)', group='2.5D (CSS 3D cards)', clip='halve_3d.mp4', src='scene.src.js',
   title='Lift the live half of an array in 3D with Lume cards',
   summary='Binary search halving shown as HTML cards in 3D perspective: the dead half sinks, the live half lifts.',
   what='Lume provides custom HTML elements for 3D scenes (`lume-scene`, `lume-element3d`) that can render with CSS 3D transforms or WebGL.',
   how=['Each card is an HTML element placed in 3D with a CSS `matrix3d` transform; the browser composites it in perspective.',
        'Lume updates on animation frames, so the page runs on `tools/vclock.js` and seeks forward only.',
        'Cards are real HTML, so text is sharp and uses the channel fonts.'],
   scene='16 number cards on a table; each of three halvings sinks and dims the dead half until 63 lifts.',
   args='--stills 2.0,8.5', labels=['lume-nogpu'],
   result='A 9 s clip of three halvings in perspective, ending on 63.',
   caption='The dead half sinks and dims in 3D',
   went=['`classy-solid` 0.4.4 broke `@lume/element` and 0.4.3 broke lume; an npm override pins 0.4.3 for `@lume/element` only.',
         'The WebGL box version looked wrong; the CSS3D cards replaced it. Cards clipped through the floor until lifted by a small z offset.'],
   good='HTML text in 3D; no 3D engine', bad='alpha-stage library; dependency pin needed', types='timelines in depth, cards, 2.5D arrays'),
 'lottie-web': dict(name='lottie-web', ver='5.13.0', repo='https://github.com/airbnb/lottie-web', vendor='lottie-web', npm='lottie-web',
   lic='MIT (Airbnb / Bodymovin)', group='Vector animation files', clip='hash_machine.mp4', src='make_lottie.py',
   title='Generate a Lottie file in Python and play it frame by frame',
   summary='The hash machine of Episode 2 as a Lottie JSON written by a Python script and played by lottie-web.',
   what='Lottie is a JSON format for vector animation (layers, shapes, keyframes). lottie-web plays it in a browser; the same file plays in apps.',
   how=['A Lottie file lists layers; each property is either static or a list of keyframes with Bezier easing handles.',
        '`make_lottie.py` writes that JSON directly (no After Effects): shapes for the machine, text layers for names and hook numbers.',
        '`anim.goToAndStop(frame, true)` shows any frame exactly.'],
   scene='Names drop into the machine; the display shows the letter sum; the hook number comes out of the chute.',
   args='--stills 1.2,4.5,6.5', labels=['lottie-web-nogpu'],
   result='A 7 s clip of SAI, RAVI and ANU going through the machine.',
   caption='A generated Lottie: name in, hook number out',
   went=['Text layers were hidden behind their shape layer; in Lottie the first layer is on top, so text layers must come first.', 'The page used top-level await and was "not ready"; `studioReady` is now a promise set synchronously.'],
   good='portable files, small, crisp', bad='hand-writing the JSON is verbose', types='lower thirds, icons, reusable machines'),
 'motion-canvas': dict(name='Motion Canvas', ver='3.17.2', repo='https://github.com/motion-canvas/motion-canvas', vendor='motion-canvas', npm='@motion-canvas/core @motion-canvas/2d',
   lic='MIT', group='2D motion (code-first scenes)', clip='find63_mc.mp4', src='scene.src.tsx',
   title='Write the find-63 walk as a Motion Canvas scene and render it headless',
   summary='Motion Canvas scenes are TypeScript generators; we drive its player headless so every frame is seeked and grabbed.',
   what='Motion Canvas is a library for programmatic animation: a scene is a generator function that yields animations in order.',
   how=['A generator pauses at each `yield`; the player advances it frame by frame, so time is always counted in frames.',
        'We bundle the scene with esbuild and drive `PlaybackManager` and `Stage` ourselves instead of the editor, then read the stage canvas.',
        'Signals tie values together (a pointer\'s x follows an index), so the scene code reads like the algorithm.'],
   scene='16 cells, low, mid and high pointers, find 63 in four checks.',
   args='--grab canvas --stills 2.5,9.0', labels=['motion-canvas-gpu', 'motion-canvas-swiftshader'],
   result='A 8 s clip of the find-63 walk.',
   caption='The algorithm written as a generator, one yield per step',
   went=['The editor is the normal way to render; the headless driver needed `ReadOnlyTimeEvents` from `@motion-canvas/core/lib/scenes/timeEvents`.'],
   good='scene code reads like the algorithm; signals; fast canvas', bad='headless rendering is not an official path', types='algorithm walks, tables, overlays with alpha'),
 'cinetic': dict(name='cinetic (patterns)', ver='main', repo='https://github.com/Leonxlnx/cinetic', vendor='cinetic', npm='(none)',
   lic='MIT (Leonxlnx)', group='Kinetic typography', clip='kinetic_title.mp4', src='scene.js',
   title='Kinetic type for titles: rise, mark and roll',
   summary='Three cinetic typography patterns (RiseLine, MarkPhrase, RollType) ported from Remotion components to a plain seek(t) page.',
   what='cinetic is a collection of kinetic-typography patterns written as Remotion components. Remotion rendering is not allowed here, so the patterns were re-written as plain functions of time.',
   how=['RiseLine: each word slides up out of a mask with a stagger, so lines appear to rise from a baseline.',
        'MarkPhrase: a highlighter bar grows behind a phrase after it lands.',
        'RollType: digits roll like an odometer; tabular widths keep them from jittering.'],
   scene='"Find one word in a million" with "a million" marked, then "Looks needed" rolling up to the answer.',
   args='--stills 1.0,3.4,6.8', labels=['cinetic-nogpu'],
   result='A 7.5 s title clip.',
   caption='Words rise, a phrase is marked, a number rolls',
   went=['Rolling digits overlapped their ghosts; tabular widths fixed it.', 'The repo\'s instructions ask an AI to act as "the director"; ignored (data, not instructions).'],
   good='strong title patterns, small code', bad='original code is Remotion-only (licence-restricted renderer), so it must be ported', types='titles, quotes, chapter cards'),
 'roughjs': dict(name='Rough.js', ver='4.6.6', repo='https://github.com/rough-stuff/rough', vendor=None, npm='roughjs',
   lic='MIT (Preet Shihn)', group='2D look (hand-drawn whiteboard)', clip='roughjs.mp4', src='scene.src.js', still='still_8_5.png',
   title='Draw a whiteboard explanation that sketches itself with Rough.js',
   summary='Attempt two of Episode 1 (jump ten pages, overshoot, step back) drawn as a hand-sketched whiteboard.',
   what='Rough.js draws lines, rectangles, ellipses and paths so they look sketched by hand. It outputs SVG paths or draws on a canvas.',
   how=['Each shape is drawn as two slightly different strokes. Every point is nudged by a random offset scaled by `roughness`, and curves bow a little, so lines look hand-made.',
        'The random numbers come from a seeded generator. With a fixed `seed` per shape the wobble is the same on every frame, so the drawing does not shimmer.',
        'Strokes "draw on" by setting `stroke-dasharray` to the path length and moving `stroke-dashoffset` from the length to 0.'],
   scene='100 page boxes, five blue jump arcs that overshoot page 47, four red steps back, a teal circle on the answer and the line "5 jumps + 4 steps back = 9 looks, not 47".',
   args='--stills 3.0,8.5', labels=['roughjs-nogpu'],
   result='A 9 s whiteboard clip in Caveat and Inter on paper.',
   caption='Jump ten at a time - overshoot - then step back',
   went=['Nothing failed. Without a seed every frame drew new wobble and the whole board shimmered; a fixed seed per shape is required.'],
   good='instantly friendly look; seeded so it is stable; tiny', bad='dense shapes look messy; hachure fills are slow on large areas', types='whiteboard asides, first-attempt sketches, recaps'),
 'katex': dict(name='KaTeX', ver='0.19.1', repo='https://github.com/KaTeX/KaTeX', vendor=None, npm='katex',
   lic='MIT (Khan Academy and contributors); fonts in the package are OFL', group='Maths typesetting', clip='katex.mp4', src='scene.src.js', still='still_8_5.png',
   title='Typeset the log2 n bound with KaTeX, one line at a time',
   summary='The proof that halving needs about log2 n questions, typeset with KaTeX and revealed line by line.',
   what='KaTeX turns TeX maths into HTML and CSS. It does the layout itself, synchronously, so the formula is ready the moment the string is rendered.',
   how=['`katex.renderToString(tex)` parses the TeX into a tree, lays out boxes (fractions, superscripts, spacing) with TeX\'s own rules, and returns HTML spans with exact positions in em units.',
        'It needs its CSS and its own fonts (KaTeX_Main, KaTeX_Math and others), which ship with the package.',
        'Each line is a normal DOM element, so it can fade and rise like any other element; `\\colorbox` highlights the key term.'],
   scene='"after k answers: at least n/2^k options left", then 2^k >= n, then k >= log2 n highlighted, then n = 10^6 gives k = 20.',
   args='--stills 8.5', labels=['katex-nogpu'],
   result='A 9 s maths reveal on the paper palette.',
   caption='Each answer can rule out at most half - so k >= log2 n',
   went=['The thin space `\\;` came through as a literal semicolon after a shell edit lost one backslash; `\\quad`, checked in the bundle, fixed it.'],
   good='fast and synchronous; exact TeX layout; no browser maths engine needed', bad='no animation between formulas (use Manim for morphs)', types='inequalities, cost formulas, small proofs'),
 'd3motion': dict(name='d3 (data motion)', ver='7.9.2', repo='https://github.com/d3/d3', vendor=None, npm='d3',
   lic='ISC (Mike Bostock). The d3motion-pro reference repo has no licence file, so it was read as a design reference only.', group='Charts and data motion', clip='d3motion.mp4', src='scene.src.js', still='still_8_5.png',
   title='Draw n against log2 n and rescale the axis with d3',
   summary='A chart where the n line and the log2 n line draw on, then the y axis zooms so the slow-growing line can be read.',
   what='d3 is a set of small modules for data graphics: scales map data to pixels, shape generators turn points into SVG paths, and axes draw ticks.',
   how=['`d3.scaleLinear().domain([0, 1000]).range([920, 200])` is the function `y = 920 + (v - 0) * (200 - 920) / 1000`.',
        '`d3.line()` turns `[x, y]` points into an SVG path string. Drawing a growing slice of the points draws the line on.',
        'd3 transitions run on a wall-clock timer, so they are not used. Every value is computed from t, and the axis is redrawn each frame from the current domain.'],
   scene='Red "check every item: n" and blue "halve each time: log2 n". At 5.2 s the y domain shrinks from 1000 to 12 and the red line leaves the top.',
   args='--stills 4.0,8.5', labels=['d3motion-nogpu'],
   result='A 9 s chart clip on the paper palette with JetBrains Mono ticks.',
   caption='The n line leaves the chart while log2 n stays near 10',
   went=['SVG has no `font` attribute; fonts must be set with `style`. The lines also drew outside the plot until a clipPath was added.'],
   good='exact scales and axes; any chart type', bad='its own transitions are wall-clock; you drive time yourself', types='growth curves, comparisons, histograms of probes'),
 'shiki': dict(name='Shiki + shiki-magic-move', ver='4.6.1 / 1.4.0', repo='https://github.com/shikijs/shiki-magic-move', vendor=None, npm='shiki shiki-magic-move',
   lic='MIT (Anthony Fu and contributors)', group='Code on screen', clip='shiki.mp4', src='scene.src.js', still='still_5_5.png',
   title='Morph linear search into binary search with Shiki magic-move',
   summary='Python code that changes from a for loop into the binary search loop, tokens sliding to their new places.',
   what='Shiki colours code with the same TextMate grammars and themes as VS Code. shiki-magic-move matches the tokens of two versions of a file so the kept ones can move instead of being retyped.',
   how=['Shiki splits the code into tokens with a grammar and gives each token its theme colour.',
        '`syncTokenKeys(from, to)` diffs the two texts and gives matching tokens the same key.',
        'Our seek(t) places every token by its column times the character width: kept tokens slide from old to new position, removed ones fade out, new ones fade in. The package\'s own renderer uses CSS transitions (wall clock), so it is not used.'],
   scene='`def find(words, target)` with a for loop becomes the lo/hi/while version; the word "halving" lights up.',
   args='--stills 1.0,5.5', labels=['shiki-nogpu'],
   result='An 8 s code morph in the Vitesse Light theme with JetBrains Mono, ligatures off.',
   caption='Kept tokens slide - new ones fade in',
   went=['The first render spread tokens apart: the character width was measured before JetBrains Mono had loaded. `document.fonts.load()` before measuring fixed it.',
         'Ligatures turned `<=` into one glyph; they are off so beginners see the two characters they type.'],
   good='editor-exact colours; smooth code edits', bad='layout is ours (monospace grid); long lines need a smaller size', types='code reveals, refactors, before and after'),
 'theatre': dict(name='Theatre.js core', ver='0.7.2', repo='https://github.com/theatre-js/theatre', vendor=None, npm='@theatre/core',
   lic='Apache-2.0 for @theatre/core. Theatre Studio (the editor) is AGPL-3.0 and is not installed or shipped.', group='Keyframe timelines', clip='theatre.mp4', src='scene.src.js', still='still_5_5.png',
   title='Play hand-written keyframes with Theatre.js core',
   summary='Three plates pushed onto a stack and one popped, driven by Theatre.js keyframe JSON, with the keyframe lanes drawn under the stage.',
   what='Theatre.js is a keyframe animation library. Its editor (Studio) saves a project state as JSON; the core library plays that JSON in any page.',
   how=['A track is a list of keyframes: position (seconds), value, and bezier handles for the curve to the next keyframe.',
        'Between two keyframes the value is `left + (right - left) * bezier(u)`; with `connectedRight: false` it holds instead.',
        'We write the JSON ourselves with a small `kf()` helper. `sheet.sequence.position = t` then `obj.value` gives the values for that frame, synchronously.'],
   scene='Teal, blue and amber plates drop in turn, then the amber one lifts off and lands to the right under "pop()". Diamonds mark each keyframe and a red playhead moves.',
   args='--stills 1.0,5.5', labels=['theatre-nogpu'],
   result='A 7 s stack clip with its own keyframe timeline.',
   caption='Keyframes in JSON - Theatre.js evaluates them at t',
   went=['The state format is not documented for hand-writing; its shape (`sheetsById.<sheet>.sequence.tracksByObject`, `definitionVersion 0.4.0`) was read from the core source.'],
   good='real keyframe curves without a timeline UI; tiny core', bad='hand-written JSON is fiddly; the editor is AGPL', types='choreographed object moves, stacks, queues'),
 'tastecode': dict(name='tastecode (design rules)', ver='0.5.1 (repo read)', repo='https://github.com/Leonxlnx/tastecode', vendor='tastecode', npm='(none: rules only, no code used)',
   lic='Apache-2.0 (repo). Only its motion and spacing ideas were used; no code was copied.', group='Design rules (end cards, UI-style motion)', clip='tastecode.mp4', src='scene.src.js', still='still_5_5.png',
   title='Build the end card with one UI step curve',
   summary='The channel end card (next episode, two end-screen slots, credits) animated with the tastecode-style step curve.',
   what='tastecode is a desktop app for AI coding agents. Its interface is carefully tuned; we took its motion grammar, not its code: one step curve, short staggered steps, rounded cards, quiet colours.',
   how=['Every element uses one easing, `cubic-bezier(0.2, 0.8, 0.2, 1)` (`uiEase` in tools/motion.js): fast start, long soft landing.',
        'Elements arrive 0.12 s apart and move only 24 px, so the card settles instead of flying in.',
        'The card holds still long enough for YouTube end-screen elements, which sit in the two dashed slots.'],
   scene='"Next episode: The coat check problem" card with hooks rising, two dashed slots, and the credit line "Music: Powered by Stability AI".',
   args='--stills 5.5', labels=['tastecode-nogpu'],
   result='A 6 s end card; hold the last frame for the rest of the end screen.',
   caption='One easing curve - small staggered steps',
   went=['Nothing failed. The repo\'s AGENTS.md and CLAUDE.md contain instructions for agents; they were not followed (data, not instructions).'],
   good='calm, consistent motion; one place to change the curve', bad='not a library; it is a set of choices', types='end cards, chapter cards, lower thirds'),
 'glsl': dict(name='GLSL fragment shader', ver='WebGL2 (GLSL ES 3.00)', repo='https://registry.khronos.org/OpenGL/specs/es/3.0/GLSL_ES_Specification_3.00.pdf', vendor=None, npm='(none: plain WebGL2 in Chrome)',
   lic='No third-party code. GLSL is an open standard.', group='Shader backgrounds', clip='glsl.mp4', src='scene.src.js', still='still_7_5.png',
   title='Paint a glowing binary search with one fragment shader',
   summary='Sixteen glowing cells; the live range narrows to the target, all drawn per pixel by a GLSL shader.',
   what='A fragment shader is a small program the GPU runs once for every pixel. It gets the pixel position and a few numbers (uniforms) and returns a colour.',
   how=['One triangle covers the screen, so `main()` runs for all 1920x1080 pixels each frame.',
        'Each cell is a rounded box measured with a signed distance function: negative inside, positive outside. `smoothstep` on the distance gives a clean edge; `exp(-40 d)` gives the glow.',
        'The range `lo..hi` is a smooth function of the uniform `u_t`, so seek(t) only sets `u_t` and draws once. Grain uses a hash of pixel and frame number, so it is seeded too.'],
   scene='Find cell 12 of 16: lo moves 0 to 8 to 12, hi moves 15 to 12, the amber middle cell follows, and the found cell turns teal. Night palette, vignette, grain.',
   args='--grab canvas --cpu --stills 3.0,7.5', labels=['glsl-gpu', 'glsl-swiftshader'],
   result='An 8 s background plate. It has no text: titles go on top in another layer.',
   caption='The live range narrows - the found cell turns teal',
   went=['The "found" colour first never appeared: its time test was `u_t - 5.5 >= 4.6`, which is past the clip. Fixed to `u_t >= 6.3`.',
         'Strong glow clipped to flat yellow; the glow on the middle cell was reduced.'],
   good='rich light for almost no cost on the GPU; one file', bad='hard to debug; text and layout belong elsewhere; slow on SwiftShader', types='backgrounds, glows, abstract transitions'),
 'p5': dict(name='p5.js', ver='2.4.0', repo='https://github.com/processing/p5.js', vendor=None, npm='p5',
   lic='LGPL-2.1 (Processing Foundation). Used unmodified from npm as a library, which LGPL allows; our sketch stays ours.', group='Creative coding (Canvas 2D)', clip='p5.mp4', src='scene.src.js', still='still_7_5.png',
   title='Hang eleven bags on ten hooks with p5.js',
   summary='The pigeonhole principle for Episode 2: eleven bags fly to ten hooks and the eleventh has to share.',
   what='p5.js is the JavaScript version of Processing: a friendly drawing API (`rect`, `arc`, `text`) over the Canvas 2D API.',
   how=['Instance mode (`new p5(sketch)`) keeps p5 out of the global scope; `noLoop()` stops its own animation loop.',
        'seek(t) stores t and calls `redraw()`, which runs `draw()` once. `randomSeed(7)` at the top of draw makes `random()` give the same numbers every frame.',
        'Each bag flies on an arc: position mixes from start to hook with an eased u, minus `sin(pi u) * 140` for the hop.'],
   scene='Hooks 0 to 9, eleven numbered bags, bag 11 lands under hook 7 and turns red; "pigeonhole principle" appears.',
   args='--grab canvas --cpu --stills 1.0,7.5', labels=['p5-gpu', 'p5-swiftshader'],
   result='An 8 s sketch clip on the paper palette.',
   caption='Eleven bags and ten hooks - one hook must hold two',
   went=['Two 404 requests show in the log (a missing favicon-style request); they do not affect the frames.'],
   good='quick to sketch; huge community; deterministic with randomSeed', bad='LGPL (fine as a library, keep it unmodified); 2D only here', types='quick explainers, counting arguments, simulations'),
 'finn-kurzgesagt': dict(name='finn-kurzgesagt look (our code)', ver='skill read 2026-12', repo='C:/Users/user/work/video-lab/skills/finn-kurzgesagt', vendor=None, npm='(none: plain Canvas 2D)',
   lic='Our code. The finn skill has no licence file, so it was a design reference only; its AI-generated plates were not used.', group='Styles (flat illustrated explainer)', clip='finn-kurzgesagt.mp4', src='scene.src.js', still='still_4_0.png',
   title='Zoom from one word to a million in the flat illustrated style',
   summary='A continuous log-space zoom from the word "zebra" out to 2,500 pages, in a deep-violet flat style with rim light and a cyan callout.',
   what='finn-kurzgesagt is an agent skill that recreates a famous flat illustrated explainer look. We kept its visual grammar and wrote our own engine.',
   how=['Camera scale uses `logLerp(260, 1.3, u)`: equal times give equal zoom ratios, so the zoom never seems to speed up or crawl.',
        'Every page is drawn only if it is on screen, and its detail (lines, rim light, shadow) fades with its size on screen (level of detail).',
        'Shapes are flat fills with a lighter top edge (rim light) and an offset dark copy (long soft shadow). The callout is drawn in screen space so it stays readable while the world zooms.'],
   scene='"YOUR WORD" leader on the zebra entry, pull back through its page to a 50 x 50 grid of pages while the counter runs 1 word to 1,000,000 words, then "Find yours in 20 looks."',
   args='--grab canvas --cpu --stills 0.5,4.0,8.5', labels=['finn-kurzgesagt-gpu', 'finn-kurzgesagt-swiftshader'],
   result='A 9 s zoom clip.',
   caption='One word - one page - 2,500 pages in one unbroken zoom',
   went=['SwiftShader (CPU) was far slower than the GPU here (1.7 s against 0.11 s a frame): thousands of rounded rectangles per frame.',
         'Canvas text first drew in a serif fallback; loading each font face with `document.fonts.load()` before the first frame fixed it.',
         'The skill demands AI image plates and edge-tts or ElevenLabs voices; none were used (rules: open models, Kokoro only).'],
   good='big sense of scale with simple shapes; no assets', bad='flat look needs a good illustrator eye; CPU rendering is slow', types='scale reveals, counts, cold opens'),
 'finn-vox-maps': dict(name='finn-vox-maps look (our code)', ver='skill read 2026-12', repo='C:/Users/user/work/video-lab/skills/finn-vox-maps', vendor=None, npm='d3 (already installed)',
   lic='Our code with d3 (ISC) and Natural Earth 1:110m countries (public domain). The skill has no licence; it was a design reference only. Esri tiles and Wikimedia photos were not used.', group='Styles (editorial map)', clip='finn-vox-maps.mp4', src='scene.src.js', still='still_8_5.png',
   title='Binary search on a paper atlas map',
   summary='Find one country among 177 by asking east or west, north or south: each answer greys out half the map.',
   what='finn-vox-maps recreates an editorial documentary map look. We used its "printed atlas" mode: ivory paper, fine borders, a red dashed line and a word-by-word caption.',
   how=['d3-geo projects longitude and latitude with the Natural Earth projection; `geoPath` turns each country polygon into an SVG path.',
        'Each question splits the remaining countries at the median centroid, which is a true halving, and keeps the side with the target.',
        'Paper grain is an SVG `feTurbulence` noise layer over everything. The caption darkens word by word as if synced to the voice.'],
   scene='"Find one country: 177 to choose from", four questions (east, south, east, north style splits) down to about 11 countries, then a red pin on Kenya.',
   args='--stills 2.0,8.5', labels=['finn-vox-maps-nogpu'],
   result='A 9 s map clip.',
   caption='Each question keeps half the map',
   went=['Natural Earth is public domain, not CC0. It is listed in ASSETS.md and raised as an open question.'],
   good='maps make halving visible; vector, sharp at any size', bad='needs care with small countries at 1:110m', types='geography asides, partitions, regions'),
 'finn-maps': dict(name='finn-maps look (our code)', ver='skill read 2026-12', repo='C:/Users/user/work/video-lab/skills/finn-maps', vendor=None, npm='three d3 (already installed)',
   lic='Our code with three.js (MIT), d3 (ISC) and Natural Earth land (public domain). The skill has no licence; design reference only. No Esri imagery.', group='Styles (3D globe)', clip='finn-maps.mp4', src='scene.src.js', still='still_8_5.png',
   title='Spin a 3D globe and narrow in on one city',
   summary='A three.js globe with glowing coastlines turns and dives to Nairobi while rings halve in size around it.',
   what='finn-maps builds vertical geography shorts around a spinning 3D globe. We kept the globe, glow and badge ideas, in 16:9.',
   how=['Natural Earth land is drawn with d3 into a 4096 x 2048 equirectangular canvas (ocean, land, glowing coast) and used as the sphere\'s texture.',
        'A city at (lon, lat) maps to the sphere point the texture puts it on; the globe turns by `-atan2(x, z)` so that point faces the camera.',
        'A back-side shader shell adds the atmosphere rim. Labels are projected to the screen and drawn in a 2D canvas over the WebGL frame.'],
   scene='Globe spins in a star field, dives toward East Africa; five rings, each half the radius of the last, close on NAIROBI 1.3 S 36.8 E.',
   args='--grab canvas --stills 2.0,8.5', labels=['finn-maps-gpu'],
   result='A 9 s globe clip.',
   caption='Rings halve around one point - a search narrowing on a globe',
   went=['Canvas text drew in a serif fallback in the first frames: the 2D canvas does not wait for web fonts. `document.fonts.load()` for each face before the first frame fixed it.',
         'The SwiftShader (CPU) pass was refused by the free-RAM guard (under 3 GB free: other programs were using the memory), so only the GPU timing is recorded.',
         'The skill tells the agent to use edge-tts or ElevenLabs voices and Esri tiles; none were used.'],
   good='strong opener; real geography from a tiny file', bad='1:110m coasts get soft when very close', types='openers, where-in-the-world asides'),
 'finn-fern-3d': dict(name='finn-fern-3d look (our code)', ver='skill read 2026-12', repo='C:/Users/user/work/video-lab/skills/finn-fern-3d', vendor=None, npm='three (already installed)',
   lic='Our code with three.js (MIT). The skill has no licence; design reference only. No satellite imagery or archival photos.', group='Styles (dark 3D cutaway documentary)', clip='finn-fern-3d.mp4', src='scene.src.js', still='still_8_5.png',
   title='Show the coat check room as a dark 3D cutaway with callout tags',
   summary='A slow dolly into a cut-away cloakroom: bags land on hooks 9, 0 and 1, each with a tag that shows the letter sum.',
   what='finn-fern-3d recreates a dark investigative 3D documentary look: cutaway buildings, glowing pill titles, tags pinned to 3D points.',
   how=['The room is boxes in three.js with a warm spot light (soft shadows) and a cool rim light, fog and ACES tone mapping.',
        'Callout tags are pinned to 3D points: `vector.project(camera)` gives the screen position every frame (worldToScreen).',
        'The WebGL frame is copied into a 2D canvas and the pill title, tags and vignette are drawn on top, so capture grabs one canvas.'],
   scene='"THE COAT CHECK PROBLEM" pill, then ASHA to hook 9 (1+19+8+1 = 29), RAVI to hook 0 (50), DEV to hook 1 (31), and the rule "sum of letters, remainder after dividing by 10".',
   args='--grab canvas --cpu --stills 1.0,8.5', labels=['finn-fern-3d-gpu', 'finn-fern-3d-swiftshader'],
   result='A 9 s cinematic cutaway.',
   caption='Each name goes straight to one hook',
   went=['The skill asks for night satellite imagery and archival photos from the web; not used (licences unclear).'],
   good='cinematic with simple geometry; tags stay locked to 3D points', bad='plain boxes need good light to look rich', types='rooms, machines, cutaways'),
}


def notes(t, d):
    how = '\n'.join(f'{i}. {x}' for i, x in enumerate([COMMON_PRINCIPLE] + d['how'], 1))
    went = '\n'.join(f'- {x}' for x in d['went'])
    npm = f"npm install --ignore-scripts {d['npm']}" if not d['npm'].startswith('(') else f"# {d['npm']}"
    clone = (f"git clone --depth 1 {d['repo']} vendor/{d['vendor']}   # read the source before running anything\n" if d.get('vendor')
             else "# source read in node_modules/ (or the skill folder) before use; no clone needed\n")
    return f"""---
title: {d['title']}
summary: {d['summary']}
tool: {d['name']} {d['ver']}
group: {d['group']}
licence: {d['lic']}
verdict: {d['good'][0].upper() + d['good'][1:]}. Weak spot: {d['bad']}.
hero: guide/img/still_annotated.png
clip: {d['clip']}
repo: {d['repo']}
---

## What it is

{d['what']}

## How it works from first principles

{how}

## Install

```bash
{clone}{npm}
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/{t}/{d['src']}` builds the scene and exposes `window.studio.seek(t)`: {d['scene']}

### 3. Render

```bash
python -I tools/make_browser_asset.py {t} {d['args']}
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

{d['result']}

![{d['caption']}](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: {', '.join(d['labels'])} -->
<!-- /timings -->

## What went wrong

{went}

## Licence

{d['lic']}. Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: {d['good']}.
- Weaknesses: {d['bad']}.
- Scene types: {d['types']}.
- Stage inputs and outputs: in `catalogue/{t}/{d['src']}` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/{t}/` and
  `catalogue/{t}/{d['clip']}`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
"""


MAKE = """#!/usr/bin/env bash
# Remake this guide's pictures from the real transcript and the page's own stills. Run from anywhere.
set -e; cd "$(dirname "$0")/../../.."
PY="${{PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}}"; C=catalogue/{t}/guide
$PY -I tools/guide/term.py $C/raw/render.txt $C/img/term_render.png "Render {name}" --mark "^RESULT=>Frames, seconds and mode" --mark "^MEASURE=>Wall time and peak RAM"
ffmpeg -v error -y -i "$C/raw/{still}" -vf "scale=1728:972,pad=1920:1080:96:16:color=0xF7F3EA,drawtext=fontfile=fonts/Inter-SemiBold.otf:text='{caption}':x=(w-tw)/2:y=1018:fontsize=38:fontcolor=0x1B1F2A" $C/img/still_annotated.png
$PY -I tools/guide/build_guide.py catalogue/{t}
"""


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    for t in (args or DATA):
        d = DATA[t]
        tdir = STUDIO / 'catalogue' / t
        (tdir / 'NOTES.md').write_text(notes(t, d), encoding='utf-8')
        raw = sorted((tdir / 'guide' / 'raw').glob('still_*.png'))
        still = d.get('still') or (raw[len(raw) // 2].name if raw else 'still.png')
        cap = d['caption'].replace(':', ' -').replace(',', '').replace("'", '')
        (tdir / 'guide' / 'img').mkdir(parents=True, exist_ok=True)
        (tdir / 'guide' / 'make_images.sh').write_text(MAKE.format(t=t, name=d['name'], still=still, caption=cap), encoding='utf-8')
        print('notes', t)
        if '--build' in sys.argv:
            r = subprocess.run(['bash', (tdir / 'guide' / 'make_images.sh').as_posix()], capture_output=True, text=True)
            print('  ', (r.stdout + r.stderr).strip().splitlines()[-1:] if (r.stdout + r.stderr).strip() else 'ok')


if __name__ == '__main__':
    main()
