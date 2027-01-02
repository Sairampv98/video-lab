# Library: every asset is kept once and can be found again

State: **approved** by SAI on 1 January 2027; A1, A2, A4, A5, A8, A11, A12 built in batch 94 (2 January). Index: [../INDEX.md](../INDEX.md). Needs: P1, M1.

Batch 94: `studio/tools/library.py` (keep, find, show, index, check), the folder from `paths.library()` (VIDEO_LAB_LIBRARY, else `video-lab-library` beside the projects folder), "Keep in library" on each model, picture and sound of a step's page, and the desk's Library page (`tests/test_library.py`). Search: words of name, title, words, kind, notes and films, weighted in that order; a plural, a start of a word, one typing mistake (two in a long word) and two words written as one are forgiven; ties go to the card whose title names it first. 30 of the 30 searches in the test are right; 2,038 cards answer in about 70 ms here, cold.

## Why

SAI, 1 January 2027: the asset library keeps growing with every film. It needs one standard for naming, storing and searching, so that something made long ago is found again. Today a model, picture or sound lies in the out folder of the film that made it. Another film cannot see it, and cleaning that folder can delete it.

## What already exists

| Ability | Where |
|---|---|
| Ready characters, fetched and checked by hash | `shelf.py`, `studio/pins/mesh2motion-shelf.json` |
| Your own model, scaled to the right height | `script3d.py`: the hand-edited or uploaded model wins |
| List of a project's models and their parts | `asset_parts.py`, the desk's Parts page |
| Movements with an index that can be searched | `studio/motions/human/index/index.json` |
| Credit lines and licence rules | `studio/credits.json`, `studio/ASSETS.md` |
| The prompts and seeds of made sounds | `sa_library.py` |

There is no common store, no common name and no search over all kinds.

## The standard

- **Kinds:** `character`, `prop`, `place`, `material`, `picture`, `movement`, `sound`, `music`, `voice`, `web-scene`, `manim-scene`, `look`.
- **Name:** `kind/what-variant`, small letters a to z, numbers and `-`: `character/fox-winter-coat`, `sound/door-wood-slam`. What it is, never the film or the date. A name is never given to something else.
- **Version:** `v1`, `v2`, ... A kept version never changes. A change makes the next one.
- **Folder:** `LIBRARY/kind/what-variant/v1/` holds the files, `asset.json` and `preview` (a picture, or for a sound a short waveform picture).
- **`asset.json`:** name, version, title, words to find it by, kind, files with size and hash, made by (tool, prompt, seed, source pictures), made for (film), licence, source link, credit line, `private` yes or no, and for 3D: height, triangles, skeleton, face shapes, movements.

## Requirements

| No. | Requirement | Check |
|---|---|---|
| A1 | One library folder for all films, outside the repo, set in one place (`paths.py`). | A fresh clone works with an empty library, and with one on another drive |
| A2 | "Keep in library" on each model, picture and sound of a film. The desk fills in the card; you correct name and words. | A fox from film 1 is kept in under a minute, without a file or a command |
| A3 | After a film, the desk lists what was newly made and offers to keep it. Nothing is kept without your tick. | A film with three new assets: three are offered, one ticked, one kept |
| A4 | A Library page: search by words, filter by kind, licence and film; with pictures, sizes and "used in". | 2,000 made-up cards: a result in under 0.3 s on the laptop |
| A5 | Search looks in name, title, words and notes, and forgives small typing mistakes: "foks" finds the fox. No model and no internet needed. | A list of 30 searches with the expected first result; at least 27 are right |
| A6 | "Use in this film" writes name and version into the script. A film keeps its version until you change it. | v2 is made: the old film still renders with v1, and says that v2 exists |
| A7 | A copied or opened example brings its assets along, by name and version, without storing them twice. | Copy a film: it renders, and the disk grows by less than 5 MB |
| A8 | The same file is never kept twice. | Keep the same model again: the desk shows the one that is there |
| A9 | An asset without a licence, or marked private, cannot go into a public repo or a shared package, and says so. | The export refuses it by name. Recordings, Epic-based persons and Renderpeople scans are always private |
| A10 | "Free space" (P7) and "Put away" (P6) never touch the library. An asset in use cannot be removed; others go to an archive first. | Try both: a clear message, nothing lost |
| A11 | The list can be built again from the cards alone, and a check finds missing or changed files. | Delete the list, build it: the same results |
| A12 | The same by command, `library.py find "red fox"`, so that an LLM looks there before it makes something new. Rule in `docs/CAPABILITIES.md`. | The command gives the same order as the page |
| A13 | "Bring in old films": looks through existing out folders and offers their assets. | `last_ferry` offers its people, lantern, pictures and sounds |

## What it cannot do

It does not judge quality, and it does not guess a licence: unknown stays unknown, and counts as private. It is not a backup: a second copy on another drive is your step until a backup is agreed.

## Done when

A1 to A13 pass, and SAI finds five assets from older films by words alone, each in under 20 seconds.

## Questions for SAI

Answered on 1 January 2027:

1. On SAI's computer the library lies in `D:\video-studio-library`. That is a setting of this computer, never a path in the code; a new computer gets a folder beside its projects.
2. An asset goes to video-lab-pictures only when SAI presses "Share", and never if it is private (A9).
