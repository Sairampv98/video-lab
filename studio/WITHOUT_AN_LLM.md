# Making a video without an LLM

SAI's question of 22 Dec 2026: can a person use video-lab with no LLM, and what makes that easy? This page holds what was
tried, what a person can do today, and what has to be built (DECISIONS row 23).

**Short answer:** yes. Every step after the script runs without an LLM. Writing the script and setting up a project by hand is
what stops a person today. Menus and checks fix that; a small model does not.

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

### The checker on typical mistakes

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

The checker has rules of its own and does not use `schemas/video_script.v1.json`.

### A ready character

- **It can already be used:** upload a `.glb` on the review desk's Models page, or save it as `models_edit/<character>.glb`.
  Mesh2Motion's fox went through all 20 stages that way.
- **Two faults:** it keeps its own size (1.69 m high; the script said 0.6), so the camera saw only its belly, and it stands
  still. `rig_clips.py` finds no legs on Mesh2Motion's bone names (tried on the fox, the zombie and the spider).
- **The library:** Mesh2Motion has 49 characters with bones and 342 clips. Its `RigConfig.ts` marks five as not CC0: Carrot the
  cat, Bunny, Jay and Sintel (CC-BY), and Sophia (CC-SA 4.0).

### Small models

- **Cactus Mirage** (pictures), untrained: 4 of 59 pictures given the right kind of character, where guessing gets about 7.
- **Cactus Needle** reads text only.
- Fine-tuning either was not tried. A menu is one click and always gives a valid answer, so a model can only save the click.
- **A local LLM** can drive the review stops (`DRIVING.md`, `openai_compatible`). It was not tried on SAI's laptop.

## What a person can do today

1. Copy `projects/lion_and_rabbit` to a new folder. In `job.json` replace the name, and the names of its places and scenes.
   Keep `look.json`.
2. Write `script.json`; `templates/VIDEO_SCRIPT.md` explains every field. Take each choice from its list, letter for letter.
3. `python -I tools/script3d.py check SCRIPT.json`
4. `python -I tools/pipeline.py run JOB.json --draft`
5. Characters: the pictures stage writes prompts to `PICTURES.md` in the output folder; paste them into any image chat. Or upload a ready model.
6. `python -I tools/pipeline.py desk JOB.json`. The desk needs no LLM for pictures, models, voices, pauses, captions, the
   thumbnail and re-rendering.

An image model is needed only for a new, original character.

## What has to be built, in this order

A suggestion; SAI has not decided yet.

1. **A checker that tells the truth.** Check every field against the schema, with one plain sentence for each mistake: where, what,
   and the allowed values. No Python errors. *Done when* all eight mistakes above get such a sentence.
2. **`script3d.py new`.** Makes a project folder with `script.json`, `look.json` and a `job.json` whose file names come from the
   script. *Done when* the one-scene project runs through at the first try.
3. **A shelf of ready characters.** Pick one by its picture; it is scaled to the script's height and gets its own clips. Only
   CC0 ones, or the credit is written into the video's description. *Done when* the fox walks at 0.6 m.
4. **A form on the desk that writes the script.** The schema's 23 closed lists become menus and its numbers sliders; the person types
   the title, the names, the looks and the story. The check runs after every change. *Done when* a person who has never seen
   the JSON makes the one-scene video.
5. **Only then a small model,** if people still ask for it: it turns a typed sentence into a menu choice, and the person confirms.
   *Done when* it beats the menu in a test; otherwise leave it out.

Steps 1 and 2 also help an LLM, which makes the same mistakes.
