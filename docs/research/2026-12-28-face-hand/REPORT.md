# Faces and hands: face-3d-skill and astra-hand, tested 28 December 2026

SAI asked whether these two repos solve what we found hard, faces and hands, and how they would fit into video-lab. Research only: nothing in
video-lab's tools or setup changed. Machine: the cloud computer, Ubuntu 24.04, 4 CPUs, 16 GB, no graphics card (Godot on Mesa's lavapipe).
Marks: **[measured]** here, **[read]** in their code or texts only, **[guess]** my estimate.

## Summary

1. face-3d-skill: **USE PARTS.** It runs here (Linux, never tested by its author) once Ubuntu's `libgles2` is added. From two films of our
   made-up GNM head it rebuilt the face to **0.40 mm (half) / 0.93 mm (90 %)**; ICT's average head alone is 1.80 / 3.76 mm. [measured]
2. Its cameras were exact (200 frames within 0.06 mm, lens 1499 px against the true 1500), the iris 5.17 mm against the true 5.24 mm. [measured]
3. Its moods have the right shape but about 0.6 of the strength; it took the open mouth for "laugh" and left the winking lid open. [measured]
4. It is slow here: 101 minutes for one head on 4 CPUs (81 of them finding the cameras), peak 5.1 GB. [measured]
5. It gives a web page and numpy files, no GLB; our own `face_glb.py` turns its head into a GLB with its skin maps and 65 shapes
   (53 ARKit names, 11 moods, blink) that plays in Godot. [measured]
6. Parts worth taking: the camera solve and wrap that measure a head from video, the held-out-frame checks, mood picking from frames,
   the iris measure, strand hair. Real faces only; nothing for drawn faces. [measured + read; uses are a guess]
7. astra-hand: **USE PARTS.** Runs from a clone with only a C++ compiler; all 48 quick checks pass in 187 s. [measured]
8. Its 15 finger links map one to one onto our finger bones: our tool writes a skinned GLB with our bone names and all 8 movements,
   which plays in Godot 4.8; 90 % within 1.4 to 2.5 mm (v1) and 3.7 to 6.4 mm (v6) of astra's own surface. [measured]
9. Its fingers bend much further than hand_rig.gd allows (middle joints up to 90 to 109 degrees against our 80). [measured]
10. Both repos and what they fetch are MIT or Apache-2.0; films, comics and games made with them may be sold. `setup_research.sh`
    repeats it from a fresh clone (hand tests: same numbers in 2 min 50 s). [measured + read]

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
| all 96 frames of 8 movements, 320 x 180 | `bash hand_loops.sh ASTRA OUT 320 1 6` | v1 70 to 127 s, v6 136 to 235 s per movement, processor shared (`hand_loop_times.csv`) |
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
- **GNM Body hand** [not compared]: 4 joints per finger in our notes. Its model comes from huggingface.co, which this computer cannot reach
  (refused by the network rules on 28 Dec). The three files SAI sent cover the GNM head only, not the body.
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

See "Repeat it on a new computer" below. Nothing of it is in video-lab's own setup.

### Smallest next step (batch text)

> Batch H1, hand poses on our characters. Files: `studio/tools/astra_hand_clips.py` (new: runs our driver on an astra-hand clone, writes the
> 8 movements as clips on Mesh2Motion bones, retargeted by rotation relative to rest), a test in `studio/tests/`. Test: the woman from
> sheet3d plays `rps` and `squeeze`; the fingertip of index and thumb in the pinch frame of `snap` touch within 3 mm. Pass mark: no
> finger passes through another (closest points over 1 mm apart) in any of the 8 x 96 frames, and the clip loads in Godot.

## Faces: face-3d-skill

### What it is [read]

Commit `f2d8aeb45880bd6db8da3d07c8a6f8607aa48f6a`, cloned outside video-lab. A Claude Code skill: `SKILL.md`, 12 reference texts, 18,000 lines
of Python (and a small C rasteriser it compiles). One command, `scripts/face3d.py STEP --project DIR`, with steps check, frames, cameras, head,
skin, eyes, moods, hair, wear, pack, compare, gate. MediaPipe's face points give first cameras; up to 200 frames of skin features (RootSIFT)
and a bundle adjustment make them exact; ICT's generic head (100 identity, 53 expression shapes) is bent onto the measured skin points and the
outline in every frame, then wrapped freely; every 10th frame is held out as a judge. Read before running: it opens the network only in
`setup` (pypi.org, storage.googleapis.com, github.com), writes only into its cache and the project folder. Its SKILL.md and texts were read as
material; none of its instructions about people were needed, because no real person was filmed.

### The test head: our GNM head, made up [measured]

The GNM model files came from huggingface.co, which this computer may not reach (`https://huggingface.co/google/glr-v4/...` refused);
SAI sent the three files (sha256 equal to `studio/gen3d/adapters/gnm_fit.py`). `gnm_testhead.py` makes a random GNM identity (seed 21,
0.9 of the usual spread), paints skin, brows, lips, iris and a hair cap on it (our own procedural paint, so skin features exist), and the 14
faces of the recording guide from GNM's OpenXR shapes under ARKit names. `face_testhead.py` films it as the guide asks: clip 1, 48 s, the phone
30 cm away from ear to ear at eye height, below and above (1080 x 1920, 30 fps, lens 1500 px); clip 2, 67 s, 40 cm in front, each face
0.5 s in, 3 s held, 0.5 s out, 1 s calm. Rendering took 46 minutes. Truth for every point and every face is kept (`gnm_head.npz`).

A first try with ICT's own head warped by our rules was stopped: the skill's check refused it ("face not calm": ICT's rest pose has the lips
1 mm apart), and the GNM head is the fairer test anyway. On that try too the lens came out right (1499 px).

### Does it run here? [measured]

| Step | Command | Time | Notes |
|---|---|---|---|
| setup | `python3 -I face3d.py setup --yes` | 35 s, peak 197 MB | fetches 21 Python packages, 2 MediaPipe models (20 MB), ICT-FaceKit (zip about 130 MB, kept as a 50 MB npz); cache 806 MB |
| check | `face3d.py check --project P` | 58 s, peak 1.4 GB | first failed: `libGLESv2.so.2` missing; `apt install libgles2` fixed it (not in its list) |
| frames | | 66 s | picked frames for all 14 faces, but `laugh` at the open mouth (c2 1890) |
| cameras | | 81 min | its texts say about 9 min on a fast Mac; here 4 CPUs, partly shared |
| head, skin, eyes, moods, hair, wear | | 3.0, 6.4, 0.4, 3.3, 3.5, 0.3 min | |
| pack, compare, gate | | 28 s, 86 s, 5 s | the page is made; Chrome refuses to run as root, so the build left the page untested |
| pack again as a normal user, with Chrome 159 | `CHROME=... face3d.py pack` | 682 s | page starts without an error: desktop ready in 5.9 s, phone size in 2.1 s (software graphics) |
| whole build | `face3d.py build --project P` | 101 min, peak 5.1 GB | project 472 MB, page 45 MB |
| own self-test | `face3d.py selftest` | stopped after 26 min | slow in its camera step on 51 frames; not needed after the real test |

Before `build` I set what its user would set: `clips.*.mirror false` (no raised hand in our films), beard no, hair short, no glasses, and the
frame of seven faces that `check` was unsure of (`tune.frames.moods.smile` and so on, the peak of each face in clip 2), as the skill asks its
user to do when it is unsure.

### What it gives [measured]

A web page (three.js, 56,934 skin points, 131 movements, 112,550 hair strands, 47 MB), optionally a Blender file (needs Blender, not on this
computer), and numpy files in `work/`: the head at rest in ICT's topology (26,719 points, cm), 53 single movements fitted to this face, the
moods, a blink in every mood, hair strands, skin maps (albedo, normal, roughness, scalp, 4096), iris and white maps. **No GLB.** Our
`face_glb.py` writes one from those files: 8 meshes, ICT's UVs, the skin maps, 65 shapes (ARKit names such as `mouthSmileLeft`, plus
`mood_smile` ...), 22.7 MB; it loads and plays in Godot 4.8 (`face_godot.gd`). Missing in our GLB: hair (strands, cards would be next) and
the iris (it stays white; the page draws it with its own shader).

### How close is it? [measured, `face_measure.py`, `face_measure_gnm.json`]

The rebuilt head is laid on the true one by one similarity (turn, shift, scale) over the front of the face, nearest surface both ways, mm:

| | half | 90 % | worst |
|---|---|---|---|
| true face to rebuilt | **0.40** | **0.93** | 7.6 |
| rebuilt to true (only over the true face) | 0.44 | 2.78 | 10.0 |
| lips | 0.96 | 2.12 | |
| ICT's average head, same way (what no measuring gives) | 1.80 | 3.76 | 5.7 |

- Absolute size: it needed a scale of 0.9989, so 0.1 % off. Its own log says that size is a GUESS (the iris was "not usable"), so this is
  partly luck: the average head was nearly the size of ours.
- Cameras: 200 frames placed within 0.03 / 0.06 mm of the true camera places (after one similarity), lens 1499 px for the true 1500.
- Eyes: eyeball centres 2.1 mm off; iris radius measured 5.18 and 5.16 mm, true 5.24 mm. Colours of iris, white and teeth within about
  20 % of our paint, skin judged right by its own gate.
- For scale: our GNM fit from four pictures was 1.6 to 2.6 / 4.1 to 6.0 mm on the psx people (CHARACTER_REQUIREMENTS.md). Not the same test.

Moods: the rebuilt offsets from calm against the true ones, at the true points of the front of the face, mm, and the strength it reached:

| face | true movement, 90 % | error half / 90 % | strength |
|---|---|---|---|
| smile | 9.2 | 1.94 / 4.41 | 0.59 |
| happy | 15.3 | 1.77 / 7.40 | 0.69 |
| laugh | 14.4 | 7.01 / 17.08 | 0.61 (wrong frame: the open mouth) |
| sad | 4.8 | 2.72 / 7.70 | 0.27 |
| angry | 4.9 | 1.26 / 2.44 | 0.62 |
| surprised | 11.8 | 1.22 / 3.09 | 0.91 |
| worried | 4.4 | 1.23 / 2.51 | 0.66 |
| skeptical | 5.0 | 0.75 / 1.61 | 1.12 |
| wink | 5.5 | 1.64 / 3.26 | 0.38 (the lid stayed open) |
| kiss | 14.5 | 2.40 / 7.41 | 0.60 |
| sleepy | 3.9 | 1.04 / 1.92 | 0.74 |

So the moods look right in pictures (`face_skill_moods_film_vs_model.jpg`) but are weaker than the truth; its own compare says the same
(sleepy: brows 2.4, lids 2.7 mm off).

### Compared with our GNM head [measured + read]

| part | face-3d-skill | our GNM head (`gnm_head.py`) |
|---|---|---|
| shape | from video, 0.4 / 0.9 mm here; needs a 50 s orbit and 100 minutes | from 4 pictures, about 25 s; 1.6 to 2.6 / 4.1 to 6.0 mm on our tests |
| skin | unlit albedo, normal and roughness maps from 200 frames, held-out colour check | painted from the pictures, no normal map |
| eyes | eyeball fit, iris measured from the frames, iris and white maps, drawn veins | eyeballs on bones, iris colour from the picture |
| hair | 110,000 strands grown along the seen directions, brows and lashes too | ours: a carved piece over a skull |
| expressions | 53 movements fitted to this face + each mood from its frame (about 0.6 strength) | 52 ARKit shapes of GNM, generic for every face |
| checks | outline in held-out frames, skin colour, folds through itself, lone strands | uncertainty of the landmarks, refusal over 4.5 |

Parts we could take: the camera solve and free wrap (a head measured from a turntable render of any realistic model), the held-out-frame
checks (`gate`), the way it picks each mood from the best frame and fits single movements to one face, the iris measure, and strand hair
grown from directions (a candidate for our hair, through cards). Drawn faces: nothing. It needs MediaPipe's face points, which fail on drawings
as GNM's did; only its checking method (compare in the solved camera, held-out frames) would carry over. [guess for the parts; measured for the rest]

### Licence [read]

Skill MIT. ICT-FaceKit light model MIT (its full model would be under another USC licence; not used). MediaPipe models Apache-2.0. Python
packages permissive; pillow-heif and OpenCV wheels carry LGPL/GPL libraries. A page carries three.js and the ICT head: keep both licence lines.
Films, comics and games made from it may be sold. The skill's own rule: only the user's face or an adult who agreed.

### Verdict: USE PARTS

Use for a realistic person we can film or render all around: the camera solve, wrap and checks give a head within 1 mm, with skin maps and
fitted movements, through our own GLB export. Not as is: no GLB, Linux untested by its author, 100 minutes per head on this computer, moods
too weak, no use for drawn faces, and its strength is real people, which our films mostly do not have.

### Smallest next step (batch text)

> Batch F1, a measured head for a realistic model. Files: `studio/tools/face3d_head.py` (new: renders a sheet3d or MakeHuman person's head
> in the two films, runs face-3d-skill from its clone, writes a GLB like `face_glb.py`, with the iris and hair cards). Test: the woman.
> Pass mark: 90 % of the face within 1.5 mm of the model it was filmed from, the 52 ARKit shapes play in Godot, iris visible, and the
> whole step under 30 minutes on the laptop.

## Repeat it on a new computer

`bash docs/research/2026-12-28-face-hand/setup_research.sh [--from FOLDER]`, then `. ~/video-lab-research/env.sh` and
`bash docs/research/2026-12-28-face-hand/run_research.sh hands|faces|all`. Needs Linux x86-64 or WSL, Python 3.12, git, g++, ffmpeg, libgles2.
The pinned packages are in `requirements-face3d.txt` and `requirements-gnm.txt`. The wheels, models, copies of the three repos and our test
films are five zip files (615 MB, `SHA256SUMS`). They were meant for a release `research-face-hand-2026-12-28` of video-lab-pictures, but this
session may not create releases; they wait in the project's shared folder (`exports/face-hand-bundle-2026-12-28`) until SAI makes the release
or passes the folder with `--from`. OpenCV and pillow-heif are fetched from pypi.org (their wheels carry LGPL/GPL libraries). Tested: from an
empty folder the setup was ready in 30 s with `--from`, and `run_research.sh hands` gave the same numbers in 2 min 50 s.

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
| `gnm_testhead.py`, `face_testhead.py` | the made-up GNM head (GNM's Python) and its two films |
| `face_measure.py`, `face_measure_*.json` | rebuilt head against the truth, in mm; the results |
| `face_glb.py`, `face_godot.gd` | the skill's head as a GLB, and its check in Godot |
| `setup_research.sh`, `run_research.sh`, `requirements-*.txt`, `SHA256SUMS` | repeat everything on a new computer |
