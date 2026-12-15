---
title: Low-poly models in sculta, text added in Godot with Label3D
summary: The e01-01 set (dictionary with 6 flippable pages, desk, room props, a simple human) written as sculta text, built to small GLB files with named parts and hinge pivots, dropped into Godot by node name, and given real typeset text with Label3D and the OFL Inter font.
tool: sculta (built from source, run as a tool) + Godot 4.8 Label3D + previz2godot model drop-in
group: 3D modelling (code-first props) into Godot
licence: sculta GPL-3.0-or-later as a tool; the .sculta sources, GLB files and Godot scenes are ours; Inter SIL OFL 1.1
verdict: Good for clean low-poly props an agent can write and fix as text. Keep all lettering out of sculta (capitals only, fixed font) and add it in Godot, where it stays sharp and editable.
hero: guide/img/sculta_to_godot.png
repo: https://github.com/wrong-nebula/sculta
---

## What it is

sculta builds 3D models from a short text language (primitives piped through operations). For round 3 we wrote four
models for the cold open: the **dictionary** (two covers, a rounded spine, two page blocks, six single sheets that
flip, a ribbon), the **desk**, the **room props** (lamp, mug, pencils, shelf and books) and a **simple human** for
rigging. Text such as the title on the cover, the headwords and the definition of "quokka" is not modelled: it is added
in Godot with `Label3D`, which renders real font glyphs.

## How it works from first principles

* **Named parts.** Each top-level assignment in a `.sculta` file (`Book_Page_01 = ...`) becomes one named node and
  mesh in the GLB. The shot spec refers to parts by these names, so a model can be replaced without touching the shot.
* **Pivots.** `| pivot((x, y, z))` puts a part's origin on its hinge. The spec rotates objects about their origin, so
  a page with its pivot on the spine flips correctly in the previz and in Godot.
* **Limits we kept to:** at most 200,000 faces a model (ours: 220 to 2,186 triangles), at most 128 sides on a
  cylinder or sphere, text in capital letters only with a fixed font (we used none), and no editor (the source text is
  the model).
* **Text in Godot.** A `Label3D` is a flat quad of font glyphs. Its `pixel_size` sets the size: with Inter, capital
  height = 0.727 x font size x pixel_size, so previz2godot sets pixel_size = height / (0.727 x 96) for a 96 px font.
  Labels are unshaded by default so the text stays the exact palette colour under any light.

## Install

sculta is built from source in `vendor/sculta` (see the sculta guide). Godot 4.8 is in studio.env. The Inter font
and its OFL licence are in `studio/fonts/`, copied into each Godot project's `fonts/`.

## Steps

### 1. Write the model

`round3/e01-01/models/dictionary.sculta` (43 lines). Units are metres, Z up. Every moving part's pivot is on
the spine. A comment block at the top says how each part moves, for the next person (or agent) who edits it.

### 2. Build and check

```bash
node vendor/sculta/bin/sculta.mjs eval --scene --out D:/video-studio-out/round3/models/dictionary.glb \
  --render D:/video-studio-out/round3/models/dictionary.png --view iso round3/e01-01/models/dictionary.sculta
$PY -I tools/glbinfo.py D:/video-studio-out/round3/models/dictionary.glb
```

![sculta's report: one line per named part, all watertight; then the GLB stats](guide/img/term_build.png)

The build is deterministic: rebuilding gave a byte-identical GLB.

### 3. Drop the models into the shot

In the spec, an object names its GLB and node: `model={'glb': 'models/dictionary.glb', 'node': 'Book_Page_01'}`.
`previz2godot.py --models` saves that mesh as `shots/parts/dictionary__Book_Page_01.res` and puts it under the
object, hiding the stand-in boxes.

### 4. Add the text

```python
{'object': 'Book_Cover_Front', 'name': 'Cover_Title', 'text': 'DICTIONARY', 'at': [0.1, 0.035, T / 2 + 0.0008],
 'rot': [0, 0, 0], 'height': 0.016, 'font': 'fonts/Inter-Bold.otf', 'color': '#E8C66A', 'width': 0.14, 'shaded': True}
```

Each label becomes a `Label3D` child of its object, so it moves and flips with the part. Cover text is shaded so it
sits in the scene's light; page text is unshaded so it stays crisp ink.

![The sculta model as built, and in the Godot shot with its text](guide/img/sculta_to_godot.png)

## Measured here

| Model | Triangles | GLB size | Parts |
|---|---|---|---|
| dictionary | 220 | 21.6 KB | 12 |
| desk | 248 | 14.6 KB | 1 |
| props | 2,186 | 74.6 KB | several |
| human (before rigging) | 1,852 | 52.6 KB | 1 |
| human rigged by Mesh2Motion | 1,852 | 209.9 KB | 1 mesh, 28 joints, 5 clips |

All four models together are under 165 KB and 4,600 triangles. sculta built the dictionary in 34 ms.

## What went wrong

* An open book's spine is not a flat slab: the first version stuck up between the pages. The spec now squashes the
  spine to 42% of its height as the book opens.
* Text in the glow pass: a glow threshold of 1.1 put a haze round thin page text. The pretty look uses 2.5.

## Licence

sculta is GPL-3.0-or-later and runs here as a tool; the models it makes are ours. Inter is SIL OFL 1.1.

## Verdict

Use sculta for low-poly props and sets that an agent writes and edits, with pivots on hinges and parts named for the
shot. Put every letter in Godot.
