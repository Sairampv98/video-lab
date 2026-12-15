---
title: Turn a previz into an equal Godot 4.8 scene with previz2godot
summary: One shot-spec JSON feeds both the cpp-motion-guide previz and a generated Godot scene (placement, timing, camera path, AnimationPlayer tracks, AnimationTree clips, Label3D text, a flythrough paths.json). A pixel check proves the two agree.
tool: tools/previz2godot (our code) + cpp-motion-guide + Godot 4.8 Forward+
group: 3D pipeline (previz to final)
licence: Our code; cpp-motion-guide MIT; Godot MIT
verdict: Works. The Godot scene matches the previz exactly (per-colour IoU 1.000 on 116 frames). Use it for every 3D shot: write a spec, check the previz, then build and render in Godot.
hero: guide/img/three_views.png
repo: (local) C:/Users/user/work/video-lab/studio/tools/previz2godot
---

## What it is

previz2godot is the studio's general stage between a rough previz and the final 3D render. A shot is written once as a
**shot spec** (`shotspec/1`, plain JSON): objects with a pivot, stand-in shapes, optional GLB models, keyframe tracks
with easings, a camera path, character clips, text labels and timed events. Two stages read that one file through
one Python module (`shotspec.py`):

* the **previz** (cpp-motion-guide, about 0.02 s a frame): stand-in boxes, an ID pass, a depth pass and a wireframe;
* the **Godot 4.8 scene** (`previz2godot.py`): the same objects, timing and camera as a `.tscn`, with the real models
  dropped in by node name, ready to render with Movie Maker.

Nothing in the tool knows what a shot is about. A new video is a new spec file, which keeps the path open to the
owner's end goal: a desktop app that makes any video.

## How it works from first principles

A previz and a final render disagree when each one has its own idea of where things are. Here both use the same
evaluator: `shotspec.py` turns the spec into a position, rotation and scale for every object at every frame. The
previz plays a per-frame bake of that evaluator. The Godot builder writes **one key per frame** from the same
evaluator into an `AnimationPlayer`, so Godot never interpolates the spec's easings itself (its curves and its
quaternion slerp differ from the spec's). The two are equal by construction; the compare step only proves it.

Axes: the spec is Z up, in metres (like sculta and Blender). Godot and cpp-motion-guide are Y up, so a point
(x, y, z) becomes (x, z, -y). Lenses are millimetres on a 36 mm sensor; the Godot camera keeps the horizontal angle
(`KEEP_WIDTH`). The full mapping table is in `tools/previz2godot/FORMAT.md`.

## Install

Nothing to install beyond the studio's Godot 4.8 (`GODOT` in studio.env), Python venv and the cpp-motion-guide build.
The Godot side is an addon that the converter copies into the target project (`addons/previz2godot/`).

## Steps

### 1. Write the spec

Write the spec by hand or with a script. `round3/e01-01/make_spec.py` writes `round3/e01-01/shotspec.json` from the
cold-open scene: 20 objects, 13 tracks, 10 labels, 4 camera keys, 694 frames at 24 fps.

```bash
PY=C:/Users/user/work/video-lab/.venv/Scripts/python.exe
$PY -I round3/e01-01/make_spec.py
```

### 2. Check the previz

```bash
$PY -I tools/previz2godot/spec2cmg.py render round3/e01-01/shotspec.json --pass guide --out D:/video-studio-out/round3/previz/e01-01_guide.mp4
```

Look at the guide video and its contact sheet. Fix placement and timing in the spec, not later in Godot: a spec
change rebuilds both stages in seconds.

### 3. Build the Godot scene

```bash
$PY -I tools/previz2godot/previz2godot.py round3/e01-01/shotspec.json --project round3/pilot --models
```

![The converter's output: nodes, stand-ins, models, labels, tracks and keys](guide/img/term_build.png)

It copies the addon into the project, writes `shots/e01-01.godot.json` (the dense bake), `shots/e01-01.paths.json`
(the camera path in the owner's flythrough format) and runs a headless Godot script that builds
`shots/e01-01.tscn`. The line `BUILD OK` closes a good run.

### 4. Prove the two stages agree

```bash
$PY -I tools/previz2godot/compare.py round3/e01-01/shotspec.json --project round3/pilot --every 6
```

The previz ID pass and a Godot flat-matte render (`--look ids`) are both reduced to their matte colours and compared
colour by colour (intersection over union). A thin band at colour edges is left out, because the two renderers
anti-alias edges differently.

![Previz, Godot ID matte and Godot pretty look at the same frame](guide/img/three_views.png)

### 5. Render the final look

```bash
$PY -I tools/previz2godot/render.py --project round3/pilot --shot e01-01 --look pretty --format png --label r3-plate-e01-01
```

`render.py` runs Godot's Movie Maker at a fixed clock (`--fixed-fps 24`), so frame n is the same picture on any
machine. `--from` and `--to` render a range; characters and simulations pre-roll from frame 0, so chunks join
without a seam.

## Result

![The flythrough path file and the camera it drives](guide/img/term_paths.png)

## Measured here

<!-- timings: r3-previz-guide3, r3-previz-ids, r3-compare-e01-01, r3-plate-e01-01 -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| r3-previz-guide3 | - | 16.5 s | - | 597 MB | 3.54 GB |
| r3-previz-ids | - | 14.6 s | - | 579 MB | 3.54 GB |
| r3-compare-e01-01 | - | 13.2 s | - | 477 MB | 5.0 GB |
| r3-plate-e01-01 | - | 38.1 s | - | 799 MB | 4.36 GB |
<!-- /timings -->

* Build: 20 nodes, 34 stand-ins, 15 model drop-ins, 10 labels, 17 tracks, 11,110 keys, a 310 kB `.tscn`.
* Equivalence: 116 frames (every 6th), per-colour IoU 1.000 (minimum 1.000) outside 2-pixel edge bands; raw pixel
  agreement 99.81% with the edges included.

## What went wrong

* **Every Godot 1080p render on this laptop was zoomed 2.9%.** The screen is 1920x1080 at 150% scale, so Windows
  clamps a 1920x1080 window to 1920x1050; Movie Maker then scales that up to 1080 lines and crops. The first
  compare scored IoU 0.954 and blob tests showed a scale of exactly 1.0286 (1080 / 1050). Fix: set
  `display/window/stretch/mode="viewport"` in project.godot, so the root viewport is 1920x1080 whatever the window.
  Applied to round3/pilot, round3/phys-bench and catalogue/godot/project. Phase-2 Godot renders made before the fix
  are zoomed 2.9%.
* A script that extends `SceneTree` cannot have a member named `root` (it already has one).
* An `AnimationNodeBlendTree` refuses `connect_node` to a node it does not hold yet: add the `Clips` node first.
* A headless `--script` run does not know `class_name` types until the project was imported once
  (`--headless --import`).
* Rebuilding the scene replaces the `.tscn`, so anything added to it afterwards is lost: run phys-presets'
  `bake_shot.gd` again after every rebuild (the page simulations are re-created exactly; same hashes).

## Licence

Our code. It drives cpp-motion-guide (MIT) and Godot (MIT). Nothing third-party is copied into the outputs.

## Verdict

Use it for every 3D shot. The spec is small enough to write by hand and exact enough that the previz is a true
preview of the final framing and timing. Limits: dense keys are not meant for editing by hand in the Godot editor
(edit the spec and rebuild), and rotations interpolate per Euler component, so keep large turns about one axis.
