# Phase 3, step 14: review desk fixes from the Windows test, FilmCraft, and outside reviews

SAI ran the review desk on Windows and wrote down what was unclear or broken. Each finding and what changed:

| Finding | What changed |
|---|---|
| EffectCraft and Godot: no idea where the file is, so it can't be saved | Every Edit row shows **How to save** for that program, the full path, **Copy path** and **Show in folder** |
| No picture editing, because there were no pictures | The pictures step has a button to the **Pictures and prompts** page, and an empty picture list says where to drop pictures |
| The env stage, validate, deliver and verify are unclear | Every step has a "What this step does" box in plain words (`STAGE_HELP` in `tools/review_desk.py`) |
| "Can't use env file" | A program that isn't found says "X is not installed", gives its download page and the `studio.env` line; on Windows the usual install folders of Audacity, Blender, Krita/GIMP and FilmCraft are tried first, so a default install needs no `studio.env` line |
| Render says "edit in EffectCraft" | Only the vfx step offers EffectCraft; render says Godot draws the shots |
| Plan has no visual edit; Shotcut is unfamiliar | **FilmCraft** edits the whole timeline (below), on the join step's video |
| No edit in sfx; mix's edit not set up | Audacity opens **your own copy** in `projects/<id>/sound_edits/`, so a rerun never overwrites it; the mix uses it on every run. `projects/<id>/mix.json` sets music, effects and per-stem levels |
| Captions in a text editor | A **Captions** page: the video with its sound, a waveform with every caption as a box, and a table to change words, start and end; the video shows your text live. Saved to `projects/<id>/captions_edit.json`, used by every captions run |
| Pictures and prompts are a separate thing | It has its own entry in the side list, apart from the steps |

## FilmCraft (timeline editing)

FilmCraft (storytold/filmcraft, MIT/Apache, Rust, runs on CPU) opens and saves OpenTimelineIO. The bridge:

* `tools/editor_export.py ... --to filmcraft` writes `NAME.otio` (`editor_bridge.to_otio`) and makes `NAME.fcproj` with
  `filmcraft-cli import NAME.otio --save-as NAME.fcproj`, then opens FilmCraft on it.
* After you save in FilmCraft, `tools/editor_import.py --project NAME.fcproj` reads it back: `filmcraft-cli exec
  file.exportOtio` writes OTIO, `editor_bridge.from_otio` turns it into the same editor timeline as the Shotcut reader,
  and the scene list, clips and voice timing are rebuilt as before.
* FilmCraft keeps only its own metadata on a save, so each clip's scene id comes back from `NAME.editor.json` by its
  media file. It also writes media paths relative to the project; they are resolved against the project's folder.
* Tested here with the real story: an untouched round trip changes nothing; deleting s03 with its voice line and
  trimming s01 by a second in FilmCraft (its own commands, headless) came back as "s03 removed, s01 12.33 s". FilmCraft
  rendered a frame of the edited timeline in 0.7 s on CPU.
* `studio.env`: `FILMCRAFT` (the app) and `FILMCRAFT_CLI` (`filmcraft-cli`, in the same folder in the release; either
  finds the other).
* In FilmCraft, delete a scene together with its voice line on A1 (A1 is sync-locked). A transition is a marker at the
  cut, such as `transition dissolve 0.5s`, as in Shotcut, or one of FilmCraft's own transitions on the cut (read back
  since 21 Dec, decision 16: `editor_bridge.FILMCRAFT_TRANSITIONS` maps each to the nearest of ours).

## Hand edits tested with Blender's Python

`pip install bpy` (Blender 5.3 as a Python module) in its own environment played a person's edit: open the lion with
`model_edit.py`'s script, cut through the head (1,237 new edges), add an `ear_tuft` bone with its own weights, save.
The save wrote the .glb, the jaw and eye "face" extras survived, the 53 old joints kept their rest poses (largest change
3.6e-7), and the models stage used the edit and animated the new bone with a "moves" entry.

* `BLENDER_PY` in `studio.env` (a Python with bpy) writes the .glb from a .blend with no Blender install; opening the
  window still needs Blender.
* A move's `axis` can now be a word: `side` (swings forward and back), `up` (turns), `forward` (leans), or `[x, y, z]`.
* Weights painted in Blender share a vertex between bones; normalise them (Weights > Normalize All) so a new bone
  moves its part fully.

## Outside reviews

`docs/review/EXPERT_REVIEW_PROMPTS.md` holds a setup prompt, six expert prompts (video maker, animator, VFX, SFX,
mixing engineer, UI/UX) and a merge prompt, for another model to test this branch on SAI's computer. The builder
should not also be the judge.

## The other ArtCraft apps

See `docs/review/ARTCRAFT_APPS.md`.
