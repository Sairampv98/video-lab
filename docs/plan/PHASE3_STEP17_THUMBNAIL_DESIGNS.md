# Phase 3, step 17: designed thumbnails, editable in VectorCraft and synced back to code

SAI's choice 1 in `docs/DECISIONS.md` on 21 Dec 2026 was the thumbnail stage. Partway through, SAI asked for more than
a frame: 3 or 4 composited SVG thumbnails made from the video's name and plot, built with the same tools that make
the video's pictures, editable in VectorCraft, with a two-way pipeline between the editor and the code an LLM writes.
How it works: `studio/THUMBNAILS.md`.

## What was built

| Part | What it does |
|---|---|
| `projects/<id>/thumbnails.json` | The designs, written from the title and plot (by an LLM, or a plain one written by code when missing). Format: `schemas/thumbnail_designs.v1.json` |
| `tools/story/thumbs.html` | Draws each design as one SVG, one `<g id>` per layer: paper, gradient, a video frame, the map (the map pages' land), characters and props rendered with three.js from the video's own GLB models in a pose of their clips (cut out, outlined), sketches from `cardlib.js`, words in Inter or Kalam, rough or clean shapes |
| `tools/thumbs.mjs` | Opens that page in headless Chrome (CPU) and saves each SVG and its 1280x720 PNG |
| `tools/thumb_designs.py` | The design file, the folders the editor opens, VectorCraft masters, and the way back: reads an edited SVG layer by layer and writes the change into `thumbnails.json` |
| `tools/thumbnail.py` | The `thumbnail` stage (after `deliver`, before `verify`); `sync` and `unfreeze` commands; `--frame-only` keeps the first version (best frame and title) |
| Frame picker | Kept: it chooses the frame for a `frame` layer (`pick: 1` = the best moment of a scene) |

## The four designs for how_it_travelled

| Design | Idea |
|---|---|
| **The trick at the well** (picked) | "A HARE FOOLED A LION": the lion big, the hare small, the well between them, an arrow |
| From India to Paris | The route of the book on the night map, the lion walking it |
| Hand-drawn | The video's own sketches (the well, the jackals) on palm-leaf paper, "The trick that travelled" |
| A frame of the video | The frame picker's best moment of s02, "HOW A STORY TRAVELLED" |

## The two-way loop, tested with VectorCraft itself

VectorCraft 0.26.0 has no Linux release, so its command-line tool was built from source (21 minutes on 4 cores). Its
round trip keeps every layer id. A person's edits were made with VectorCraft's own commands on `master.vectorcraft`
(move the hare's layer, move the title, change "HARE" to "RABBIT", delete the arrow, draw a star on a new layer), then
`thumbnail.py sync` was run:

| Edit in VectorCraft | Written into thumbnails.json |
|---|---|
| hare's layer moved | `"transform": "translate(-60 20)"` |
| title moved and its words changed | `"text": "A RABBIT\nFOOLED\nA LION"`, `"transform": "translate(10 30)"`, the coloured word cleared (VectorCraft's own text change keeps the first style) |
| arrow deleted | `"hidden": true` |
| a star on a new layer | a new `svg` layer `Layer_7` with the star's markup |

The changed design is then drawn again **from code**, and a second sync finds no change. VectorCraft writes a move
into each element's own matrix and a text outline as a separate path, so the sync compares the layer's points (a move
or an even resize is one transform; anything else is a redraw) and reads text by its words, colour, size and place.
A layer redrawn inside is kept as drawn (`frozen_svg`) until `thumbnail.py unfreeze`.

## Tests

111 pass, 1 skipped (FilmCraft). New: `tests/test_thumbnail.py` (12): the layer order, digits that differ without a
change, move / hide / new words / new drawing, a VectorCraft-style move and word change, a redrawn sketch frozen, text
colour and size, reorder, the design file check (and every project's file), the plain first designs, the hand-edit
guard. The whole run: 22 steps, verify ok, thumbnail.jpg 1280x720 at 120 KB.

## Left for later

- PhotoCraft: the designs are vector, so VectorCraft is their editor. PhotoCraft could take the cut-outs and the frame
  as raster layers; it needs a Linux build checked first (DECISIONS row 16).
- How the words read at YouTube's smallest size (168x94): a check is offered (DECISIONS row 12).
- The hare's pictures are grey clay, so the hare is grey on the thumbnail too.
