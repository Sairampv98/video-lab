# How a Panchatantra story travelled: a run from the video script (Linux, 19 and 20 Dec 2026)

`how_it_travelled_720p.mp4` is the delivered video, re-encoded small for git (the run made a 1080p copy too).
All 20 stages of `../job.json` passed (`pipeline_status.json`, `verify.json`): 86.7 s, 1920x1080, -14.0 LUFS, -1.0 dBTP.

* Ten scenes from one script: a sketch strip, one 3D scene (the lion and the hare at the well, three voices, a card and
  a splash), five map scenes on one map, a split screen of the 3D scene and the Basra map, a words page and an end card.
* `pages/` holds the resolved page specs that `tools/story/page.html` filmed (every word cue turned into a time) and
  `cards.json`, where each card was placed. The EffectCraft projects are `../vfx/s02.ecproj`, `s05.ecproj` (cards) and
  `s08.ecproj` (the split screen).
* Times: pages and cards 5.7 minutes, the 3D scene 4.5, effects and the split 1.5, grade 16, delivery 5.
* The lion was built by sheet3d from 12 pictures; the hare is a stand-in. Paths inside the JSON files are the test machine's.

## 20 Dec: a review round

* `pipeline.py run ../job.json --review stop` walked the stages one sheet at a time; then a fix note on the godot stage
  ("Use the Compatibility renderer", `review/notes.md`, now ticked) and `pipeline.py fix ../job.json` re-ran godot,
  render and every later stage whose inputs changed, and rebuilt their contact sheets (`review/render_sheet.jpg`,
  `review/models_sheet.jpg`). All 20 stages pass again: 86.7 s, -14.0 LUFS, -1.0 dBTP.
* The 3D scene rendered with Godot's Compatibility renderer in 132 s instead of 260 s with Forward+. Grade 11.8
  minutes, delivery 3.4. The video above is this run.
