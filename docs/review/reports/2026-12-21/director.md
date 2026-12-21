# Director Review: video-lab (`how_it_travelled`)

Commit tested: `16b4f80` (detached at `origin/linux-validation`). Python: `C:\Users\user\work\video-lab\.venv\Scripts\python.exe`.
Unit tests (A1): `Ran 93 tests in 77.876s — OK (skipped=1)`.
Scratch copy (A2/A3): `D:\video-review\director\project` -> `D:\video-review\director\out`. Rewrote Lion's line in `s02` (`script.json` line 171) from `"Then I will fight him!"` to `"No other lion rules this forest!"`.

## 0. Step A Walkthrough Log & Edit Results

| # | Step | Minutes | Understood from desk box? | Problem / Confusion |
|---|---|---|---|---|
| 1 | `check` | 0.00 (0.1s) | Yes: validates `script.json` before rendering. | Auto-approved, yet desk opened on `check` instead of waiting step `pictures`. Still showed bright blue `Looks right` button. Header truncated `job.json` description instead of video title. |
| 2 | `pictures` | 0.01 (0.3s) | Yes: writes image prompts and `PICTURES.md`. | `sheet.jpg` hard-clips every line on the right (no wrap). Tool printed `0 of 3 assets` while `PICTURES.md` lists 4 rows. `INDEX.md` has empty heading `## Set pieces (for the environment, not built by this tool yet)`. Sample ships no pictures (stand-ins only). |
| 3 | `models` | 0.01 (0.7s) | Yes: builds 3D models or stand-ins via sheet3d. | Duplicate heading `models models`. 3D viewer never flags that `bhasuraka.glb` is a stand-in. Stale repo `bones/bhasuraka.json` (`found.eyes: 2`, `found.mouth_y: 1.7331`) appears on sheet even for faceless stand-in. Crown stand-in has tall spiky cones, not previewed on lion. `last lines` clipped right edge. `Edit in Blender` sits below fold. |
| 4 | `env` | 0.04 (2.1s) | Partly: says "rootcause and loverocks", but `PHASE2_STEPS_4-6.md` says loverocks is unused. | Zero visual preview — only raw JSON numbers (`flatness_var: 0.0162`, `ground.nx: 65`). `european_beech` trees used for an Indian forest. `one / side by side / flip A/B` controls shown for a single JSON file. |
| 5 | `vo` | 0.00 (0.1s) | Yes: collects narration lines for Kokoro. | `sheet.jpg` shows only counts (`scenes[]: 10`), not the actual lines, so I could not verify my `s02` rewrite. Desk did not advance to next waiting step after approve. |
| 6 | `voice` | 0.43 (26.0s) | Yes: speaks lines via Kokoro on CPU. | `s02.wav` peaks at `-0.1 dB` (others `-1.0 dB` or `-0.9 dB`). In `s02.timing.json`, Hare's 5 words `"Your rival lives down there,"` cram into `0.71s` (`4.217–4.927s`) while `"my"` takes `0.641s` and `"king."` takes `1.069s`. Top-level `voice` says `am_michael` even though scene uses 3 voices. |
| 7 | `shots` | 0.00 (0.1s) | Yes: plans 3D shot blocking, camera, clips. | `clips.json` truncated at `s04` (`s05–s10` missing from sheet). No storyboard or framing preview. |
| 8 | `godot` | 0.08 (4.7s) | Yes: builds Godot project and `.tscn` shot scenes. | `sheet.jpg` shows 9 clipped lines of raw `.tscn` text — useless visually. No preview still rendered before committing to `render`. |
| 9 | `render` | 0.33 (19.9s) | Yes: clearly states Godot renders here, not EffectCraft. | Fast (15s for 326 frames), but `s02` is a static 13.58s wide two-shot with a bare tree trunk growing straight out of the lion's crown across all 8 frames. Water inside well is invisible from camera height. Tiny hare unreadable at phone size. Sheet labels silent Godot clip `+ sound`. |
| 10 | `pages` | 4.18 (250.6s) | Yes: draws 2D scenes in browser. | `sheet.jpg` shows only 2 of 9 filmed clips (`s01`, `s10`) because `job.json` omits `s03–s09` from `outputs`/`review_files`. Director cannot inspect any map page (`s03–s07`), split bg (`s08`), or words page (`s09`). Also looped with `vfx` (see blocker #1). |
| 11 | `vfx` | 1.00 (59.8s) | Yes: EffectCraft effects/cards/text. | **Blocker loop:** approving `vfx` caused `pages` to re-run (0.2s), and approving `pages` caused `vfx` to re-run (59.0s) forever via `clips.json` ↔ `cards.json`. Also `s05_fx` missing from `sheet.jpg`. Middle-frame sheet for `s02_fx` hides both yellow note and splash. `s08_fx` split screen slices lion in half and clips yellow note off left edge. Re-run printed `changed: s02_fx.mp4 changed` on identical inputs. |
| 12 | `validate` | 0.00 (0.1s) | Yes: checks scene list before assembly. | Auto-approved, skipped stop. Warned `s02 -> s04` (after FilmCraft delete) had `0.1s < 0.6s` head handle (first frame held during fadeblack). |
| 13 | `plan` | 0.00 (0.2s) | Yes: builds timeline; points to FilmCraft on `join`. | `sheet.jpg` shows raw metadata (`anchor: before`, `bar_lock: None`, `outro.color: None`), no scene-by-scene cut list or timeline bar. |
| 14 | `join` | 0.72 (43.2s); 0.65 (39.0s) after edit | Yes: joins clips with transitions. | **`joined.mkv` (FFV1, 1.65 GiB) cannot play in Chrome** — dead black `0:00` video box in desk. While re-rendering, desk replaced player with `"This stage left no files to look at."` alongside stale contact sheet. `Edit in FilmCraft` worked and exported cleanly in 1.68s. |
| 15 | `sfx` | 0.01 (0.3s) | Yes: whooshes/hits on cuts, Audacity/sound_edits. | Only 2 sounds on 8 cuts (`whoosh` at 24.0s, `boom` at 80.0s). Each stem is an 83.46s WAV mostly full of silence (32 MB total). Audio player shows no waveform. Bottom log drawer covers `* Captions` in sidebar with no collapse button. |
| 16 | `mix` | 0.12 (7.1s) | Yes: mixes to `-14 LUFS`, levels in `mix.json`. | **`Made from:` button opens `script.json`, not `mix.json`.** No music bed at all in this project. Loudness hits `-14.0 LUFS / -1.0 dBTP` cleanly. |
| 17 | `grade` | 13.10 (785.9s) | Partly: says brightness/contrast/warmth; omits grain/bloom/vignette and ~13 min warning. | **`graded.mkv` (2.45 GiB) cannot play in Chrome** — dead black `0:00` video box. `grain: 0.08` leaves heavy muddy snow on dark navy scenes (`s07`, `s09`, `s10`) and inflates 1080p encode to 43.3 Mbit/s. |
| 18 | `captions` | 0.00 (0.1s) | Yes: writes captions from word times; points to Captions page. | Missing a direct button to jump to the Captions page (unlike `pictures` -> Pictures and prompts). Line breaks split phrases awkwardly (e.g. `three / dull princes`, orphan `jackals.`). |
| 19 | `deliver` | 1.69 (101.1s); 1.63 (97.9s) after edit | Yes: final 1080p/720p MP4s, sheet, manifest, EDL. | First frame at `0:00` is blank brown parchment with two dots. `how_it_travelled_1080p.mp4` is **439.2 MB (418.9 MiB / 43.3 Mbit/s)** for 81s. Middle-frame sheet shows `"lila wa Dimna · about 750"` clipped off left edge. |
| 20 | `verify` | 0.00 (0.2s) | Yes: checks duration, resolution, audio, loudness, files. | Reports `"ok": true` despite blank 3.5s hook, clipped map labels, sliced split screen, 25s dead air, and 43 Mbit/s bitrate. Does not check thumbnails (none exists). |

*Note on Chrome desk window:* Maximizing the desk Chrome app window caused Chrome to stop repainting (all-dark window until Restore + F5). Pressing F5 reopened on the previously viewed approved step (`2 pictures`), not the current waiting step (`3 models`).

### Edit Results (A5)

| Edit | Made | Saved | Reached final video | Kept on next run |
|---|---|---|---|---|
| **FilmCraft (on `join`)**: delete `s03` (+ `s03 · voice` on A1), shorten `s01` out by 1.0s (`24f`), move `s09` before `s08` | **Worked** (via `filmcraft-cli` after clicking `Edit in FilmCraft` opened GUI cleanly). Hit two friction bugs: A1 sync-lock blocked ripple-trim of `s01`, and `timeline.move` with `insert: true` sliced `s07` into an 8f stub — had to redo cleanly with `insert: false`. | **Worked** (`how_it_travelled.fcproj` updated; desk auto-ran `editor-import` in 0.11s on `Run on / re-render`). | **Worked**, with transition marker bug: `s03` gone (cuts straight `s02 -> s04`), `s01` is `12.33s` (`296f`), `s09` plays before `s08` (`58s -> 65s`). Total `80.96s` (`1943f`). However, `s07 -> s09` dissolve became a hard cut and an unmatched marker remained at `79.417s`. | **Worked for `plan`/`join`** (`--only plan --force` kept `80.958333s`, 9 scenes, `s09` before `s08`, `s01: 296f`). *Caveat:* re-running `shots` overwrites `scenes.v1.json`. |
| **Captions page**: changed cue 4 `"Crows who plan a war."` → `"Crows who plot a war."` | **Worked** (on `★ Captions` page; text input clips long cues on 1 line). | **Worked** (`captions_edit.json` saved). | **Worked** (`captions.srt:16` and burned-in subtitle visible at `00:08.20` in `how_it_travelled_1080p.mp4`). | **Worked** (`--only captions --force` kept `"Crows who plot a war."`). |

---

## Verdict

No, a professional YouTube creator would not accept this output today: it opens on 3.5 seconds of empty background, has 25 seconds of dead silence with no music bed, clips map labels and split-screen subjects off-frame, delivers flat unacted TTS dialogue, and exports a 439 MB 81-second file with no thumbnail. The workflow is promising as a reproducible local pipeline, but the infinite `pages ↔ vfx` loop in `--review stop`, unplayable `.mkv` previews in the desk, and heavy FilmCraft editing friction block a solo creator from finishing a 3-minute video in a weekend without fighting tooling.

---

## Findings (Most Serious First)

### 1. `blocker` — Infinite `pages ↔ vfx` loop breaks `--review stop`
- **What is wrong:** `pages` lists `{out}/clips.json` as an input while `vfx` overwrites `{out}/clips.json`; `vfx` lists `{out}/work/cards/cards.json` as an input while `pages` overwrites it.
- **Evidence:** `studio/projects/how_it_travelled/job.json` lines 16–17. During A4, approving `vfx` immediately re-ran `pages` (0.2s) and stopped on `pages`; approving `pages` immediately re-ran `vfx` (59.0s) and stopped on `vfx` again. Had to pass `--from validate` on CLI to escape.
- **Why it matters:** Any creator using the advertised `--review stop` workflow gets trapped looping between steps 10 and 11 forever and can never reach delivery.
- **Smallest open-source fix:** Split `clips.base.json` (written by `shots`, read by `pages` and `vfx`) from `clips.json` (written only by `vfx`), or remove `{out}/clips.json` from `pages.inputs`.

### 2. `blocker` — Split screen (`s08`) slices main character in half and clips both overlay cards off-screen
- **What is wrong:** `s08` crops the left half of `s02` and right half of `s05` without reframing or hiding their full-frame `cards`.
- **Evidence:** `how_it_travelled_1080p.mp4` at `01:08.00–01:12.00` (`frame_69_5s.jpg`, `grid_40_81s.jpg` `00:28`–`00:32`): the lion is cut vertically through the middle of his face/torso, `s02`'s yellow sticky note reads `"lion / ed by / hare"` off the left edge, the hare hugs the far-left border, and `s05`'s card reads `"Kalila / Dim"` off the right edge.
- **Why it matters:** Looks broken and amateurish; viewers cannot read the cards or see the lion during the story's thematic payoff.
- **Smallest open-source fix:** In `tools/vfx.py` (`layout_layers`), reference clean pre-card clips or scale-to-fit / explicitly pass per-panel crop center `(cx, cy)` in `script.json` (`layout.crops`).

### 3. `blocker` — First 3.5 seconds are completely dead visually (no hook, no title, no subject)
- **What is wrong:** `s01` shows an empty wood-grain palm background with two brown dots from `00:00.00` until `00:03.50`, then waits until `00:06.00` for the first sketch card (`Jackals`).
- **Evidence:** `how_it_travelled_1080p.mp4` `00:00.00–00:03.50` (`hook_0_4s.jpg`, `grid_0_40s.jpg` `00:00`–`00:06`). Even `deliver` opens on blank wood texture in the desk preview.
- **Why it matters:** YouTube retention collapses in the first 3 seconds; nothing moves, intrigues, or names the topic when the viewer clicks play.
- **Smallest open-source fix:** Trigger `s01`'s title and first card/doodle at `at_s: 0` (or open on a 2-second 3D lion/hare action teaser before the strip).

### 4. `major` — Map callout labels clip off the left edge of the 1080p frame
- **What is wrong:** Fixed pixel offsets (`dx`, `dy`) ignore camera framing and screen bounds, cutting off text in both `s04` and `s05` (and the middle frame of the final delivered sheet).
- **Evidence:** `how_it_travelled_1080p.mp4` at `00:29.80` (`frame_29_8s.jpg`: white box for `"Middle Persian · about 570"` clipped off left edge, reads `"bout 570"` at `00:30.00`) and `00:36.00–00:40.00` (`frame_38_0s.jpg`: `"Kalila wa Dimna · about 750"` reads `"lila wa Dimna · about 750"`). Root cause: `script.json` lines 309–316 (`dx: -40`) and lines 357–364 (`dx: 30, anchor: "end"`).
- **Why it matters:** Key historical names and dates are literally unreadable on desktop and phone.
- **Smallest open-source fix:** In `tools/story/page.html`, clamp every label box inside a safe margin (`x ∈ [48, 1872 - w]`, `y ∈ [48, 920 - h]`) before drawing in d3/SVG.

### 5. `major` — 31% dead silence (8 gaps of 2.15–3.30s) and no music bed
- **What is wrong:** The project ships zero music track, only 2 procedural SFX blips (`whoosh` at `24.03s`, `boom` at `79.96s`), and large `vo_lead`/`hold_s` padding between scenes.
- **Evidence:** `ffmpeg silencedetect=noise=-38dB:d=0.4` on `how_it_travelled_1080p.mp4`: 8 scene gaps over 2.15s (`00:21.89–24.05`, `00:30.44–32.71`, `00:39.42–41.62`, `00:47.26–49.43`, `00:55.50–58.01`, `01:03.59–66.02`, `01:10.89–73.22`, `01:16.66–79.96`), totaling ~25s out of 80.96s. Full 81s `gemini-helium` listen additionally flagged an abrupt gap at `00:11` (9 total pauses perceived as jarring dead silence). `sfx/sfx_events.json` lists only 2 events.
- **Why it matters:** On YouTube, 2–3 seconds of total digital silence sounds like a broken upload or buffering freeze and kills pacing.
- **Smallest open-source fix:** Tighten default `hold_s`/lead gaps to `0.3–0.6s`, add a subtle CC0 ambient/story bed (or ACE-Step 1.5 instrumental track) ducked `-18 LU` under narration, and trigger soft whoosh/pen-scratch SFX on card/pin reveals.

### 6. `major` — Film grain (`0.08`) + CRF 16 bloats 81s video to 439 MB (43.3 Mbit/s) and muddies dark scenes
- **What is wrong:** `look.json` sets `"grain": 0.08` and `deliver.py` encodes with `--crf 16` (`deliver.py` lines 82, 101). High-frequency random noise destroys H.264 compression and smears dark navy backgrounds (`s07`, `s09`, `s10`). Total `out/` folder is **4.73 GB** for an 81s clip (`joined.mkv` 1.65 GiB, `graded.mkv` 2.45 GiB).
- **Evidence:** `ffprobe` on `how_it_travelled_1080p.mp4`: `439,241,181 bytes`, `bitrate=43,255,723 bps`. `720p`: `125,393,882 bytes` (`119.6 MiB`). Visible noisy snow in `frame_76_0s.jpg` (`s10`) and `frame_63_0s.jpg` (`s09`). `grade` alone consumed 13.1 min (78% of render time).
- **Why it matters:** Four times YouTube's recommended 1080p24 bitrate, ugly snow on dark explainer cards, huge upload/disk cost, and 13+ min waiting per tweak.
- **Smallest open-source fix:** Lower `grain` to `0.01–0.02` (or `0` for flat 2D pages) and default `deliver.py` to `--crf 20–22` (still sharp for animation, ~5–8× smaller); add a `--skip-grade` draft flag for fast iteration.

### 7. `major` — Kokoro voices flatten dramatic acting; Hare sounds like a slow ASMR whisper
- **What is wrong:** In `s02`, Hare (`af_nicole`) reads `"Your rival lives down there, my king."` in a slow, breathy, creepy whisper, and Lion (`am_onyx`) reads my rewritten exclamation `"No other lion rules this forest!"` completely flat/deadpan. Across the full 81s video, a native `gemini-helium` audio listen also flagged synthetic sibilance on narrator `"s"` sounds (`00:04–00:06`), stiff pronunciation of `"Kalila wa Dimna"` (`00:35–00:37`), choppy mechanical micro-pauses on `"It is short. It is funny. And it is true."` (`00:58–01:04`) and `01:06–01:11`, uniform downward prosody (`00:57–01:11`), and a flat closing CTA (`01:13–01:17`).
- **Evidence:** Direct listen to `s02_hare_clip.mp3` and `s02_lion_clip.mp3`, plus full 81s native `gemini-helium` audio review of `how_it_travelled_1080p.mp4` and live 5s Windows speaker loopback check (`peak=0.4426`). Also `s02.timing.json` lines 84–120 compress `"Your rival lives down there,"` into `0.71s` (`0.15s`/word) while stretching `"my"` (`0.641s`) and `"king."` (`1.069s`). `s02.wav` peaks at `-0.1 dB` vs `-1.0 dB` on other scenes.
- **Why it matters:** Dialogue scenes lose all humor and character contrast, and skewed word timings break jaw sync and word-triggered cards/SFX.
- **Smallest open-source fix:** Swap `af_nicole` for a brighter Kokoro voice (`af_heart`/`af_bella`) or support optional Qwen3-TTS (Apache-2.0) emotion instructions when a GPU is available; normalize every line to `-1 dBTP` before concat; fix `voice.py` word-alignment fallback when silence splits misplace commas.

### 8. `major` — `s02` shot direction is a static 13.6s wide shot with bad blocking and a mistimed splash
- **What is wrong:** One unmoving wide two-shot holds for 13.58s with zero coverage (no Hare close-up, no Lion reaction, no well insert). A background tree trunk grows straight out of the lion's crown. Well water is hidden below the rim, and the `splash` cue (`t: 0.95`) fires for ~0.2s *during* the `fadeblack` while both characters stand far away.
- **Evidence:** `render/sheet.jpg`, `frame_20_5s.jpg`, `s02_splash_check.jpg` (panel 6 shows splash mid-fadeblack). `phone_s02.jpg`: tiny hare peg unreadable at 360px wide.
- **Why it matters:** Storytelling feels dead and staged; the punchline splash is barely visible as the screen goes black.
- **Smallest open-source fix:** Split `s02` into 3 beats (two-shot establish → medium Hare → close Lion + top-angle well insert with splash at `t: 0.6` before fadeblack), and widen the tree-exclusion cone directly behind subjects in `script3d.py`.

### 9. `major` — Review desk hides 7 of 9 filmed pages, cannot play `.mkv` masters, and traps FilmCraft edits
- **What is wrong:**
  1. `pages/sheet.jpg` shows only `s01` and `s10` (`s03–s09` omitted from `job.json` outputs/review_files); `vfx/sheet.jpg` omits `s05_fx`.
  2. `joined.mkv` and `graded.mkv` (FFV1) render as dead black `0:00` video boxes in Chrome on steps 14 and 17.
  3. On `join`, FilmCraft's A1 track is exported sync-locked with `link: null` and `s02 · voice` overlapping `s01` video (`lead_s: 0.35`, frame 312 < 320), blocking ripple-trim on `s01`.
  4. `editor_import.py` keeps transition markers pinned to old timestamps when scenes move: moving `s09` before `s08` turned `s07 -> s09` into a hard cut and orphaned `"transition dissolve 0.5s"` at `79.417s` (`import.report.json`).
- **Evidence:** `pages/sheet.jpg`, `vfx/sheet.jpg`, desk screenshots of `14 join` and `17 grade`, `import.report.json` lines 29–62, and `filmcraft-cli` error `"A1 is sync-locked and has a clip in the way"`.
- **Why it matters:** The director cannot visually approve map pages, word pages, joined transitions, or the color grade inside the review desk, and simple FilmCraft timeline edits fail or corrupt transitions.
- **Smallest open-source fix:** List `{out}/clips/s*.mp4` in `pages`/`vfx` `review_files`; generate a fast H.264 proxy alongside `joined.mkv`/`graded.mkv` (just like Captions page already does) for desk playback; export FilmCraft video+voice clips as linked pairs without overlapping previous scene tail; bind transition markers to clip IDs/cuts in `editor_import.py`.

### 10. `major` — No thumbnail stage or output
- **What is wrong:** Neither `job.json` nor `deliver.py` produces a YouTube thumbnail (`1280×720` PNG/JPG with title hook).
- **Evidence:** `D:\video-review\director\out\` contains only `how_it_travelled_sheet.jpg` (contact sheet); `job.json` has no thumbnail stage.
- **Why it matters:** On YouTube, packaging (title + thumbnail) determines clicks before the video ever plays. A solo creator cannot ship directly from the pipeline without opening another tool.
- **Smallest open-source fix:** Add a `thumbnail` stage using Playwright/Chrome HTML template (reusing `cardlib.js` fonts/colors) or Blender still composite at `1280×720`.

### 11. `minor` — FilmCraft `timeline.move` with `insert: true` splits an unrelated clip and leaves a gap
- **What is wrong:** Calling `timeline.move` (`insert: true`) on `s09` (`clip: 41` to frame 1400, `53` to 1392) split `s07` (`1196–1400`) into an 8-frame orphan stub (`1592–1600`) after `s09` and left a 192-frame gap before `s10`.
- **Evidence:** `filmcraft-cli` output during A5 (`(57, 's07 · Why it lasted', 1592, 1600, 8)` and `s08` ending `1774`, `s10` starting `1966`).
- **Why it matters:** Reordering scenes in FilmCraft risks silent stray frames and black gaps.
- **Smallest open-source fix:** Always snap/compute move targets to exact cut boundaries; report or auto-flag <0.5s duplicate clip stubs in `editor_import.py`.

### 12. `minor` — Desk UX rough edges and stale copy
- **What is wrong:**
  - `env` help box says `"rootcause and loverocks"` (`review_desk.py` line 76), contradicting `PHASE2_STEPS_4-6.md` (loverocks unused).
  - `mix` step's `Made from:` button opens `script.json` instead of `mix.json`.
  - Bottom log panel overlaps `★ Captions` in sidebar with no collapse button.
  - `captions` page uses single-line `<input>` fields that clip long captions (`cue 1`, `cue 6`), and step `18 captions` lacks a quick button to jump to `★ Captions`.
  - Header truncates `job.json`'s long description instead of `script.json`'s short title; step headings repeat (`models models`, `join join`); approved steps keep a bright blue `Looks right` button.
  - Chrome app window goes dark on Maximize until Restore + F5; F5 reopens an approved step instead of the waiting step.
  - Contact sheets (`pictures`, `models`, `godot`, `deliver`) clip text lines hard at the right edge with no wrapping.
- **Evidence:** Screenshots from A4/A5 (`pictures/sheet.jpg`, `models/sheet.jpg`, `16 mix`, `★ Captions`, `15 sfx`).
- **Why it matters:** Small friction adds up over 20 steps and undermines trust in what buttons actually edit.
- **Smallest open-source fix:** Update `review_desk.py` button mappings, add a collapsible toggle on the log bar, switch caption inputs to wrapping `<textarea>`, and wrap lines in `tools/review.py` text cards.

### 13. `minor` — Typography, polish, and caption line-break blemishes
- **What is wrong:**
  - `s06` map disclaimer `"Pins show roughly where each version was read"` is unreadable at phone size (`360px` wide) and touches the subtitle (`phone_s06.jpg`).
  - `s05` `"Kalila and Dimna"` card pops in blank white at `00:38.00` before text/doodle draw on.
  - `s01` crow doodle has a stray diagonal brown line across its back (`frame_08_2s.jpg`).
  - `s10` end card subtitle sits right under `"The lion and the hare"` (`frame_76_0s.jpg`).
  - `captions.srt` splits phrases mid-constituent (`three / dull princes`, orphan `jackals.`, `would / follow`).
- **Evidence:** `frame_08_2s.jpg`, `frame_76_0s.jpg`, `phone_s06.jpg`, `grid_0_40s.jpg` `00:38`, `captions.srt` cues 1, 6, 12, 15, 24.
- **Why it matters:** Noticeable polish defects on mobile screens.
- **Smallest open-source fix:** Increase map disclaimer font/move top-left, start card fade with content already drawn, clean crow stroke in `tools/story/cardlib.js`, and balance two-line caption wrapping in `tools/captions.py`.

### 14. `major` — Real `sheet3d` lion build shows horizontal jaw seam, projection patches, and non-syllabic lip-sync
*(Added from follow-up run in `D:\video-review\director\real-models-test` using `D:\tins-lms\video-sample\character-test\narsimha` as `bhasuraka` and `cyclops\crown` as `lion_crown`.)*
- **What is wrong:**
  1. `bhasuraka_face.png` shows speckled tearing/z-fighting across forehead, nose bridge, chin, and neck, plus a hard horizontal cut seam running across both sides of the mane at `mouth_y = 1.7331`. In Godot (`lion_talk_closeup.jpg`, `lion_fullbody_closeup.jpg`), the lower jaw reads like a hinged block resting on the mane with a dark edge seam.
  2. Both forearms show sharp unblended dark-orange texture patches; the dhoti flares into flat jagged flaps behind the legs; left shoulder mane has a blocky rectangular projection seam. Model sizes balloon to `42.4 MB` (`bhasuraka.glb`) and `13.4 MB` (`lion_crown.glb`).
  3. Lip-sync uses a canned 2.0s looping `"talk"` clip (`models.json`), not word/phoneme-driven mouth shapes: `s02.shotspec.json` switches `"idle" -> "talk"` at `7.785s` -> `"idle"` at `10.675s` (line plays `7.655s–10.45s`), giving one slow open-close cycle (`8.0–10.0s`) rather than syllable beats.
  4. Same background tree trunk still aligns vertically straight out of the crown cross finial (`s02_real_7s.jpg`). No `shashaka` rabbit sheet exists in `character-test`, so `s02` pairs a photorealistic 2.2m lion with a flat green-cylinder stick-figure rabbit.
- **Evidence:** `D:\video-review\director\real-models-test\out\work\bones\bhasuraka_face.png`, `inspect\lion_fullbody_closeup.jpg`, `inspect\lion_talk_closeup.jpg`, `inspect\lion_idle_blink.jpg`, `inspect\s02_real_7s.jpg`, `out\models.json`, `out\shots\s02.shotspec.json`.
- **Why it matters:** Real character close-ups — once framing is fixed — immediately expose the jaw slice and projection seams; viewers on YouTube also expect syllable-paced mouths and style-matched co-stars.
- **Smallest open-source fix:** Feather `jaw`/`head` skin weights and confine the `mouth` cut width strictly inside the lips (not across the mane); blend multi-view textures with normal-weighted blending in `sheet3d` and decimate/compress GLB textures (WebP/KTX2) before Godot import; drive `jaw` rotation directly from `voice/*.timing.json` RMS envelope instead of a fixed 2s `"talk"` loop.

---

## What Works Well Enough to Keep

- **Map storytelling look (`s03–s07`):** Parchment style, compass, dotted routes, and especially the `s07` glowing-routes-to-night ending look cohesive and genuinely YouTube-worthy.
- **Captions page + `captions_edit.json`:** Inline editing, save, auto re-delivery, and persistence across `--force` re-runs work cleanly end-to-end.
- **FilmCraft bridge (`editor_export`/`editor_import`):** One-click export in 1.68s, auto-import on `Run on / re-render` in 0.11s, and clean persistence of cut/trim/order in `plan`.
- **Audio loudness, `sheet3d` & CPU speed:** Loudnorm hits `-14.0 LUFS / -1.0 dBTP`; Kokoro runs 3.09× real time; Godot renders `s02` in 15–16s (0.05s/frame); `sheet3d` built `lion_crown` (8.4s) + real `narsimha` lion (30.3s) with flush crown, working blink (`lion_idle_blink.jpg`), and jaw opening (`lion_talk_closeup.jpg`).
- **Reproducible data-first architecture & unit tests:** All 93 unit tests pass (1 skipped), and `script.json` rewrite propagated cleanly into voice, captions, and final MP4.

---

## What I Could Not Check, and Why

- **Mouse-dragging clips inside FilmCraft's GUI window:** Opened FilmCraft via `Edit in FilmCraft` and visually confirmed all 10 video clips, voice clips, and markers loaded, then applied the 3 edits via `filmcraft-cli` against the saved `.fcproj` (custom canvas timeline drag targets are unreliable for automated clicking; note `PHASE3_STEP14_REVIEW_DESK_FIXES.md` tested FilmCraft the same way).
- **Real `shashaka` (rabbit) character model:** `D:\tins-lms\video-sample\character-test` contains lion (`narsimha`), cyclops, crown, and prop assets, but no rabbit sheet, so `shashaka` stayed a stand-in during the real-model `s02` render. (`bhasuraka` real model, `lion_crown`, blink, and jaw opening WERE tested above — see Finding #14.)
- **Real full-pipeline render with real lion:** Rendered `s02.mp4` in Godot (`16s`) to inspect real face, crown, blink, and jaw; did not re-run the 13-minute `grade` + `deliver` pass with the real lion.
- **Blender, Godot editor, EffectCraft, and Audacity edit buttons:** Outside the director role's A5 scope (only FilmCraft and Captions were tested).
- **Which single unit test was skipped (`OK (skipped=1)`):** Did not investigate since all 92 active tests passed.
