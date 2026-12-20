# Prompts for an outside model to review video-lab as six experts

Why: the model that built video-lab should not also be its only judge. Paste these into another model that can run
commands on your computer (an agent in an IDE). Paste **Part 1** first, then **one role prompt** per session, so
each review starts fresh. When all six are back, paste **Part 3** with their reports.

Fill in the three paths in Part 1 if yours differ.

---

## Part 1: setup (paste first, every session)

```
You are reviewing an open-source, CPU-only video production pipeline called video-lab. You did not build it. Your
job is to find what is wrong, missing or confusing, not to praise it. Be specific and blunt.

Where it is on this Windows computer:
- Repository: C:\Users\user\work\video-lab   (git branch: linux-validation; do not switch branches)
- Studio folder (run commands from here): C:\Users\user\work\video-lab\studio
- Python: ..\.venv\Scripts\python.exe   (call it PY below)
- Output folder for the sample project: D:\video-studio-out\projects\how_it_travelled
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

Rules for you:
- The computer has no graphics card (Ryzen 5 5600H with built-in Radeon graphics, about 5 GB of free memory). A full run
  takes about half an hour. Run only what your role needs; reuse the outputs that already exist.
- Do not change, commit or push anything in the repository. If you want to try a fix, copy the file to a scratch folder
  outside the repository and say what you changed.
- Do not install anything, sign in anywhere, or call a paid service. If a check needs a program that is missing, say
  which program and stop that check.
- Do not upload or share any picture or video from the project; they are private.
- Only open-source tools may be suggested as fixes. Never suggest FLUX.1 dev, DUST, Ideogram 4.6, Qwen-Image 2.1 or
  YuE.
- Back every finding with evidence: the file and line, the command and what it printed, or the time in the video
  (mm:ss.ff) and what you see or hear there.

Write your report in this shape:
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
Watch D:\video-studio-out\projects\how_it_travelled\how_it_travelled_1080p.mp4 in full, then read script.json and
job.json. Judge:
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
Look at the characters in the 3D scene s02 (the lion bhasuraka and the hare shashaka): their models in
D:\video-studio-out\projects\how_it_travelled\models\, the clips added by tools\rig_clips.py, the face tools
(tools\bones.py, the bone spec in projects\how_it_travelled\bones\), and the clip in clips\s02.mp4.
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
Look at the effects layer: tools\vfx.py, studio\projects\how_it_travelled\vfx\*.ecproj (EffectCraft projects),
the clips with _fx in their names in D:\video-studio-out\projects\how_it_travelled\clips\, and the cards and
split screens made by tools\pages.py.
Judge:
- The splash, ripples, dust and text effects: scale, timing, integration with the 3D shot (light, perspective,
  contact), motion blur, edges.
- The two-way edit: open an .ecproj in EffectCraft from the review desk, change a layer, save, run --from vfx. Is it
  clear where the file is and how to save? Are your edits kept?
- Compositing order and colour: are effects graded with the shot or pasted on top?
- What a VFX artist would expect that is missing (tracking, masks, particles, depth, render passes from Godot).
```

### Sound designer (SFX)

```
Your role: a sound designer for online video and animation.
Listen to D:\video-studio-out\projects\how_it_travelled\how_it_travelled_1080p.mp4 on headphones and look at
tools\sfx_cuts.py, the sfx folder in the output, and studio\projects\how_it_travelled\script.json (vfx cues, scenes).
Judge:
- The procedural whooshes, risers and impacts on the cuts: taste, level, frequency, repetition.
- Missing sound: footsteps, foley, the well's water splash, ambience beds per scene, room tone.
- Sync: does sound land on the picture event (the splash at the well, card pops)?
- The workflow: how would a sound designer replace or add a sound and keep it on the next run? Is there an edit
  option for SFX in the review desk? What tool and file layout would you want?
```

### Mixing engineer

```
Your role: a re-recording mixer for online video.
Measure and listen to D:\video-studio-out\projects\how_it_travelled\how_it_travelled_1080p.mp4 and its mix.wav, and
read tools\mix.py, mix.report.json and tools\voice.py (Kokoro voices on the CPU).
Judge:
- Loudness for YouTube (integrated LUFS, true peak, loudness range), dialogue intelligibility, music ducking under
  the voice, balance between narrator and characters, clipping, noise, sibilance.
- The voices: Kokoro's naturalness, emotion, pacing, and how each character sounds different.
- Stems and hand mixing: are voice, music and SFX kept as stems? Could you open the mix in Audacity (the chosen
  editor) and have your changes kept on the next run? What file would you change?
- What a mixer would need: per-scene levels, EQ, compression, reverb per space, automation.
Use ffmpeg's ebur128 and astats filters for numbers and give them.
```

### UI / UX expert

```
Your role: a UI and UX designer for creative desktop tools, judging the review desk as a product for a solo creator
who is learning Godot, Blender and editing by hand.
Open the review desk: PY -I tools\pipeline.py desk projects\how_it_travelled\job.json, and use it for 30 minutes:
go through every step, try every Edit button, the split and flip views, the Pictures and prompts page, notes and
re-render.
Judge:
- Can a newcomer tell what each step does (check, pictures, models, env, vo, voice, shots, godot, render, pages, vfx,
  validate, plan, join, sfx, mix, grade, captions, deliver, verify) and what to do next?
- Edit buttons: is it clear which program opens, which file, where it is saved and how the change comes back?
  What happens when the program is not installed?
- Empty states (no pictures yet), errors, progress during a long re-render.
- Captions: should they be edited next to the video and audio rather than in a text editor? Sketch that screen.
- The timeline: FilmCraft (Edit in FilmCraft on the join step; read back by tools/editor_import.py) against Shotcut, for someone new to editing.
Deliver a ranked list of changes with a rough sketch (ASCII or a list of panels) for the three most important screens.
```

---

## Part 3: bring the reports together (paste after all six)

```
Here are six expert reviews of video-lab (paste them below). Act as the producer who must decide what to fix first.
1. Merge duplicates and list the 10 most important fixes, each with the roles that raised it, severity, and the
   smallest open-source fix.
2. Mark any finding you think is wrong or out of scope for a CPU-only, solo, open-source setup, and say why.
3. Say which three fixes would most improve the next video a viewer sees, and which three would most improve the
   creator's workflow.
```
