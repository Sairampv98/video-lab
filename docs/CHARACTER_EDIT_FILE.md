# One small edit file per character (23 Dec 2026; the small version is built)

Step 7 of `docs/CLOUD_NEXT.md`. SAI said on 23 Dec to make a small one. **Built in round 49** (`tools/char_edit.py`): the sections
`bones`, `moves`, `face`, `grips` and `log`, applied by the models step after every build, and `script3d.py check` reports their
mistakes. **Not built yet:** `shape` (Sculpta strokes), `clips` (changes in the motion script's words), the rig editor writing to it,
and its list on the desk's Models page. The rest of this page is the whole proposal. The choice it answers is in
`docs/DECISIONS_ANIMATION.md` under "To decide later" ("How the editor and the LLM share edits": the suggested way is this file).

## What it is for

A character is built again from its pictures whenever they or sheet3d change. Changes made by hand afterwards must survive that:
in the rig editor (Mesh2Motion's web editor, row "Rig editor for people"), in Blender, or by an LLM. Today there are two places:

- `projects/<id>/bones/<character>.json` (`bones.v1`, `tools/bones.py`): joints added, moved, removed, renamed, reweighted, the
  mouth. Applied after every build, so it survives. The face spec the models step writes lives here too.
- `projects/<id>/models_edit/<character>.glb` (`tools/model_edit.py`): a whole model saved from Blender. It replaces the build, so
  it does **not** follow a rebuild: a new picture is ignored until the edit is dropped.

The edit file joins the first and gives the rest the same lasting form, in a file small enough for an LLM to read and write.

## Where and what

`projects/<id>/edits/<character>.json`, kept in git with the project. Format `character_edit.v1`:

```json
{
  "format": "character_edit.v1",
  "character": "sam",
  "shape": [
    {"stroke": "inflate", "at": {"bone": "arm_2_l", "along": 0.5}, "radius": 0.04, "amount": 0.01, "why": "thin forearm"}
  ],
  "bones": [ ...the ops of bones.v1, unchanged... ],
  "face": {"jaw": {"open_deg": 18}, "eyes": {"closed_scale": 0.1}},
  "clips": {
    "walk": {"pace": 0.9, "stride": 1.1},
    "wave": {"from": "greeting", "arm": "l"}
  },
  "grips": {"ball": {"hands": 1, "side": "r"}},
  "log": [
    {"when": "2026-12-23T19:40", "by": "rig editor", "what": "moved the jaw down 1 cm"},
    {"when": "2026-12-23T19:52", "by": "llm", "what": "thicker left forearm"}
  ]
}
```

- `shape`: Sculpta strokes added to the build's `model.sculpta` after the hull and before the colours are painted, as the hand
  and coat strokes are now. Only the strokes the script already allows (`inflate`, `deflate`, `crease`, `add`, `carve` with
  a capsule or a loft). Places are given on a bone (`{"bone", "along"}` or `{"bone", "offset"}`), never in metres from the
  feet, so a stroke stays on the forearm when a rebuild moves the arm.
- `bones`: the `bones.v1` ops, as they are today. The models step reads them from here; an old `bones/<character>.json` is read
  as if it were this section, so nothing breaks.
- `face`: the jaw's opening and the eyes' closing, over what the face spec found.
- `clips`: changes to a clip in the motion script's own words (`tools/motion_script.py`: pace, stride, size, turn, borrow ...),
  made again after each build of the clips.
- `grips`: how a prop is held, over what `tools/hold.py` works out from its size.
- `log`: who changed what, newest last; read by people, never applied.

## How it is applied, and who writes it

1. sheet3d builds the model; the `shape` strokes go into `model.sculpta` before it runs (a stroke whose bone is gone is left out,
   with a WARN line naming it).
2. The models step applies `bones`, then `face`, then makes the clips with `clips` and `grips`.
3. One tool writes it, for both the rig editor and an LLM: `tools/char_edit.py check | apply | add SECTION JSON | drop INDEX`.
   It refuses keys it does not know, checks every place against the built model, and writes the file in a fixed layout so that
   a diff shows only what changed. The rig editor sends its changes through the same tool, so the two cannot write different
   forms.
4. The review desk's Models page lists each character's edits with a Remove button, and re-runs from the models stage.

## What it does not do

- It does not keep a whole Blender model. `models_edit/<character>.glb` stays as it is, for changes no stroke can make; the desk
  says when one is in use, because it hides new pictures.
- It does not touch tinyNeDO's files or the sound steps.

## To decide before building

1. This file, or edits stored inside the GLB (the other option in DECISIONS_ANIMATION.md).
2. Whether `shape` strokes are wanted now, or only `bones`, `face`, `clips` and `grips` first (strokes are the largest part).
3. Whether the rig editor is wired to it in the same step, or later.
