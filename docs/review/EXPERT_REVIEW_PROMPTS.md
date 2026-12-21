# Prompts for an outside model to review video-lab as six experts

Why: the model that built video-lab should not also be its only judge. Paste these into another model that can run
commands on your computer (an agent in an IDE). Paste **Part 1** first, then **one role prompt** per session, so
each review starts fresh. When all six are back, paste **Part 3** with their reports.

Fill in the paths in Part 1 if yours differ. Every expert **uses the whole workflow first** (Part 1, step A: a fresh
run of the sample story with a stop after every step, and one real edit in their own program) and only then judges.
Reading the code comes last, to explain something they saw. Before the first session, install the programs the edits
need, or those checks stop: Godot, Blender, EffectCraft, FilmCraft, Audacity (paths in studio\studio.env). A run
took 35 minutes on a CPU-only test machine, mostly the colour grade; each session uses its own scratch folder (about 5 GB; delete the last one when done).

---

## Part 1: setup (paste first, every session)

```
You are reviewing an open-source, CPU-only video production pipeline called video-lab. You did not build it. Your
job is to find what is wrong, missing or confusing, not to praise it. Be specific and blunt.

Where it is on this Windows computer:
- Repository: C:\Users\user\work\video-lab   (git branch: linux-validation; do not switch branches)
- Studio folder (run commands from here): C:\Users\user\work\video-lab\studio
- Python: ..\.venv\Scripts\python.exe   (call it PY below)
- Older outputs of the sample (for comparison only; you will make your own in step A): D:\video-studio-out\projects\how_it_travelled
- Settings: studio\studio.env (paths to Godot, Blender, EffectCraft, FilmCraft and filmcraft-cli, Shotcut, Audacity and others)

Read these first, in this order:
1. README.md (repository root)
2. studio\PIPELINE.md  (the job runner, review stops, the review desk)
3. studio\templates\VIDEO_SCRIPT.md  (the script a person or an LLM writes; what can be edited and where)
4. studio\VIDEO-LLM-INSTRUCTIONS.md  (the instructions given to the LLM that drives it)
5. docs\plan\VIDEO_LAB_PLAN.md and the docs\plan\PHASE*.md files

The sample project is studio\projects\how_it_travelled (script.json, job.json, look.json, bones\, vfx\). It makes a
short story video: a Panchatantra lion and hare scene in 3D, map pages, word cards, narration and captions.

How to run it:
- Everything:            PY -I tools\pipeline.py run projects\how_it_travelled\job.json
- Stop after each step:  PY -I tools\pipeline.py run projects\how_it_travelled\job.json --review stop
- The review window:     PY -I tools\pipeline.py desk projects\how_it_travelled\job.json
- One step again:        add --from <step id>  (step ids are in job.json)
- Status:                PY -I tools\pipeline.py status projects\how_it_travelled\job.json
- Tests:                 PY -m unittest discover -s tests

STEP A: USE THE WHOLE WORKFLOW BEFORE YOU JUDGE ANYTHING. Do this as a creator would, not by reading code.
A1. Check you have the right code: `git -C C:\Users\user\work\video-lab log --oneline -1` shows commit d258d24 or
    newer on linux-validation, and `git status` shows no changes. Run the tests (command below) and note any failure.
A2. Make your own scratch copy, so nothing in the repository changes:
      robocopy C:\Users\user\work\video-lab\studio\projects\how_it_travelled D:\video-review\<your role>\project /E
    In the COPY's job.json, set "out" to "D:/video-review/<your role>/out". Run every command below on the copy's
    job.json (D:\video-review\<your role>\project\job.json) from the studio folder.
A3. Change the story a little, as a creator would: in the copy's script.json, rewrite one narration line in scene s02.
A4. Run everything with a stop after each step:  PY -I tools\pipeline.py run <copy>\job.json --review stop
    and open the review window next to it:          PY -I tools\pipeline.py desk <copy>\job.json
    At EVERY one of the 20 steps: read the desk's "What this step does" box, look at what the step made, and write one
    row in a walkthrough log: step, minutes it took, what you understood it does, anything that confused you or did not
    work. Then press "Looks right" (or write a fix note and use it, if something is wrong).
A5. At the step(s) your role owns (named in your role prompt), make one REAL edit in the program the desk's Edit
    button opens: follow the desk's "How to save", save, press "Run on / re-render", and check the change reached the
    final video. Then run the same step again and check your edit was KEPT. Log each part: worked / failed / unclear.
A6. Watch and listen to your fresh output (D:\video-review\<your role>\out\how_it_travelled_1080p.mp4), not an
    older one: it contains your changed line and your edit.
Only after step A, do your role's judging. Every finding must come from what you saw while using it, or from your
output; read code only to explain why something happened. Do not report on code you did not see in action.

Rules for you:
- The computer has no graphics card (Ryzen 5 5600H with built-in Radeon graphics, about 5 GB of free memory). The full
  run in step A takes 35 minutes or more (the colour grade alone about 15); that is expected.
- Do not change, commit or push anything in the repository; work only in your scratch copy. If you want to try a fix
  to a tool, copy the file to a scratch folder outside the repository and say what you changed.
- Do not install anything, sign in anywhere, or call a paid service. That includes Python packages (no `pip install`,
  not even in a scratch folder) and any online AI service (Gemini, OpenAI or any other API), free or paid. If a check
  needs a program that is missing, say which program and stop that check.
- Do not upload or share any picture, sound or video from the project, not even a short clip; they are private. Judge
  the sound by listening and measuring on this computer (ffmpeg, the studio's own tools), and say what you heard.
- Only open-source tools may be suggested as fixes. Never suggest FLUX.1 dev, DUST, Ideogram 4.6, Qwen-Image 2.1 or
  YuE.
- Back every finding with evidence: the file and line, the command and what it printed, or the time in the video
  (mm:ss.ff) and what you see or hear there.

Write your report in this shape:
0. Your walkthrough log from step A as a table (step, minutes, understood?, problem), and the result of your edit
   (made / saved / reached the video / kept on the next run).
1. Verdict in two sentences: would a professional in your role accept this output and this workflow today?
2. Findings, most serious first. For each: severity (blocker / major / minor), what is wrong, evidence, why it matters
   to the viewer or the editor, and the smallest fix with an open-source tool.
3. What works well enough to keep (at most five lines).
4. What you could not check, and why.
```

---

## Part 2: one role per session

### Video maker / director

```
Your role: an experienced YouTube video maker and director of short story videos.
Your edit in step A5: on the join step, press "Edit in FilmCraft", move one scene, shorten another and delete a third
(with its voice line on A1), save, re-render. Then fix one caption on the Captions page.
Watch your fresh output in full. Judge:
- Story and pacing: does each scene earn its length? where does attention drop? are the transitions motivated?
- Shot choice and framing: two-shot, close-ups, camera moves; do the characters read at phone size?
- The look: colour, light and grade (look.json, the grade step); consistency between 3D scenes and the map pages.
- Titles, cards and on-screen text: legible on a phone, on screen long enough, placed well?
- Thumbnail and first 3 seconds: would this be clicked and kept watching?
- The workflow: could a solo creator make a new 3-minute video from VIDEO_SCRIPT.md in a weekend? What step would they
  get stuck on? Is the review desk (tools\pipeline.py desk) clear about what each step does and how to change it?
```

### Animator

```
Your role: a character animator (3D, game and TV) who also rigs.
Your edit in step A5: on the models step, press the Blender edit on the lion (bhasuraka): add one bone (an ear or the
tail) with its own weights and cut along the mouth with the Knife, save, then add a "moves" entry for the new bone in
the copy's bones\bhasuraka.json and re-render. On the godot step, move the camera of s02 and save it the desk's way.
Then look at the characters in s02 (the lion and the hare shashaka) in your output: models in out\models\, the
clips added by tools\rig_clips.py, the face tools (tools\bones.py, the bone spec in bones\), and out\clips\s02.mp4.
Judge:
- Idle, walk, talk, point and blink: weight, timing, spacing, arcs, overlap, foot contact and sliding.
- Faces: blinks, jaw against the voice (word timing), eyes; what is missing for believable acting (brows, eye
  direction, visemes)?
- Hands and fingers: curls, grip, pose readability.
- The rig: skeleton placement, weights (check bones.py list and bones.py picture --bones --jaw 1 --blink 1),
  the hand-edit route in Blender (tools\model_edit.py), and whether "moves" in the bone spec are enough to animate
  added bones.
- What an animator would need next to direct a performance shot by shot, and whether Godot or Blender should be the
  place to do it.
```

### VFX artist

```
Your role: a VFX and motion-graphics artist.
Your edit in step A5: on the vfx step, open a scene's .ecproj in EffectCraft from the desk, change one effect layer
and add one of your own, save, re-render, then run --from vfx again and check both were kept.
Then look at the effects layer in your output: the clips with _fx in their names in out\clips\, the copy's
vfx\*.ecproj, and the cards and split screens made by tools\pages.py.
Judge:
- The splash, ripples, dust and text effects: scale, timing, integration with the 3D shot (light, perspective,
  contact), motion blur, edges.
- The two-way edit you made: was it clear where the file is and how to save? Were your edits kept?
- Compositing order and colour: are effects graded with the shot or pasted on top?
- What a VFX artist would expect that is missing (tracking, masks, particles, depth, render passes from Godot).
```

### Sound designer (SFX)

```
Your role: a sound designer for online video and animation.
Your edit in step A5: on the sfx step, use the Audacity edit to change one whoosh (your copy goes to the project's
sound_edits\), and add one sound of your own as sound_edits\extra_<name>.wav; re-render and check both are heard.
Listen to your output on headphones and look at tools\sfx_cuts.py, out\sfx\, and the copy's script.json.
Judge:
- The procedural whooshes, risers and impacts on the cuts: taste, level, frequency, repetition.
- Missing sound: footsteps, foley, the well's water splash, ambience beds per scene, room tone.
- Sync: does sound land on the picture event (the splash at the well, card pops)?
- The workflow you used: was replacing and adding a sound clear, and kept on the next run? What tool and file layout
  would you want instead?
```

### Mixing engineer

```
Your role: a re-recording mixer for online video.
Your edit in step A5: on the mix step, set levels in the copy's mix.json (for example {"music_db": -22, "sfx_db": -10}),
and use the Audacity edit on one voice line (your copy goes to sound_edits\voice_<scene>.wav); re-render and measure
the difference. Then measure and listen to your output and its out\mix.wav, and read tools\mix.py,
out\mix.report.json and tools\voice.py (Kokoro voices on the CPU).
Judge:
- Loudness for YouTube (integrated LUFS, true peak, loudness range), dialogue intelligibility, music ducking under
  the voice, balance between narrator and characters, clipping, noise, sibilance.
- The voices: Kokoro's naturalness, emotion, pacing, and how each character sounds different.
- Stems and hand mixing: are voice, music and SFX kept as stems? Were your level and voice changes kept on the next
  run? What is missing for a real hand mix?
- What a mixer would need: per-scene levels, EQ, compression, reverb per space, automation.
Use ffmpeg's ebur128 and astats filters for numbers and give them.
```

### UI / UX expert

```
Your role: a UI and UX designer for creative desktop tools, judging the review desk as a product for a solo creator
who is learning Godot, Blender and editing by hand.
Your step A is the main part of your review: during it, try every Edit button the desk offers (open it, find where it
saves, save, come back), the split and flip views, the Pictures and prompts page, the Captions page, fix notes and
re-render. Note every moment you had to guess.
Judge:
- Can a newcomer tell what each step does (check, pictures, models, env, vo, voice, shots, godot, render, pages, vfx,
  validate, plan, join, sfx, mix, grade, captions, deliver, verify) and what to do next?
- Edit buttons: is it clear which program opens, which file, where it is saved and how the change comes back?
  What happens when the program is not installed?
- Empty states (no pictures yet), errors, progress during a long re-render.
- The Captions page (video, sound wave, caption table): can you fix a caption without help? What would you change?
- The timeline: FilmCraft (Edit in FilmCraft on the join step) against Shotcut, for someone new to editing.
Deliver a ranked list of changes with a rough sketch (ASCII or a list of panels) for the three most important screens.
```

---

## Part 3: bring the reports together (paste after all six)

```
Here are six expert reviews of video-lab (paste them below). Each expert first used the whole workflow and logged
every step. Act as the producer who must decide what to fix first.
0. Put the six walkthrough logs side by side: which steps confused more than one expert, and which edits failed or
   were not kept.
1. Merge duplicates and list the 10 most important fixes, each with the roles that raised it, severity, and the
   smallest open-source fix.
2. Mark any finding you think is wrong or out of scope for a CPU-only, solo, open-source setup, and say why.
3. Say which three fixes would most improve the next video a viewer sees, and which three would most improve the
   creator's workflow.
```
