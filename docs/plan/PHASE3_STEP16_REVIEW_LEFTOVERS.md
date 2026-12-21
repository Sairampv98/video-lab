# Phase 3, step 16: review leftovers, the desk and the picture

SAI's choice 1 in `docs/DECISIONS.md` on 21 Dec 2026: the "Also worth doing" list of
`docs/review/reports/2026-12-21/merged.md`. Voices, pacing and music were left for SAI to decide.

## The review desk

| Finding | What changed |
|---|---|
| The desk redraws every 2.5 s and wipes a half-typed fix note and the player | The header, log and step list follow the run every 2.5 s; the page itself is drawn again only when what it shows changed (a new file, a status, a note), never while you type in it, and a redraw keeps the typed note, the cursor, the scroll and each player's time. Checked in Chrome: a note added from outside appeared and the half-typed note stayed |
| "Add fix note" | Clears the box when the note is added |
| Captions page: long cues clipped | Each caption is a text box that wraps (up to 4 lines) |
| Captions page: no zoom on the sound wave | A zoom slider (1x to 12x); the zoomed wave scrolls and follows the playhead while it plays |
| Captions page: saving resets the scroll and the playhead | Save captions saves in place; the page and the video stay where they were |
| "Run on / re-render" stays disabled after a re-render | The button follows the run on every refresh, the Captions page included |
| Duplicated headings ("models models") | A step's title shows only when it differs from its name (desk and status board) |
| Stale help text: the env step "with rootcause and loverocks" | It says what the step does: ground, trees and rocks from rootcause, set pieces from sculta or from props built from pictures |

## The picture

| Finding | What changed |
|---|---|
| s08: a card over the captions | A card is kept inside a 40 px edge and above the captions' two lines (`vfx.py card_box`); s08's "bottom" card now sits higher |
| The first 3.5 s show only the background | s01's title ("Animal stories") is on from the start. `pages.py` now warns when a strip, words or end-card page shows nothing for more than 2 s |
| Two empty dashed boxes on the end card | Each end-screen frame is solid with a sketch of its story, found from the caption's words ("lion", "hare", "crocodile" ...) or named (`{"text": ..., "doodle": "croc"}`); `"guides": true` gives the old dashed guides |

## Tools

| Finding | What changed |
|---|---|
| `editor_import` keeps transition markers at old times when scenes move | An editor leaves markers where they were. A marker the export wrote and nobody touched (same text, same frames) is pinned to the two scenes it was made for and follows them; only moved, edited or new markers are matched by time; and when the scene after a scene changed (deleted, reordered), the scene keeps its own way out. Trimming s01 by 1.3 s no longer turns its fade into a cut. New test |
| `bones.py` exits 0 when a face op does nothing | Exit 3 (the model and spec are still written) when a jaw or eye bone moves no vertices, a mouth finds no lips to part, or the face search finds no eyes or no mouth line, with a WARN line saying which. The models step accepts 3 and prints the warning. New test |
| `bones.py list` undercounts after Blender's normalise (0.5/0.5) | It lists every vertex a bone moves at all, and how many it moves at least half |
| A lion of 817k triangles | `script3d.py models` counts the triangles of each model built from pictures and builds it again at a lower detail when it is over the limit: 300,000 for a character, 80,000 for a prop (`"max_triangles"` in the script changes it). Lion 563k to 310k, hare 470k to 277k, crown 213k to 60k; the bone edits still apply. It also warns when a model's height is more than 25% off the script's |

## Tests

99 pass, 1 skipped (FilmCraft). New: markers that follow their scenes (`test_editor_bridge`), a face op that finds
nothing (`test_bones`), the weight count. One older test changed on purpose: after s03 is deleted, s02 keeps
its own whip instead of taking the s03 to s04 marker that sits near the new cut.

## The full run after the fixes

21 of 21 steps (with the new `sounds` step; this machine has no Stable Audio models, so it fell back to the made
sounds), `verify.json` ok: 85.0 s, -14.2 LUFS, -1.8 dBTP delivered, no black, no silences, no warnings. The 3D render
took 154 s (241 s with the finer models); the lion and the hare look the same at the shot's distance.
