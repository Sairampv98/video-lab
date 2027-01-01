# Desk-safe: the desk never destroys work

State: **approved** by SAI on 1 January 2027. Index: [../INDEX.md](../INDEX.md)

## Why

The audit found places where the desk deletes parts of a film without a word, or says that all is well when it is not. This part comes first: every other desk part builds on these pages.

## What already exists

| Ability | Where |
|---|---|
| The Script form, drawn from the schema | `studio/tools/review_desk/desk.html`: `FORM`, `sfField`, `sfDraw`; `review_desk.py`: `script_form`, `script_check`, `script_save` |
| The last ten scripts in `versions/`, and `script.json.bak` | `review_desk.py`: `keep_version`, `script_versions`, `script_restore`; `desk.html`: `sfVersions` |
| Capes, flags, sheets, hair | `desk.html`: `drawMoves`; `bends.py`: `KEYS` |
| Tests that open the desk in a browser | `studio/tests/desk_*_page.mjs`, `test_script_form.py` |
| A script with every schema field, the K1 check on every page that saves | `studio/tests/full_script.py`, `test_desk_safe.py`, `desk_safe_page.mjs` |
| Errors in words, a late page never drawn | `desk.html`: `ask`, `post`; `review_desk.py`: `do_POST` |
| The bar before leaving a changed page, Undo remove | `desk.html`: `changed`, `go`, `leaveBar`, `SFUNDO` |
| job.json written again when it no longer fits | `review_desk.py`: `refit_job` (Script page, Choices, Restore) |

## Requirements

| No. | Requirement | Check (fault number in the audit) |
|---|---|---|
| K1 | Saving a page keeps every field that the page does not show. | For each page that saves: load a script with every schema field filled, change one field, save. Only that field differs |
| K2 | A dialogue list is never shown or saved as plain text. Until S1 is built, the box is locked and says why. | A script with speakers, one other field changed: `vo` is the same (2) |
| K3 | "Camera frames" keeps props and set pieces that the camera shows, and offers them too. | A scene with a prop in `camera.on`: tick a person, the prop stays (3) |
| K4 | "Things that bend" keeps the weight of cloth, and has a field for it. | `weight: 2.5` is still there after saving (4) |
| K5 | Leaving a page with unsaved changes asks first, inside the page. No browser dialog. | Change, press another page: a bar with "Save", "Throw away", "Stay" (9) |
| K6 | "Remove" can be undone until the next save. | Remove a scene, press "Undo": the script is as before |
| K7 | Any error on a save or an action is shown in words, and the desk goes on. | The caption time `abc` gives a message; the next save works (6) |
| K8 | A page that loads late never draws over another page. | Press Models, then Set up at once: Set up stays (8). The same for every page in the menu |
| K9 | A new narrator voice on the Choices page reaches the next run. | Change the voice, run from the start: step "check" passes (21) |
| K10 | A ready character that is not on this computer is marked in the Script form, with what will happen: a plain blue figure. | No file there: the mark is seen before the run (5) |
| K11 | `script_save` keeps the last ten versions, not one. | Save three times: three versions can be restored from the Script page |
| K12 | The setup of a new Windows computer never starts a large download without a yes, also without a keyboard. | `setup_windows.ps1` with no input: it stops and says how to go on |

K1 to K11 are done (batches 84 and 85); K12 waits for SAI's Windows computer. What they left open: [../OPEN.md](../OPEN.md).

## What it cannot do

It does not add abilities. It cannot bring back what an earlier save destroyed.

## Done when

K1 to K12 pass, each with a test that failed before; the old tests and `newpc_check.py` pass.

## Questions for SAI

None. These are repairs.
