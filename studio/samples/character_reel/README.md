# character_reel: a one-minute end-to-end test through the pipeline meta-wrapper

Job: `job.json` (format `pipeline_job.v1`, run by `tools/pipeline.py`). The film is 60 s, 10 scenes x 6 s, 1080p30:

- 6 Godot shots of the two `sheet3d` character models from `D:/tins-lms/video-sample/character-test`
  (`model.bin` = girl 1.6 m, `monkey.bin` = monkey 1.0 m, both glTF binaries) rendered with the `pretty` look
  at 30 fps: `girl_front`, `girl_orbit`, `girl_close`, `girl_low`, `monkey_orbit`, `monkey_front`.
- 4 existing phase-2 sample clips as method interludes: kinetic type (`s12`), Manim (`s06`), Lottie (`s11`),
  anime.js (`s07`).
- Narration: 10 lines spoken by Kokoro (`am_michael`); cut sounds from `sfx_cuts.py`; transitions: fade, dissolve,
  slide-left, wipe-up, luma, flash, whip, zoomblur, dip, outro fadeblack.

Run it:

```bash
PY=<venv python>
$PY -I tools/pipeline.py run    samples/character_reel/job.json      # ~15-20 min (grade is ~12 min)
$PY -I tools/pipeline.py status samples/character_reel/job.json      # table; writes status.html
$PY -I tools/pipeline.py check  samples/character_reel/job.json
```

Then open `D:/video-studio-out/round5/char_reel/status.html` for the board and
`character_reel_1080p.mp4` for the film; `verify.json` holds the final checks.

Files here: `job.json` (stages, handoffs, inputs/outputs), `build.py` (stage glue: `models`, `clips`, `scenes`,
`mix`, `verify`; `clips --preview` renders one still per shot), `look.json` (grade look).

Camera note: the sheet3d characters face **+X** in Blender coordinates (not -Y), so all cameras sit on +X;
`orbit()` starts at +X and uses `cam_interp: hermite` for a smooth 360 degree turntable.
