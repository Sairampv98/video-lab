# Phase 2, step 8: the VFX layer in EffectCraft

Done on 20 Dec 2026 India time (19 Dec UTC), branch `linux-validation`, after SAI chose it.

## The choice

EffectCraft 0.26.0 (storytold/effectcraft, MIT or Apache-2.0, already pinned in video-lab) is the VFX project file.
It passed every test this step needed:

* It runs on Linux with no screen. `effectcraft-cli` builds a project from a list of commands, renders a still in about
  0.5 s and a 1080p clip at about 10 frames a second on this CPU (8.5 s of s08 in 30 s).
* Its project file (`.ecproj`) is plain versioned JSON: every layer, effect, key and comment can be read back, so the
  pipeline can tell what a person changed.
* The same file opens in the EffectCraft app on Windows and Linux, with After Effects-style layers, 308 effects
  (particles, rain, snow, glow, wipes, text) and keyframes.

So no other tool was needed.

## What changed

| Piece | File | What it does |
|---|---|---|
| Effects step | `studio/tools/vfx.py` (also `script3d.py vfx`) | For each scene with `vfx` cues or `on_screen_text`: reads the shot spec, puts each cue's 3D point on screen frame by frame with the same camera maths as the Godot render, works out pixels per metre there, writes or updates `projects/<id>/vfx/<scene>.ecproj` (the Godot clip as footage plus one `auto_` layer per cue), renders it over the clip to `clips/<scene>_fx.mp4` and points `clips.json` at it. |
| Effects | `vfx.py` | `splash` (a column of drops at real gravity, hidden below the near edge of the water), `ripples` (three rings that grow and fade, flattened to the camera's angle), `dust` (puffs that trail a walking character), `sparkle`, `glow`, `flash`, `rain`, `snow`, and `on_screen_text` as a text layer near the top, clear of the captions. Sizes are in metres. |
| Keeping your edits | `vfx/<scene>.auto.json` | A hash of each `auto_` layer the run made. Next run: a layer you added is kept; an `auto_` layer you changed is kept as you left it; one you deleted stays deleted; untouched ones are made again from the script. `--reset auto_splash_1` (or `all`) brings the script's version back. |
| Script field | `schemas/video_script.v1.json`, `templates/VIDEO_SCRIPT.md` | `vfx: [{type, at, up_m, t, size_m, color, amount}]` per scene; the template's edit table, fields, AI prompt and limits are updated. |
| Pipeline | `projects/lion_and_rabbit/job.json` | A `vfx` stage between `render` and `plan` (19 stages). The story now has dust behind the lion walking to the well (s06), a splash and ripples in the well as s08 opens, and "Wits beat strength." drawn at last. |
| Setup | `tools/linux/setup_linux.sh`, `studio.env`, `studio.linux.env` | Downloads EffectCraft 0.26.0 for Linux (checked against sha256 `d176035e…`) and adds `EFFECTCRAFT_CLI`. |
| Test | `studio/tests/test_vfx.py` | The screen position matches the Godot camera basis (roll included); a splash keys its emitter every frame and stops; with EffectCraft: its particle units still match vfx.py's, and an edited scene (one layer changed, one deleted, one added) keeps all three edits over two runs, then `--reset all` restores the script's layers. 8 tests, 2 s. |

Pictures: `img/vfx_splash_ripples_text_dust.jpg` (the splash, ripples, text and dust in the rendered clips),
`img/vfx_s08_before_after.jpg` (s08 before and after the effects).

## How to edit an effect by hand

1. Run the pipeline once, so `studio/projects/<id>/vfx/<scene>.ecproj` exists.
2. Open it in EffectCraft. The comp is `<scene>_vfx`; the Godot clip is the bottom layer.
3. Move, recolour or retime an `auto_` layer, delete one, or add your own layers. Save.
4. Run `python -I tools/pipeline.py run projects/<id>/job.json --from vfx`. It says which of your changes it kept.

## Test result

The lion and rabbit job ran again from the new `vfx` stage: all 19 stages passed (61.8 s, 1920x1080, -14.0 LUFS,
-1.0 dBTP). The vfx stage took 50 s for two scenes (s06 17 s, s08 30 s, both 1080p); grading took 11 minutes and
delivery 3. The delivered video uses `s06_fx.mp4` and `s08_fx.mp4`, and the text sits clear of the captions. A frame
of s08 without effects is within 0.5 of the Godot clip's mean colour (the clip is re-encoded once, at 20 Mbit/s).
The new video is `studio/projects/lion_and_rabbit/linux_run/lion_and_rabbit_720p.mp4`.

The edit test was also run by hand on s08: recolouring the splash, deleting the text and adding a title in EffectCraft,
then running the step twice. Both runs kept all three edits and remade only the ripples; `--reset` gave back the same
layers as the first run (same hashes).

## Limits

* Effects are drawn over the picture, so nothing in the shot passes in front of them. A splash hides its drops below
  the near edge of the water to make up for this; dust behind a character still shows over them.
* Effects follow points, not shapes: no fire on a body, no water that fills a container, no shadows from the effects.
* In s07 (the lion's close-up) the well is out of frame, so the splash went to the start of s08 instead. The script
  cannot yet ask for an extra shot of the well; that is a job for the camera, not the VFX layer.
* Particle looks are tuned by rule (real gravity and sizes in metres), not by an artist. Change them in EffectCraft
  and the change is kept.
