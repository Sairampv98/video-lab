---
name: film
description: Make a short film shot from code in video-lab (a Godot shot from a video script, or a page that capture.mjs films), the way that gets it looking right: a brief first, a grey build, six stills, fix the worst thing, look before and after side by side, check the motion with numbers, add sound, and prove that the same time gives the same picture. Use for any new shot, look or effect (meadow, macro camera, rain, mist, a zoom through scales) and when a render looks fake. Not for editing footage that was filmed, and not for AI video generators.
---

# film: shots made from code, looked at until they are right

The work is a loop: write down what the shot must be, build it grey, look at it, fix the worst thing, look again. The tools only
make each turn of the loop quick. The checks are in `studio/tools/film.py`; run everything from `studio/` after
`. ~/video-lab-linux/env.sh` (Linux) or with the studio's Python (Windows).

## Rules that hold all the time

- Look at the pictures yourself (open the PNG). A test that passes is not a look, and a look is not a test: do both.
- The same time gives the same picture. A shot reads only the frame number and seeded random numbers; nothing reads the clock,
  and nothing keeps state from earlier frames unless it was worked out before (a baked path, a simulation run from the start).
- Ask SAI before installing, downloading or opening anything new; say its name, why, its size and its licence. Only open tools
  whose licence allows commercial use. Versions stay pinned.
- Subjects are our own: no real brands, logos, famous characters or a living artist's scene.
- Say what is true: what was rendered, at what size, how long a frame took, and what still looks wrong.

## 1. The brief (before any code)

Eight to twelve lines in the script's `beat` or a note beside it. Fill a gap with your own choice and say which you chose; ask only
when the answer changes the engine, the length or what it costs.

- **Change:** one sentence in which something is different at the end.
- **Hero:** the one thing to remember, and its real size in metres (a bee is 0.015 m; that decides the lens and the focus).
- **Frame:** size, frames a second, length, where any words go.
- **Camera:** lens in mm, height, one move and why it moves.
- **Light:** where the sun or key comes from, how warm, what stays dark.
- **Surfaces:** two or three, each with its flaw (dust, wet edges, a worn corner).
- **Motion:** what drives it (weight, wind, a hand), when it hits, when it rests.
- **Sound:** three to six things we hear and when each lands.
- **First and last frame:** why the first one holds the eye; how the end holds still or loops.
- **Done when:** three checks that can fail (for example "the focus is on the bee's eye at 2.0 s", "no foot slides", "−14 LUFS").

## 2. Pick the way

- **A Godot shot** from a video script (`tools/script3d.py`): anything with characters, places, set pieces, contacts, cloth and
  hair from the plugin. It renders on the processor here (llvmpipe), so measure seconds a frame before promising a length.
- **A page** (`tools/capture.mjs`; the page contract is at its top): 2D motion, maps, type, diagrams, three.js. A page must give
  `window.studio.seek(t)`; for the motion numbers it also gives `studio.probes(t)` (named points) and `studio.still`.
- **A zoom through scales** (`tools/zoom.py`, a spec like `templates/zoom.json`): levels from the largest to the smallest, each with
  the width of the view it fills, and keys of [seconds, width in view]; Godot draws it with a scale bar that is always right.
- Blender only on Windows (`import bpy` does not work on the cloud machine).

## 3. The grey build

Shapes, camera and timing only: no textures, no fog, no sound. In a video script that is the env, models and shots steps with a
plain look; on a page, flat colours. Render it small and short (`RES=480x270 FRAMES=48` for `projects/anim_check/run.sh`, or
`--res 480x270` for `script3d.py render`).

## 4. Six stills

    python -I tools/film.py stills OUT/clips/s01.mp4 --out stills.png

Look at all six and write down the three things that look most wrong (what a carpenter, a gardener or a camera operator would
laugh at). Go down `looks_fake.md` beside this file in its order (light, contact, scale, material, camera, effects) and use its
three habits: shrink the frame, turn it grey, flip it. Fix the worst one first, then look again. Do not fix two things between two
looks. The review desk shows the same list on every stage page.

## 5. Before and after

    python -I tools/film.py side before.mp4 after.mp4 --t 1.0,2.5 --out side.png

Keep the render from before each fix. The sheet shows both at the same times, and how much of the picture changed; a fix that
changed nothing you can see is not done.

## 6. Motion with numbers

    python -I tools/film.py motion OUT/godot/shots/s01.godot.json        # a Godot shot
    node tools/capture.mjs --page PAGE --probes probes.json --res 640x360 # a page, then
    python -I tools/film.py motion probes.json [--loop]

- **Speed jumps:** a point whose speed changes by more than 60% of its usual speed in one frame. A throw, a hit or a cut is meant;
  anything else is a missing ease.
- **Slides:** a point that should stand and moves: a character's node moving while it plays a standing clip, a foot that is down
  and moves along the floor (the feet of every character in a Godot shot are played as the shot plays them), a point the page
  says is still.
- **The seam:** for a loop, the step from the last frame to the first against the usual step (`--loop`); for the picture,
  `film.py seam VIDEO`.
- Clips on their own: `tools/clip_check.py` (foot slide in each clip, parts on the floor).

## 7. Sound

Sound comes last: the voice from `tools/voice.py`, cues from `tools/sfx_cuts.py`, the mix from `tools/mix.py` (−14 LUFS, true
peak under −1.5 dBTP). Check the result:

    python -I tools/film.py sound OUT/mix.wav

## 8. Same time, same picture

Before the full render, prove it for the frame that matters most:

    python -I tools/film.py same godot OUT/godot s01 --frame 60            # drawn alone, and after the 24 frames before it
    python -I tools/film.py same page PAGE.html --t 2.5                     # seeked straight there, and played up to it

SAME means the two files are equal byte for byte. DIFFERENT names how many pixels differ; find what keeps state (a counter, a
particle system on the wall clock, a simulation that does not start from frame 0) and make it a function of the time.

## 9. The full render and the report

Render at full size only after steps 4 to 8 pass. Report: the length, the size, seconds a frame, the three checks of the brief
and whether each passed, and what still looks wrong. Put the stills, the before/after sheet and the numbers where SAI can see them
(the project files), never in git when they are pictures from `video-lab-pictures` or anything from `~/cloud_reference`.
