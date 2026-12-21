# VECTOR-SYNC: browser vector assets edited by hand in VectorCraft / AniCraft, synced back to code

Status: first working bridge, 19 Dec 2026. Tool versions: VectorCraft 0.26.0, AniCraft 0.3.0 (pinned in
`VERSIONS.lock.json`). Code: `tools/vector_bridge.py`, `schemas/vector_asset.v1.json`, `samples/kit/vector.js`,
`tests/test_vector_bridge.py`. Same idea as the Shotcut bridge (`EDITOR-TIMELINE-HANDOFF.md`), one level lower: the
thing edited by hand is a **vector asset**, not the whole timeline.

## The idea in one line

Split **art** from **choreography**. The art lives in a file a person edits in VectorCraft (static vector) or AniCraft
(2D vector animation); the page's code only loads the derived file and refers to the art by **anchor ids**. The AI
builds both in the browser; when a human wants to change the drawing, they open the master in the editor, save, and
run one sync command - the browser asset is regenerated from the master and the page picks it up without code edits.

## What was verified on this machine (19 Dec 2026)

| Question | Answer |
|---|---|
| Does VectorCraft keep SVG element ids through a round trip? | **Yes.** `vectorcraft-cli convert art.svg art.vectorcraft` then `convert art.vectorcraft out.svg` (and `run --in art.vectorcraft --export out.svg`) kept all 7 ids (`scene, bg, book, cover, title, coin, arrow`); groups and `<text>` untouched, `<path>` normalised to `<line>`. |
| VectorCraft headless commands | `convert IN OUT`, `run --in FILE [--cmd ID --params JSON \| --commands FILE]... --export FILE`, `info FILE`, `commands` (1719), `mcp`; the desktop app takes `--control PORT`. Native `.vectorcraft` = versioned compressed JSON. |
| AniCraft headless commands | `new --out X.anicraft --width --height --fps`, `run DOC SCRIPT.json --save OUT [--in-place]`, `exec`, `info`, `export DOC --format <id> --out PATH`, `formats`, `commands` (406), `render`, `render-seq`, `serve`, `mcp`. |
| What AniCraft exports | png, svg, png-sequence, svg-sequence, sprite-sheet, gif, apng, webp, video (webm/mp4), **lottie**, html. |
| How AniCraft gets an SVG in | `file.import {path, match_stage:true}` makes **one layer named after the file**; `layer.rename {name}` renames it. Inner SVG ids are **not** kept: exported Lottie shape layers are all named after the layer (`nm`). |
| Does AniCraft import Lottie? | **No** - Lottie is export only (opens `.anicraft`/`.fla`/`.xfl`, imports `.svg`, `.png`, `.jpg`, audio). So the editable master is `.anicraft`; Lottie is the *derived* browser file. |
| Fonts | AniCraft warned "Fonts not on this computer, drawn in Arial: Inter" - install Inter system-wide (or accept Arial) before trusting AniCraft text. |

## The asset folder (`schemas/vector_asset.v1.json`)

```
<asset dir>/
  asset.json            manifest: id, kind (static|animated), editor, master, browser{svg|lottie}, anchors[]
  art.svg               derived (vectorcraft) or source drawing - what the page inlines
  art.lottie.json       derived (anicraft) - what the page plays with lottie-web
  master.vectorcraft    the human edits this in VectorCraft   (or master.anicraft in AniCraft)
  anchors.snapshot.json ids/layer names + signatures at the last sync (the diff base)
  sync.report.json      added / removed / changed anchors + page ref check
  open_in_<editor>.cmd  double-click: opens the master in the editor   (the "plugin" for Windows)
  sync_to_browser.cmd   double-click: runs vector_bridge.py sync on this folder
```

`anchors` are **SVG `id` attributes** for VectorCraft assets and **AniCraft layer names** for AniCraft assets.
`kind: static` -> VectorCraft, `kind: animated` -> AniCraft.

## The two loops

**Static art (VectorCraft).**
1. The browser side has `art.svg` with ids (`<g id="book">`, `<rect id="cover">`, ...) - the page's drawing or a frame
   exported from a live page (`exportSvgFrame(svgEl)` in `samples/kit/vector.js`).
2. `python -I tools/vector_bridge.py new ASSET_DIR --kind static --editor vectorcraft --svg art.svg --id NAME` writes
   `asset.json`, `art.svg`, `master.vectorcraft` (via `vectorcraft-cli convert`) and runs the first sync.
3. The human opens `open_in_vectorcraft.cmd` (or `vector_bridge.py open DIR`), edits in VectorCraft, **saves** the
   master (Ctrl+S / File > Save).
4. `sync_to_browser.cmd` (or `vector_bridge.py sync DIR --page page.js`) runs
   `vectorcraft-cli run --in master --export art.svg`, diffs the anchors (added / removed / changed), updates the
   manifest and checks the page's references.
5. The page fetches `art.svg` and inlines it (`loadVectorAsset(base, host)` in `samples/kit/vector.js`) and refers to
   `byId('book')` etc. No page code is rewritten: **the derived file is the code contract**.

**Animated art (AniCraft).**
1. `vector_bridge.py new ASSET_DIR --kind animated --editor anicraft [--svg art.svg] --id NAME` runs
   `anicraft-cli new`, then (with an SVG) `anicraft-cli run ... 'file.import' + 'layer.rename NAME' --save ... --in-place`,
   then sync exports `art.lottie.json` via `anicraft-cli export master.anicraft --format lottie --out art.lottie.json`.
2. The human opens `open_in_anicraft.cmd`, draws / keys / tweens in AniCraft, saves.
3. `sync_to_browser.cmd` writes the new `art.lottie.json`; anchors = non-empty **layer names**; the diff reports
   renamed / removed / added layers.
4. The page loads the Lottie with lottie-web (`loadVectorAsset` -> `{ lottie, seek(frame) }`); `window.studio.seek(t)`
   maps time to `seek(round(t*fps))`. One AniCraft layer = one Lottie layer (`nm`); the page controls the asset as a
   whole (time, transform, opacity) unless it addresses separate named layers.

**Reverse-first (browser -> editor).** From a running page, `exportSvgFrame(svgEl)` serialises the current SVG with
computed styles; that frame becomes the `--svg` source of a new VectorCraft asset. A Lottie written by code
(`catalogue/lottie-web/make_lottie.py`, M11) has **no import path into AniCraft**; it stays code-owned until
re-authored from SVG/layers in AniCraft (or polished in Effectcraft, which does read Lottie).

## Commands

```bash
PY=<venv python>
$PY -I tools/vector_bridge.py new DIR --kind static  --editor vectorcraft --svg art.svg --id NAME [--page page.js]
$PY -I tools/vector_bridge.py new DIR --kind animated --editor anicraft --svg art.svg --id NAME
$PY -I tools/vector_bridge.py open DIR [--print]          # launches the editor on the master
$PY -I tools/vector_bridge.py sync DIR [--page page.js]   # editor master -> browser file, anchor diff, ref check
$PY -I tools/vector_bridge.py anchors DIR                 # ids + signatures
$PY -I tools/vector_bridge.py check DIR [--page page.js]  # manifest, files, anchors, dangling page refs
$PY -I tools/vector_bridge.py diff A.svg B.svg            # added / removed / changed ids
$PY -I tests/test_vector_bridge.py                        # offline tests (diff, page refs)
```

Test run on 19 Dec 2026 (`D:/video-studio-out/round5/vector_bridge/`), **both ways**:

| Direction | What ran | Result |
|---|---|---|
| SVG -> VectorCraft master | `new demo_title --kind static --editor vectorcraft --svg art.svg` | 7 ids preserved through `vectorcraft-cli convert`; `check` OK |
| VectorCraft master change -> browser file | master replaced by `convert art_edited.svg master.vectorcraft`, then `sync` | diff `added ['flash'] removed ['arrow'] changed ['coin']`; `art.svg` verified: `coin fill="#ff2222"`, `flash` present, `arrow` gone; page refs `book`/`coin` OK, `#old_title` flagged |
| Browser page loads VectorCraft art | `browser_test/page_svg.html` via `loadVectorAsset` in headless Chrome (`run.cjs`) | `byId('book')` and `byId('flash')` found, `coinFill "#ff2222"`, 9 SVG children; screenshot checked; `exportSvgFrame` -> 2368-byte SVG |
| Browser frame -> VectorCraft asset | `new demo_from_browser --svg browser_test/frame_from_browser.svg` | 7 anchors kept after computed styles inlined; `check` OK |
| SVG -> AniCraft master | `new demo_anim --kind animated --editor anicraft --svg art.svg` | layer renamed `demo_anim`; `art.lottie.json` 5 shape layers |
| AniCraft master change -> browser file | `anicraft-cli run` imported `art_edited.svg` as new layer `flash` (saved in place), then `sync` | diff `added ['flash']`; Lottie re-exported with 10 layers (5 `demo_anim`, 5 `flash`); `check` OK |
| Browser page loads AniCraft Lottie | `browser_test/page_lottie.html` via `loadVectorAsset` + lottie-web in headless Chrome | renders 34 SVG nodes, duration 0.033 s (1 frame at 30 fps), screenshot shows the art (red coin + flash) |

Bug found by the reverse test and fixed: `anicraft-cli export` refuses to overwrite an existing file without
`{"confirm": true}`; `derive_browser` now passes `--options '{"confirm": true}'`.

GUI and other paths tested (19 Dec 2026):
- **VectorCraft desktop app** (launched by `open_in_vectorcraft.cmd`; window title `master.vectorcraft — VectorCraft`):
  Ctrl+A, 5x arrow-right (nudge), Ctrl+S in the GUI changed `master.vectorcraft` (sha256 0237.. -> 8e70..); `sync`
  then reported `changed ['bg', 'coin', 'cover', 'flash', 'title']` (coin cx 1300 -> 1305, flash x 1000 -> 1005,
  title x 340 -> 345) and `check` OK. Screenshots: `browser_test/gui_vectorcraft.png`, `gui_vectorcraft_after.png`.
- **AniCraft desktop app** (`anicraft.exe --control 9878 master.anicraft`; token in `anicraft-0.3.0/data/control.json`,
  portable): `tools.call` `anicraft_run` `layer.rename {name: 'gui_coin', layer: 1}` (revision 3), then `file.save`
  with `roots` = the asset folder -> saved the open document; closed with WM_CLOSE; `sync` reported
  `added ['gui_coin'] removed ['coin']`, Lottie `nm` = `gui_coin`, `check` OK. Screenshot `browser_test/gui_anicraft.png`.
- **AniCraft desktop app, launched by `open_in_anicraft.cmd`** (window `AniCraft — master.anicraft`, stage 1920x1080,
  layer `coin` with the tweened rect): Ctrl+A, 5x arrow-right nudge, Ctrl+S in the GUI changed `master.anicraft`
  (sha256 ac52.. -> 750a..); `sync` re-exported the Lottie where key 0's group position moved 40 -> 59.29; `check` OK.
  The anchor diff stayed empty on purpose: AniCraft anchor signatures are structural (layer name, keyframe count,
  element count), so a nudge shows in the Lottie diff, not as an anchor change. Screenshot
  `browser_test/gui_anicraft_launcher*.png`.
- **Launchers**: `sync_to_browser.cmd` ran for real (`SYNC demo_title: 7 anchors ...`, `art.svg` mtime updated, exits
  on EOF at its `pause`); `open_in_vectorcraft.cmd` and `open_in_anicraft.cmd` both opened their editor on the master.


## Limits measured (19 Dec 2026, harness `round5/vector_bridge_limits.py`, outputs in `$STUDIO_OUT/round5/vector_bridge/limits/`)

**VectorCraft 0.26.0 - feature-heavy SVG round trip** (34 ids: gradients, clipPath, mask, filter, pattern, marker,
CSS class, tspan, use, symbol, data-URI image, nested svg, matrix transform, dasharray, visibility):
- Rendered output is visually identical: **99 of 400,000 pixels differ, max 15/255, none above 16**.
- **Object ids survive** (rect, circle, ellipse, polygon, polyline, path, g, text, use, symbol, image, nested svg).
- **Defs ids are renamed** by VectorCraft: gradients/clipPath/mask/filter/pattern become `linear-gradient-1`,
  `radial-gradient-1`, `clip-path-1..5`, `mask-1`, `filter-1`, `pattern-1` and the `url(#...)` references are
  rewritten. Do not use a defs id as an anchor.
- `tspan` id is lost (text and tspan element kept). `<marker>` + `marker-end` arrowhead is **dropped** (the line
  stays). Elements with `visibility="hidden"` are **removed**.
- Duplicate ids: both shapes kept, the id appears once (collapse) - ids must be unique.
- Extra generated id: a `Layer_1` wrapper group around the art.
- Scale: 1,000 rects 0.06 s in / 0.05 s out; 5,000: 0.24 / 0.11 s; **20,000: 0.32 / 0.22 s**, all 20,000 ids kept,
  sizes 1.43 MB SVG -> 6.56 MB `.vectorcraft` -> 1.53 MB SVG. No practical element limit hit.

**AniCraft 0.3.0:**
- SVG import report on the same feature SVG: *"Not yet supported: 1 filters, 1 images, 1 pattern or unknown fills,
  1 stretched or skewed gradients (approximated), 1 style sheets (inline styles are read), 1 text with mixed styles
  (drawn in its main style). Fonts not on this computer, drawn in Arial: Inter."*
- **Motion tween -> Lottie works.** Keys land on the shape group's transform (`tr.p` 40 -> 480, `tr.r` 0 -> 90 deg)
  and stroke/fill opacity (`o` 100 -> 30), not on the layer `ks`; exported `op` = 30 frames @ 30 fps = 1.0 s.
  lottie-web playback measured: bbox x = -20 at frame 0 (centre 40), x = 183 w = 170 at frame 15 (45 deg rotation
  widens the box), x = 420 at frame 29; `window.studio.seek(15/30)` lands on frame 15.
- AniCraft authoring gotchas: `motion.set_key` needs a **motion tween** (`timeline.create_motion_tween`), not a
  classic tween (`timeline.create_tween`); `timeline.set_easing` refused with "this span has no tween" - use
  `motion.set_ease`; `anicraft-cli run` needs `--save X --in-place` to overwrite the same file; `export` needs
  `--options '{"confirm": true}'`.
- Layer rename diff: renaming `coin` to `coin_v2` reports `added ['coin_v2'] removed ['coin']` (rename = remove +
  add; the AniCraft page check is layer-level only).
- **Classic tween -> Lottie** (`timeline.insert_keyframe` at 29, `element.set_transform {x:480,y:150}`,
  `timeline.create_tween {easing:'Linear'}`): one layer `classic_rect`, one animated shape-group transform `tr.p`
  (t=0 [90,200] -> t=29 [480,150]); lottie-web bbox x 40 -> 242 -> 430 at frames 0/15/29, 30 frames / 1.0 s.
- **Shape tween -> Lottie** (`timeline.insert_blank_keyframe` + `draw.ellipse` + `timeline.create_shape_tween`):
  AniCraft exports **two layers, both named `morph`** - layer 1 `ip=0 op=1` (the start rect on frame 0) and layer 0
  `ip=1 op=30` with an animated path `sh.ks` (key times 1, 28, 29), fill colour `c` (1 -> 29: #38bdf8 -> #f97316) and
  group position `p` (1 -> 29). lottie-web bbox at frames 0/15/29: 120x80 rect -> 141x121 (morphing) -> 160x160
  ellipse. Reading Lottie layers must respect `ip`/`op` (they are not 0/30 for shape tweens).



## Plug-ins and agents

- **Per-asset launchers**: `open_in_vectorcraft.cmd` / `open_in_anicraft.cmd` and `sync_to_browser.cmd` are written by
  `vector_bridge.py new` into the asset folder - that is the on-machine "plugin" today (double-click, no terminal).
- **MCP**: both apps ship an MCP server over the same command registry - `vectorcraft-cli mcp --headless` and
  `anicraft-cli mcp --automation-read-root DIR --automation-write-root DIR` - registerable like the `shotcut` MCP so
  an agent can drive the editors directly.
- **Command scripts**: `vectorcraft-cli run --commands file.json` and `anicraft-cli run DOC script.json` run
  `[{cmd, params}, ...]` batches (e.g. `file.import`, `layer.rename`, `file.export_lottie {path}`); `vector_bridge.py`
  builds those scripts for the import/export steps (see `cmd_new`).
- Not yet done: a menu/shortcut entry inside the apps' UI for "sync to video-lab" (an ArtCraft script panel), and
  registering the two MCP servers in the client settings.

## Rules and limits

- **Never hand-edit** `art.svg` / `art.lottie.json`: they are outputs. Edit the master, then sync.
- `check` flags a **stale** asset: if `master.vectorcraft` / `master.anicraft` is newer than the derived browser file
  (an edit was saved but not synced) it fails and tells you to run sync.
- `new` refuses a folder that already has a master (so scaffolding cannot silently overwrite hand edits); delete the
  master or the folder to start over. (`anicraft-cli new --out` itself also refuses an existing file, rc 1.)
- Renaming or deleting an anchor the page uses is caught: `sync` / `check` fail on dangling `#id` /
  `getElementById` references for VectorCraft assets. For AniCraft assets the check is layer-level only, and its
  anchor diff is **structural** (layer name, keyframe count, element count): moving or recolouring a shape inside a
  layer does not mark the anchor changed - read the Lottie diff for that.
- VectorCraft normalises geometry (a straight `<path>` became `<line>`); that shows as `changed` in the diff, not as
  removed/added.
- AniCraft SVG import flattens inner element ids into one layer; if the page must address sub-elements, author them as
  separate AniCraft layers (or keep them as separate assets).
- Fidelity not yet measured: an AniCraft doc with keyframes/tweens exported to Lottie (this test used one static
  keyframe; AniCraft has classic tweens and shape tweens - check on a real animated asset).
- Scope: DOM/SVG/Lottie browser methods (M07 anime.js, M11 lottie-web, M12 kinetic type, M13 code trace, M15 rough.js,
  M17 maps). Canvas/WebGL methods (M04, M05, M08, M09, M10, M14) stay code-owned; they can still bake a frame to SVG
  or PNG for hand polishing in VectorCraft / Effectcraft.

## Files

- `tools/vector_bridge.py` - the bridge (new / sync / anchors / check / diff / open)
- `schemas/vector_asset.v1.json` - manifest schema
- `samples/kit/vector.js` - browser helpers: `loadVectorAsset(base, host)`, `exportSvgFrame(svgEl)`
- `tests/test_vector_bridge.py` - offline tests
- `VERSIONS.lock.json` - VectorCraft 0.26.0 and AniCraft 0.3.0 sha256 pins (see `PINS.md`)

## Thumbnails (round 17)

The thumbnail designs are vector assets of this kind, one folder per design (`OUT/thumbnails/<design>/`), with the layer
ids as anchors. Their reverse pass goes one step further than `sync`: `tools/thumbnail.py sync` writes each change back
into the designs' code (`projects/<id>/thumbnails.json`), so a rebuild keeps it. On Linux, `vectorcraft-cli` is built
from source and found through `VECTORCRAFT_CLI`. See `THUMBNAILS.md`.
