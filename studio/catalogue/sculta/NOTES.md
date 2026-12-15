---
title: Model a hero prop as text with sculta, then turn it on a turntable
summary: The Episode 3 plate dispenser (a stack you can only take from the top) written in sculta's pipe language, built to a GLB with named parts, checked by its linter, and shown on a three.js turntable where the spring compresses and the top plate pops off.
tool: sculta (main, built from source) + three.js 0.187.0 turntable
group: 3D modelling (code-first props)
licence: sculta GPL-3.0-or-later, run as a tool only; the .sculta source and the .glb it makes are ours
verdict: Good for clean, simple hard-surface props an agent can edit as text, fast and tiny. Weak spot: no organic shapes and no materials beyond simple PBR, so it feeds Godot or three.js rather than replacing them.
hero: guide/img/two_renders.png
clip: turntable.mp4
repo: https://github.com/wrong-nebula/sculta
---

## What it is

sculta is a small headless 3D modelling engine written in Rust. You describe a model in its "pipe" language
(primitives chained with operations, like `cyl(...) | bevel(top_rim, ...) | mat(...)`), and `sculta eval` builds a
watertight mesh, checks it, and exports a GLB. It also renders a quick preview picture.

## How it works from first principles

1. **Primitives are meshes made from formulas.** `cyl(r, h, segs=64)` places 64 points on a circle at the bottom and
   the top and joins them with faces. `torus` and `pipe` work the same way with more circles.
2. **Operations change the mesh.** `bevel(top_rim, 0.025)` cuts the sharp top edge into small faces so light catches it.
   Selectors such as `top_rim` pick edges by meaning, not by index numbers that change when you edit the model.
3. **A helix is a list of points.** The spring is `tube([(0.40 cos(0.3 i), 0.40 sin(0.3 i), 0.125 + 0.0092 i) ...])`:
   points that turn around a circle while they climb, swept by a round tube.
4. **Named parts stay separate.** Each named part (`spring`, `platform`, `Plate_Square` ...) becomes its own node in
   the GLB, so a renderer can animate it by name: squash the spring, move the platform, pop the top plate.
5. **The linter checks the geometry.** It reports watertightness, holes and genus per part, and warns when two parts
   overlap in volume, which causes flicker and bad shadows.
6. **The turntable is a seek page.** The camera angle is `2 pi t / 8`, the spring's Z scale and the plate's height
   are functions of t, so `capture.mjs` can render any frame in any order.

## Install

```bash
git clone --depth 1 https://github.com/wrong-nebula/sculta vendor/sculta   # read the source first
# Build or run the Node wrapper as its README describes; no install scripts were run, no MCP server was set up.
```

The README also shows a `curl ... | sh` agent setup and an MCP server; neither was used.

## Steps

### 1. Write the model

`catalogue/sculta/plate_dispenser.sculta` (34 lines): steel base, glass tube, rim, helix spring, platform, four plates and
a square symbol on the top plate.

### 2. Build and check it

```bash
node vendor/sculta/bin/sculta.mjs eval --scene --out $STUDIO_OUT/sculta_check.glb \
  --render catalogue/sculta/guide/raw/sculta_iso.png --view iso catalogue/sculta/plate_dispenser.sculta
```

![sculta eval output: one line per part, then the lint warning](guide/img/term_build.png)

The linter warned that the rim and the tube overlap in volume. It is harmless in a turntable but should get a small
clearance before a close-up.

### 3. Render the turntable

```bash
python -I tools/measure.py --label sculta-turntable-gpu --frames 240 --res 1920x1080 -- \
  node tools/capture.mjs --page catalogue/sculta/turntable.html --grab canvas --out $STUDIO_OUT/sculta/turntable.mp4
```

![Turntable render transcript](guide/img/term_turntable.png)

## Result

![The same source file as sculta's own preview and as a PBR turntable](guide/img/two_renders.png)

![Turntable frame](guide/img/still_annotated.png)

![Nine frames across the turntable](guide/img/sheet.jpg)

## Measured here

<!-- timings: sculta-turntable-gpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| sculta-turntable-gpu | 240 | 12.4 s | 0.052 | 1260 MB | 2.71 GB |
<!-- /timings -->

sculta's build itself takes well under a second. The turntable is 240 frames at 0.032 s a frame of render time
(0.052 s a frame wall time including start-up), 1.26 GB peak RAM for Chrome and ffmpeg together.

## What went wrong

- The first turntable run failed: the output folder `$STUDIO_OUT/sculta` did not exist and ffmpeg cannot create it.
  Creating the folder fixed it.
- Lint warning `rim<->tube: parts volumetrically interpenetrate` (left as is; noted above).
- The repo's README, AGENTS.md and SKILL.md contain setup instructions for agents (curl install, MCP server). They
  were treated as data and not followed.

## Licence

sculta is GPL-3.0-or-later. It runs here as a tool, like Blender; the models it makes are not covered by its licence.
Our `.sculta` source, the GLB and the turntable page are ours. three.js is MIT.

## Verdict

- Strengths: text source an agent can edit and diff; named parts ready for animation; fast; tiny; a linter.
- Weaknesses: hard-surface only; simple materials; young project.
- Scene types: hero props for Godot scenes (stack dispenser, coat hooks, dictionary stand), product-style turntables.
- Stage inputs and outputs: in `plate_dispenser.sculta`; out `plate_dispenser.glb` (to Godot or three.js),
  `turntable.mp4`, timings in `catalogue/timings.jsonl`.
