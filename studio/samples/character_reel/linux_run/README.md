# Character reel, made on Linux (19 Dec 2026)

The `character_reel` job (`samples/character_reel/job.json`) run end to end on Ubuntu 24.04 with no GPU:
13 of 13 stages done, `verify.json` all checks true (60.0 s, 1920x1080, -14.0 LUFS, -1.0 dBTP).

```
export STUDIO_ENV=$PWD/studio.linux.env VL_NO_MUSIC=1
python -I tools/pipeline.py run samples/character_reel/job.json
```

`VL_NO_MUSIC=1` because the Stable Audio models could not be downloaded on that machine: the four method samples it
uses (`inputs/`) have narration and no music bed. The reel's own mix (voice + procedural SFX) is complete.

## What is here

| File or folder | Made by | What it is |
|---|---|---|
| `character_reel_720p.mp4` | deliver | the finished video, 720p |
| `character_reel_sheet.jpg` | deliver | contact sheet |
| `models/girl.glb`, `models/monkey.glb` | input (sheet3d) | the two rigged sheet3d characters |
| `inputs/*.mp4` | input (`samples/run.py` on Linux) | the Manim, anime.js, Lottie and kinetic-type samples the reel cuts to |
| `girl_shots.json`, `monkey_shots.json` | clips | the Godot shot specs (cameras, frames, look) |
| `clips/*.mp4` | clips | the six Godot 4.8 shots |
| `character_reel.scenes.v1.json`, `clips.json` | scenes | the scene list and clip lengths |
| `timeline.json` | plan | starts, blends, cut times, voice placement |
| `voice/` | voice | Kokoro narration per scene, with word timings |
| `sfx/sfx_events.json` | sfx | where each whoosh, riser and impact lands |
| `mix.report.json` | mix | loudness of the mix |
| `captions.srt`, `.vtt`, `.ass`, `chapters.txt`, `description.txt` | captions | captions, chapters, upload text |
| `character_reel.edl`, `character_reel.manifest.json` | deliver | CMX3600 edit list and the manifest with sha256 |
| `pipeline_status.json`, `status.html` | pipeline.py | the status board of this run |
| `timings.linux.jsonl` | every stage | wall time and peak RAM of each step on Linux |

Left out to keep the repo small, all remade by the same command: the 1080p video (65 MB), the lossless masters
(`joined.mkv` 220 MB, `graded.mkv` 1.1 GB, Godot AVI files), `mix.wav` and the SFX WAV stems (57 MB). Paths inside the
JSON files are the test machine's (`/home/user/studio-out/...`).

## Times on the 4-core cloud machine

| Stage | Time |
|---|---|
| clips: 6 Godot shots, 180 frames each, Forward+ on software Vulkan | 777 s (0.64 to 0.74 s a frame, 1.2 to 1.4 GB) |
| join | 36 s |
| voice (Kokoro) | 13 s |
| mix | 9 s |
| grade (numpy) | 752 s |
| deliver | 127 s |
| total | about 29 minutes |
