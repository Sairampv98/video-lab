# Lion and rabbit: a run from the video script (Linux, 19 Dec 2026)

`lion_and_rabbit_720p.mp4` is the delivered video, re-encoded small for git (the run made a 1080p copy too).
Every one of the job's 19 stages passed (`pipeline_status.json`, `verify.json`): 61.8 s, 1920x1080, -14.0 LUFS,
-1.0 dBTP, captions and delivery files present.

* Third run, with the effects layer (`tools/vfx.py`, EffectCraft 0.26): dust behind the lion on the way to the well
  (s06), a splash and ripples in the well as s08 opens, and "Wits beat strength." over the last scene. Their
  EffectCraft projects are `../vfx/s06.ecproj` and `../vfx/s08.ecproj`; the vfx stage took 50 s.
* Second run, with walk, idle and talk clips (`tools/rig_clips.py`): every character walks, stands and talks.
* The lion was built by sheet3d from 12 pictures; the rabbit, the deer and the crown are stand-ins until their
  pictures exist (`PICTURES.md`). The crown is fixed to the lion's head bone.
* `shots/` holds the eight shot specs: edit a camera or a move there and run the job `--from godot`.
* `env/` holds each place's rootcause script, its trees-and-rocks script and `env.json` (stage centre, ground
  heights, objects, sky colours).
* `render_times.jsonl`: 0.63 to 0.94 s a frame at 1920x1080 on the CPU (Godot with lavapipe), 23 minutes for the eight
  shots. The colour grade took 11 minutes and delivery 4.
* Paths inside the JSON files are the test machine's.
