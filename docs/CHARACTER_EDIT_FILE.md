# One small edit file per character (23 Dec 2026; built except `shape` and the rig editor)

Step 7 of `docs/CLOUD_NEXT.md`. SAI said on 23 Dec to make a small one. **Built in round 49** (`tools/char_edit.py`): the sections
`bones`, `moves`, `face`, `grips` and `log`, applied by the models step after every build, and `script3d.py check` reports their
mistakes. **Built on cloud-batches (28 Dec, batch 78):** the section `hands`. **Built on cloud-studio (24 Dec):** `char_edit.py` is the one writer (`add`, `drop`, `list` on the command line,
`add()` and `drop()` for other tools); the desk's Models page lists each character's edits with Remove and has an Add line, both
through it; and the `clips` section. **Not built yet:** `shape` (Sculpta strokes; needs sheet3d, which belongs to the other
session) and the rig editor writing to it (there is no rig editor in video-lab yet: Mesh2Motion's web editor is planned as the
last step, after the clips are right, row "Rig editor for people"; when it comes it calls `char_edit.add` and `drop` like the
desk). The rest of this page is the whole proposal, with what was built marked. The choice it answers is in
`docs/DECISIONS_ANIMATION.md` under "To decide later" ("How the editor and the LLM share edits": the suggested way is this file).

## Using it

```
python tools/char_edit.py new  projects/<id>/script.json sam              an empty file
python tools/char_edit.py add  projects/<id>/script.json sam clips '{"walk": [{"stride": 0.9}]}' --what "shorter steps"
python tools/char_edit.py list projects/<id>/script.json sam              every edit, numbered
python tools/char_edit.py drop projects/<id>/script.json sam 1            take edit 1 out
python tools/char_edit.py check projects/<id>/script.json                 every file's mistakes
```

`add` and `drop` check the whole file before they write and write nothing on a mistake; each adds a `log` line with who
(`--by`, `hand` unless given; the desk writes `desk`). The file is always written in the same layout, so a diff shows only the
change. `bones` and a list of `moves` are appended to; `face`, `grips` and `clips` take `{key: value}` merged over what is there.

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
    "walk": [{"pace": 0.9}, {"stride": 1.1}],
    "wave_hand": [{"mirror": true}]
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
- `clips` (built): `{motion script: [changes]}`, the changes in the motion script's own words (`tools/motion_script.py` KINDS:
  pace, stride, size, turn, hips, mirror, trim, repeat, at_least, borrow), made on top of the script for this character only,
  each time the clips are built; the clip keeps its name. An edit of `walk` also goes on every styled walk (`walk+tired`); an
  edit of exactly `walk+tired` goes on that one only, after the walk's. `check` and `add` make the changes once on the script,
  so a value it cannot take (`"pace": 9`) is named then and not at a build. The clips step prints a line for each clip it
  changed and a WARN for an edit of a clip the character does not play. It works for clips that come from motion scripts
  (`animation.from: "script"`, people only); for ready-made Mesh2Motion clips it has nothing to change and says so.
- `grips`: how a prop is held, over what `tools/hold.py` works out from its size.
- `hands` (built, batch 78): real hands for realistic people, astra-hand's mesh (`tools/hand_mesh.py`, kit in `assets/hands`).
  `{"preset": "woman", "size": 1.1, "tendons": 0.3, "r": {"index_length": 1.05}, "mesh": "film"}`: the sliders of
  `python tools/hand_mesh.py info` (size, palm width and thickness, length and thickness of all fingers and of each one, tips
  pointed to blunt, tendons, veins, knuckles, creases, plumpness, nail length and shape up to a claw, colour, nail colour, wrist
  width, the thumb at rest). Both hands follow one set; `"l"` or `"r"` changes one side only. The models step makes the hands
  again after every build from the untouched kit and these numbers, so they survive a rebuild from new pictures; taking an entry
  out goes back to the state before, byte for byte, and taking the whole section out gives sheet3d's own hands back. `add` merges
  `{key: value}` (and `"l"`, `"r"` one level deeper); a value `null` takes the key out. A hand sculpted in Blender and saved with
  the same points is kept as a difference on top of the sliders: `python tools/hand_mesh.py sculpt SCRIPT.json CHARACTER
  saved.glb --out OUT` copies it to `models_edit/<character>_hands.glb` and adds `"sculpt": {"file", "over"}` (the numbers it was
  sculpted on); a model with other points is refused in one sentence. The desk's Models page has the sliders and a picture of the hand.
- `log`: who changed what, newest last; read by people, never applied.

## How it is applied, and who writes it

1. sheet3d builds the model; the `shape` strokes go into `model.sculpta` before it runs (a stroke whose bone is gone is left out,
   with a WARN line naming it).
2. The models step applies `bones`, then `face`, then makes the clips with `clips` and `grips`.
3. One tool writes it, for both the rig editor and an LLM: `tools/char_edit.py new | check | show | list | add SECTION JSON | drop N` (built).
   It refuses keys it does not know, checks every place against the built model, and writes the file in a fixed layout so that
   a diff shows only what changed. The rig editor sends its changes through the same tool, so the two cannot write different
   forms.
4. The review desk's Models page lists each character's edits with a Remove button and an Add line (section, the change as
   JSON, words for the log), both through `char_edit.py` (built). A change alters the build's cache key (`char_edit.key`), so the
   next **Run on / re-render** builds that character again; the desk does not start it by itself.

## What it does not do

- It does not keep a whole Blender model. `models_edit/<character>.glb` stays as it is, for changes no stroke can make; the desk
  says when one is in use, because it hides new pictures.
- It does not touch tinyNeDO's files or the sound steps.

## Decided

1. This file (SAI, 23 Dec), not edits stored inside the GLB.
2. `bones`, `face`, `grips`, `clips` first; `shape` later, by the sheet3d session.
3. The rig editor later: it does not exist yet, and DECISIONS_ANIMATION.md puts it last, after the clips are right.
