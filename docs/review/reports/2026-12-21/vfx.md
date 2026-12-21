# Video-Lab Review — VFX & Motion-Graphics Artist

Environment check (Step A1): `git -C C:\Users\user\work\video-lab-review log --oneline -1` -> `16b4f80` (`linux-validation`); `git status --short` had pre-existing `M studio/catalogue/timings.jsonl` (untouched). `C:\Users\user\work\video-lab\.venv\Scripts\python.exe -m unittest discover -s tests` -> `Ran 93 tests in 2.660s — OK (skipped=1)`.
Scratch copy created at `D:\video-review\vfx\project` (`out`: `D:/video-review/vfx/out`). Step A3 edit in [script.json](file:///D:/video-review/vfx/project/script.json#L171): `s02` Lion line changed from `"Then I will fight him!"` to `"Then I will leap down and fight him right now!"`.

---

## 0. Step A Walkthrough Log & Edit Round-Trip

| # | Step | Minutes | Understood what it does? | Problem / Confusion |
|---|---|---:|---|---|
| 1 | `check` | 0.00m (`0.1s`) | Yes — validates `script.json` keys and schema (`10 scenes, 166 words`). | Silently auto-approved and skipped `--review stop` ([pipeline.py](file:///C:/Users/user/work/video-lab-review/studio/tools/pipeline.py#L278-L282)); Desk does not pause here even on first run. |
| 2 | `pictures` | 0.00m (`0.1s`) | Yes — writes `PICTURES.md` prompt sheets for external image generation (`0 of 3 assets`). | Zero visuals created; leaves only text prompts and stand-in notice, giving VFX no look-dev color/scale reference. |
| 3 | `models` | 0.01m (`0.6s`) | Yes — builds placeholder rigged character GLBs (`bhasuraka`, `shashaka`, `lion_crown`). | Pure cylinder/sphere primitives (`0 built from pictures, 3 stand-ins`); no mouth/jaw (`jaw no`), no fingers, no eye geo — blocks believable facial lighting/reflection interaction later. |
| 4 | `env` | 0.03m (`2.0s`) | Yes — places terrain, `Set_well`, and 49 trees into `old_well/env.json`. | Desk shows only text numbers (`stage at (170.0, 16.0, -140.0), flatness 0.016 m²`); no wireframe/top-down contact preview to inspect obstacle clearance before render. |
| 5 | `vo` | 0.00m (`0.1s`) | Yes — splits script `vo` cues into `how_it_travelled.vo.json`. | All timing slots are `duration_s: 1.0` placeholders until TTS runs, making early pacing impossible to judge. |
| 6 | `voice` | 0.42m (`25.3s`) | Yes — synthesizes Kokoro speech WAVs (`74.3s`) + word timestamps (`s02.wav` = `11.37s`). | Contact sheet (`voice/sheet.jpg`) prints single global `--voice am_michael` banner even though cast uses multiple voices; edited `s02` line plays clearly (`11.37s`). |
| 7 | `shots` | 0.00m (`0.1s`) | Yes — computes timings/blocking for `s02.shotspec.json` (`12.47s + 0.6/0.7s handles = 13.77s`, total `87.8s`). | JSON-only preview; no storyboard frame strip or camera frustum diagram showing `Set_well` framing or VFX anchor clearance. |
| 8 | `godot` | 0.08m (`4.7s`) | Yes — imports GLBs and writes `godot/shots/s02.tscn`. | Desk displays 1,110 lines of raw `.tscn` text; no viewport thumbnail, and no AOV/compositor pass configuration (depth, alpha, object IDs). |
| 9 | `render` | 0.34m (`20.3s`) | Yes — renders `s02.mp4` (`1920x1080`, `24fps`, `13.750s`, `330 frames`, `8.96 Mbps`). | Outputs only flat baked `yuvj420p` H.264 `.mp4` (no depth/matte/shadow-catcher pass); a thin tree trunk sits vertically straight behind Lion King's crown; user narration change lengthened `s02.mp4` to `13.75s` (triggering Step 11 bug). |
| 10 | `pages` | 4.15m (`248.8s` initial; `0.1s` stale rerun) | Yes — headless Chrome renders animated maps (`s03,s05,s07`), strips (`s04,s06`), words (`s09`), end card (`s10`), blank plate (`s08`), and 3 PNG card sequences (`cards.json`). | Slowest non-grade stage (`4.15m`); [job.json](file:///C:/Users/user/work/video-lab-review/studio/projects/how_it_travelled/job.json#L16) only registers `s01.mp4` and `s10.mp4`, hiding `s03..s09` from `pages/sheet.jpg` and Desk; `s10` has two empty dashed placeholders; self-invalidates every time `vfx` overwrites `clips.json`. |
| 11 | `vfx` | 1.03m (`61.6s` initial; `0.97m` edit; `0.99m` rerun) | Yes — builds/renders EffectCraft `.ecproj` comps for `s02`, `s05`, `s08` (`s02_fx.mp4`, `s05_fx.mp4`, `s08_fx.mp4`). | **Critical tail bug**: extended `comp` to `13.75s` after A3 edit but left `s02.mp4` layer `out_point` at `12.625s` -> `1.08s` black void in `s02_fx.mp4`. `s05_fx.mp4` is invisible in Desk and `vfx/sheet.jpg` due to [job.json](file:///C:/Users/user/work/video-lab-review/studio/projects/how_it_travelled/job.json#L17). `s08` split hard-crops 50% of `s02_fx` & `s05_fx`. |
| 12 | `validate` | 0.00m (`0.1s`) | Yes — schema/semantic validation of `scenes.v1.json` (`0 error(s), 0 warning(s)`). | Auto-approved & skipped `--review stop`; validates JSON structure only — completely blind to black-frame tails, missing files, or card collisions. |
| 13 | `plan` | 0.00m (`0.2s`) | Yes — writes `timeline.json` (`10 scenes, 5 blends, 87.79s @ 24 fps`). | Schedules `s02_fx.mp4` up to `13.07s` right across its `12.625s..13.750s` black tail; JSON-only review view with no visual timeline bar. |
| 14 | `join` | 0.72m (`43.3s`) | Yes — joins 2,043 solo + 64 cross-dissolved frames into `joined.mkv` (`1807.50 MiB`, FFV1). | Desk `<video>` preview for `.mkv` shows an unplayable black `0:00` box in Chrome; only `join/sheet.jpg` renders; dissolve at `s02->s03` blends straight through `s02_fx` black frames. |
| 15 | `sfx` | 0.01m (`0.3s`) | Yes — places cut transitions (`sfx_whoosh.wav`, `sfx_boom.wav`) into `sfx_events.json`. | Only transition whooshes/booms exist; zero splash/water impact SFX in `s02` where water splash VFX erupts. |
| 16 | `mix` | 0.13m (`7.5s`) | Yes — mixes narration + SFX + loudnorm (`-14.0 LUFS`, `-1.0 dBTP`) to `mix.wav`. | Desk description claims `"Voices, music and sound effects"`, yet no background music bed exists in `mix.wav`. |
| 17 | `grade` | 14.45m (`867.0s`) | Yes — CPU numpy look (`grade_multiply`, bloom `14px`, `vignette: 0.08`, `grain: 0.08`) -> `graded.mkv` (`2631.65 MiB`). | **Wrong pipeline order**: grades `joined.mkv` AFTER 2D cards, VFX text, maps, and end-card are baked in (splattering film grain & vignette on UI/text); `.mkv` preview is also broken black `0:00` in Chrome Desk; takes `0.411 s/frame`. |
| 18 | `captions` | 0.00m (`0.1s`) | Yes — builds word-synced `captions.ass/srt/vtt` (`26 cues, 6 chapters`). | Captions are burned at bottom without checking layout overlays; collides directly under `auto_card_1` in `s08` (`01:10`). |
| 19 | `deliver` | 1.84m (`110.5s`) | Yes — burns ASS subtitles and encodes `1080p`/`720p` MP4s, EDL, manifest. | `how_it_travelled_1080p.mp4` is **427.59 MiB (`448.4 MB`, `40.86 Mbps`)** for `87.79s` due to `-crf 16` trying to preserve full-frame synthetic film grain over vector cards. |
| 20 | `verify` | 0.00m (`0.2s`) | Yes — runs final checks (`verify.json`: `"ok": true`). | Rubber-stamps broken output (`duration_matches_timeline` & loudness pass while completely missing `00:25.29` black frames, card/caption overlap, clipped labels, and cropped split panels). |

### Step A5 Edit Verification (`11 vfx` — EffectCraft `.ecproj` Round-Trip on `s02`)
- **Made**: **Worked** (with UX friction). Clicked `Edit in EffectCraft` in Desk -> opened `EffectCraft v0.26.0` on `D:\video-review\vfx\project\vfx\s02.ecproj` (dismissed `v0.27.0` update popup). Edited `auto_splash_1` `Particle Emitter 2D` (`Longevity`: `0.57 -> 2.0`, `Birth Rate`: `60.0 -> 100.0`, `Velocity`: `4.84 -> 12.0`) and added a new top text layer `"VFX EDIT TEST"` (`72px` Inter white at `(122.9, 212.3)`).
- **Saved**: **Worked**. `Ctrl+S` updated `s02.ecproj` (`148,966 B -> 180,028 B`), cleared `*`, and Desk immediately flipped to green `SAVED`.
- **Reached the video**: **Worked** (`58.1s` via `Run on / re-render`, though Desk re-render mode had to be switched back to `"stop after each stage"` first). Both `VFX EDIT TEST` and the taller/denser splash reached `s02_fx.mp4` and `how_it_travelled_1080p.mp4` (`00:13.3–00:25.8`). **Side effect**: `"VFX EDIT TEST"` also leaked cropped as `"TEST"` onto the left split panel of `s08_fx.mp4` and final video (`01:08.5`).
- **Kept on the next run**: **Worked**. Re-running `vfx` a second time (`59.4s`) left `s02.ecproj` at `180,027 B` and preserved both `"VFX EDIT TEST"` and modified `auto_splash_1` (`12.6s`/`13.0s` frames confirmed).

---

## Verdict

No VFX supervisor or motion designer would accept either this output or this pipeline today: changing one dialogue line leaves a 1.08-second black-void tail at the end of scene `s02` that burns straight into the final cut, the `s08` split-screen amputates half of both source shots and their sticky-note cards, and the pipeline runs heavy CPU film grain and vignette *after* flatly baking vector UI cards, maps, and VFX text together. While the EffectCraft `.ecproj` edit-preservation loop works cleanly for single-scene tweaks, missing 3D matte/depth AOVs, unshaded linear-wipe splash hacks, and Review Desk asset blindspots make reliable shot finishing impossible.

---

## Findings (Most Serious First)

### 1. [CRITICAL] Lengthening a 3D scene breaks `s02.ecproj` layer `out_point`, baking a black-frame tail into the final cut
- **What is wrong**: When Step A3 dialogue revision lengthened `s02.mp4` from `12.625s` to `13.750s`, `vfx` updated the EffectCraft composition duration (`13.75s`) and called `file.reloadFootage`, but never extended the `s02.mp4` footage layer's `out_point` (`12.625s`). The last `1.125s` of `s02_fx.mp4` drops the 3D plate completely to pure black `[0, 0, 0]` behind lingering particles and overlay text, and `plan` schedules this black section straight into the final video and cross-dissolve into `s03`. Both `validate` and `verify` pass with zero errors.
- **Evidence**:
  - [vfx.py](file:///C:/Users/user/work/video-lab-review/studio/tools/vfx.py#L424-L429): runs `comp.settings` with new `duration` and `file.reloadFootage` / `file.replaceFootage`, with zero `layer.timing` / `out_point` update on existing `Footage` layers.
  - `D:\video-review\vfx\project\vfx\s02.ecproj` layer dump: `s02.mp4` `out=3206952000000` (`12.625s`) vs `auto_splash_1` and `VFX EDIT TEST` `out=3492720000000` (`13.750s`).
  - `ffmpeg -ss 12.0 -i D:\video-review\vfx\out\clips\s02_fx.mp4 -vf crop=600:600:1300:0,blackdetect=d=0.04:pix_th=0.05`: `black_start:0.625 black_end:1.708333 black_duration:1.083333` (`12.625s–13.708s` black void in `s02_fx.mp4`).
  - `how_it_travelled_1080p.mp4`: `00:25.25` background snaps to solid black under `VFX EDIT TEST` and splash droplets; `blackdetect` logs `00:25.29–00:25.42` (`0.125s` full-frame black) before `00:25.45–00:25.80` muddies into a black dip dissolve over `s03`'s parchment map.
  - [validate_scenes.py](file:///C:/Users/user/work/video-lab-review/studio/tools/validate_scenes.py#L70-L97) and `verify` (`verify.json`: `{"duration_matches_timeline": true, ...}`): never inspect rendered clips for dead/black trailing frames.
- **Why it matters**: Any routine story tweak that lengthens narration corrupts the cut with black flashes on air while automated QA stamps it green.
- **Smallest open-source fix**: In [vfx.py](file:///C:/Users/user/work/video-lab-review/studio/tools/vfx.py#L425-L429), after updating `comp.settings`, query or extend any base `Footage` layer (`sid*`) whose `out_point < new_duration` (or `out_point == old_comp_duration`) via `effectcraft-cli` `layer.timing` / JSON update, and run an `ffmpeg` `blackdetect` check on clip heads/tails inside `validate` / `verify`.

### 2. [HIGH] `s08` split-screen layout hard-crops 50% of `s02_fx` and `s05_fx`, bisecting characters, sticky cards, and VFX overlays
- **What is wrong**: `layout_layers()` builds split screens by placing full `1920x1080` source clips (`s02_fx.mp4`, `s05_fx.mp4`) at 100% scale inside `960x1080` centered crop masks, throwing away the outer 480 px on left and right. Because it also ingests `_fx` clips instead of clean plates, scene `s02` overlays (`auto_card_1`, `VFX EDIT TEST`) leak chopped into `s08`.
- **Evidence**:
  - [vfx.py](file:///C:/Users/user/work/video-lab-review/studio/tools/vfx.py#L359-L362): `cw = W / n`, `rect=[round(W / 2 - cw / 2, 1), 0, round(cw, 1), H]` with no pan/crop offset or aspect-fit zoom.
  - `how_it_travelled_1080p.mp4` (`01:08.50–01:15.50`, e.g. `01:08.50` and `01:10.00`): left panel crops `s02_fx.mp4` down the Lion's snout/face, slices `auto_card_1` (`"A lion fooled by a hare"`) to `"lion / led by / hare"`, and slices `"VFX EDIT TEST"` to `"TEST"`; right panel slices `s05_fx.mp4`'s `"Kalila and Dimna"` doodle card off completely while leaving the map label box clipped right beside the center divider.
- **Why it matters**: Split screens are meant to compare two visual moments cleanly; instead `s08` looks like a broken export with decapitated text cards and leftover `s02` test text bleeding through.
- **Smallest open-source fix**: Reference clean base plates (`clips[pid]` pre-card, or re-frame via source pan/scale parameters per panel in `layout_layers`) and scale/crop intentionally around focal subjects (e.g. `960x1080` letterboxed/zoomed region per panel rather than blind center `[480,0,960,1080]` clipping).

### 3. [HIGH] `grade` runs post-editorial on flattened UI cards, maps, and VFX text, while Godot exports no AOVs or camera data
- **What is wrong**:
  1. `job.json` runs `17 grade` on `joined.mkv` *after* `pages` and `vfx` are baked in, applying linear-light film grain (`grain: 0.08`), corner vignette (`0.08`), bloom (`14px`), and warm multiply (`[1.03, 1.0, 0.965]`) identically onto 3D renders, clean parchment maps, crisp white VFX text, and flat vector end cards.
  2. Godot `render` outputs only flat 8-bit `yuv420p` H.264 `.mp4` (`crf 16`) with no Z-depth pass, shadow catcher, object ID/alpha matte, or camera export, forcing `vfx.py` to project 2D layers blindly onto RGB footage.
- **Evidence**:
  - [job.json](file:///C:/Users/user/work/video-lab-review/studio/projects/how_it_travelled/job.json#L20-L23) and [look.json](file:///C:/Users/user/work/video-lab-review/studio/projects/how_it_travelled/look.json#L1): `grade.py` reads `{out}/joined.mkv` (all 10 scenes flattened).
  - Frame comparison (`joined.mkv` vs `graded.mkv` at `00:24.5` and `01:09.0`, plus `how_it_travelled_1080p.mp4` `01:16.0` and `01:24.0`): `VFX EDIT TEST` white lettering, `Same story. New lands.` cream sticky note, `Which story next?` dark-blue end screen, and parchment map backgrounds all receive visible grain speckles and darkened vignette edges; `grade` burns `14.45m` (`867.0s`, `0.411 s/frame`) CPU time grading solid flat UI backgrounds.
  - [script3d.py](file:///C:/Users/user/work/video-lab-review/studio/tools/script3d.py#L1314-L1326) (render stage): dumps raw viewport RGB frames to `yuv420p` `.mp4` only.
- **Why it matters**: Motion graphics and subtitles/cards lose crisp typography and pick up chromatic grain noise + darkened corners, while VFX compositing cannot pull depth-based fog, Z-occlusions, or shadow passes.
- **Smallest open-source fix**: Separate 3D plate grading from 2D graphic compositing (apply `grade.py` only to 3D `render` plates—cutting CPU grade time sharply on a 10-scene timeline dominated by 2D pages—then composite clean 2D cards, UI text, and captions in linear/sRGB before `deliver`), and optionally export an OpenEXR/16-bit PNG Z-depth + foreground character matte from Godot/Blender.

### 4. [HIGH] `s02` water splash fails 3D integration (floating in front of stone wall, linear-wipe sliced, zero water physics or SFX)
- **What is wrong**: The `auto_splash_1` particle effect (`ec.sim.ccparticlesystems2`, `"Faded Sphere"`) emits flat unshaded grey-white blobs from a 2D solid at projected well coordinates `(945.2, 699.9)`, visually sitting **on top of the well's exterior stone wall**. Occlusion is faked with a horizontal `ec.transition.linearwipe` (`angle: 0.0`, `feather: 6.0`) and shortened longevity (`0.7 * 2 * v / g`), cleanly chopping falling droplets along an artificial horizontal line. There are no water ripples, mist/spray, directional sun key/rim shading, contact wet darkening, or splash audio.
- **Evidence**:
  - [vfx.py](file:///C:/Users/user/work/video-lab-review/studio/tools/vfx.py#L167-L202): applies `ec.sim.ccparticlesystems2` and `ec.transition.linearwipe` at `cut = y + 0.15 * size * p * max(0.05, vz)` on a 2D solid.
  - `s02_fx.mp4` (`12.45s–13.00s`) and `how_it_travelled_1080p.mp4` (`00:24.80–00:25.25`): flat grey-white spheres pop abruptly out of a low-poly stone rim, ignore the warm sunlight direction and stone occlusion, and get sliced off horizontally mid-air; `sfx/sfx_events.json` + `how_it_travelled_1080p.mp4` audio at `00:24.80` play only a transition whoosh with zero water splash SFX.
- **Why it matters**: It breaks spatial depth at the narrative climax of scene `s02`—looking like a pasted 2D overlay rather than water inside a well.
- **Smallest open-source fix**: Render a 3D depth/rim holdout matte of `Set_well` (front stone lip + beam) from Godot/Blender to drive proper particle occlusion instead of `linearwipe`, shade particle ramp against the scene key light, add a subtle secondary mist/ripple layer, and emit a `sfx_events.json` splash cue aligned to `cue["t"]`.

### 5. [HIGH] Motion-graphics framing, SVG wipe reveals, caption collisions, and unfinished placeholder end card (`pages` + `captions`)
- **What is wrong**: Four separate motion-graphics quality defects ship straight into `how_it_travelled_1080p.mp4`:
  1. **Unclamped map label clipping**: In `s05`, map callout box `"Kalila wa Dimna · about 750"` extends past the left frame edge (`...lila wa Dimna · about 750`).
  2. **Mid-glyph wipe slicing + floating corner tick artifacts**: `writeText()` animates an SVG `<clipPath>` rectangle left-to-right, slicing individual calligraphic glyphs cleanly in half mid-stroke; `card()` fades paper fill `[0.0..0.2]` while drawing outer border `[0.08..0.5]`, producing 4 stray black corner-bracket fragments before lines connect.
  3. **Card / caption collision**: In `s08`, `auto_card_1` (`at: "bottom"`, `y = 0.74 * H`) sits directly behind burned-in ASS captions.
  4. **Unfinished wireframe End Card**: `s10` (`"Which story next?"`) renders two huge empty orange dashed boxes over dark blue grain.
  5. **3D staging tangency**: In `s02` (`00:13.4–00:25.2`), a slender tree trunk stands directly behind Lion King's crown in silhouette.
- **Evidence**:
  - `s05_fx.mp4` (`7.0s`) and `how_it_travelled_1080p.mp4` (`00:44.50`): left border cuts off `"Ka"` in `"Kalila wa Dimna · about 750"`; root cause [page.html](file:///C:/Users/user/work/video-lab-review/studio/tools/story/page.html#L155-L160) computes `bx` from pin offset without clamping `bx >= margin`.
  - [cardlib.js](file:///C:/Users/user/work/video-lab-review/studio/tools/story/cardlib.js#L189-L198) and `how_it_travelled_1080p.mp4` (`00:28.00` `"How the story trc..."`, `01:10.00` `"Same story. Neu..."`) + `01:09.00` (`joined.mkv` frame: 4 isolated black L-shaped corner segments hovering over paper before borders join, [cardlib.js](file:///C:/Users/user/work/video-lab-review/studio/tools/story/cardlib.js#L215-L217)).
  - [vfx.py](file:///C:/Users/user/work/video-lab-review/studio/tools/vfx.py#L321) (`"bottom": (0.5, 0.74)`) and `how_it_travelled_1080p.mp4` (`01:10.00`): white burned subtitle `"The same trick."` overlaps/crowds bottom-aligned `Same story. New lands.` card.
  - [page.html](file:///C:/Users/user/work/video-lab-review/studio/tools/story/page.html#L268-L272) and `how_it_travelled_1080p.mp4` (`01:24.00`): two empty `740x416` dashed boxes labeled `Next story` / `The map so far` with zero preview art.
- **Why it matters**: Clipped titles, chopped glyphs, overlapping subtitles, and dashed wireframe placeholders look unfinished and amateurish.
- **Smallest open-source fix**: Clamp label box `bx` inside `[40, W - w - 40]` in `page.html`; replace hard `<clipPath>` rect wipes with per-character fade or `stroke-dashoffset` calligraphy reveals and lift `"bottom"` card safe zone above caption title-safe (`<= 0.64 * H`); populate end-card slots with scaled thumbnails from existing scenes/cards instead of empty dashed boxes.

### 6. [MEDIUM-HIGH] Review Desk asset blindspots, broken MKV previews, stale cache loop, and bloated delivery bitrate
- **What is wrong**:
  1. `job.json` registers only subset filenames in `pages` (`s01.mp4, s10.mp4`) and `vfx` (`s02_fx.mp4, s08_fx.mp4`) with no `review_files` glob for `s03..s09` or `s05_fx.mp4`. Consequently **`s05_fx.mp4` (and its `Edit in EffectCraft` button) and 7 of 9 motion-graphic scenes (`s03..s09`) are completely absent from contact sheets and Review Desk**.
  2. **Infinite `pages` stale trigger**: `pages` lists `{out}/clips.json` as an input ([job.json](file:///C:/Users/user/work/video-lab-review/studio/projects/how_it_travelled/job.json#L16)), while `vfx` overwrites `{out}/clips.json` ([job.json](file:///C:/Users/user/work/video-lab-review/studio/projects/how_it_travelled/job.json#L17)), making `pages` appear outdated on any subsequent `pipeline.py run --review stop` after `vfx` runs (`started_ts < newest_input`, [pipeline.py](file:///C:/Users/user/work/video-lab-review/studio/tools/pipeline.py#L397)).
  3. **Unplayable MKV previews**: `14 join` (`joined.mkv`, FFV1) and `17 grade` (`graded.mkv`, FFV1) show non-functional black `0:00` HTML5 `<video>` boxes in Chrome Desk.
  4. **Oversized `1080p` encode**: Delivering heavy full-frame synthetic grain at `-crf 16` ([deliver.py](file:///C:/Users/user/work/video-lab-review/studio/tools/deliver.py#L101)) bloats an 88-second stylized/card piece to `40.86 Mbps`.
- **Evidence**:
  - [job.json](file:///C:/Users/user/work/video-lab-review/studio/projects/how_it_travelled/job.json#L16-L17) vs `D:\video-review\vfx\out\clips\` (contains `s01..s10.mp4` and `s02_fx.mp4, s05_fx.mp4, s08_fx.mp4`): Desk `11 vfx` listed only `s02_fx.mp4`, `s08_fx.mp4`, `clips.json`; Step `10 pages` re-triggered unexpectedly at `09:26:59` right after Step `11 vfx` ended at `09:25:11`.
  - `ffprobe` on `how_it_travelled_1080p.mp4`: `1920x1080 24/1 h264 yuv420p dur=87.792s size=427.59MB br=40.86Mbps` (`deliver.py` log: `448.4 MB`).
- **Why it matters**: A VFX artist reviewing in Desk cannot even see or launch EffectCraft on `s05`, cannot inspect motion/banding on `join`/`grade` videos directly in Desk, wastes cycles on false `pages` re-approvals, and ships a 41 Mbps file for an animated explainer.
- **Smallest open-source fix**: Add `"review_files": ["{out}/clips/s0[13456789].mp4", "{out}/clips/s10.mp4"]` to `pages` and `"{out}/clips/*_fx.mp4"` to `vfx` in `job.json`; split `vfx`'s output manifest (`clips_vfx.json`) from `shots/clips.json`; serve a lightweight proxy/preview MP4 or JPEG scrub strip for `.mkv` stages in Desk; use `-crf 18–20` (and `-tune grain` only on actual 3D plates if kept) in `deliver.py`.

---

## What works well enough to keep

- `vfx.py` layer-hash state tracking (`.auto.json` + `.ecproj`) reliably preserves artist-tweaked effects and newly added EffectCraft layers across full re-renders while safely regenerating untouched script cues (`s02.ecproj` round-trip succeeded cleanly).
- Two-way `Edit in EffectCraft` launcher + auto-detected `SAVED` status + `How to save` instructions in Review Desk work intuitively without hunting filesystem paths.
- Rough.js + `d3-geo` parchment map animation (`s03, s05, s07`) has a cohesive, handmade visual identity (warm parchment palette, glowing night-route reveal, readable calligraphy typography when unclipped).
- Deterministic `pipeline_status.json` stage resumption, per-stage `review/sheet.jpg`, and exact word-level `timing.json` alignment give solid structural scaffolding once stage dependencies and previews are fixed.

---

## What could not be checked, and why

- **Picture-to-3D character/prop shading, UV quality, and texture integration**: `pictures` had `0 of 3 assets` in the sample repo, so `models` generated geometric stand-ins only (`bhasuraka`, `shashaka`, `lion_crown`).
- **EffectCraft internal particle shader behavior**: `effectcraft.exe` (`v0.26.0`) and `effectcraft-cli.exe` are closed-source portable Windows binaries (`D:\video-studio-out\tools\effectcraft-0.26.0`), so particle rendering internals could only be verified from `vfx.py` inputs and rendered frames.
- **Interactive Shotcut / FilmCraft / Audacity timeline edits**: Not owned by this VFX review role; tested `deliver` consumption and EffectCraft `.ecproj` round-trip only.
