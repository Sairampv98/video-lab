# Phase 2: walk, idle and talk clips for every character

Done on 20 Dec 2026 India time (19 Dec UTC), branch `linux-validation`, after SAI chose it over the VFX layer.

## What changed

| Piece | File | What it does |
|---|---|---|
| Clip maker | `studio/tools/rig_clips.py` | Adds five looping clips to a character GLB from its skeleton's own shape: `idle` (arms lowered from the A-pose, a breath, the head looking round), `walk_slow`, `walk`, `walk_fast` (one stride at three cadences; hips swing, knees fold on the forward swing, arms swing against the legs, the body bobs, the chest turns; four legs in diagonal pairs) and `talk` (idle plus nods and a forearm gesture). Stride and cycle come from the leg length. 0.3 s for the lion. |
| Jointed stand-ins | `studio/tools/script3d.py` (`standin_sculta`) | A character without pictures is now made of parts with pivots at the hips, shoulders and neck (sculta `pivot`), so the same clips work on it: the rabbit walks on two legs and the deer on four. |
| Models step | `script3d.py models` | Runs rig_clips on every character after the props are attached; `models.json` keeps each one's walk speeds. |
| Shots | `script3d.py shots` | Each character plays `idle`, the walk whose speed is nearest the move's, then `idle`; `talk` while its new `talks` [start, end] lasts. The step bob is dropped for characters with clips. Godot cross-fades clips in 0.25 s (previz2godot's AnimationTree). |
| Script field | `schemas/video_script.v1.json`, `templates/VIDEO_SCRIPT.md` | `talks` on a cast entry. The lion and rabbit script now has the deer, the rabbit and the lion talking in their scenes. |
| Test | `studio/tests/test_rig_clips.py` | Two- and four-legged stand-ins: every clip loops exactly, rotations are unit quaternions, left and right legs swing against each other, diagonal pairs move together, walk speeds are ordered, a second run replaces the clips, and the shot picks the right walk. 5 tests, 0.7 s. |

Pictures: `img/clips_lion_front_idle_walk_talk.jpg` (idle, walk, talk from the front),
`img/clips_lion_side_idle_walk_talk.jpg` (side view over six seconds), `img/clips_in_shots.jpg` (six shots of the
story with the clips playing).

## Test result

The whole lion and rabbit job ran again with the clips: all 18 stages passed (61.8 s, 1920x1080, -14.0 LUFS,
-1.0 dBTP). Rendering the eight shots took 23 minutes (0.63 to 0.94 s a frame), about the same as without clips.
The new video is `studio/projects/lion_and_rabbit/linux_run/lion_and_rabbit_720p.mp4`.

## Limits

* The clips are made by rules, not captured, so the walk is plain and the same for every character of a kind.
* No mouth movement, no turning on the spot with steps (a character turns while standing), no sitting or jumping.
* The three walk speeds cover most moves; between them, the feet can slide a little.
* sheet3d's own `poses` (arms_down, walk) are still engine test poses; the clips are added after the build, so they
  also work on any GLB that follows sheet3d's joint names.
