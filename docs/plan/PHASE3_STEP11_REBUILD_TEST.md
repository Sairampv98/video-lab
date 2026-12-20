# Phase 3, step 11: the rebuild test (Dec 20, 2026)

The plan's promise is that SAI can rebuild a video from the project files alone, without an LLM. This test checks
that: copy only the project files to a clean folder, rebuild everything into an empty out folder, and compare the two
runs by what each file holds.

## How it was run

1. A clean project folder, `/home/user/rebuild/how_it_travelled/`, with only `script.json`, `job.json` (its `out`
   changed to a new folder), `look.json`, the EffectCraft projects in `vfx/` and the pictures. No renders, no models,
   no voice files, no Godot project.
2. `pipeline.py run job.json` into an empty out folder: 20 of 20 stages passed in 26 minutes of stage time.
3. `tools/rebuild_check.py OUT_A OUT_B --job job.json --here DIR_A DIR_B` compares every file the job promises.
   Videos are compared by their decoded frames (ffmpeg framemd5), sound by its decoded samples, JSON by its data
   with each run's folder written out of it, and other files by their bytes.

## Result

**61 of 64 files matched at first, and both final videos match frame for frame:** 17 videos with 11,326 frames
between them (the 3D scene, the map and word pages, the effects and split screen, the joined, graded, 1080p and
720p videos), every voice file and the mix, every JSON of shots, timings and scenes, and the captions.

The three that differed:

| File | Why | What was done |
|---|---|---|
| `models/bhasuraka.glb`, `models/shashaka.glb` | A real fault. When the models stage ran again on a model it had cached, `rig_clips.py` replaced the clips but left the old clips' data in the file, so the file grew with every run. The pictures, frames and video were not affected. | Fixed: `rig_clips.py` now drops the old clips' data (`compact`). After one more models run, both models match the rebuild byte for byte. A test checks that a second pass gives the same file. |
| `how_it_travelled.manifest.json` | It records the date of the run and the SHA-256 of two JSON files that hold the run's own folder path. | Expected. The JSON files themselves match once the folder is written out. |

Also found and handled in the check itself: Godot gives every node a random `unique_id` each time it saves a shot
scene, so `.tscn` files are compared without those numbers; the renders from them match exactly.

## What this means

The same project files give the same video on this machine. The renders (Godot Compatibility renderer on a CPU,
Chrome pages, EffectCraft, ffmpeg) repeat exactly. Not tested yet: the same files on SAI's Windows laptop against
this Linux run. Different CPUs, drivers or builds of the same programs may change some pixels. `rebuild_check.py`
can show by how much: it reports how many frames differ and the first one.

Files: `studio/tools/rebuild_check.py`, `studio/tests/test_rebuild_check.py`, the fix in `studio/tools/rig_clips.py`
with its test in `studio/tests/test_rig_clips.py`, and the report in
`studio/projects/how_it_travelled/linux_run/rebuild_check.json`.
