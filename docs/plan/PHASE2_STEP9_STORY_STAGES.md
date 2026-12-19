# Phase 2, step 9: the story channel's stages in video-lab

Done on 20 Dec 2026 India time (19 Dec UTC), branch `linux-validation`, after SAI chose it.

## What the story channel had

The story channel's videos (`story-channel/pilot` and `long1`, made before video-lab had a script format) ran on their own
stage scripts: Rough.js cards with hand-drawn doodles, map pages on Natural Earth land with d3-geo, word and sketch pages,
split screens put together in Python, a per-video grade, and stages that only knew their own scene ids. Every page was
written by hand in one HTML file (`long1/tools/stage4/page.html`, 555 lines), so a new video meant new code.

## What moved, and how it works now

| Piece | File | What it does |
|---|---|---|
| Page scenes | `studio/tools/pages.py` (also `script3d.py pages`), `studio/tools/story/page.html` | A scene with `"kind": "page"` is drawn by data, not code: `map` (places, pins, routes, paper labels, rivers, a moving camera, the glowing-route ending), `words` (lines on cards), `strip` (sketch panels with stamps), `end_card`, or `html` (your own page). Filmed by the studio's existing `capture.mjs`. |
| One map across scenes | `pages.py` | Scenes with the same `map_id` share a map: pins and routes drawn earlier are still there and the camera starts where it stopped, as in long1's six map scenes. |
| Word cues | `pages.py` (`Timing`) | Anything can appear `on_word` (a word of the scene's narration), `t` (a fraction) or `at_s`, and leave `until_word`. Times come from the narration timing, so they move when the voice changes. |
| Cards | `studio/tools/story/card.html`, `cardlib.js`, `vfx.py` | `cards` on any scene, 3D or page: drawn once as transparent frames, then placed in the scene's EffectCraft project as `auto_card_<n>` layers, so they can be moved or retimed by hand and are kept on the next run. |
| Split screens | `vfx.py` (`layout_layers`) | A scene with `"kind": "layout"` lays other scenes' finished clips (effects and cards included) over its paper: `split`, `columns` or `triptych`, each panel revealed on a word. It is an EffectCraft project too. |
| Several voices | `voice.py`, `script3d.py vo` | `vo` can be a list of lines with `who`; `voices` maps speakers to Kokoro voices, and every line is levelled to the same loudness, as long1's stage 2 did. |
| Script format | `schemas/video_script.v1.json`, `templates/VIDEO_SCRIPT.md` | `kind`, `page`, `layout`, `cards`, `voices`, `places`. A script made only of pages needs no characters or environments. The template's AI prompt knows the new scene kinds. |
| The rest | unchanged | Join, grade, mix, captions and delivery are video-lab's own stages, so a story video gets the same handles, transitions, loudness and files as any other. |
| Tests | `studio/tests/test_pages.py` (7), `test_vfx.py` (2 more, 9 in all) | Word times in clip time, one map across scenes, routes with several legs, card sizes and times, script checks, a filmed map and a transparent card; a card placed at its time and a split screen with two clips revealed on their words. |

The map data (Natural Earth 1:50m land, public domain), topojson-client and the Kalam font are in `studio/tools/story/vendor/`
with their licences; d3 and Rough.js come from the studio's pinned npm packages. `tools/story/CREDITS.md` lists them.

## Test: How a Panchatantra story travelled

`studio/projects/how_it_travelled/` is a 10-scene, 87-second video built from one script: a sketch strip of the
Panchatantra's animal stories, a 3D scene of the lion and the hare at the well (the narrator, the hare and the lion in three
voices, a sticky-note card and a splash), five map scenes from India to Persia, Basra and Europe on one map (with a card
inset of Kalila and Dimna and the glowing-route ending), a split screen of the 3D scene beside the Basra map, a words page
and an end card.

The job (20 stages: video-lab's 3D stages, then `pages`, `vfx` and the usual finish) passed every stage twice: 86.7 s,
1920x1080, -14.0 LUFS, -1.0 dBTP, captions and delivery files present (`linux_run/`). On the second run, after a change that
draws the map's land only when the camera moves, filming the nine pages and four cards took 5.7 minutes (12.7 before); the
3D scene rendered in 4.5 minutes, effects, cards and the split screen in 1.5, the grade in 16 and delivery in 5.
Picture: `img/story_how_it_travelled_frames.jpg`. The video: `studio/projects/how_it_travelled/linux_run/how_it_travelled_720p.mp4`.

The first run found two problems, both fixed: the 3D scene's two-shot put the lion in front of the well, so the splash
covered him (the cast moved apart), and the split screen's dividing line came out as a small square (now a solid layer).

## What did not move, and why

* long1's two phone scenes (the OTP call and the loan app) are animations written for that video. They can come in as
  `html` pages (the page file plus `"page": {"type": "html", "src": "..."}`), but they are not general enough to be a
  page type.
* long1's grade lifted two dark scenes before its look. `grade.py` applies one look to the whole video; a per-scene lift
  is not built yet.
* long1's thumbnail (a graded frame with a two-line title) is not a stage yet; `deliver.py` makes a contact sheet.
* The pilot's Godot sets (the car at night, the jamun tree) were built by hand for those shorts. `script3d.py` builds
  outdoor places from the script; an indoor set would come in as a sculta set piece.

## Limits

* Map pages film at about 0.14 s a frame while the camera holds still and 0.5 to 0.7 s while it moves (Chrome on the CPU).
* Effects and cards are drawn over the picture; nothing in a 3D shot passes in front of them.
* The ten doodles are code in `cardlib.js`. A new doodle (a new animal, a new object) means adding a drawing function there.
