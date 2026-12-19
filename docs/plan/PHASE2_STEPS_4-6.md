# Phase 2, steps 4 to 6: from a video script to rendered 3D shots

Done on 19 Dec 2026 on the Linux test machine (Ubuntu 24.04, CPU only, Godot through lavapipe), branch
`linux-validation`. Test: "The Lion and the Clever Rabbit", 8 scenes, 2 places, about 62 seconds.

## What was built

| Piece | File | What it does |
|---|---|---|
| Script format | `studio/schemas/video_script.v1.json` | One file for the narration, cast, props, places and how each scene is shot. Cast fields are the same as sheet3d's cast list, so the picture prompts come straight from it. |
| Template and guide | `studio/templates/VIDEO_SCRIPT.md` | How to write a script, every field, what to edit after a run, and a prompt that turns a story idea into a script in any AI chat. |
| The tool | `studio/tools/script3d.py` | `check`, `pictures`, `models`, `env`, `vo`, `shots`, `godot`, `render`, `mix`, `verify`. Each step writes plain files the next step reads. |
| Example project | `studio/projects/lion_and_rabbit/` | `script.json`, `job.json` (18 pipeline stages, script to delivered MP4), `look.json`. Pictures stay out of git. |
| Outdoor look | `studio/tools/previz2godot/godot_addon/shot_look.gd` | `--look outdoor`: sky, sun, fog and a grass surface, with colours and the sun direction taken from the place. |
| rootcause binaries | `sheet3d/bin/linux/rootcause`, `sheet3d/bin/windows/rootcause.exe` | wrong-nebula/rootcause (MIT) at 3c993c5, so the place step needs no separate install. |
| sheet3d fix | `sheet3d/src/attach.rs` | A low-poly hat or crown with no vertex a quarter of the way up made `attach` fail; it now measures the lower half instead. |

### Step 4: the script template

`script3d.py pictures` writes one prompt file per character, prop and place (through `sheet3d prompts`) and
`PICTURES.md`, a table of which pictures exist and which are still missing. Anything without pictures is built as a
plain coloured stand-in of the right height, so the story, timing and cameras can be checked before the pictures
exist. A place takes one optional wide picture; its colours set the sky, ground and haze.

### Step 5: the sheet3d step

`script3d.py models` runs `sheet3d build` for every character and prop whose pictures are present (the lion: 12
pictures, 32 s), stand-ins for the rest, then fixes worn props to their bone with `sheet3d attach` (the crown on the
lion's head). It keeps a fingerprint of the pictures and the script entry, so a second run rebuilds only what
changed. `models.json` records where each model came from.

### Step 6: the place step

`script3d.py env` writes a rootcause script per place (terrain, a flattened stage, the biome's ecosystem, optional
rivers, sky), runs it (1.3 to 2.5 s), finds the flattest spot and makes it the stage centre, keeps the ecosystem's
trees out of a clearing round the stage (70 nearest, then 2 variants per species), builds rocks with rootcause and set
pieces such as the well with sculta, and writes `env.json`: the ground heights, every object's place, and the sky
colours. loverocks is not needed for this: rootcause's own rock generator gives hero rocks in milliseconds, while
loverocks only exports through its browser page (13 MB, 281k triangles per rock in the phase 1 test).

### Assembly: one Godot shot per scene

`script3d.py shots` turns each scene into a previz2godot shot spec: the land, trees and set pieces as models,
the cast placed on the ground height, walks as keyed moves with a small step bob, and a camera from the shot type
(`establishing`, `wide`, `two_shot`, `medium`, `close`, `over_shoulder`, `orbit` or your own keys). Scene length
comes from the narration, which is made first. Trees that would stand between the camera and the subject are left
out of that shot. It also writes the `scenes.v1` list and `clips.json`, with head and tail handles for the
transitions, so the existing join-and-finish stages run unchanged.

## Test result

| Stage | Time on this machine |
|---|---|
| models (lion from 12 pictures, 3 stand-ins, crown attached) | 29 s |
| env (2 places) | 2.5 s |
| voice (8 scenes, Kokoro) | 16 s |
| shots + Godot import and scene build | 13 s |
| render, 8 shots, 1722 frames at 1920x1080 | 22 min (0.62 to 0.85 s a frame) |
| join, cut sounds, mix, captions | under 2 min |
| colour grade | 12 min |
| deliver (1080p, 720p, manifest, EDL) | 4 min |
| **total, script to verified video** | **about 42 min**; all 18 stages passed, 61.8 s, -14.0 LUFS, -1.0 dBTP |

The run's files are in `studio/projects/lion_and_rabbit/linux_run/` (720p video, shot specs, places, timings).

## Limits found

* **No character animation yet.** sheet3d's models have bones but no clips, so characters slide with a step bob and
  turn on the spot, in their A-pose. A walk, an idle and a talk clip per character is the biggest gap on screen.
* **Godot's Movie Maker renders at the project's 1920x1080** whatever `--res` says, so a draft at 720p is not faster.
* **rootcause has no Indian tree species**, and its oak, elm and magnolia are 100k to 580k triangles each, so the
  tropical forest uses beech and banana.
* **One stage per place.** All scenes in a place share the same flat spot, about 30 m across.
* **`on_screen_text`** reaches the scene list but is not drawn yet.
* Shot framing is automatic and plain; a person will want to adjust some cameras. That is what the Godot two-way step
  (phase 2, step 7) is for.
