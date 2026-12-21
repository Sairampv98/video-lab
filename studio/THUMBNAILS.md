# THUMBNAILS: designed thumbnails from the title and plot, editable in VectorCraft, synced back to code

Status: first working version, 21 Dec 2026 (round 17). Code: `tools/thumbnail.py` (the `thumbnail` stage),
`tools/thumb_designs.py`, `tools/thumbs.mjs`, `tools/story/thumbs.html`, `schemas/thumbnail_designs.v1.json`,
`tests/test_thumbnail.py`. Same idea as `VECTOR-SYNC.md`: code draws, a person edits in VectorCraft, one command
brings the edit back into code.

## The idea in one line

An LLM writes **designs** (data) from the video's title and plot; code draws each design as a **layered SVG** with
the video's own tools (three.js for the characters from their GLB models, rough.js sketches from the cards, the map
pages' land outline, frames of the video); a person changes any design in **VectorCraft**; `thumbnail.py sync` reads
the change back into the design file, so the next build from code keeps it.

## Files

```
projects/<project>/thumbnails.json      the designs (written by the LLM from the plot; sync writes edits here)
OUT/thumbnails/<design>/
  art.svg                 what VectorCraft (or any SVG editor) opens: one <g id="<layer>"> per layer
  master.vectorcraft      the same in VectorCraft's format (made when vectorcraft-cli is set up)
  preview.png             the 1280x720 picture
  built.svg               exactly what code drew last (for comparison)
  layers.snapshot.json    each layer as built: the base the sync compares against
  asset.json              a vector_bridge asset manifest (anchors = the layer ids)
  sync.sh / sync.cmd      runs the sync for this design
OUT/thumbnail.jpg          the picked design ("pick"), JPEG under 2 MB
OUT/thumbnail.json         what was made: designs, frames used, problems
OUT/work/thumbnail/candidates.jpg   all designs side by side (the review desk shows it)
```

## Layers (bottom first)

| type | draws | main fields |
|---|---|---|
| `paper` | the cards' paper: base colour, soft vector stains, vignette | `style` cream, parchment, palm, night, note_* |
| `gradient` | a straight colour fade | `angle`, `stops` [[offset, colour, opacity]] |
| `frame` | a frame of the finished video (the frame picker chooses) | `scene`, `at_s` or `pick` (n-th best), `zoom`, `dim` |
| `map` | the map pages' land, routes and pins | `center`, `span_deg`, `route`, `pins`, `labels`, `style` |
| `character` / `prop` | a cut-out of the model, rendered with three.js in a pose of its own clips, outlined | `cast` / `prop`, `clip`, `at`, `yaw`, `pitch`, `box`, `outline`, `align` |
| `doodle` | a sketch from `tools/story/cardlib.js` | `name`, `box` [x, y, size], `style`, `seed` |
| `text` | words, Inter Black or Kalam, outlined, some words coloured | `text`, `x`, `y`, `size`, `font`, `fill`, `stroke`, `highlight`, `anchor` |
| `shape` | rect, circle, arrow, burst, ribbon (rough or clean) | per shape |
| `svg` | markup kept as it is (drawn by hand in the editor) | `svg` |

Every layer also takes `hidden`, `transform`, `opacity`. `yaw` > 0 turns a figure toward the right of the picture.

## The two loops

**Code to picture.** The `thumbnail` stage (after `grade`, before `verify`) loads `thumbnails.json` (or writes a
plain one from the title, cast, places and sketches when it is missing), grabs any video frames it needs, writes
`work/thumbnail/render_spec.json` and runs `node tools/thumbs.mjs`, which opens `tools/story/thumbs.html` in headless
Chrome (CPU, SwiftShader) and saves each design's SVG and PNG. Each design then goes into its editor folder. A design
someone saved but did not sync yet is **not overwritten**: the step says so and keeps it.

**Editor to code.**
1. Open `OUT/thumbnails/<design>/master.vectorcraft` (or `art.svg`) in VectorCraft. Move, resize, recolour, rewrite,
   delete or draw. Save (or export as SVG to `art.svg`).
2. Run `tools/thumbnail.py sync OUT [--design ID]` (or `sync.sh` / `sync.cmd` in the folder).
3. The sync exports `art.svg` from the master, compares every layer with the snapshot and writes into
   `thumbnails.json`: a moved or resized layer gets `transform`; new words, colour, size or position of a text layer
   go into its fields (coloured words into `highlight`); a deleted layer gets `hidden: true`; a new drawing becomes an
   `svg` layer in its place in the order; a layer redrawn inside (a recoloured sketch, an edited path) keeps the hand
   drawing as `frozen_svg`. The picture is redrawn from the edited SVG and `thumbnail.jpg` follows the pick.
4. `tools/thumbnail.py unfreeze OUT DESIGN LAYER` lets code draw a frozen layer again.

`verify` warns about a design that was saved in the editor and not synced.

The review desk's **Choices** page shows every design and makes another one the thumbnail at once
(`tools/thumbnail.py pick OUT DESIGN`).

## Writing designs (for the LLM)

Read the script's `title`, each scene's `beat` and `vo`, `characters`, `props`, `places` and the page specs. Then write
3 or 4 designs that each sell **one** hook of the plot in a glance:

- the turning point of the story with its characters (who is small, who is big, what is between them);
- the journey or the setting (the map, if the video has places);
- the hand-drawn look of the video's own pages (its sketches, its paper);
- a frame of the video, for the honest "this is what you will see".

Rules: at most about five big words; facts only from the script (no numbers it does not say); the face of the main
character big and turned toward the words or the other character; the words on the side with nothing behind them; one
highlight colour. Write `plot` and each design's `idea` in a sentence, so a reader sees why. Set `pick` to the one you
would choose. Check with `tests/test_thumbnail.py` (it validates every project's file).

## VectorCraft on Linux

VectorCraft 0.26.0 has no Linux release; its command-line tool builds from source (MIT or Apache-2.0, needs Rust
1.100): `git clone --depth 1 --branch v0.26.0 https://github.com/storytold/vectorcraft` then
`cargo build --release -p vectorcraft-cli`, and set `VECTORCRAFT_CLI` in the studio env file to
`target/release/vectorcraft-cli`. Without it the step still works: it makes `art.svg` only, and the sync reads an
`art.svg` saved by any editor. On Windows the toolchain bundle's `vectorcraft-cli.exe` is found as before.

Fonts: the SVGs name Inter and Kalam; install both (`studio/fonts`, `tools/story/vendor`) where the editor runs, or
it shows another font. The PNGs are always drawn in Chrome with the right fonts.
