# Phase 3, step 12: faces, fingers and a bone tool (20 Dec 2026)

SAI asked for faces and fingers on the models, and a free tool that lets an LLM or a person add bones and joints.

## What was found first

sheet3d places the `head` joint half way up the head and the `neck` bone runs up to it, so the face was skinned to the
neck and the chest, not the head (on the lion, the muzzle followed `spine_2`). Head turns in the clips moved only the
top of the skull. The face step now fixes this on every character (the next sheet3d change should put the head joint
at the chin, so the fix is not needed).

## tools/bones.py

```
python -I tools/bones.py list    MODEL.glb [--json]
python -I tools/bones.py face    MODEL.glb --spec SPEC.json [--picture FACE.png] [--eyes 1] [--mouth Y]
python -I tools/bones.py apply   MODEL.glb SPEC.json --out OUT.glb [--report R.json] [--picture CHECK.png]
python -I tools/bones.py check   MODEL.glb SPEC.json
python -I tools/bones.py picture MODEL.glb --out FRONT.png [--bones] [--jaw 1] [--blink 1]
```

- A spec (`bones.v1`) is a list of ops: `add`, `move`, `reweight`, `remove`, `rename`. `add` hands the mesh inside a
  region (sphere, ellipsoid, box, capsule, cut by height or side) from chosen bones to the new joint, fading over
  `soft` metres; `mirror` adds the other side. Inverse bind matrices are rebuilt, so the rest pose never moves.
- `face` renders the front of the head from the model's own texture, finds the eyes (a symmetric pair of dark spots
  between the neck and the top of the head) and the mouth (the strongest dark line below them), and writes a spec:
  head fix, `jaw` (turns 10 degrees about the side axis) and `eye_l`/`eye_r` (squash toward the lower lid). The eyes
  were right on the lion, the girl and the cyclops; the mouth was right on the lion only (the girl's chin shadow and
  the cyclops's nose won), so the picture is shown at the models review stop and `--mouth Y` fixes it.
- The picture has a 5 cm grid with heights, so a person or an LLM that can read pictures can give positions.

## In the pipeline

- `script3d.py models`: after a sheet3d build, the character's spec in `projects/<id>/bones/<char>.json` is applied
  (written by `face` the first time). Editing it rebuilds that model on the next run. The face picture and the spec
  are on the models review sheet.
- `rig_clips.py`: fingers curl a little in every clip, about each finger's own axis toward the palm (the palm side is
  the thumb's side); `--grip r` closes the hand round a held prop (script3d passes it when a character `holds`
  something); a new `point` clip; a `blink` clip; idle and talk blink once; talk moves the jaw about 4.5 times a second.
- `script3d.py shots`: a character with face joints gets a `face` track in its shot: the jaw opens on each syllable of
  its own voice lines (from the voice's word times; lines are matched by `who`) and the eyes blink every 2.5 to 5 s
  (seeded, the same every run). Its talk clip now runs while it actually speaks.
- Godot: `face_player.gd` sets the jaw and eye bones after the AnimationTree on every frame, from the shot time only.

## Tested

- `tests/test_bones.py` (5): rest pose unchanged after add/move/remove (inverse bind matrices), weights sum to 1, the
  jaw takes exactly its region, mirror, move keeps children, remove gives the mesh to the parent, fingers curl toward
  the palm, the clips carry jaw, eye and finger channels.
- 68 studio tests pass, these included (bones, clips, stages, Godot two-way, review, rebuild, timeline, scenes, vfx, pages).
- `how_it_travelled` s02 rebuilt: the lion's spec was written on its own, applied in about 1 s; 303 frames rendered
  in 140 s. The lion blinks at 1.2, 4.7 and 8.1 s and its jaw follows "Then I will fight him!".

## Mouth inside (added the same evening, SAI's pick)

- New op `{"op": "mouth", "jaw": "jaw", "y": Y, "half_width": W}`: deletes the row of triangles that crosses the mouth
  line across the mouth's width (35 on the lion), splits the weights hard at the line (below: jaw, above: head, eased
  toward the corners and within about 1 cm of the line only, so the nose and chin don't stretch), and adds a dark
  closed shape behind the lips (`mouth_inside` material, double sided) whose front follows the skin, upper half on
  the head and lower half on the jaw. Shut, it shows as a thin dark mouth line.
- `face` now measures the mouth's width from the picture and sets the jaw angle to open the lips by about 2% of the
  height (8.7 degrees and about 4 cm on the lion).
- s02 rendered again (180 s): the lion's mouth opens dark on "Then I will fight him!".
- Also checked, for SAI: kaminos's UniMate runs from its own PyTorch code on a CPU (kaminos captured its accuracy
  fixtures that way), so no WebGPU translator is needed. Its weights are CC BY-NC 4.0 (non-commercial).

## Limits

- No teeth or tongue yet; the inside is one dark colour.
- Blinks squash the painted eye; there are no eyelid meshes.
- Stand-ins (the hare) have no skin, so no face.
- Mouth shapes for different sounds (visemes) are not made; the jaw only opens and shuts. Rhubarb Lip Sync (MIT)
  could give mouth shapes from the voice if we add mouth shapes to the models.
