# Making a video without an LLM

SAI's question of 22 Dec 2026: can a person use video-lab with no LLM, and what makes that easy? This page holds what was
tried, what a person can do today, and what has to be built (DECISIONS row 23). Steps 1 and 2 of that list were built on 23 Dec.

**Short answer:** yes. Every step after the script runs without an LLM. Setting up a project by hand was
what stopped a person; a command does that now, and the checker names every mistake. Writing the script as JSON is what is
left; a form with menus fixes that, a small model does not.

## What was tried on 22 Dec

A project with one scene ("A fox walks home."), written by hand, with no LLM, no image model and no internet service.

- **It works:** the draft video came out whole, 20 of 20 stages, 4 seconds with voice, captions and thumbnail. A second
  project like it took 30 seconds to run on SAI's laptop.
- **It took six runs.** Each of the first five stopped at something the checker had not said:

| Stopped at | Why | What a person would have to know |
|---|---|---|
| env | the biome was `meadow`; `script3d.py check` had said `SCRIPT ok` | the four names in the schema |
| env (two more times), shots | `job.json`, copied from `lion_and_rabbit`, names that project's places and scenes in the env, shots and vfx stages | which file names each stage makes |
| grade | `look.json` was missing | that the file exists at all |

One of the two env stops was a `*` tried in the middle of a path in `job.json`, which it does not accept.

- **Without pictures the character is a block figure**, a stand-in. Good for timing, not for a finished video.

### The checker on typical mistakes (as it was on 22 Dec)

| Mistake | `script3d.py check` says |
|---|---|
| kind `fourlegs` | names the four kinds: good |
| a name in the cast that is not a character | names it: good |
| `camra` for `camera` | asks for a camera shot and lists them: good, but does not name the typing mistake |
| a biome that does not exist | `SCRIPT ok`: wrong |
| no `look` for a character, though the schema needs it | `SCRIPT ok`: wrong |
| `at` as the word `left` | `SCRIPT ok`: wrong |
| height `60 cm` | a Python error |
| a missing comma | a Python error |

That checker had rules of its own and did not use `schemas/video_script.v1.json`. Since 23 Dec it does (step 1 below).

### A ready character

- **It can already be used:** upload a `.glb` on the review desk's Models page, or save it as `models_edit/<character>.glb`.
  Mesh2Motion's fox went through all 20 stages that way.
- **Two faults (fixed 24 Dec, step 3 below):** it kept its own size (1.69 m high; the script said 0.6), so the camera saw only
  its belly, and it stood still: `rig_clips.py` finds no legs on Mesh2Motion's bone names (tried on the fox, the zombie and the spider).
- **The library:** Mesh2Motion has 49 characters with bones and 342 clips. Its `RigConfig.ts` marks five as not CC0: Carrot the
  cat, Bunny, Jay and Sintel (CC-BY), and Sophia (CC-SA 4.0).

### Small models

- **Cactus Mirage** (pictures), untrained: 4 of 59 pictures given the right kind of character, where guessing gets about 7.
- **Cactus Needle** reads text only.
- Fine-tuning either was not tried. A menu is one click and always gives a valid answer, so a model can only save the click.
- **A local LLM** can drive the review stops (`DRIVING.md`, `openai_compatible`). It was not tried on SAI's laptop.

## What a person can do today

1. `python -I tools/script3d.py new my_video --title "My video"` makes `projects/my_video` with a script of one scene that runs.
2. Change `script.json`; `templates/VIDEO_SCRIPT.md` explains every field.
3. `python -I tools/script3d.py check SCRIPT.json` names every mistake: where it is, what is wrong and what is allowed. It also
   says when `job.json` no longer fits the script (a new place, a new scene with effects). Then run
   `python -I tools/script3d.py new my_video --job`: it writes `job.json` again and keeps the old one.
4. `python -I tools/pipeline.py run JOB.json --draft`
5. Characters: the pictures stage writes prompts to `PICTURES.md` in the output folder; paste them into any image chat. Or upload a ready model.
6. `python -I tools/pipeline.py desk JOB.json`. The desk needs no LLM for pictures, models, voices, pauses, captions, the
   thumbnail and re-rendering.

An image model is needed only for a new, original character.

## What has to be built, in this order

SAI chose steps 1 and 2 on 23 Dec; both are done. The rest is a suggestion.

1. **Done, 23 Dec: a checker that tells the truth.** Check every field against the schema, with one plain sentence for each mistake: where, what,
   and the allowed values. No Python errors. *Done when* all eight mistakes above get such a sentence.
   Built: `tools/script_check.py`, with no new package. All eight get their sentence, in one run. 4,504 scripts with random damage
   gave no Python error. The schema now also describes the entries of a page's lists, the camera keys and the transitions.
   Since 24 Dec (cloud-studio) it also says when a picture, a file, a sound kind or a word named in `on_word` (and
   `until_word`, `glow_word`, `reveal_on_word`) is not there: `reference_problems` in `tools/script_check.py`.
2. **Done, 23 Dec: `script3d.py new`.** Makes a project folder with `script.json`, `look.json` and a `job.json` whose file names come from the
   script. *Done when* the one-scene project runs through at the first try.
   Built: `tools/new_project.py` and `templates/job.json`. Two new projects ran through all their stages at the first try: one scene,
   19 stages; and a scene with text plus an end card at 30 frames a second, 21 stages. The character is a plain stand-in figure
   until its pictures are made. The optional Stable Audio stage is not in the new `job.json`.
3. **Done, 24 Dec (cloud-studio): a shelf of ready characters.** Pick one by its picture; it is scaled to the script's height
   and gets its own clips. Only CC0 ones, or the credit is written into the video's description. *Done when* the fox walks at 0.6 m.
   Built: `tools/shelf.py` and `pins/mesh2motion-shelf.json`: 34 of Mesh2Motion's own models with bones (people, the fox, dog,
   panda, horse, two birds, the dragon, a lizard and a T-rex), each pinned by its sha256; left out, with the reason: five marked
   CC-BY or CC-SA in Mesh2Motion's list, and the shark, whale, snake and spider (no walking body here). `python tools/shelf.py get`
   fetches them from GitHub and draws each one's picture. In the script: `"shelf": "fox"`; on the desk's Models page: a
   **Ready character** list with the picture. Both faults found on 22 Dec are fixed for every model whose skeleton is
   Mesh2Motion's own (`retarget_clips.native_body`): it is turned to face +X and scaled to `height_m`, and it plays its own
   body's clips as they are (`retarget_clips.copy_clips`, the hips' path scaled to its legs), with no presets. The credit goes
   into `models.json` and the video's description. The fox at 0.6 m was rendered through all 19 stages and looked at.
4. **Done, 24 Dec (cloud-studio): a form on the desk that writes the script.** The schema's 23 closed lists become menus and its numbers sliders; the person types
   the title, the names, the looks and the story. The check runs after every change. *Done when* a person who has never seen
   the JSON makes the one-scene video.
   Built: the desk's **Script** page (`tools/review_desk.py` script_form, script_check, script_save; `desk.html` drawScript). It is
   drawn from `schemas/video_script.v1.json`: every closed list it shows is a menu, every number a slider with a box beside it, words
   a box; the video, its characters (with the shelf and its pictures), props, places and scenes with who is in them and where
   they walk. Fields it does not show stay as they are in script.json. The check runs 0.4 s after every change and names the problems
   on the page; Save writes script.json (the old one kept), and writes job.json again when the script no longer fits it (a new place
   or scene, a new title, fps or voice), keeping the old one. A new id is followed in the scenes. In Chrome, from a project made by
   `script3d.py new`, only the Script page and Run on / re-render made the one-scene video of the fox (19 of 19 stages).
   The pipeline now counts the project files a step's command names (script.json) as its inputs, so a saved change is made again.
5. **Only then a small model,** if people still ask for it: it turns a typed sentence into a menu choice, and the person confirms.
   *Done when* it beats the menu in a test; otherwise leave it out.

Steps 1 and 2 also help an LLM, which makes the same mistakes.
