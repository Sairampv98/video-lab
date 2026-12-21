You are reviewing an open-source, CPU-only video production pipeline called video-lab. You did not build it. Your
job is to find what is wrong, missing or confusing, not to praise it. Be specific and blunt.

Where it is on this Windows computer:
- Repository: C:\Users\user\work\video-lab-review   (git branch: linux-validation; do not switch branches)
- Studio folder (run commands from here): C:\Users\user\work\video-lab-review\studio
- Python: C:\Users\user\work\video-lab\.venv\Scripts\python.exe   (call it PY below)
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
A1. Check you have the right code: `git -C C:\Users\user\work\video-lab-review log --oneline -1` shows commit d258d24 or
    newer on linux-validation, and `git status` shows no changes. Run the tests (command below) and note any failure.
A2. Make your own scratch copy, so nothing in the repository changes:
      robocopy C:\Users\user\work\video-lab-review\studio\projects\how_it_travelled D:\video-review\animator\project /E
    In the COPY's job.json, set "out" to "D:/video-review/animator/out". Run every command below on the copy's
    job.json (D:\video-review\animator\project\job.json) from the studio folder.
A3. Change the story a little, as a creator would: in the copy's script.json, rewrite one narration line in scene s02.
A4. Run everything with a stop after each step:  PY -I tools\pipeline.py run <copy>\job.json --review stop
    and open the review window next to it:          PY -I tools\pipeline.py desk <copy>\job.json
    At EVERY one of the 20 steps: read the desk's "What this step does" box, look at what the step made, and write one
    row in a walkthrough log: step, minutes it took, what you understood it does, anything that confused you or did not
    work. Then press "Looks right" (or write a fix note and use it, if something is wrong).
A5. At the step(s) your role owns (named in your role prompt), make one REAL edit in the program the desk's Edit
    button opens: follow the desk's "How to save", save, press "Run on / re-render", and check the change reached the
    final video. Then run the same step again and check your edit was KEPT. Log each part: worked / failed / unclear.
A6. Watch and listen to your fresh output (D:\video-review\animator\out\how_it_travelled_1080p.mp4), not an
    older one: it contains your changed line and your edit.
Only after step A, do your role's judging. Every finding must come from what you saw while using it, or from your
output; read code only to explain why something happened. Do not report on code you did not see in action.

Rules for you:
- The computer has no graphics card (Ryzen 5 5600H with built-in Radeon graphics, about 5 GB of free memory). The full
  run in step A takes 35 minutes or more (the colour grade alone about 15); that is expected.
- Do not change, commit or push anything in the repository; work only in your scratch copy. If you want to try a fix
  to a tool, copy the file to a scratch folder outside the repository and say what you changed.
- Do not install anything, sign in anywhere, or call a paid service. If a check needs a program that is missing, say
  which program and stop that check.
- Do not upload or share any picture or video from the project; they are private.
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

Notes for this computer (they take priority over the paths above):
- The repository here is a git worktree at C:\Users\user\work\video-lab-review, detached on purpose at origin/linux-validation (16b4f80).
- Work only in D:\video-review\animator. Apart from running its Python, do not read or change anything in C:\Users\user\work\video-lab.
- studio.env does not point to FilmCraft. In every shell, before running the desk or the pipeline, set:
    FILMCRAFT=D:\video-studio-out\tools\filmcraft-0.21.1\filmcraft-0.21.1-windows-x64-portable\filmcraft.exe
    FILMCRAFT_CLI=D:\video-studio-out\tools\filmcraft-0.21.1\filmcraft-0.21.1-windows-x64-portable\filmcraft-cli.exe
- If you cannot operate a program's window, mark that check "could not check". Never report an edit you did not make.
- studio\catalogue\timings.jsonl may already show as modified by an earlier review run. That is expected; leave it.
- Wait for long commands to finish. Your final answer must be the complete report in the shape above.
- Also save that report as C:\Users\user\work\video-lab-review-reports\animator.md. Do not open the other files in that folder.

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
