---
title: Hand-edit a sculta GLB in Blender and bring it back to Godot without breaking the shot
summary: Blender 5.3 used as a tool on one model: import the dictionary GLB, merge the split vertices, bevel the covers, add a title plate parented to the front cover, export a GLB. Node names, pivots and materials survive, so the shot spec and previz2godot keep working.
tool: Blender 5.3.1 (glTF 2.0 importer and exporter v5.3.43), scripted with Python so the edit can be repeated and timed
group: 3D modelling (hand edits)
licence: Blender GPL-2.0-or-later, run as a tool; the model and the script are ours
verdict: Safe for hand edits, with one rule: never rename or re-origin a part the spec animates. Merge by Distance before any bevel, because the glTF importer splits vertices at sharp edges.
hero: guide/img/blender_edited_annotated.png
repo: https://projects.blender.org/blender/blender
---

## What it is

sculta writes models as text and has no editor. When a model needs a touch that is easier by hand (a bevel, a small
added part, a UV fix), Blender can open the GLB, change it, and export it again. The risk is breaking what the shot
relies on: the part names, the pivots (each page turns about the spine) and the material names. This guide shows the
edit and the checks.

## How it works from first principles

A GLB stores a tree of nodes, each with a name, a transform (its pivot) and a mesh. Blender's glTF importer makes one
object per node, keeping names and transforms, and converts Y-up to Z-up. The exporter does the reverse. Two things
change on the way through:

* **Vertices are split at sharp edges.** glTF stores one normal per vertex, so a flat-shaded box arrives as six loose
  faces with no shared edges. A Bevel modifier then finds no edges to bevel (our first run: 20 faces in, 20 out).
  Merge by Distance first.
* **Meshes are rebuilt.** Triangle counts and vertex order change; anything that relied on vertex indices (none of
  ours) would break. Names, origins and materials stay.

## Install

Blender 5.3 from blender.org, path in studio.env (`BLENDER`). To keep the owner's own Blender settings untouched, the
scripted run uses a private settings folder (`BLENDER_USER_RESOURCES`), which also turns the splash screen off.

## Steps

### 1. Import

File > Import > glTF 2.0 and choose `D:/video-studio-out/round3/models/dictionary.glb`. The outliner lists the 12
named parts.

![The sculta dictionary in Blender, 12 named parts](guide/img/blender_imported_annotated.png)

### 2. Edit

* Select Book_Cover_Front and Book_Cover_Back. Tab into Edit Mode, Mesh > Clean Up > Merge by Distance (it removed
  16 and 72 split vertices), Tab back.
* Add a Bevel modifier (Amount 0.002 m, Segments 2) and Apply it; then Object > Shade Auto Smooth (30°).
* Add a cube, scale it into a thin plate on the front cover, name it `Book_Title_Plate`, give it the `paper_edge`
  material, and parent it to Book_Cover_Front (Ctrl+P > Object) so it turns with the cover.

![After the edit: bevelled covers and the new title plate](guide/img/blender_edited_annotated.png)

### 3. Export

File > Export > glTF 2.0, format GLB, +Y Up on, Apply Modifiers on. Save as `dictionary_blender.glb`.

The same three steps as a script, for repeat runs:

```bash
BLENDER_USER_RESOURCES=D:/video-studio-out/round3/blender-edit/userres "$BLENDER" --window-fullscreen \
  --python round3/blender-edit/edit_dictionary.py -- D:/video-studio-out/round3/models/dictionary.glb \
  D:/video-studio-out/round3/blender-edit/dictionary_blender.glb D:/video-studio-out/round3/blender-edit
```

### 4. Check it in Godot

```bash
"$GODOT" --headless --path round3/pilot-gator --script res://check_glb.gd -- res://models/dictionary.glb res://models/dictionary_blender.glb
```

![Godot reads both files: same names and pivots, one new child part](guide/img/term_check.png)

## Measured here

| | Before (sculta) | After (Blender) |
|---|---|---|
| Size | 21.6 KB | 28.0 KB |
| Triangles | 220 | 712 |
| Nodes | 12 | 13 (Book_Title_Plate, child of Book_Cover_Front) |
| Pivots changed | | none (checked for all 12 parts) |
| Materials | leather, paper, paper_edge, ribbon | the same four |

The whole scripted run (start Blender, import, edit, two screenshots, export) took 12 s with 0.7 GB peak RAM.

## What went wrong

* The bevel did nothing until the split vertices were merged (see above).
* Blender 5.3's first start shows a Quick Setup splash and writes preferences to the user's AppData. The scripted run
  now uses its own settings folder; the AppData folder made by the first runs was removed again.

## Licence

Blender is GPL-2.0-or-later and runs here as a tool; its output is ours.

## Verdict

Use Blender for hand touches on sculta models. Keep names and origins of animated parts, merge before bevelling, add
new parts as children of the part they move with, and run the Godot check before rebuilding the shot. If the edit
should last, port it back into the .sculta source (sculta has `bevel`), so the text stays the master copy.
