# CC0 sample: one character to try the steps on

A man in a grey polo shirt and jeans, as eight character-sheet pictures in `sample_pictures/walker/`, so the model,
face, bone, clothes-layer and Blender steps can be tried without anyone's own pictures (decision 17).

**Licence: CC0 1.0.** The pictures are renders of "Male 10" from the Mesh2Motion app's model library
(github.com/Mesh2Motion/mesh2motion-app, `static/assets/human/variations/psx-10.glb`, made by elbolilloduro). Mesh2Motion
releases its 3D models under CC0 (its `LICENSE-CC0.MD`; `src/lib/RigConfig.ts` lists the few that are CC-BY or CC-SA,
and this one is not among them). The renders, `script.json`, `job.json` and `bones/walker.json` are CC0 too.
Unlike `pictures/` in the other projects, `sample_pictures/` is kept in git.

## Run it

    python -I tools/pipeline.py run projects/cc0_sample/job.json

or step by step (`$OUT` is where the output goes):

    python -I tools/script3d.py models projects/cc0_sample/script.json --pictures projects/cc0_sample/sample_pictures --out $OUT

That builds the model from the eight pictures in about 30 s on a CPU, finds the face and writes `bones/walker.json`
(head pivot at the chin, a jaw, two eyes: check `$OUT/work/models/walker/` and edit any position), splits the shirt
and jeans off the body as a clothes layer (`"layers": {"clothes": ["top", "bottom"]}`, see `LAYERS.md`), and makes the
walk, turn and talk clips.

Things to try:

* **Bones:** edit `bones/walker.json` (`tools/bones.py`, see its `--help`) and run the models step again.
* **Blender, both ways:** `python -I tools/model_edit.py open projects/cc0_sample/script.json walker --out $OUT`, change
  the model and save; every save writes `models_edit/walker.glb`, which the next models run uses. With no Blender window,
  `BLENDER_PY` (a Python with `pip install bpy`) writes the .glb from a saved .blend.
* **The review desk:** the models page shows the model, its generators and the clothes and hair row.
* **TextureCraft:** on the desk, Edit in TextureCraft paints the model's colours (`studio/MATERIALS.md`).

## Making the pictures again (or from another CC0 model)

    node tools/sheet_views.mjs psx-10.glb --out projects/cc0_sample/sample_pictures/walker --id walker --arms 50

`--arms` lowers the arms from the T-pose into the A-pose that `CHARACTER_SHEET_PROMPT.md` asks for. The pictures in git
were then reduced to 256 colours to keep them small (about 90 KB each).

The sample found two faults, both fixed on 21 Dec: the hands came out paler than the arms (they now take their colour
from the hands in the front picture), and the clothes split lost the picture texture (it keeps it now). What it still
shows: the PSX model's low-resolution face gives a soft face, and the fingers sit close together (try
`"finger_spread": 2` in `script.json`).
