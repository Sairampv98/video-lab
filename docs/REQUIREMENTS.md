# What video-lab must do for the person who uses it

SAI, 25 Dec 2026: the tool gives the same result every time, a person can make a video with it without an LLM, and it checks
what it needs and guides the person to what is missing. This page says what is true today and what is still to be built.
Characters have their own page: `CHARACTER_REQUIREMENTS.md`.

## 1. The same files give the same video

| | State |
|---|---|
| Whole video made twice on one Linux machine | **Tested in December:** both final videos the same frame for frame, 61 of 64 files the same. One real fault was found and mended (`plan/PHASE3_STEP11_REBUILD_TEST.md`). Tool: `studio/tools/rebuild_check.py` |
| Programs and models | Pinned by version and sha256 (`studio/VERSIONS.lock.json`); `studio/tools/check_pins.py` reports any change |
| Windows against Linux, one graphics card against another | **Not tested.** Some pixels may differ |
| Steps added since that test (cloth and hair on the graphics card, MakeHuman people, new characters) | **R1, tested 25 Dec on a small job** (below): a shelf character with its clips, rain that stops, the anime look with the painted background and a synth score, made twice: 21 of 21 files the same. Cloth and hair on the graphics card and MakeHuman people were not in it (no graphics card here) |
| Pictures, 3D models or words made by an AI model | Can't be promised. Rule: the result is saved in the project as a file, and the video is made from the file |

To build: **R2** the same project on Windows and Linux, with the difference written down. The Linux programs of sheet3d and sculpta were built again on 26 Dec (cloud batch 35) from the source of round 65 (`b00226b`), so they have the joints and animal legs, flat soles, hands along their outline and long hair down the back that the Windows program has; `test_skeleton_joints`, `test_animal_joints`, `test_flat_sole`, `test_hand_place` (the police officer's part too) and `test_hair` pass on Linux.

**R1, the rebuild test with the newer steps (cloud batch 30, 25 Dec).** `python -I tools/rebuild_check.py --twice samples/anime/rebuild_small.json --synth samples/anime/rebuild_small.synth.json --work DIR --look anime --paint`: two clean project folders, every step of `script3d.py` from check to render, 4 s at 480x270, about 70 s a build on the cloud machine.

| What | Result |
|---|---|
| The picture (`clips/s01.mp4`, 110 frames, painted) and the film with its score (`film.mkv`) | the same, frame for frame and sample for sample |
| The score (`score.wav`), the place (backdrop, land, sky, env.json), the model of the fox, the shot spec, the clips list, the plans | the same |
| `models/mira.gait.json` | differed only in its "model" stamp, the cache key made of the model's size and **file time**; the clip speeds in it are the same. Explained, and the check now leaves that stamp out |
| The Godot project (not compared by the tool) | the scene and its plan are the same once the two folders' paths and Godot's random node ids are written out; Godot's own import cache (`.godot/imported`, `uid_cache.bin`) differs from build to build, and the frames drawn from it are the same |

## 2. A person can make a video without an LLM

Works today: `script3d.py new`, a checker in plain sentences, 34 ready characters, and the desk with a form for the script,
pictures, models, voices, pauses, captions and thumbnail. A one-scene video was made from the desk alone (`studio/WITHOUT_AN_LLM.md`).

Missing:

- **R3** Starting without a command line: one file to double-click that opens the desk, with "New video" on its first page.
- **R4** A test by a person who has never seen the tool. So far only Claude has tried it.
- **R5** The editor for characters, props and places (`ASSET_EDITOR_PLAN.md`).

## 3. What the computer needs

The list exists only in pieces (`GET_EVERYTHING.md`, `studio/ENV.md`), written for Claude or a developer. `check_pins.py` compares
versions with the lock file; it doesn't explain what a program is for, whether you need it, or how to get it. The Windows installer
defaults to the folders of SAI's laptop. A missing setting stops the run with "NAME is not set".

| Kind | What |
|---|---|
| **Computer** | Windows 11 or Linux (tested on Ubuntu 24.04). No NVIDIA card needed for a normal video. The least memory, disk space and graphics card: **not measured yet** (tested with 16 GB on Linux; the Windows downloads alone are 7.4 GB) |
| **Always** | Python with the pinned packages, Node, Chrome, ffmpeg, Godot 4.8, the Kokoro voice, the repo with its own sheet3d programs |
| **For some steps** | EffectCraft (effects), Blender (edits, MakeHuman people), Natron, Shotcut, Stable Audio (music), Audacity (sound edits) |
| **Optional, large** | TRELLIS, TripoSR, Qwen pictures: an NVIDIA card or a free Colab T4 |
| **From the person** | A story. Pictures only for an original character. No paid account |

To build:

- **R6** `studio/tools/setup_check.py`: one line for each item of the table: found or not, what it is for, needed or optional, and the exact
  next step. It also checks free disk space, memory and the graphics card. It changes nothing. With `--job` it names only what that video needs.
- **R7** The pipeline runs R6 before its first stage and stops with those sentences, not in the middle of a long run.
- **R8** The same list as a "Set up" page on the desk, green and red.
- **R9** An installer that asks for the folder and needs no knowledge of the repo; licences are shown, and the person accepts them.
- **R10** One guide for a new person, `docs/START_HERE.md`: from an empty computer to the first video, tried on a clean machine.

Order: R6, R7, R8, R10, R3, R1, R2, R9, R4. R6 with R7 is batch 13 of `CLOUD_BATCHES.md`, R8 is batch 14.

## 4. Fire, water and light

SAI, 25 Dec 2026: fire has to answer to breath, movement and fuel; water has to look like a sea, a river or a pond, and light has to play in it. Building waits until the cloud batches are done.
Read in the code and tests that day; nothing was filmed again.

| | Today |
|---|---|
| Fire (`FastFire3D`) | a computed 3D flame: rises, leans with one wind for the whole box, goes round bodies and is stirred by them |
| Water (`FastWater3D`) | a computed box of water: basin, breaking dam, tap. One highlight of the sun, the sky's colour as reflection, a bent view of what is behind it, darker with depth |
| Pond, rain, mist | a pond as a sheet; 3D rain with rings on ponds; sun shafts in misty **air** (`studio/tools/mist.py`) |

To build:

- **R11** A carried fire trails behind; the node's own speed is not used now.
- **R12** Blowing at one place: a jet of air with a place, a direction and a strength; a gentle one feeds the flame, a hard one can put it out.
- **R13** Blowing fuel in: a jet of fuel with a place, a direction and a speed. Now there is only more `fuel` at the source or `burst()`.
- **R14** Open sea from a ready MIT one (two are named in `GODOT_PLUGIN_REQUIREMENTS.md`); a river that flows through; rain that disturbs the computed water; foam and spray.
- **R15** Light **under water**: the moving net of bright lines on the sea bed (caustics), shafts of light that move with the waves, the bright underside of the surface. None of it exists.
  *Done when* the lines and the shafts come from the same waves as the surface, and move with them.
- **R16** Light **on water**: the glittering path of a low sun, made of many small flashes on small waves, with small stars at the brightest ones; long, broken reflections of lamps at night. Now one smooth highlight, and lamps are not reflected.
- **R17** Water that **glows by itself** (sea sparkle at night): blue light where the water is stirred, at the shore and round a moving body, which also lights the sand near it.

R15 to R17 come from three pictures SAI gave: a view under water, a sea against the sun, a glowing bay at night. Order: R15 and R16 first (drawing only, no new computing), then R11 to R13 in the
fire node, R14, R17.
