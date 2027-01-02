# Building from the specs on the cloud machine

For the cloud machine (4 processor cores, 16 GB memory, Ubuntu 24, no graphics card). One batch = one piece of work = one commit. Batches 1 to 83 are in `docs/CLOUD_BATCHES.md`; the numbers go on here.

## The text to paste

> Work on video-lab, repo https://github.com/Sairampv98/video-lab.git, branch `desk-spec` (if it does not exist, create it from `linux-validation`).
> Read `AGENTS.md`, `spec/INDEX.md`, `spec/CLOUD_START.md`, and the spec of the first open batch. Before you write code, tell me in at most ten lines: what exists already, what you will change, what it will not do. Then do the batch, commit, push `desk-spec`, and take the next open one.

## The batches

| No. | Part | Requirements | State | Result |
|---|---|---|---|---|
| 84 | desk-safe | K1, K2, K3, K7, K8 | done | 1 January, 699dc2d: saves keep unshown fields, dialogue box locked, camera frames offers props and set pieces, errors in words, no late page over another (`tests/test_desk_safe.py`) |
| 85 | desk-safe | K4, K5, K6, K9, K10, K11 | done | 1 January, 4f59acc: weight and stiffness boxes, a bar before leaving a changed page, Undo remove, Choices refits job.json, a mark for a ready character not here, ten kept versions with Restore |
| 86 | memory | M1 to M5 | done | 1 January, 806b57b: docs/CAPABILITIES.md, docs/NOW.md, AGENTS.md rule 6, check 6 in newpc_check.py, the ten questions for a fresh session |
| 87 | desk-script | S1 to S5 | done | 1 January, f5f8901: lines with speaker, words, voice, speed, Listen; move, add, remove; text and lines keep the words; last_ferry saves unchanged |
| 88 | desk-script | S6 to S12 | done | 2 January, e44a200: transition kinds show their fields with 0.5 s, camera fields with their usual values and keys, one check for form and step (faults 1, 10, 19, 22), Shotcut markers back into script.json (`tests/test_desk_joins.py`, pages in Chrome too) |
| 89 | desk-run | R1 to R5 | done | 2 January, d15edbb: Stop in the desk and `pipeline.py stop` end the run and all it started; stopped or killed steps show "stopped", lose their half-made files and run again; the reason first on a failed step's page; the top line says what the film waits for (`tests/test_desk_run.py`) |
| 90 | desk-run | R6 to R11 | done | 2 January, 96f732d: Run only this step and Run from here (`--redo`), later steps marked out of date; Run again with this note and Close the note; Take back (`unapprove`); the running step, its time and newest log line on the top line every 2 s; "not known yet" in the plan; `--only` ends with 0 when the chosen steps worked (`tests/test_desk_run.py`) |
| 91 | direction | D1 to D3 | done | 2 January, 3e3a80f: a scene with a focus or an aperture gets forward_plus without naming a renderer; a forced compatibility renderer is named by the check and the godot step; lens and focus refused ("lampp", 900 mm, since batch 88); a character standing or walking inside a solid set piece is warned, from its size_m; warnings shown on the Script page (`tests/test_direction.py`, the page in Chrome too) |
| 92 | desk-projects | P1 to P3 | done | 2 January, 524906b: "Projects and New video", first in the menu, lists every project under studio/projects and VIDEO_LAB_PROJECTS with title, picture, date, length and state, a broken one with its reason; Open turns the desk to another project without a restart, and a page drawn for the old one saves nothing; a run going there keeps going or is stopped, as you choose, with Stop on the list and "also running" on the top line (`tests/test_desk_projects.py`, the page in Chrome too) |
| 93 | desk-projects | P4 to P8 | done | 2 January, 41e8feb: Copy with its own id in script, job and file names and its own out folder, runs to deliver; Rename keeps the id, so a run after it skips every step (the copy of last_ferry: 20 of 20); Put away into VIDEO_LAB_PROJECTS/put_away and Bring back with the same files, no button deletes; each row's disk space and Free space, which removes only step outputs, their work folder and logs (1.8 GB of last_ferry's copy); an example opens as a copy, my_<id>, and its draft rendered all 20 steps; new projects go to ~/video-lab-projects so git status stays clean; all of it by command too (`tests/test_desk_projects.py`, the page in Chrome too) |
| 94 | library | A1, A2, A4, A5, A8, A11, A12 | done | 2 January, a44185f: `tools/library.py` and the library folder from `paths.library()` (VIDEO_LAB_LIBRARY, else beside the projects folder; empty works); Keep in library on each model, picture and sound of a step, the card filled in and corrected, a licence never guessed; the same files never kept twice; the Library page searches words with typing mistakes forgiven, filters kind, licence and film (30 of 30 searches right, 2,038 cards in about 70 ms); the list built again from the cards and `library.py check`; `library.py find` in the page's order, the rule in CAPABILITIES (`tests/test_library.py`, the page in Chrome too) |
| 95 | library | A3, A6, A7, A9, A10, A13 | open | |
| 96 | learning | T1, T2, T5, T6 | done | 2 January, 5a5ae75: `tools/learn.py` writes decisions.jsonl outside the repo (off until Set up switches it on): template, voices, models and what the models step made of them, clip sources, landscapes, camera, transitions, thumbnail and each step's program, added by the run after each step; the desk's saves give the old line its new choice and the reason from the header box, removed scenes are thrown away, a delivered film keeps the rest; no keys, home paths, sounds or pictures; closed-AI text marked and left out of the export (`tests/test_learn.py`, pages in Chrome too) |
| 97 | learning | T3, T4, T7 | done | 2 January, e280c7c: after a real render the desk asks good, usable or bad in one click, with a reason and Not now (`learn.py mark` too); the verify step is a passed check; `learn.py export` and Export for training on Set up keep only lines a person marked or changed or whose film passed verify, failures marked, with how many of each, into train.jsonl and test.jsonl, one film in five set aside by film (`tests/test_learn.py`, pages in Chrome too) |

The Windows side of R1 was done on 2 January 2027. K12 and the Windows side of P1 to P8 are done on SAI's computer, because they need Windows. T8 is done there too.

A batch may start only if its part is **approved** in `spec/INDEX.md`. If the next one is not approved, take the next approved one whose needs are done. If there is none, stop and say so.

## Rules

- **One session at a time on `desk-spec`.** All batches change `review_desk.py` and `desk.html`; two at once would undo each other.
- **First the test that fails, then the change.** Each requirement gets a test that shows its check. For pages, use the way of `studio/tests/desk_seed_page.mjs`: open the desk in Chrome without a window, press the real button, read the saved file.
- **Add to what is there.** Each spec names the functions. No new framework, no second desk, no new package. If one seems needed, stop and write why.
- **The desk works without an LLM, and everything works by command too.**
- **Words on the page** are plain and short. Say what happened, and what to do next.
- **Done** means: `docs/NOW.md` is replaced and, when something new can be done, `docs/CAPABILITIES.md` is changed, in the same commit (spec/memory M5); the new tests pass, the tests that name `review_desk`, `pipeline`, `script_check` or the changed file pass, `newpc_check.py` says NEW COMPUTER OK, the GitHub job "New computer" is green, and you looked at one picture of each changed page.
- After a batch: fill in its row (commit, one line of result), add what it left open to [OPEN.md](OPEN.md), change the spec where the truth changed, commit files by name, push `desk-spec` only. Never merge, never force-push, never push to `linux-validation` or `main`. SAI's computer tests on Windows and merges.
- **Blocked or twice as big as it looked?** Commit what works, write the reason in the row, take the next one.
- **Not yours:** `sheet3d/`, the Godot plugin in `studio/tools/tinynedo`, generators, look and colour. Tests for those are running elsewhere. Other faults you notice go into your report, one line each, and into [OPEN.md](OPEN.md).
- The repo is public: no keys, no names of private people, no pictures of real people, nothing that Epic's licence covers.
- Setup on a new machine: `bash studio/tools/linux/cloud.sh` must end with READY; then `. ~/video-lab-linux/env.sh` in every shell.
- After about three batches, or when the context grows long, stop and ask SAI to open a new session with the same text.

## Report after each batch

At most ten lines: what a person can do now that was not possible before, the tests, what is open, what SAI should look at.
