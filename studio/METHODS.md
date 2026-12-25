# METHODS: ways to make a DSA explainer shot

Phase 1 of the studio. Each method below has a catalogue entry under `catalogue/<tool>/` (make script, asset, NOTES.md, guide).
The scripts (`scripts/ep01..03.scenes.json`) name one method per scene by its id (M01 to M18).

Timings are seconds per 1920x1080 frame, measured on this laptop (AMD Radeon iGPU, about 5 GB free RAM) by `tools/measure.py`.
They include capture and encoding, not only drawing. "CPU" means the same job with no GPU at all
(SwiftShader for browsers, Cairo for Manim, the software renderer for cpp-motion-guide). The cloud column is the
coordinator's round-2 run on a 4-core cloud CPU. Raw rows are in `catalogue/timings.jsonl`.

## How the methods fit together

```
 script stage        voice/music/SFX         models            previz              shading layer          render              edit + finish
 scripts/*.json  ->  Kokoro + Stable Audio -> Blender/three.js -> cpp-motion-guide -> looks/<name>/*.tres -> Godot plates  ->  Natron comp, overlays,
 (words, timing)     (wav + timing json)     /sculta -> .glb    or Godot editor      (swappable)            + 2D methods       ffmpeg mux + loudnorm
```

Every stage is one command that reads and writes files, takes paths from arguments or `studio.env`, and can run on the
laptop, on a Claude cloud session (4 CPU cores, no GPU), or (only where marked in COLAB-PLAN.md) on a free Colab T4.

## The methods

### M01. Godot 4.8 3D plates (main 3D method)
- What: the free MIT game engine renders the episode's GLB with a shot list, frame by frame, through Movie Maker mode
  (`--write-movie` with `--fixed-fps`, so the clock is the frame count and never wall time).
- Use for: every 3D beat. Arrays of cells, pointers, the dictionary, hooks and bags, the plate dispenser, hero shots.
- Command: `python -I catalogue/godot/render_shot.py --shot hero --look pretty --renderer forward_plus --to 216`
  (wraps `godot --path project --rendering-method forward_plus --write-movie out.avi --fixed-fps 24 --resolution 1920x1080 -- --shot hero --look pretty`).
- Options kept from the owner's round-2 project: `--shot`, `--look plain|pretty`, `--exposure`, `--ambient`, `--sun`,
  `--floor-y`, `--no-floor`; added `--pass beauty|alpha|depth`, `--from/--to`, `--shots`, `--glb`.
- Shading is a separate layer: `project/looks/<look>/look.json` plus `.tres` files. A new look is a new folder.
- Laptop timings (Radeon iGPU, 1080p, wall time with start-up and encode): Compatibility 0.106 s, Forward+ plain 0.083 to 0.089 s,
  Forward+ pretty 0.096 to 0.103 s a frame; the GPU itself needs only 7 to 23 ms a frame. Lossless PNG passes for the
  flagship (48-frame test): beauty 0.119, alpha 0.103, depth 0.113 s a frame. Peak RAM 0.3 to 0.73 GB.
- Strength: fastest good-looking 3D here, AgX tone mapping, soft shadows, SSAO, glow and DOF for free, low RAM, free camera in the editor.
- Weakness: Forward+ needs Vulkan (Radeon here; on a GPU-less cloud box only Compatibility through a software GL, see COLAB-PLAN).
  Text inside 3D must be meshes in the GLB or Label3D. Godot is MIT; no export templates needed for Movie Maker.
- Films from code (24 Dec): a real lens with motion blur (camera `focus_on`, `f_stop`, `motion_blur`), a meadow (environment `meadow`), rain
  (environment or scene `rain`), mist with shafts of sun, and a zoom through scales (`tools/zoom.py`). `tools/film.py` checks such a film:
  stills, before and after, the same frame twice, motion, the seam of a loop, sound.

### M02. Flagship: Godot plates + 2D overlay layer + Natron composite
- What: Godot writes lossless passes (beauty, alpha, depth as PNG sequences). A 2D tool writes titles, callouts,
  lower thirds and kinetic type as PNG with alpha. Natron (GPL node compositor, run as a tool) layers them, then adds grade,
  glow, vignette, grain, lens distortion and transitions. ffmpeg adds the mixed audio and encodes once at the end.
- Headless check (15 Dec 2026): **Friction 1.0.0 cannot render without its window** (its `main.cpp` has
  `isRenderer = false; // todo`; the only argument opens a project in the GUI). Friction stays a hand-design tool; the
  scripted overlays come from any seek page (M05, M07, M12) captured with `tools/capture.mjs --png-dir` as lossless RGBA PNG.
  **Natron works headless**: `catalogue/flagship/comp.py` builds the node graph in Python, saves a `.ntp`, and renders it
  with `NatronRenderer -w Write1`. The stable Natron 2.5.0 crashes on start on this laptop; the official RB-2.6 weekly
  build works. Natron costs 1.82 s a frame in its low-RAM mode (`nParallelRenders=1`, `noRenderThreads=4`, `maxRAMPercent=8`,
  1.5 GB peak; the default in `comp.py`) or 0.56 s a frame with defaults (4.2 GB peak, which left only 1.4 GB free).
  Friction is for designing overlays by hand only. Details in `catalogue/flagship/NOTES.md`.
- Rule: PNG or other lossless files between tools; only the final encode is lossy.
- Use for: the hero beats of each episode (title reveal, the "aha" halving shot, the origin story).

### M03. cpp-motion-guide (C++ previz and CPU style pass)
- What: a small C++ engine (MinGW build) that plays the same shot list with flat shading and writes guide, wire,
  ID and depth passes, plus a CPU "style pass" that inks and paints the frames.
- Use for: previz of every 3D scene before Godot, animatics, a paper-cut look.
- Strength: renders 300 frames in 6 to 8 s on the CPU; no GPU needed, so it runs on the cloud session.

### M04. three.js headless (toon)
- What: three.js scene in headless Chrome, seeked frame by frame; toon materials and outlines.
- Use for: quick 3D diagrams inside the browser pipeline (a 3D array next to 2D labels), model making and GLB export.
- Variants measured in this round: the sculta turntable (PBR, 0.032 s a frame of render), the finn-fern-3d dark cutaway
  (0.036 s) and the finn-maps globe (0.036 to 0.039 s), all with labels drawn in a 2D canvas over the WebGL frame.

### M05. Motion Canvas (TypeScript, code-first 2D)
- What: generator-based animation library (MIT). We drive its PlaybackManager and Stage headless, so each frame is seeked.
- Use for: step-by-step algorithm walks, code with highlights, tables that change, overlays with alpha for M02.

### M06. Manim Community (math animation, Cairo)
- What: Python library from 3Blue1Brown's work (MIT). Cairo renderer, CPU only.
- Use for: proofs and equations (log2 n, halving table), bracket and stack checks, number lines.
- Warning: first run after a font change rebuilds caches (139 s and 4.0 GB peak; 62 s and 3.2 GB after the font swap).
- Array walks on Linux (cloud batch 33): `samples/m06_binary_search/scene.py` reads its array, target, length and title from
  `params.json` (or the file in `PARAMS`), so one class serves any binary search: low, high and mid pointers, the compared
  half greyed out, a line saying why. On the cloud machine's CPU (Manim CE 0.19.2 in its own venv, `MANIM_PY`), 10 s took
  7.3 s at 960x540 24 fps and 12.3 s at 1920x1080 30 fps, start-up included: about 0.7 s and 1.2 s for each second of
  video. `tools/plan_timeline.py` and `tools/join.py` joined it to a Godot clip with a 0.5 s fade in 1.7 s.
  Use it when: the picture is flat diagrams that change step by step (arrays, pointers, trees, number lines) and the steps
  come from data; it needs no browser and no graphics card. Use Motion Canvas (M05) when a code panel or live preview matters,
  and Godot when the explainer needs 3D or characters. Render command: `$MANIM_PY -m manim render -r 960,540 --fps 24
  --media_dir OUT samples/m06_binary_search/scene.py BinarySearch`.

### M07. DOM/SVG tween pages (anime.js, Motion, Shifty, Ola)
- What: an HTML page exposes `window.studio.seek(t)`; tween libraries are driven by the frame clock, not by the wall clock
  (`tools/vclock.js` fakes time for libraries that read it). Captured by `tools/capture.mjs` through Chrome with GPU off.
- Use for: counters, pointer walks, step tables, charts, callouts. anime.js for timelines, Motion for springs, Shifty
  for pure interpolation, Ola for smoothly changing numbers.

### M08. Canvas scene graph (Konva, TweenJS)
- What: 2D canvas libraries; frames are read with `canvas.toDataURL`, so the GPU path is fast.
- Use for: many moving objects (bags flying to hooks, plates dropping), particle-like motion.

### M09. Two.js vector scenes
- Use for: clean geometric diagrams with one renderer API for SVG and canvas (two stacks, a hash machine).

### M10. Lume CSS3D (2.5D cards)
- Use for: cards in perspective (array cells lifting out, timelines in depth) without a 3D engine.

### M11. Lottie (generated JSON, played by lottie-web)
- What: `make_lottie.py` writes Lottie JSON from Python; lottie-web plays it in the page.
- Use for: reusable vector assets: lower thirds, icons, the hash machine; the same file plays on the web and in apps.

### M12. Kinetic type (cinetic patterns ported to seek(t))
- Use for: titles, chapter cards, quotes ("nine out of ten programmers"), word reveals timed to the voice.

### M13. Code trace (AffectUI CodeBlock in React; Shiki magic-move)
- Use for: the code beat of each episode: line highlight follows the walk-through, variables shown beside the code.
- Shiki magic-move is now measured (0.054 s a frame, `catalogue/shiki/`): editor-exact colours, and code that morphs from
  one version to the next (linear search into binary search) with kept tokens sliding to their new places.

### M14. Loops and GIFs (gifenc)
- Use for: community posts, README loops and the end screen; frame differencing keeps files small.

### M15. Whiteboard sketch (Rough.js on SVG, Excalidraw-style)
- Use for: the "naive attempts" beats the owner planned in Excalidraw: hand-drawn boxes, arrows, crossings-out.
- Status: measured (MIT): `catalogue/roughjs/`, 0.056 s a frame with the GPU off. A fixed seed per shape keeps the wobble still.

### M16. Blender EEVEE hero stills and Workbench previz
- Use for: thumbnails, the end card, very few hero frames, and Grease Pencil ink sketches. Measured here (`catalogue/blender/`):
  an EEVEE 1080p still with 32 samples renders in 21 s on the Radeon (24 s with start-up, 2.4 GB peak); Cycles on 4 CPU
  threads takes 77 s; Grease Pencil frames take 0.53 to 0.61 s each on EEVEE (2.1 GB peak). The round-2 cloud CPU did
  EEVEE at 7 to 10 s a frame. Workbench crashed after about 139 frames in round 2, so frames render in resumable pieces of 48.

### M17. Maps and globe (finn vox-maps / maps skills, Natural Earth data)
- Use for: the origin stories (Babylon, Philadelphia, IBM in New York, Munich, Sydney) and partition asides.
- Status: measured. Paper atlas map with d3-geo and Natural Earth 1:110m countries (`catalogue/finn-vox-maps/`, 0.063 s a
  frame with the GPU off) and a three.js globe (`catalogue/finn-maps/`, 0.036 to 0.039 s on the GPU). Natural Earth is public
  domain (not CC0, see ASSETS.md); the skills' Esri tiles are not used.

### M18. Generated b-roll (Wan 2.2 on a free Colab T4; finn-happywan prompts only)
- Use for: short atmospheric clips (a wedding counter, a canteen plate stack) if 3D is too slow to build.
- Status: prompts and storyboard only. Wan 2.2 is Apache-2.0. Never FLUX.1 dev; no paid HappyWan or Higgsfield calls.

## Audio stage (used by every method)
- Voice: Kokoro 82M ONNX (Apache-2.0), local, about 3x real time on the CPU, 600 MB. `tools/voice.py`.
- Music and SFX: Stable Audio 3 small (ONNX, fp16) on the CPU: 20 s of music in 21 s, but 3.8 GB peak. Run it alone, with 4.5 GB free.
  Credit "Powered by Stability AI" in the description and end card.
- Mix: `tools/mix.py`: voice at -14 LUFS integrated, music 18 to 20 LU under the voice with sidechain ducking, true peak -1 dBTP.

## Comparison table

| Id | Method | Licence | Best for | Laptop s/frame (GPU path) | CPU-only s/frame | Cloud 4-core s/frame (round 2) | Peak RAM | Headless, no clicks | Alpha out | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| M01 | Godot 4.8 Forward+ pretty | MIT | 3D hero and all 3D beats | 0.096 to 0.103 (GPU 23 ms) | n/a (needs Vulkan) | 0.48 | 0.73 GB | yes | yes (`--pass alpha`) | measured |
| M01 | Godot 4.8 Forward+ plain | MIT | 3D, fast drafts | 0.083 to 0.089 (GPU 8 ms) | n/a | 0.12 | 0.65 GB | yes | yes | measured |
| M01 | Godot 4.8 Compatibility | MIT | 3D on weak or no GPU | 0.106 to 0.107 (GPU 7 ms) | software GL, see COLAB-PLAN | 0.08 | 0.30 GB | yes | yes | measured |
| M02 | Godot + overlays + Natron | MIT + GPL tools | flagship hero beats | Godot PNG 0.11 + overlay 0.06 + Natron 1.82 (low-RAM) or 0.56 (fast) = 2.0 or 0.73 | Natron is CPU only | n/a | Natron 1.5 GB low-RAM, 4.2 GB fast | Natron yes; Friction no | yes | measured (48-frame test) |
| M03 | cpp-motion-guide | MIT | previz, animatic, paper style | 0.019 (D3D11) | 0.026 guide, 0.13 depth, 0.42 style pass | n/a | 0.5 to 0.9 GB | yes | ID pass | measured |
| M04 | three.js toon | MIT | browser 3D diagrams | 0.035 to 0.044 | 0.206 | 0.13 (three.js) | 1.1 to 1.7 GB | yes | yes | measured |
| M05 | Motion Canvas | MIT | algorithm walks, code | 0.035 | 0.123 | n/a | 1.3 GB | yes (our driver) | yes | measured |
| M06 | Manim CE (Cairo) | MIT | equations, proofs, array walks | n/a | 0.037 to 0.058 warm (0.21 cold); Linux cloud 0.03 a frame at 540p24, 0.04 at 1080p30 (batch 33) | n/a | 0.6 GB warm, 3.2 to 4.0 GB cold | yes | yes (`-t`) | measured |
| M07 | anime.js / Motion / Shifty / Ola on DOM | MIT | counters, walks, callouts | 0.053 to 0.066 (Chrome, GPU off) | 0.188 (SwiftShader) | n/a | 1.0 GB | yes | yes (transparent page) | measured |
| M08 | Konva / TweenJS canvas | MIT (Konva: check) | many moving objects | 0.031 to 0.032 | 0.098 to 0.109 | n/a | 1.0 to 1.2 GB | yes | yes | measured |
| M09 | Two.js | MIT | geometric diagrams | 0.056 | not run | n/a | 1.0 GB | yes | yes | measured |
| M10 | Lume CSS3D | MIT | 2.5D cards | 0.088 | not run | n/a | 1.1 GB | yes | yes | measured |
| M11 | Lottie (lottie-web) | MIT | reusable vector assets | 0.066 | not run | n/a | 1.0 GB | yes | yes | measured |
| M12 | Kinetic type (cinetic port) | MIT | titles, quotes | 0.065 | not run | n/a | 1.0 GB | yes | yes | measured |
| M13 | Code trace (AffectUI, React; Shiki magic-move) | MIT | code beats | 0.052 to 0.054 | not run | n/a | 1.0 GB | yes | yes | measured |
| M14 | gifenc loops | MIT | GIFs, social loops | 1.6 s per 96-frame GIF | same | n/a | 0.3 GB | yes | 1-bit | measured |
| M15 | Rough.js whiteboard | MIT | naive-attempt sketches | 0.056 (Chrome, GPU off) | same (CPU path) | n/a | 1.0 GB | yes | yes | measured |
| M16 | Blender EEVEE / Cycles / Grease Pencil | GPL tool | thumbnails, end card, ink sketches | still 24 s (EEVEE 32 samples); Grease Pencil 0.59 to 0.61 | Cycles still 80 s (4 threads) | EEVEE 7 to 10; Workbench 0.83 | 2.1 to 2.4 GB | yes (`-b`) | yes | measured |
| M17 | Maps (Natural Earth + d3-geo; three.js globe) | PD data, ISC/MIT code | origin-story locations | 0.063 paper map (GPU off), 0.036 to 0.039 globe | map: same; globe not run (RAM guard) | n/a | 1.0 to 1.7 GB | yes | yes | measured |
| M18 | Wan 2.2 b-roll on Colab T4 | Apache-2.0 | atmosphere clips | n/a | n/a | T4 only | T4 | notebook cells | no | prompts only |

Notes on the table:
- Browser pages with DOM or SVG are 20 times faster with the GPU off (0.06 s against 1.2 s per frame): Chrome's GPU
  screenshot path stalls on read-back. Canvas pages are fastest with the GPU on and `toDataURL`. `tools/capture.mjs` picks this by default.
- Godot's GPU time is only 7 to 23 ms per frame; most of the wall time is the MJPEG encoder and start-up. PNG output
  (needed for alpha and lossless handoff) is slower; see `catalogue/godot/NOTES.md`.
- The laptop Godot numbers are faster than the cloud CPU numbers for Forward+ pretty (0.10 against 0.48) because the
  Radeon does the shading; Compatibility is slightly slower here than on the cloud box because the frame is read back over OpenGL.

## Supporting tools measured in phase 1

These are not methods of their own: each one plugs into a method above as a layer or a variant. All were rendered here at
1920x1080 through the same seek-and-capture path; numbers are seconds per frame with capture and encode.

| Tool | Licence | Plugs into | What it adds | Laptop s/frame | CPU-only s/frame | Catalogue |
|---|---|---|---|---|---|---|
| KaTeX 0.19.1 | MIT, OFL fonts | M06, M07 | exact TeX layout for static formulas, revealed line by line | 0.053 (GPU off) | same | `katex/` |
| d3 7.9.2 | ISC | M07, M17 | scales, axes, line drawing for growth charts | 0.058 (GPU off) | same | `d3motion/` |
| Shiki 4.6.1 + magic-move 1.4.0 | MIT | M13 | editor colours, code morphs | 0.054 (GPU off) | same | `shiki/` |
| Theatre.js core 0.7.2 | Apache-2.0 (Studio is AGPL, not used) | M07, M08 | keyframe curves from JSON | 0.057 (GPU off) | same | `theatre/` |
| GLSL fragment shader | none (standard) | M02 backgrounds | glow, light sweeps, grain, per pixel | 0.042 to 0.054 | 0.181 (SwiftShader) | `glsl/` |
| p5.js 2.4.0 | LGPL-2.1, used unmodified | M08 | quick canvas sketches, seeded random | 0.026 | 0.107 to 0.114 | `p5/` |
| tastecode rules | Apache-2.0 repo, no code used | M12, end card | one step curve `cubic-bezier(0.2, 0.8, 0.2, 1)` | 0.054 (GPU off) | same | `tastecode/` |
| finn-kurzgesagt look (our code) | ours; skill has no licence | M08 | flat illustrated style, log-space zoom | 0.113 to 0.121 | 1.69 (SwiftShader) | `finn-kurzgesagt/` |
| finn-fern-3d look (our code) | ours | M04, M01 | dark cutaway, pill titles, 3D-pinned tags | 0.036 | not run | `finn-fern-3d/` |
| finn-vox-maps look (our code) | ours + Natural Earth (PD) | M17 | paper atlas map, word-by-word caption | 0.063 (GPU off) | same | `finn-vox-maps/` |
| finn-maps look (our code) | ours + Natural Earth (PD) | M17 | 3D globe with glowing coasts | 0.036 to 0.039 | not run (RAM guard) | `finn-maps/` |
| finn-happywan | skill has no licence; prompts only | M18 | prompt grammar for Wan 2.2 b-roll | not rendered | n/a | `finn-happywan/prompts.md` |
| sculta | GPL-3.0+, run as a tool | M01, M04 props | text-source hard-surface models, named parts, lint | build under 1 s; turntable 0.032 | n/a | `sculta/` |
| MoviePy 2.2.1 | MIT | edit stage | scripted cuts, cross-fades, lower thirds, audio in Python | n/a | 0.21 (CPU only, 1.7 GB) | `moviepy/` |

## Which method for which beat

| Beat type | First choice | Second choice |
|---|---|---|
| 3D object reveal, hero, camera move | M01 Godot pretty | M04 three.js toon |
| Flagship opening and title | M02 | M01 + M12 |
| Step-by-step algorithm walk | M05 Motion Canvas | M01 Godot with dimming cells |
| Naive attempt, crossed-out sketch | M15 Rough.js | M07 anime.js |
| Numbers that grow (checks, steps) | M07 Ola or anime.js | M05 |
| Proof, equation, log2 n | M06 Manim | KaTeX lines on M07 |
| Code walkthrough | M13 code trace | M05 code node |
| Origin story place | M17 maps | M12 type over M01 plate |
| Many flying objects | M08 Konva | M01 |
| Social loop | M14 | |
| Growth chart (n against log n) | d3 on M07 | M06 |
| Scale reveal (one word to a million) | finn-kurzgesagt look on M08 | M01 camera pull-back |
| Room or machine cutaway | M01 Godot | finn-fern-3d look on M04 |
| End card | tastecode rules on M12 | M07 |

## Going general: what is DSA-specific today

The studio will become a chat director for any video: it writes a script and a scenes.json, a router picks a
method per scene, and the stage scripts run. The pieces below already work for any subject. The list after them is
what still carries Episode 1 (binary search) content inside code, and what would make it general.

General now (files in, files out, no DSA content):
- `tools/voice.py`, `tools/sa_audio.py`, `tools/mix.py`: script scenes in, WAV out; SFX and music from job lists.
- `samples/run.py`: reads `samples/samples.json`; every sample's events, SFX cues and `params` are data there, and
  word anchors (`w:word#n`, `s:i`, `ev:name`) resolve against any voice-over. Writes `timeline.json` for the stage.
- `tools/capture.mjs`: any page that meets the seek contract (`window.studio`), frames or MP4 out.
- `catalogue/godot/render_shot.py` + `samples/godot_shot.py`: shots.json and hud.json in, PNG frames out. The scene
  file is a parameter (`Shot(..., glb=...)`, `--shots`); `ep01_binary_search.glb` is only the default.
- Natron comp (`comp.ntp`), `tools/guide/build_guide.py`, `samples/make_index.py`, `samples/serve.mjs`,
  `samples/kit/cinetic.js` (`riseLine`, `markPhrase`), `samples/kit/motion.js` (easing, springs, palette).

DSA-specific today, and the change that makes each general:

| Piece | What is hard-coded | To make it general |
|---|---|---|
| Sample pages (s04, s05, s07, s08, s09, s10, s12, s13, s14, s15) | array values, labels, card text and layout in `page.src.*`; only timing is in `params` | move text, values and colours into the scene's `params` (scenes.json) and keep the page as a template per beat type (array walk, card row, counter, code trace, map pin, kinetic line) |
| `s01`/`s02` `shot.py` (Godot shot builders) | the find-63 choreography: which cells, pointer moves, HUD lines | a beat schema (`{array, target, steps[], hud[]}`) read from params; the builder becomes `array_walk.py params.json -> shots.json + hud.json` |
| `ep01_binary_search.glb` | cells, pointers, book, number line | a small kit of named props per subject, or a GLB chosen per scene by the router |
| `s03` `film/film.cpp` + `make_events.py` | staircase of 100 columns, guess-50 story | events are already generated from the timeline; the film body would read a scene description instead of C++ constants (rebuild per scene costs about 10 s) |
| `s06` Manim `scene.py` | the halving tree and the log2 n lines | Manim scene classes per beat type that read a params JSON (`--params file`) |
| `s11` Lottie `make_anim.py` | book, chips and title words | already "timeline in, JSON out"; the props and words would come from params |
| `s16` Blender `stills.py` | title and end-card words | `--title`, `--subtitle` flags (the CLI already takes `--mode` and `--out`) |
| `s17` `make.py` | cuts from the s07 render | `--src`, `--from`, `--len` flags |
| `tools/script_build.py` | episode source format `scripts/src/epNN.py` | a scenes.json written by the director in the same shape |

Rule for new builders: content in data, a command line with files in and files out, no episode names in code.


## Join and finish (2026-12-16)

The layer that turns separate scene clips into one finished video. It is general: no stage assumes DSA content. Guide:
`guides/index.html` entry "Join and finish" (`catalogue/join-and-finish/NOTES.md`). Router data: `transitions.json`
(the 21 transition types with tier, ffmpeg name, default length and look) and `methods.json` (every picture method and
the join stages, with cost, RAM, handles and command). Both are generated or checked by tests (`tests/test_scenes_and_handles.py`).

Stages, each a script with files in and files out:

| Stage | Command | Measured here |
|---|---|---|
| Scene format | `tools/validate_scenes.py`, `tools/migrate_scenes.py`; schema `schemas/scenes.v1.json` | migrated 53 scenes, 19 spellings, 18 ambiguous |
| Plan | `tools/plan_timeline.py scenes --clips clips.json --out timeline.json` | 0.2 s for 22 scenes |
| Join | `tools/join.py timeline.json --out joined.mkv` | 57 s for 1848 frames at 1080p; 342 re-encoded |
| Cut sounds | `tools/sfx_cuts.py timeline.json --out DIR` | 0.6 s for 21 sounds |
| Mix | `tools/mix.py --timeline ... --voice-dir ... --stems ...` | -14.0 LUFS, -1.0 dBTP |
| Grade | `tools/grade.py in look.json out` | 0.41 s a frame (reel), about 650 MB |
| Captions | `tools/captions.py` | 22 cues, 6 chapters |
| Deliver | `tools/deliver.py` | 95 s for 61.6 s of 1080p |

**Transitions (closed list).** cut, fade, dissolve, slide-left/right/up/down, wipe-left/right/up/down, fadeblack,
fadewhite, hblur, whip, zoomblur, glitch, luma, flash, dip (with colour), match. A scene's `transition` is the join into
the next scene; the overlap belongs to the incoming scene and is clamped to 80 percent of the shorter clip.
`continues_into_next` means a match cut with no blend. Fifteen types use ffmpeg `xfade`; whip, zoomblur, glitch, luma,
flash and dip are numpy (cost per 1080p frame: whip 120 ms, zoomblur 386 ms, glitch 80 ms, luma 66 ms, flash 260 ms,
dip 42 ms). New scene fields: `handles_s`, `vo_lead_s`, `vo_trail_s`, `sfx_on_cut`.

**Handles: which methods can render true handles cheaply.** A handle is extra picture before the first or after the last
frame of a clip, used inside a blend. Without it the join holds the edge frame (`tools/handles.py`).
- Cheap: Godot (`render_shot.py --from/--to` renders any frame range), any page that meets the seek contract
  (`window.studio.seek(t)`, via `tools/capture.mjs`: Motion Canvas, anime.js, Konva, Two.js, three.js, KaTeX, d3), Manim
  (the animation can run longer than the shot), recorded footage (the handles already exist).
- Not cheap: Blender and the Natron flagship comp (a re-render of the whole shot per handle), and any method whose render
  is a fixed take (Lottie loops, a screen recording). Use a `cut`, `match` or a short `fade` after them, or accept the hold.

**Grade: numpy against Natron (benchmark, e01-01 plate, 26 frames at 1080p).** Full look without grain: SSIM 0.9992,
PSNR 45.3 dB, Delta E 2000 mean 0.47 (p95 0.86). Per node: grade only 0.29, plus bloom 0.46, plus overlay 0.46, plus
vignette 0.48. With grain on both: SSIM 0.9771, Delta E 1.65; Natron against Natron with another grain gives SSIM 0.9909
and 1.03, so the grain cannot match more than statistically. Speed: numpy 0.66 s a frame with PNG read and write
(0.41 s in the video path), 650 MB; Natron 1.87 s a frame in low-RAM mode (1.5 GB), 0.58 s in fast mode (3.2 GB).
Decision: numpy takes the grade (multiply, gamma), the overlay merge, the vignette and the bloom (a fitted blur of 5
scales); film grain is matched by size, correlation (0.49) and strength; Natron keeps Roto, Transform, the exact CImg
bloom and LensDistortion (not benchmarked, `lens_barrel` is unverified). Friction cannot render without its window, so
it is for work by hand only. Run the benchmark with `tools/bench_grade.py --out DIR` (Natron frames are needed first).

Guides for the hand tools: `catalogue/natron-by-hand/NOTES.md` and `catalogue/friction-by-hand/NOTES.md`.

**Editor timeline (2026-12-19).** A translation layer lets a person vet and edit a composition in an open-source
video editor before rendering, then translate it back for the recommended pipeline. `tools/editor_export.py` writes
the join-and-finish composition as a Shotcut project (`NAME.mlt`, MLT 7.43 XML: V1 one clip per scene, V2 overlay,
A1 voice with J/L cuts, A2 music, A3 sfx with overlap lanes; boundaries as `shotcut:markers` whose text is e.g.
`transition whip 0.4s direction=right`, `cut`, `outro fadeblack 1.0s`) plus a neutral `NAME.editor.json`
(`editor_timeline.v1`), and launches Shotcut on the project so the timeline is shown and edited in the real editor
(Playlist, V1/V2/A tracks, markers, player). The original video-lab context is embedded compressed in the tractor
property `shotcut:videolab_project` (Shotcut keeps only `shotcut:*` tractor properties when it saves a project;
chain-level `videolab:*` props survive as they are). After editing in Shotcut and saving, `tools/editor_import.py`
maps the saved timeline back: V1 clips -> scenes (ids, fields and trims restored; added clips become new scenes;
splits become `<id>_2`; gaps are closed and reported), markers -> transitions, A1 clips -> `vo_lead_s` / `vo_trail_s`
/ voice trims (a late start becomes `voice.delays`), A2/A3 clips -> music/sfx clips. It writes `scenes.v1.json`,
`clips.json`, `composition.json` and `import.report.json`; `tools/render_composition.py` runs the recommended
pipeline from `composition.json` (`validate_scenes -> plan_timeline -> voice prep -> join -> sfx_cuts -> mix -> grade
-> captions -> deliver`). `tools/mcp/shotcut_mcp.py` is a stdio MCP server (registered as `shotcut` in the Cline MCP
settings) that drives the Shotcut window: open, list/status, capture (PNG as an MCP image), activate (ALT-key trick),
click, drag, keys, save (Ctrl+S + file stat) and close. Measured here: the 22-scene reel (61.6 s) exports in 4.6 s
(sample timeline 1.4 s), imports unchanged with 0 changes in 0.4 s, Shotcut's `melt.exe` (7.43.0) parses the project
and renders 1080p frames with audio, and a project saved by Shotcut 26.11.15 itself (through the MCP: open, ctrl+s,
close) still translates back with 22/22 scenes kept and 0 changes. Shotcut portable sits in
`D:/video-studio-out/tools/shotcut-26.11.15/Shotcut/` (`SHOTCUT`, `MELT` in `studio.env`; zip sha256 matched the
published sums). Guide: `catalogue/editor-timeline/NOTES.md` (+ `guide/index.html`, `guide/guide.pdf`). Tests:
`tests/test_editor_bridge.py` (11 tests, 17 s, including a real melt render and a CLI export -> edit -> import ->
deliver run) and `tests/test_shotcut_mcp.py` (4 tests, 0.3 s; with `SHOTCUT_MCP_GUI=1` one live open/save/close round
trip through Shotcut). Limits: overlays on V2 and speed changes are reported, not rendered by the scene pipeline;
blended transition looks are applied by `join.py`, so Shotcut previews them as cuts with a marker.
