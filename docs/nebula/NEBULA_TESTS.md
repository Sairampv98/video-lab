# The nine wrong-nebula projects: built and tested on Linux, CPU only

Tested 19 Dec 2026 on a 4-core Ubuntu 24.04 cloud machine with no GPU (software Vulkan: Mesa lavapipe / SwiftShader),
the same constraint as the Ryzen 5 5600H laptop. Each project was built from its repo at the commit shown, then run on
our own material: the sheet3d characters and props, the Panchatantra title card, a coastal scene.

Timings are wall time with peak RAM. Pictures are in `img/`.

| Project | Commit | Licence | Built here | Tests | Verdict for video-lab |
|---|---|---|---|---|---|
| jolteon | 211fdc4 | MIT | Rust, 32 s, 1.9 MB binary | renders our GLBs in all 3 modes | **Optional:** fast stills, thumbnails, turntables. Not for animation |
| clipen | c9d92b1 | MIT or Apache-2.0 | Rust, 24 s, 1.4 MB | 3 examples + our title card | **Adopt** for titles, diagrams, SVG/PDF art |
| rootcause | 3c993c5 | MIT | Rust, 45 s, 3.1 MB | world, tree, Godot kit | **Adopt** for outdoor environments |
| loverocks | 2b0d00c | MIT | npm + Vite site | 49/49 unit tests; headless GLB export | **Adopt** for hero rocks and cliffs |
| nen-icons | f21fda9 | MIT | nothing to build | 512 SVGs parse; import into clipen | **Adopt** for the wrapper app's icons |
| BoneDry | d9e3474 | MIT | Rust (round 8) | loads and re-skins our GLB | **Later:** its IK does not drive our joints yet |
| tinyNeDO | 4add69b | Apache-2.0 | C++ Vulkan, 8 s | parity suite ALL PASSED on lavapipe | **Later:** physics runs on CPU, but no mesh export and the Godot addon is a stub |
| coevolution | 86a1dc2 | Apache-2.0 | Python venv | 180 passed, 29 skipped, 1 needs Blender | **Later / Colab:** picture-to-geometry needs GPU models |
| potemkin3D | bb8b003 | Apache-2.0 (code) | npm | 349 passed, 1 file needs a browser | **Later:** paints environments from pictures; generation is paid or needs a GPU |

## jolteon: headless renderer (Rust, CPU)

How it works: `jolteon render model.glb --mode realtime|fast|pt` writes a PNG and a report of what is in frame
(objects, fill, exposure, noise). `eval` takes a `.jolt` scene script; `eval-worker` keeps the renderer open for many
frames; there is an MCP server.

Tested on the cyclops, the girl (material-region build) and the cyclops with turban and mace:

| Job | Result |
|---|---|
| 768x768 realtime / fast / path traced 16 spp | 1.8 s / 1.3 s / 2.6 s, strict check failed on noise at 16 spp (passes at 64 spp) |
| 1920x1080 realtime, fast | 1.2 s, 1.1 s, 205 MB peak |
| 24-frame 1080p turntable | 4.5 s, 276 MB: about 0.15 s a frame (Godot with lavapipe: 0.36 to 0.45 s) |

Strengths: tiny, fast, deterministic (it prints a hash), no GPU needed, reads GLB, OBJ, STL, USD and .blend; a path
tracer for thumbnails; the frame report can catch a bad shot automatically.

Limits found:
- **Ignores vertex colours (COLOR_0).** Our characters' hands and the loverocks source mesh render white. Fix on our
  side: bake hands into the body texture, or export loverocks' baked LOD instead of the source mesh.
- **No skinning or animation playback.** I found no skin or joint code. Rigged characters render only in their rest
  pose, so Godot stays the renderer for anything that moves.
- GPU backends (Vulkan, Metal) need a `--features gpu` build; the CPU build is all we need.

Role: thumbnails, turntables of new models (a quick check after every sheet3d build), stills for the story channel's
cards. Bundle: one binary per OS.

![jolteon renders of sheet3d models](img/jolteon_sheet3d_models.jpg)

## clipen: 2D vector and CAD (Rust)

How it works: a small pipe language (`artboard`, shapes, booleans, `text`, `text_on_path`, gradients) evaluated to SVG,
PDF, AI, DXF and PNG; `trace` turns a PNG into Bezier paths; `lint` checks geometry; MCP server.

Tested: 3 bundled examples (0.2 to 1.0 s, under 20 MB), a 1920x1080 title card in Kalam with text on a curve (0.16 s),
tracing the long video's thumbnail (0.5 s, 206 KB SVG).

Strengths: fonts from any TTF (the missing "different fonts" piece from day one), exact and repeatable, CPU only,
outputs SVG that the VectorCraft bridge and the browser methods already take.

Limits found:
- **No complex-script shaping.** Devanagari came out with letters missing and no joined headline, so Hindi, Telugu or
  Kannada titles must stay in the browser (Chrome shapes them correctly).
- Static output only: motion comes from the browser methods or AniCraft.
- The language is its own (`curve_through`, not `bezier`): the LLM needs `clipen spec` in its context.

Role: titles, lower thirds, diagrams, maps' labels, thumbnails' text layer. Bundle: one binary.

![clipen title card](img/clipen_title_card.jpg)

## rootcause: procedural nature and worlds (Rust)

How it works: a pipe language for trees (100 researched species + 15 presets), terrain with erosion, rivers, roads,
ecosystems and 15 biome worlds; exports GLB, heightfields, instance lists and a physical sky, plus engine kits
(`init-kit godot4` writes a Godot addon with a world importer, impostor and sky shaders).

Tested: a `15_coastal_headland` world (1.4 s, 55 MB peak; 5.2 MB GLB, 2.2 MB instance list, lookdev sheet, Godot sky
shader), a banana tree (0.1 s), the Godot 4 kit.

Strengths: very fast, deterministic per seed, Godot-ready, CC0 textures.

Limits found:
- **The world GLB is terrain only.** Trees and shrubs come as an instance list for the engine to place; the Godot kit
  does that.
- **No Indian species** among the 100 (no jamun, mango, banyan, neem, coconut palm). Banana is the closest preset.
  For the story channel we need to add species profiles or model those trees in sculta.
- The lookdev sheet is a technical view, not a final shot.

Role: the environment stage for outdoor scenes. Bundle: one binary plus the Godot kit.

![rootcause coastal world](img/rootcause_coastal_headland.jpg)

## loverocks: procedural rocks (Rust to WebAssembly + three.js)

How it works: a browser studio. Rust builds the rock (fractures, weathering, moss) as WebAssembly; three.js shows it;
Export GLB bakes it; a CLI and MCP compare triangle budgets.

Tested: `npm test` 49/49 (16 s); the CLI budget curve (5 s); a production build; then a headless browser opening the
studio and pressing Export GLB (17 s, 13 MB GLB, 281k triangles).

Limits found:
- **The CLI cannot export a GLB.** Export lives in the browser UI; my headless click script
  (`scripts/loverocks_export_glb.mjs`, Playwright) does it.
- The default export is the full-detail source with vertex colours; choose an LOD for a baked, lighter GLB.
- Needs a Chromium build matching Playwright 1.65 (Chrome for Testing 159).

Role: hero rocks, cliffs and shoreline stones next to rootcause terrain. Bundle: the built static site plus the export
script, run in the bundled Chrome.

![loverocks studio and the exported rock](img/loverocks_studio_and_jolteon.jpg)

## nen-icons: icons for the wrapper app

256 icons in rounded and sharp styles (SVG), a catalogue with categories, a React component and motion CSS. All 512
files parse; they import into clipen. The catalogue covers what our app needs: timeline, keyframe, camera, armature,
IK/FK, render queue, waveform, export, sculpt tools, and a BoneDry icon. Role: the desktop app's buttons.

## BoneDry: rigging and animation (tested in round 8)

Loads our GLB and re-skins it with a cape. Limits from round 8: its IK and actuate did not move our ball joints, and
its export dropped our texture. Role later: physics-driven secondary motion once our joint names map to its rig.

## tinyNeDO: neural cloth, hair and soft-body physics

How it works: a small neural optimiser runs cloth, jelly, hair rods and rigid boxes on the GPU through WebGPU, Vulkan,
CUDA or Metal.

Tested: built the native Vulkan backend (after pinning its Vulkan-Headers submodule) and ran the parity suite on
lavapipe, the CPU Vulkan driver: **ALL PASSED**. Per simulation step on the CPU: 47 to 213 ms (cloth fold 47, jelly 61,
trampoline 86, torus knot 106, hair rods 139, sphere 213). For a 24 fps shot that is roughly 1 to 5 s of compute per
second of video, fine for an offline render.

Limits found:
- **No way to save the simulated mesh** (no OBJ, GLB or point-cache export). We would add one.
- **The Godot addon is a stub:** it uploads buffers and compiles the shader, but never steps the simulation or writes
  vertices back.
- The browser version needs WebGPU, which a CPU-only machine lacks.

Role later: capes, dhotis and hair, baked to a point cache and played in Godot. Needs our own exporter first.

## coevolution: multi-view paint to geometry

How it works: Python. From a blockout and painted views, it estimates depth and normals, segments parts (SAM 3), fuses
them (TSDF), sculpts the mesh (manifold3d), checks physics (MuJoCo) and bakes UVs (xatlas). `cli.py doctor` lists what
is available.

Tested: its 210 tests: 180 passed, 29 skipped (GPU or model files), 1 failed because Blender is not installed.
`doctor` reports the CPU path ready, but no torch, no MapAnything, no SAM 3 checkpoint, no Blender.

Limits: the steps that make it useful (metric depth, SAM 3) need torch models and realistically a GPU; generation
calls use fal.ai or OpenRouter keys (paid). Role later: on Colab, turning environment pictures into geometry.

## potemkin3D: environments painted from pictures

How it works: start from UV-mapped geometry, render clay views, have an image model paint each view, project the paint
back onto the mesh, then add relief and PBR maps; a WebGL walkthrough viewer.

Tested: 349 tests passed, 3 skipped; 1 test file needs a Playwright browser of another version.

Strengths: this is the closest match to your idea of making environments from pictures.

Limits: painting goes through fal.ai (paid) or a local ComfyUI or diffusers server (GPU). Opportunity: its "local"
provider is just an HTTP endpoint, so a tiny server could hand back pictures **you** make in your image model for each
clay view. That would make environments from your own pictures, with no paid API. Worth a test in phase 2.

## How they join the pipeline

```
script + cast  ->  sheet3d (characters, props)  ->  Godot scene  ->  Movie Maker frames  ->  join, mix, grade, captions, deliver
                    rootcause (terrain, trees) --^      ^
                    loverocks (rocks) ------------------|
                    tinyNeDO (cloth cache, later) ------|
clipen (titles, diagrams, SVG)  ->  browser methods / VectorCraft bridge  ->  join
jolteon  ->  turntable check after each model build, thumbnails
nen-icons  ->  the desktop app
```

## Bundling them in one desktop app

- Rust CLIs (jolteon, clipen, rootcause, BoneDry, sheet3d, sculpta, sculta) ship as one binary per OS in `tools/`,
  checked against `VERSIONS.lock.json` like the rest of the toolchain.
- Browser tools (loverocks, potemkin3D viewer) ship as built static sites, opened in the bundled Chrome for Testing.
- tinyNeDO ships its native Vulkan library once an exporter exists; coevolution stays a Colab notebook.
- GPL tools (sculta, Shotcut, ffmpeg, Blender) run as separate programs, never linked, with their licences and source
  links next to them.
- Shell: a Tauri app (MIT/Apache, Rust) with nen-icons, calling `tools/pipeline.py` so the app and the CLI do the same thing.

## Two more checked on 20 Dec: humanoit and gvrm

**humanoit** (azakhary/humanoit, commit 29ef3b4): a character editor for humans in the browser (three.js): body and
face sculpting, strand hair, garments, posing, and export of a rigged GLB or a GLB "animation rig" with clips.
- Ran here: `npm ci` in 7 s (225 MB), `npm run test:public` 265 passed, 9 skipped, 0 failed on a CPU, and the editor
  builds in 28 s and opens in Chrome.
- It stops at "Companion is required to open the editor". Companion downloads up to 186 MB of character files. Its
  catalogue (`services/character-catalog.mjs`) fetches them from Unreal Engine's dependency server: the MetaHuman body
  and head models, rig and DNA, under Epic's Unreal Engine licence. Humanoit's own MIT grant excludes models and data,
  and its docs say a version without Epic files would need a new base, rig and solver. Not open source, and
  accepting Epic's terms is SAI's call, so I did not download them.
- Humans only: the lion and the hare can't be made with it.
- Animation: one built-in Idle clip plus procedural variations; other motion is imported from a Mixamo FBX or GLB and
  retargeted. So it can't give BoneDry a library of clips.
- Worth keeping: its MIT retargeting code (`src/motion/external.js`, `retarget.js`, `retarget-pbik.js`) maps Mixamo
  and Unreal bone names onto a fitted rig. It could be borrowed for BoneDry if we find open motion files.
- An older body path uses Meta's Momentum Human Rig (Apache 2.0), not shipped in the repo.
- Verdict: not usable in the pipeline as it is.

**gvrm** (naruya/gvrm): an MIT file format (its Blender reader is GPL) for Gaussian-splat avatars on a VRM 1.0
skeleton, with readers for three.js, Babylon.js, PlayCanvas, Unity, Unreal, Blender and Omniverse. Motion comes from
Mixamo FBX or VRMA files. It makes no avatars, has no Godot reader, and had one commit and 24 stars when read
(README only, not installed). Verdict: not useful until the pipeline needs photo-real people.

**humanoit, a second look for faces, cloth and hair on a CPU (20 Dec, SAI's question).** What could sit next to
BoneDry without the Epic files:
- *Eyes:* `src/portrait/eye-motion.js` (about 100 lines, MIT, pure maths, seeded so it repeats exactly) makes glances,
  small eye movements, blinks, double blinks and pupil changes over time. It could drive our characters' eyes and
  blinks, but our sheet3d models have their eyes painted on and no eyelids, jaw or face shapes yet, so the models need
  those first.
- *Mouth:* its lip sync runs Epic's MetaHuman speech models through Python (`scripts/speech/metahuman.py`), so it is
  not usable. An open CPU route is our own word timings from Kokoro, or Rhubarb Lip Sync (MIT), driving a jaw bone or
  mouth shapes.
- *Expressions:* they are MetaHuman face-rig controls (263 channels, ARKit mapping), tied to Epic's face model.
- *Cloth:* its garment tools fit clothes to its own body; the cloth bake runs NeDO, which wants a GPU. BoneDry's cloth
  already drapes on a CPU.
- *Hair:* the AnyHair strand solver (Apache 2.0, WebAssembly) turns a hair mesh into strands. It is for human hair;
  our fur is painted. Perhaps later for a mane.
- *Anatomy:* the foot and toe dynamics need its private, licensed body inputs.

## kaminos (lyonsno/kaminos), built and tried on 20 Dec

A WebGPU workbench by Noah Lyons: motion, rigs and a "rest skeleton" editor in the browser, with UniMate
(text to motion for any skeleton) inside.
- Licence: the main repo has **no licence file** at its root, so its code can't be copied. `webgpu-inference-kit` and
  `models/unimate/package` are MIT. UniMate's weights are CC BY-NC 4.0 (non-commercial only), on Hugging Face (blocked
  here), and were made for an Apple M4 Max GPU.
- Built here: `npm install`, the workbench served and opened in Chrome. On a software GPU (SwiftShader) it loses the
  WebGPU device, so it will not run on SAI's laptop.
- Built with it: UniMate's MIT rig reader (`importRig`, `bfsOrder`, `canonicalizeRest`, `skeletonConditioning`) read
  our lion's GLB: 50 joints (its limit is 71), tree diameter 2.535 m, conditioning built in 127 ms. The rabbit stand-in
  was refused because it has no skin. So our sheet3d rigs are the kind it takes.
- Worth taking as ideas, written as our own code: a skeleton editor driven by small operations that an LLM can call
  (start from a template, change the structure, change proportions) and a table of body proportions per animal.
  `tools/bones.py` (step 12) is our version of the first idea.
- Verdict: not usable on a CPU or for videos that earn money; ideas only.
