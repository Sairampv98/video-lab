# Faces and hands: face-3d-skill and astra-hand, tested 28 December 2026

SAI asked whether these two repos solve what we found hard, faces and hands, and how they would fit into video-lab. Research only: nothing in
video-lab's tools or setup changed. Machine: the cloud computer, Ubuntu 24.04, 4 CPUs, 16 GB, no graphics card (Godot on Mesa's lavapipe).
Marks: **[measured]** here, **[read]** in their code or texts only, **[guess]** my estimate.

## Summary

1. astra-hand: **USE PARTS.** It runs here from a git clone with only a C++ compiler; all 48 quick checks pass in 187 s. [measured]
2. Its 15 finger links per frame map one to one onto our Mesh2Motion finger bones. Our own tool turns it into a skinned GLB with 17 bones,
   our bone names and all 8 movements; it loads and plays in Godot 4.8. [measured]
3. That GLB stays close to astra's own surface: version 1, 90 % within 1.4 to 2.5 mm; version 6, 3.7 to 6.4 mm (its soft contacts and
   tendons are not in a skinned mesh). [measured]
4. Its fingers bend much further than our hand_rig.gd allows (index middle joint up to 90 to 109 degrees against our 80). [measured]
5. face-3d-skill: see the face part below (in progress at the first push).

## Hands: astra-hand

### What it is [read]

Commit `7be9becab8ea78a50ce5594f9100606ff50e9790`, cloned to a folder outside video-lab. Six versions, each one C++20 program that builds the
hand as a distance field (capsules and ellipsoids, millimetres), ray traces it on the CPU and writes a PPM. Version 1 is 1,417 lines; version 6 is
12,269 lines in 55 files (skin relief, veins, extensor tendons, nail plates, pad pressure, foam that bulges between fingers, friction, wrist tremor,
forearm twist). `hand.py` (standard library) builds and runs them. The poses are code: per finger an MCP bend, PIP and DIP bends, spread and roll,
and a small solver (damped Gauss-Newton, 14 steps) that bends a finger towards a fingertip target and keeps it clear of a prop. The thumb is three
points. The web viewer (`viewer/`, `tools/browser/`) compiles the same code to WebAssembly, turns the field into a mesh (dual contouring) at the
open hand (rock-paper-scissors frame 30), skins it to 17 bones (palm, 15 finger links, forearm) and plays the 96 poses with dual quaternions.
Read before running: the renderers write only the file named on their command line; `hand.py` only builds and runs them; no network anywhere.

### Does it run here? [measured]

| What | Command | Result |
|---|---|---|
| clone | `git clone https://github.com/petergpt/astra-hand.git` | 9.3 MB, nothing else is downloaded |
| quick check, all 6 versions x 8 movements | `python3 -I hand.py check` | all OK, 187 s with building, peak 419 MB |
| one frame, 640 x 360 | `python3 -I hand.py render 6 snap 13 --width 640` | version 1: 0.75 to 1.3 s; version 6: 1.7 to 6.3 s (`hand_frame_times.csv`) |
| all 96 frames of 8 movements, 320 x 180 | `bash hand_loops.sh ASTRA OUT 320 1 6` | `hand_loop_times.csv` |
| our driver around the viewer's mesh code | `python3 -I hand_build.py ASTRA WORK 6` | builds in 3 s (v1) and 14 s (v6) with g++ 13 |
| rest mesh, 1.5 mm cells | `WORK/driver-v6 rest rest-v6-1.5.bin 1.5` | v1 40,590 points, 81,176 triangles, 0.08 s; v6 45,572 points, 91,140 triangles, 0.55 s |
| poses of 16 x 96 frames | `WORK/driver-vN poses poses-vN-aK.bin K` | 4.2 s for all |
| GLB | `python -I hand_export.py WORK 6` | 4.0 MB (v1), 4.4 MB (v6), 1.4 s |
| Godot | `godot --path PROJ -s hand_godot.gd -- hand-v6.glb OUT` | 17 bones, 8 animations play; 27 to 32 ms a frame at 480 x 270 in software Vulkan |

Nothing failed. The 4K reference hashes (`hand.py check --reference`) were not run: they take minutes per frame and only prove the same compiler.

### What it gives [measured]

Pictures (PNG/PPM) from the native renderers. No mesh, no bones, no GLB, no textures in the repo. With its own viewer code we get: a triangle mesh
of the hand at rest, which primitive owns each point, and per frame the frame of every link. Our `hand_export.py` writes from that one GLB:
`hand_skin` (skinned, vertex colour with the field's ambient occlusion and nails), bones `lowerarm_r > hand_r > thumb_01_r .. thumb_03_r,
index_01_r .. pinky_03_r`, animations `wave rps snap squeeze flip roll pen walk`, metres. Props are left out (their paths are in the pose data).

### How close is the skinned GLB to astra's own hand? [measured]

`hand_skin_error.py`: the rest mesh moved by the GLB's bones and weights (linear skinning, like Godot), against astra's mesh of the same frame
(frames 0, 24, 48, 72 of each movement), in mm, half / 90 % / worst:

| movement | v1 | v6 |
|---|---|---|
| wave | 0.50 / 1.36 / 12.6 | 0.79 / 3.67 / 19.1 |
| rps | 0.48 / 1.45 / 16.2 | 1.00 / 4.44 / 21.1 |
| snap | 0.55 / 1.54 / 18.4 | 0.86 / 4.33 / 22.2 |
| squeeze | 0.56 / 1.75 / 16.5 | 0.97 / 5.13 / 20.2 |
| flip | 0.55 / 1.56 / 14.1 | 1.02 / 5.29 / 18.5 |
| roll | 0.54 / 1.55 / 16.1 | 1.00 / 5.25 / 21.6 |
| pen | 0.57 / 2.49 / 15.5 | 1.03 / 5.49 / 19.4 |
| walk | 0.53 / 1.93 / 20.7 | 1.02 / 6.38 / 33.0 |

The worst points are at the wrist and where fingers press together. Version 6 is further because its skin moves by more than bones: pads
flatten, the forearm turns over its length, muscles bulge. Seen in Godot: the wrist dents in the squeeze and roll poses (plain linear skinning).

### Compared with hand_rig.gd and the GNM Body hand

- **hand_rig.gd** [read + measured]: one number per finger (`curl_index` ...) bends its three joints together, at most 60 / 80 / 55 degrees
  (thumb 20 / 35 / 45). astra bends each joint on its own and also spreads and rolls the finger. Largest turn of each link from the open hand
  (`hand_max_bend_deg.csv`): index 85 / 90 / 55, middle 92 / 102 / 69, ring 97 / 109 / 68, pinky 89 / 95 / 66, thumb 82 / 101 / 95 (version 6).
  So a fist and a pen grip need more than our limits. astra's fingertip solver with prop clearance (`rig.h`, `Fit`) is the part our rig lacks.
- **GNM Body hand** [read only]: 4 joints per finger in our notes; its models come from huggingface.co, which this computer cannot reach
  (blocked by the network rules, 28 Dec), so it was not compared.
- **Joint angles to our rig** [measured]: yes. The GLB uses our names; for a Mesh2Motion character the bone rests differ, so the next step is to
  retarget by rotation relative to rest (as `rig_clips.py` does for bodies), and to scale the hand.

### Skin, tendons and soft contact in Godot

- Shape and motion: as GLB, done above. [measured]
- Skin, veins, tendons, nails as surface detail: the viewer shades them in a GLSL ES 3.0 fragment shader (`viewer/shading.js`) from rest
  coordinates per point, plus baked albedo and relief maps (`tools/browser/textures.py`). That can be ported to a Godot spatial shader with the
  rest position in `CUSTOM0`. [read; porting is a guess, not tried]
- Soft contact (pads that flatten, foam that bulges): per frame in the field. In a GLB only as baked vertex animation (about 45,000 points x
  96 frames x 12 bytes = 52 MB per movement) or a few blend shapes. [guess]
- 60 fps on integrated graphics: a skinned mesh of 91,000 triangles and 17 bones is small for any recent integrated chip; for a crowd, a
  decimated 15,000-triangle version with a normal map. The CPU ray tracer is 2 to 6 s per small frame: for renders only. [guess]

### Licence [read]

MIT for all of it (`LICENSE`, "Copyright (c) 2026", no name given). No models or data. Films, comics and games made with it may be sold; keep the
licence text with any code we port.

### Verdict: USE PARTS

Use: the eight movements as poses for our finger bones, and the rest mesh of the hand, both through our own export (`hand_export.py`, which reads
astra's code from its clone and copies nothing). Ideas: the per-finger fingertip solver with prop clearance for hand_rig.gd; the shader. Not
usable as is: the ray tracer (too slow, pictures only).

### What a new computer needs after a git clone

Nothing of this is in video-lab's setup. To repeat: `git`, `g++` (C++20), Python 3.10 or newer, the video-lab venv (numpy, scipy) for
`hand_export.py`, Godot 4.8 for `hand_godot.gd`, and a clone of astra-hand at the commit above.

### Smallest next step (batch text)

> Batch H1, hand poses on our characters. Files: `studio/tools/astra_hand_clips.py` (new: runs our driver on an astra-hand clone, writes the
> 8 movements as clips on Mesh2Motion bones, retargeted by rotation relative to rest), a test in `studio/tests/`. Test: the woman from
> sheet3d plays `rps` and `squeeze`; the fingertip of index and thumb in the pinch frame of `snap` touch within 3 mm. Pass mark: no
> finger passes through another (closest points over 1 mm apart) in any of the 8 x 96 frames, and the clip loads in Godot.

## Faces: face-3d-skill

(in progress at the first push)

## Files in this folder

| File | What |
|---|---|
| `measure.py` | runs a command, writes wall time and peak memory |
| `hand_frames.py` | one frame of every movement, timed |
| `hand_loops.sh` | all 96 frames of every movement, and one film per version |
| `hand_driver.cpp`, `hand_build.py` | our driver around astra's viewer code (generated from the clone by its own `geometry.py`), compiled natively |
| `hand_export.py` | skinned GLB with our bone names, and a table of joint turns |
| `hand_skin_error.py` | GLB against astra's own surface, in mm |
| `hand_godot.gd` | loads the GLB in Godot, plays the movements, saves a strip |
| `hand_*.csv` | the tables above |
