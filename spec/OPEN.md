# Open items from the batches

Things a batch found and left open, one line each, with the batch that found them. Remove a line in the change that settles it.
Faults in the audit stay in [the audit](../docs/research/2027-01-01-audit/AUDIT.md), section 9; only new ones go here.

| Found in | Part | What is open | Where it goes |
|---|---|---|---|
| 84 | desk-safe | "Run on / re-render" still asks with a browser dialog (`confirm` in `runOn`); K5 covers leaving a page only | desk-run, or ask SAI |
| 84 | desk-safe | The Pictures page save (`/api/fields`) is not tested for K1: it needs the prompts of a run. It writes only the words it shows | a test once a small run gives prompts |
| 84 | desk-safe | On Movements, an action "in its hands" whose kind is changed (pick up to throw) starts fresh and drops its other fields | ask SAI: keep them or not |
| 85 | desk-safe | A reload or a closed window does not ask first: only the browser's own dialog could, and K5 says no browser dialog | ask SAI |
| 85 | desk-safe | On Movements, Models and Choices one row's Save clears the "not saved" mark of the whole page | a mark for each row |
| 85 | desk-safe | Undo (K6) is on the Script page only; a caption removed with ✕ comes back only by not saving | K6 for Captions, if wanted |
| 86 | memory | Check 6 names each tool file and folder of studio/tools, not the tools inside its folders | enough for now |
| 87 | desk-script | Listen on Choices plays a speaker's first line; Listen on Script plays any line: two buttons for one thing | ask SAI |
| 87 | desk-script | A whole film with two speakers was checked up to the vo step here, not rendered (the voice step is heavy on this machine) | SAI's computer |
| 88 | desk-script | S10 says the form "cannot save" an over-the-shoulder shot without whose shoulder, or keys without keys. It saves, as with every problem (nothing typed is lost), names the problem, and "check" stops the run | ask SAI |
| 88 | desk-script | Fault 10's "a person inside a rock" is warned since batch 91 (D3), from the set piece's size_m: a rock of another shape, or a prop with no size_m (taken as 0.6 m across), can be missed or warned wrongly | direction or desk-place |
| 88 | desk-script | S8 reckons a scene's length from its words, as "shots" does before the voice; a slow voice makes it longer, so the check can refuse a long transition a little early | enough for now |
| 90 | desk-run | After `fix` with the review at the end, the new contact sheet replaces the step's review, so the list of notes already tried is lost: a second plain `fix` runs the same notes again, as `fix --again` does | a fix in `make_sheet`, or ask SAI |
| 90 | desk-run | The desk's notes buttons act on the whole step: "Run again with this note" makes the step again with all its open notes, as `fix --stage S --again` does | enough for now |
| 89 | desk-run | A program that leaves its parent on purpose (starts itself again in the background and its starter ends) is not found by Stop on Linux, unless it stays in the step's group | enough for now; none of our steps does it |
| 89 | desk-run | The top line also says "next: 'x'" when nothing runs and nothing failed, where it said "running / next" before | enough for now |
| 88 | desk-script | `projects/anim_check` passes "check" only with its pictures (`run.sh` copies the walker's): without them Sam's cape is refused (fault 19). `tests/test_script_check.py` now gives it them | enough for now |
| 96 | learning | The record is off after a fresh clone, and the code cannot tell SAI's computer from one: SAI switches it on once on Set up (spec said "on for SAI's computer") | SAI's computer |
| 96 | learning | A script made before recording, or written elsewhere, is taken as the person's words unless its `written_by` names the writer (T6): scripts Claude wrote in a chat need `written_by` set | ask SAI |
| 96 | learning | "tool" lines name the program of each step; only the model generator (`model_from`) and the clip source are real alternatives today, so the other steps' lines teach little until a step can choose | enough for now |
| 96 | learning | A draft run keeps nothing: only a real run whose deliver step is done marks the film's open lines kept | enough for now |
| 96 | world | On the cloud machine the env step fails for the alpine story outlines (the_gift, rescue): "unknown species `limestone_talus`" from rootcause | not ours: sheet3d |
| 97 | learning | A film's side comes from a hash of its id, so about one film in five is set aside, not exactly one in five; a film never changes side between exports | enough for now |
| 97 | learning | The question after a render comes only while recording is on and only for a real (not draft) render; a film made by command is marked with `learn.py mark` | enough for now |
| 97 | learning | A person's new choice counts as quality data only once the film gets a mark or passes verify; until then it is left out as unmarked | ask SAI |
| 97 | desk-safe | `test_desk_safe` K5 ("leave_asks") fails about one run in three with "Node is detached from document", on the code before batch 96 too (7ebe359): the page test types while the page redraws | a wait in `desk_safe_page.mjs` |
| 91 | direction | The Mobile renderer is taken as able to blur and is not warned; only compatibility is. Not tested here | SAI's computer |
| 91 | direction | A scene with a focus or an aperture now renders with forward_plus: about twice as slow on this machine (1.28 s a frame against 0.62 s for one close shot at 1080p; SAI's answer to question 2) | enough for now |
| 91 | desk-script | The Script page now shows warnings too, under the problems: also the schema's "is not a field of the script", which it did not show before | enough for now |
| 92 | desk-projects | "Projects and New video" is the first entry of the menu; the desk still opens on the step that waits for a look, not on the list | ask SAI: open on the list? |
| 92 | desk-projects | The top line's "also running" names runs this desk started or left going by Open; a run started by command in another project shows on the Projects page only | enough for now |
| 92 | desk-projects | A kept run and a new run in the open project go at the same time; the desk does not hold one back, so both are slower on 4 cores | enough for now |
| 92 | desk-projects | Only requests that say their project (the desk's own pages) are checked; a request by hand without X-Desk-Project saves into the open project, as before | enough for now |
| 93 | desk-projects | New projects go to `~/video-lab-projects` (VIDEO_LAB_PROJECTS) now, not studio/projects, so that git status stays clean; projects made before stay where they are and are listed | ask SAI: that folder, or another |
| 93 | desk-projects | A ready character from the shelf and the CC0 clips are shared downloads of the computer, checked by checksum, not copied into a copy; none of the examples uses the shelf today | library (batches 94, 95) |
| 93 | desk-projects | Put away moves the project folder only; an out folder outside it (STUDIO_OUT/projects/<id>) stays, and Free space cannot reach it while the project is put away | enough for now |
| 93 | desk-projects | Free space removes what the steps say they make, their `work` folder and logs; files a step makes without naming them (some programs' caches) stay | enough for now |
| 93 | desk-projects | Files of the project folder that name the old id (such as `vfx/*.auto.json`) are copied as they are; the steps make them again | enough for now |
| 94 | library | "Keep in library" is on each model, picture and sound that a step made; the person's own pictures on the Pictures page and an uploaded model on the Models page have no button yet | batch 95, or ask SAI |
| 94 | library | A model's preview is the character's first picture, else the step's contact sheet, else none: the library makes no 3D picture of a model | enough for now |
| 94 | library | "Used in" shows the film each asset was made for; films that use it come with "Use in this film" (A6) | batch 95 |
| 94 | library | The 0.3 s of A4 was timed on the cloud machine (about 70 ms cold for 2,038 cards), not on SAI's laptop | SAI's computer |
| 94 | library | The words are English: plurals and starts of words are forgiven in English only | enough for now |
| 94 | world | On this cloud machine the Godot tests of chain3d, scene_builder (kitchen), face_cues (a head alone) and tinynedo fail the same way on the code before batch 94: Godot cannot make user://shader_cache and writes no video. Batch 94 changes nothing they use | not ours: Godot on the cloud machine |
