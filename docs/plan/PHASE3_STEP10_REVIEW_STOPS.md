# Phase 3, step 10: review stops, the review desk, and a faster Godot renderer (Dec 20, 2026)

SAI asked for review gates in `pipeline.py` (plan step 10): stop after each stage with a contact sheet, or run to
the end and take fix notes. While it was being built SAI added three things: an Edit button at each stop that opens
the right program on the exact file, a window that shows two assets side by side or flips between them, and a way to
see the original pictures with their prompts so a character can be prompted again. SAI also asked to switch Godot to
the Compatibility renderer for speed, and chose Audacity over SoundCraft for hand edits of sound.

## What was built

| Piece | File | What it does |
|---|---|---|
| Contact sheets | `studio/tools/review.py` | One JPG per stage from whatever it left: 8 frames of a video or the middle frame of each clip, waveforms with length, peak, RMS and loudness (LUFS, true peak), a clay render of each GLB from 0, 45 and 90 degrees (numpy, no Blender), picture thumbnails, the numbers in JSON files, the first lines of text files. A rebuilt sheet keeps the last as `prev.jpg` and lists what changed, by content hash and by value. |
| Review stops | `studio/tools/pipeline.py` | `run --review stop` pauses after each stage (exit code 3) until `approve`; `run --review end` runs through and builds every sheet and `OUT/review/index.html`. `note`, `notes [--json]`, `resolve` and `fix` work on `OUT/review/notes.md`, a plain Markdown file a person or an LLM can also edit by hand. `fix` re-runs from the first stage with untried notes, forcing those stages, and remembers what it tried. A stage that re-runs after it was accepted becomes `stale` and asks for a new look. |
| Review desk | `studio/tools/review_desk.py`, `studio/tools/review_desk/desk.html` | `pipeline.py desk JOB` opens a desktop window (Chrome app mode, 127.0.0.1 with a one-time key). Every stage's clips and sounds play, models turn in 3D (three.js), one or two at a time: side by side, or flipped with the space bar, with "play both". Edit buttons open the program that owns the file (below). The desk sees the file change when you save, or you press Keep as is; Re-render runs the pipeline from the first stage your edits feed, with stops or straight through. |
| Pictures and prompts | the desk's last page | Each character, prop and place: your pictures next to the prompts that asked for them (Copy buttons), the description fields from `script.json` to change and save (the old script stays as `script.json.bak`), a drop box for a new picture of one view (the old one moves to `pictures/<id>/_old/<time>/`), and buttons to make new prompts or re-render from the models. |
| Compatibility renderer | `studio/tools/script3d.py`, `shot_look.gd` | 3D shots now render with Godot's Compatibility renderer (OpenGL) by default; `"renderer": "forward_plus"` in the script, or `--renderer`, brings back the full look. `shot_look.gd` lowers exposure to 0.68 under Compatibility so the brightness matches Forward+. |

### Which program each Edit button opens

| Stage's file | Program | Re-runs from |
|---|---|---|
| a 3D scene's clip, or its `godot/shots/sNN.tscn` | Godot editor, on that scene of the job's Godot project (press the video-lab Save edits button to keep the edit) | render |
| an `_fx` clip | EffectCraft, on `projects/<id>/vfx/sNN.ecproj` | vfx |
| the joined edit | Shotcut, on the edit exported by `editor_export.py`; on save `editor_import.py` reads it back into the scene list | validate |
| a model (`.glb`) | Blender, with a handler that writes the GLB back when you save the .blend | godot |
| a sound | Audacity | the next stage |
| a picture | `IMAGE_EDITOR` (Krita or GIMP if installed) | the next stage |
| the stage's source | a text editor on `script.json` (or `look.json` for the grade) | the stage that reads it |
| the captions | a text editor on `captions.ass` | deliver |

Programs come from `studio.env`: `GODOT_EDITOR` or `GODOT`, `EFFECTCRAFT` (or the GUI next to `EFFECTCRAFT_CLI`),
`SHOTCUT`, `BLENDER`, `AUDACITY`, `IMAGE_EDITOR`, `TEXT_EDITOR`. A program that is not on the computer shows as
"not set up" with the file to open by hand. Windows `studio.env` now names `GODOT_EDITOR`, `EFFECTCRAFT`, `AUDACITY`
(at its default install path; install it yourself) and `TEXT_EDITOR=notepad.exe`.

## Results on How it travelled

- **Stop mode** walked the job stage by stage: after each `approve`, the next `run --review stop` either paused on
  the next sheet or re-ran a stage whose inputs had changed and paused on its new sheet.
- **A fix round**: a note on the godot stage ("Use the Compatibility renderer"), then `pipeline.py fix`. It re-ran
  godot, then render and every stage after it whose inputs changed, and rebuilt their sheets with the old ones beside.
- **Compatibility renderer**: the 12.6 s well shot (303 frames at 1080p) rendered in 132 s, against 260 s with
  Forward+, so about twice as fast. On a 48-frame 720p test, Godot's peak memory fell from 1,459 MB to 804 MB. The
  look loses SSAO and depth of field, and distant tree shadows come out lighter
  (`img/godot_compatibility_vs_forward.jpg`).
- Sheets take 1 to 16 s each (13 clips: 16 s; 10 models: 3.6 s; the 87 s mix with loudness: 1.5 s).

Screens: `img/review_desk_split.jpg` (two clips side by side with their Edit buttons), `img/review_desk_model.jpg`
(a model turning in 3D). The Pictures and prompts page is left out because it shows your own pictures.

## Tests

`studio/tests/test_review.py`, 8 tests: the clay render of a GLB, the notes file round trip, stop mode stage by
stage, run-through then fix and resolve, a re-run after approval asking for a new look, the desk's edit, save and
re-render cycle, the pictures and prompts page (save fields, new picture, bad names refused), and the server refusing
requests without its key, from another origin, or for files outside the job.

## Limits

- A hand edit of a generated file (a GLB in Blender, a sound in Audacity, the captions) lasts until that stage runs
  again. Lasting changes belong in the script, the pictures, the Godot edits or the `.ecproj`, which the stages keep.
- The desk opens programs on this computer only. On the cloud machine the buttons were tested in a dry run.
- Re-prompting is by hand: the desk gives the prompt to copy; the pictures still come from your image model.
- The review page in a browser (`OUT/review/index.html`) can't write files; it gives the commands to copy. The desk
  can write, because it runs a small local server.
