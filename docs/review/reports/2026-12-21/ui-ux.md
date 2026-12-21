# `video-lab` UI/UX Review

Repo: `C:\Users\user\work\video-lab-review` at `16b4f80` (`linux-validation`). Test suite: `Ran 93 tests in 68.886s`, `OK (skipped=1)`.  
Scratch workspace: `D:\video-review\ui-ux\project` -> `D:\video-review\ui-ux\out` (narration line edited in `script.json` scene `s02`: `"Your fierce rival waits down in that dark well, my king."`).

---

## 0. Step A Walkthrough Log & Edit Results

### Walkthrough Log (All 20 Steps, `--review stop` + Review Desk)

| Step | Minutes | Understood? | Problem / Confusion Observed |
| :--- | :--- | :--- | :--- |
| 1. `check` | <0.01m (0.1s) | Yes | No editable asset (`This stage left no files to look at`), yet `Look at: one \| two side by side \| flip A/B \| play both` toolbar still renders above empty box. Clicking `Edit in text editor: script.json` opened Notepad cleanly, but `OPEN` chip stays stuck permanently even after closing editor (`sources` never refreshes mtime). |
| 2. `pictures` | <0.01m (0.1s) | Mostly | `Open the Pictures and prompts page` CTA is present; card labels prompts as Markdown files (`PICTURES.md`, `bhasuraka.md`). On empty project, `Pictures and prompts` placeholder truncates (`"view name, e.g. fron"`), opens OS file picker *before* validating empty `view name`, and fails silently into `toast` while showing chosen filename anyway. |
| 3. `models` | 0.01m (0.7s) | Contradictory | Three.js orbit preview works cleanly, but help says *"Edit a character in Blender ...; the edit is kept"* while the asset card directly below says *"A later run of this stage rebuilds the model, so lasting changes belong in the script or the pictures"*. Launching `Edit in Blender` opens `(Unsaved) — Blender 5.3.1` with Blender splash screen covering imported GLB. |
| 4. `env` | 0.04m (2.1s) | Minimal | Shows raw `env.json` only—zero visual preview of terrain/trees (`rootcause` / `loverocks`), no Edit button for `old_well`, and no `Contact sheet`. |
| 5. `vo` | <0.01m (0.1s) | Minimal | Shows `how_it_travelled.vo.json` with `"duration_s": 1.0` placeholder estimate before `voice` runs, which can mislead beginners checking pacing early. |
| 6. `voice` | 0.44m (26.1s) | Yes | Audio cards play per-line WAVs (`s01.wav`–`s10.wav`), clearly defaulting A pane to `s01.wav`. `Edit in Audacity` copies WAV into `sound_edits\voice_s01.wav` on click (tested launch; deleted temporary `voice_s01.wav` before continuing baseline). |
| 7. `shots` | <0.01m (0.1s) | Partial | Shows `how_it_travelled.scenes.v1.json` / `shotspec.json` raw JSON only (`9` outputs). Hard for someone learning Blender/Godot to map JSON coordinates (`[x, y, z]`) to staging before `render`. |
| 8. `godot` | 0.08m (5.0s) | Yes | `How to save` clearly warns against `Ctrl+S` alone (`Project > Tools > Save shot edits`). Clicking `Edit in Godot` launched Godot 4.8 directly on `shots/s02.tscn`. |
| 9. `render` | 0.34m (20.1s) | Confusing gap | `s02.mp4` plays, but `render` outputs only `s02.mp4` while `s01` and `s03`–`s10` live elsewhere (`pages`), leaving newcomers wondering why 9 scenes are missing from `render`. |
| 10. `pages` | 4.18m (250.8s) | Yes | Split (`A` + `B`) and `flip A/B (space)` work; `[data-l]` mode buttons lack an active-state highlight (`one` / `two side by side` / `flip A/B`). Asset cards list only `s01.mp4`, `s08.mp4`, `s10.mp4`—`s03`–`s07` and `s09` never appear in any step's asset list (`job.json:16`). |
| 11. `vfx` | 1.08m (64.5s) | Confusing loop | `Edit in EffectCraft` opened `project/vfx/s02.ecproj` (+ EffectCraft `0.26.0 -> 0.27.0` update modal + `.sNN.ecproj.lock` files). On CLI `--review stop`, `vfx` writes `clips.json`, which causes `pages` to trigger `--from` drift warnings (`pages` <-> `vfx` ping-pong). |
| 12. `validate` | <0.01m (0.1s) | Yes | Zero outputs; left pane says *"This stage left no files to look at"* while viewer toolbar stays visible. |
| 13. `plan` | <0.01m (0.2s) | Confusing routing | Top help says *"press Edit in FilmCraft on the join step's video"*, forcing the user to wait/advance to step 14 even though `review_desk.py:352` coded `if sid in ('plan', 'join') and k == 'video'`, and `plan` only outputs `timeline.json` (`data`). |
| 14. `join` | 0.72m (43.2s) | Broken player | `joined.mkv` (FFV1 lossless) renders as an **unplayable black `0:00` box** in Chrome `<video>`; `Contact sheet` `<details>` starts collapsed. `Edit in FilmCraft` (V1/A1 + transition markers) and `Edit in Shotcut` (V2/V1 + Playlist) both exported and opened cleanly. |
| 15. `sfx` | <0.01m (0.3s) | Yes | `sfx_boom.wav` & `sfx_whoosh.wav` play cleanly. Tested `Keep as is` on `sfx_boom.wav` -> green `KEPT` chip shown cleanly. |
| 16. `mix` | 0.13m (7.5s) | Yes | `mix.wav` player works; `mix.report.json` reports `-14.0 LUFS`, `-1.0 dBTP`. |
| 17. `grade` | 14.51m (870.6s) | Broken player | Same blocker as `join`: `graded.mkv` (FFV1) is a **black `0:00` dead `<video>`**, so after a 14.5-minute grade wait the creator sees nothing unless expanding `Contact sheet`. |
| 18. `captions` | <0.01m (0.2s) | Hidden CTA | `Edit captions next to the video` button is hidden on card #2 (`captions.srt`) below `#log` instead of next to `What this step does`. Captions page itself requires manual `Make the preview video` build before showing waveform or video. |
| 19. `deliver` | 1.82m (109.4s) | Yes | `how_it_travelled_1080p.mp4` (`88.71s`) and `how_it_travelled_720p.mp4` play smoothly inside Chrome viewer; manifest/EDL cards inspectable. |
| 20. `verify` | <0.01m (0.2s) | Yes | Shows `verify.json` (`ok: true`, `"stand_ins": ["bhasuraka", "lion_crown", "shashaka"]`). Tested `Add fix note` -> step dot turned orange (`NOTES`) + long toast (`...notes file...`); clicking `Looks right` struck note out (`approved`). |

### Step A5 Edit Results

| Edit Tested | Made | Saved | Reached the video (`how_it_travelled_1080p.mp4`) | Kept on next run of same step |
| :--- | :--- | :--- | :--- | :--- |
| **1. Captions page (`18 captions` / `★ Captions`)** | **Worked**: Built preview video, scrolled to row 8, edited `"my king."` -> `"my great king!"`. | **Worked** (with UX glitches): Clicked `Save captions`; wrote `D:\video-review\ui-ux\project\captions_edit.json`, then reset table scroll to row 1 and video playhead to `0:00`. | **Worked**: Appears burned cleanly at `00:18.92`–`00:22.12` (verified frame `00:19.50` shows `my great king!`, while voice speaks `"my king."`), and `out\captions.srt` cue 8 matches. **Side-effect bug**: stale `s02.ecproj` mtime triggered an accidental 17-min `--from vfx` re-render including 14.5-min `grade`. | **Worked**: `pipeline.py run ... --only captions --force` kept `"my great king!"` from `captions_edit.json` in `out\captions.srt`. |
| **2. Audacity external edit (`15 sfx` -> `sfx_whoosh.wav`)** | **Worked** (after popup triage): Dismissed Audacity `Automatic Crash Recovery` + `Welcome to Audacity!` modals; `Ctrl+A` -> `Effect > Volume and Compression > Amplify...` (+17.012 dB to 0.0 dB peak). | **Unclear -> Worked after catching folder trap**: `Ctrl+Shift+E` opened `"Share to audio.com \| Export to computer"` modal first, then `Export Audio` defaulted `Folder:` to an unrelated folder (`D:\video-review\mixing-engineer\project\sound_edits`) instead of `D:\video-review\ui-ux\project\sound_edits`. Fixing `Folder:` -> `Export` -> `Replace` updated `sound_edits\sfx_whoosh.wav` (`mean_volume: -37.8 dB`, `max_volume: 0.0 dB`), and closing Audacity prompted `"Save changes to sfx_whoosh?"` (.aup3 vs exported .wav). Desk showed `SAVED`. | **Worked**: Re-render from `mix` finished in ~2m and updated `mix.wav` + `how_it_travelled_1080p.mp4`. Over `00:26.11–00:26.71` (`why: "fadeblack into s03"`): `new_mp4` measured `mean -14.0 dB / max -0.8 dB` vs `old_mix` `-18.4 dB / -1.6 dB` (+4.4 dB louder cut whoosh heard in `clip_15_30.mp3`). | **Mixed (kept in `mix`, hidden on `sfx`)**: `--only sfx --force` kept `project\sound_edits\sfx_whoosh.wav` (`sha256 589cbe126099`), while `out\sfx\sfx_whoosh.wav` reset to `-54.8 dB`—meaning the `15 sfx` preview player plays the *unedited* WAV instead of the user's kept file. |

---

## Verdict

A UI/UX designer would reject this workflow today because two showcase stages (`join` and `grade`) fail to play video in its own viewer, silent mtime tracking can trap a creator in unrequested 15-minute re-renders, and key workflows (`Pictures and prompts`, `Captions`, and Audacity export folders) lack guardrails for beginners. While the pipeline topology, 20-step checklist structure, and per-program *"How to save"* explanations form a solid backbone, the Review Desk exposes raw JSON plumbing, inconsistent empty/progress states, and truncated controls rather than a cohesive desktop studio.

---

## Findings (Most Serious First)

### 1. Unplayable FFV1 Video Masters Leave `join` and `grade` Black (`blocker`)
- **What is wrong**: Clicking `14 join` or `17 grade` auto-selects `joined.mkv` or `graded.mkv` in an HTML5 `<video>` tag (`studio\tools\review_desk\desk.html:145`), which renders a black `0:00` broken player in Chromium/Chrome because Chrome cannot decode Matroska + FFV1 (`codec_name=ffv1`). Worse, `Contact sheet` `<details>` starts **collapsed** whenever any asset exists (`desk.html:104`), so beginners waiting 14.5 minutes on `grade` see only a dead black rectangle.
- **Evidence**:
  - `ffprobe` on `D:\video-review\ui-ux\out\joined.mkv` & `graded.mkv`: `format=matroska,webm`, `codec_name=ffv1`.
  - Desk UI on `14 join` and `17 grade`: `<video>` timer stuck at `0:00` on black canvas, `Contact sheet (and the one before)` collapsed above fold.
  - Code: `studio\tools\review_desk\desk.html:104` (`${assets.length ? '' : 'open'}`) and `desk.html:145` (`<video src="${u}" controls preload="metadata">`).
- **Why it matters**: Two of the three full-timeline video steps in a 20-step pipeline appear broken after the longest waits in the run, destroying trust before the user ever reaches `19 deliver`.
- **Smallest fix with an open-source tool**: Have `join` and `grade` emit a fast CRF-26 H.264/AAC MP4 sidecar proxy via `ffmpeg` (`-c:v libx264 -preset veryfast -pix_fmt yuv420p`) or teach `review_desk.py` to auto-serve/generate a cached MP4 proxy on `/f` for `.mkv` files (`paneFor`), and remove conditional collapse from `Contact sheet` (`open` by default when primary asset is not directly playable).

### 2. False Save Detection & Downstream Review Reset Cause Unwanted 17-Minute Re-renders (`blocker`)
- **What is wrong**: Opening any external editor sets `"status": "open"` and saves `opened_mtime` in `desk.json`. Whenever `mtime > opened_mtime + 0.5`—even because a **normal pipeline run** regenerated the file (`s02.ecproj` updated by `vfx`)—`snapshot()` (`review_desk.py:510-511`) falsely promotes it to `"saved"`. Pressing `Run on / re-render` (`rerender()`, line `709`) picks the *earliest* stage across all `"saved"` edits (`rerun = sorted(...)`). Conversely, `source_edits` (`script.json`, `look.json`) never check mtime (`review_desk.py:513-517`), leaving `OPEN` chips stuck forever. Additionally, running `--from vfx` resets downstream stages (`11..20`) to `review: waiting` even when only captions/audio changed (`desk_run.log:53-62`), and `plan`/`vfx`/`pages` re-writes trigger `drift` / circular re-runs (`job.json:16-17` both touch `clips.json`).
- **Evidence**:
  - `D:\video-review\ui-ux\out\review\desk.json:43-54, 75-84`: saving `captions_edit.json` (`0.1s` stage) triggered `desk_run.log:18`: `re-render from vfx: ... --from vfx --review end`, taking `~17m` (`64.1s` `vfx` + `885.1s` `grade` + `117.9s` `deliver`) because `s02.ecproj` had been overwritten earlier.
  - `D:\video-review\ui-ux\out\review\desk.json:3-12`: `script.json` stayed `"status": "open"` across the entire 20-step run.
  - Code: `studio\tools\review_desk.py:505-517`, `studio\tools\review_desk.py:706-731`.
- **Why it matters**: A user changing one word in Captions waits 15+ minutes on CPU because they clicked `Edit in EffectCraft` an hour ago to look, and then has to re-approve 9 already-reviewed stages.
- **Smallest fix with an open-source tool**: Hash file contents (SHA-256) in `desk.json` alongside `opened_mtime`, and have `pipeline.py` write outputs atomically while updating `desk.json`'s baseline hash/mtime when tools overwrite files; add a confirmation bar before `Run on / re-render` listing exact stages queued (`"Will run: captions -> deliver -> verify (~2m)"`) with checkboxes to exclude unrelated pending edits. Clear `source_edits` chips once their target stage re-runs.

### 3. Broken Audacity Save-Path UX & Unsynced `sfx` Preview Audio (`major`)
- **What is wrong**: Clicking `Edit in Audacity` copies `sfx_whoosh.wav` to `project/sound_edits/` and tells the user *"Export Audio (Ctrl+Shift+E), WAV, and save over this same file"*. On Audacity 3.x:
  1. `Ctrl+Shift+E` opens `"How would you like to export? Share to audio.com | Export to computer"` first.
  2. `Export Audio` defaults `Folder:` to Audacity's **last exported directory** (here `D:\video-review\mixing-engineer\project\sound_edits`, from an unrelated project!), NOT the directory of the opened `.wav`.
  3. Closing Audacity after exporting still prompts `"Save changes to sfx_whoosh?"` (meaning `.aup3` project, not WAV).
  4. When `15 sfx` re-runs (`--only sfx --force`), `out/sfx/sfx_whoosh.wav` regenerates at `-54.8 dB`, so the `15 sfx` playback card still plays the **unedited** `-54.8 dB` sound rather than `sound_edits\sfx_whoosh.wav` (`-37.8 dB`) that `16 mix` actually uses.
- **Evidence**:
  - Audacity `Export Audio` screenshot (`hwnd 4261550`): `Folder:` pre-filled `D:\video-review\mixing-engineer\project\sound_edits`.
  - After `--only sfx --force`: `out\sfx\sfx_whoosh.wav` measured `mean_volume: -54.8 dB` (`volumedetect`), while `sound_edits\sfx_whoosh.wav` held `mean_volume: -37.8 dB` (`sha256: 589cbe126099`) and `mix.wav` at `26.11–26.71s` jumped +4.5 dB.
- **Why it matters**: Solo creators lose edits by exporting to the wrong directory, panic at Audacity's *"Save changes?"* warning, and cannot audition their saved `sound_edits/` override on the `15 sfx` stage.
- **Smallest fix with an open-source tool**: On `assets_for()` (`review_desk.py:343-348`), when `sound_edits/<file>` exists, surface it as a `your edited copy (used by mix)` audio card or toggle A/B (`Original` vs `sound_edits/`), add a 1-line tip under `How to save` (`Click "Export to computer" -> check Folder matches Copied Path -> ignore ".aup3 Save project?" on close`), or bundle/apply a tiny open-source Audacity/SoX/rubberband preset note.

### 4. Captions Editor Suffers from Truncation, Zoomless Waveform, Preview Block, and Polling Freeze (`major`)
- **What is wrong**: Testing `★ Captions` (`desk.html:212-265`) revealed six interlocking UX defects:
  1. **Dead click zone & key leakage**: Only the bottom `<small>` or empty `<td>` padding exists below `<input class="t">` (single-line truncated field; `your rival waits...` cuts off long cues), while clicking an `<input>` does *not* jump the video (`tr.onclick` explicitly ignores `INPUT` at `desk.html:236`). Clicking the cue row outside the input lets `Ctrl+A` select the whole DOM and `Space` scroll the page instead of play/pause.
  2. **No preview/waveform without slow MP4 encode**: On first visit (`no preview yet`), **neither video nor sound wave displays** (`desk.html:250` decodes audio from `preview.mp4` instead of `out\mix.wav`, which already exists!). Clicking `Make the preview video` shows only `making it now…` with zero progress %, ETA, or cancel button (`~2m` wait on CPU).
  3. **Fixed 1x full-duration waveform**: `1200px` spans `88.71s` (~13.5 px/s, or `~5.5 px/s` at viewport width—even tiny on a 10-minute video). No zoom, no edge dragging on yellow cue boxes, no `+0.1s / -0.1s` nudge buttons, no `+ Add cue` or `Reset to generated`.
  4. **Save destroys context & footer `#log` overlaps UI**: Clicking `Save captions` calls `load()` -> `draw()` -> `drawCaptions()`, scrolling the table back to row 1 and resetting the `<video>` playhead to `0:00`, while `footer#log` (`max-height: 150px`) covers the bottom of the cue list and overlaps `The sound wave...` label.
  5. **Polling freeze on `__captions`**: `load_light()` (`desk.html:264`) returns early when `cur === '__captions'`, skipping `$('#rerender').disabled = S.running`, `$('#log').scrollTop = 1e9`, and `drawNav()`. After re-render finishes (`20/20 complete`), `Run on / re-render` **stays permanently disabled** until the user leaves or fires another API call!
- **Evidence**: `studio\tools\review_desk\desk.html:43-44, 212-265`; live desk observation during `captions_preview` + post-rerender disabled `#rerender` button.
- **Why it matters**: Captions is the single best built-in mini-editor in the desk, yet fixing timing across an entire video is cramped, unzoomable, resets your scroll position on every save, and freezes the top re-render control after completion.
- **Smallest fix with an open-source tool**: Decode waveform peaks immediately from `out/mix.wav` (`preview_source()` audio even before preview video builds), swap `<input class="t">` for auto-growing `<textarea>`, move `save`/`rerender` state + `#log` scroll updates *before* `if (cur === '__captions') return;` (`desk.html:264`), preserve `v.currentTime` and `#cues.parentElement.scrollTop` across save, and use Web Audio + Canvas zoom (`1x/2x/5x`) or open-source `wavesurfer.js` (BSD-3-Clause).

### 5. `load_light()` Clobbers User Input and Playback Every 2.5 Seconds During Any Background Run (`major`)
- **What is wrong**: While any re-render runs in the background, `setInterval(..., 2500)` calls `load_light()` (`desk.html:262-265`), which triggers a full `load()` -> `draw()` every time `log.length` grows (every completed stage). Full `draw()` destroys `#note` text currently being typed, resets `<video>`/`<audio>` playback back to `0:00`, and loses page scroll.
- **Evidence**: `studio\tools\review_desk\desk.html:263-265`: `S = n; ... const keepA = A, keepB = B; await load(); A = keepA; B = keepB;` (note also `draw()` runs *inside* `load()` **before** `A = keepA; B = keepB` is restored!).
- **Why it matters**: Users cannot type fix notes or preview clips/audio while `grade` runs for 14.5 minutes in the background.
- **Smallest fix with an open-source tool**: Update `#headline`, `#rerender.disabled`, `#log`, and `drawNav()` dots incrementally in `load_light()`; only call `draw()` when the currently displayed stage (`cur`) transitions or completes.

### 6. Misleading Empty States, Identical Status Dots, and Off-Fold Utility Pages (`major`)
- **What is wrong**:
  - **Empty (`0/20`) project looks already running**: Opening an unrun `job.json` header displays `running / next: 'check'` (`pipeline.py` status) and renders `[NOT REVIEWED]` + `[Looks right]` on stage 1 (`check`), encouraging newcomers to approve empty/non-existent outputs.
  - **Ambiguous sidebar status colors**: `desk.html:12` uses the exact same gray `#6b7280` dot for `pending` (unrun), `done` (not yet stopped for review), and `running`, and shows zero active spinner on the running step. Meanwhile `★ Pictures and prompts` and `★ Captions` sit at row 21–22 **below the 1080p sidebar scroll fold** with dead gray dots.
  - **Viewer toolbar on empty/text steps**: `Look at: one | two side by side | flip A/B (space) | play both` displays on text-only/0-asset steps (`check`, `env`, `validate`), and `[data-l]` mode buttons lack CSS active styling (`layout === b.dataset.l`).
  - **Stage gaps & hidden CTAs**: `captions` hides its `Edit captions next to the video` button on card #2 below `#log` instead of next to `What this step does` (unlike `pictures`, `desk.html:95`); `plan` tells users to go to `join` for FilmCraft/Shotcut (`review_desk.py:92`); `render` and `pages` drop scenes `s01` & `s03`–`s07` & `s09` from asset cards (`job.json:16`).
- **Evidence**:
  - Tested isolated empty copy `D:\video-review\ui-ux\empty_test` on port `8771`: header showed `running / next: 'check'`; stage `1 check` showed `[NOT REVIEWED]` + active `[Looks right]`.
  - `studio\tools\review_desk\desk.html:12, 78-83, 93-101`.
- **Why it matters**: A solo beginner opening a new project thinks something is already running and approves blank steps, loses track of which stage is actively rendering, and misses `Captions` and `Pictures and prompts` off-screen.
- **Smallest fix with an open-source tool**: Show `Ready to start (0/20)` when no stages have run, disable `Looks right` until `state === 'done'`, pin `★ Pictures and prompts` and `★ Captions` in a top sidebar section, hide `Look at:` controls unless `assets.length > 0`, highlight active layout button, add top CTA buttons on `captions` and `plan`, and list all 10 rendered scene clips in `pages`/`render`.

### 7. Missing-Program Handling: Silent `WIN_GUESS` Override & Unhelpful `TEXT_EDITOR` Prompt (`major`)
- **What is wrong**:
  1. `review_desk.py:179` claims *"A program that is set but not on this computer counts as not set up"*, but `program()` (`lines 183-184`) runs `win_guess(editor)` whenever the configured path fails `found(exe)`. Setting `BLENDER=C:\missing\blender.exe` silently ignored the broken setting and launched `Blender 5.3` anyway, preventing testing of missing-Blender UX without uninstalling Blender.
  2. When `TEXT_EDITOR=C:\missing\editor.exe`, the button correctly disables as `text editor is not installed: script.json` (`desk.html:111`), yet gives no **Copy path**, no **Show in folder**, and tells users `set TEXT_EDITOR in studio.env` without telling them *where* `studio.env` lives (`C:\Users\user\work\video-lab-review\studio\studio.env`) or offering a `"Open with Notepad / default app"` fallback.
  3. Asset-level missing-program links (`GET_PROGRAM`, `review_desk.py:125-135`) assume `EffectCraft` and `FilmCraft` live at `https://getartcraft.com/apps/...` without noting portable `studio.env` keys clearly or surfacing `Copy path` cleanly before `"How to save"` instructions.
- **Evidence**:
  - `empty_test` with `TEXT_EDITOR=C:\missing\editor.exe` & `BLENDER=C:\missing\blender.exe`: `script.json` button disabled cleanly (`text editor is not installed`), while `program('blender')` returned `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (`review_desk.py:183-184`).
- **Why it matters**: If a user points `BLENDER` to a custom version in `studio.env` with a typo, the desk silently runs the wrong version; if `TEXT_EDITOR` is missing, they cannot even copy the script path from the button row.
- **Smallest fix with an open-source tool**: Only call `win_guess(editor)` when `env(VAR)` is *empty* (not when explicitly configured and broken), surface full `studio.env` path plus `Copy path` / `Show in folder` on `Made from:` rows, and warn explicitly when an overridden env path does not exist on disk.

### 8. `Pictures and Prompts` Upload Trap, Truncated Input, and No Delete/Replace (`major`)
- **What is wrong**: Testing `Pictures and prompts` on `empty_test` (`desktop` upload of `D:\tins-lms\video-sample\character-test\front.jpg`):
  1. `placeholder="view name, e.g. fron..."` (`size="14"` at `desk.html:188`) truncates `"front"`.
  2. Clicking `Choose File` opens the OS picker **before** checking that `view name` is filled (`desk.html:200-201`). After picking `front.jpg`, the upload aborts with `Type the view name first`, yet Chrome keeps `front.jpg` displayed next to `Choose File`, tricking the user into thinking `front.jpg` uploaded (disk stays empty!).
  3. Help copy (`desk.html:180`) says *"drop the new pictures on the right view"*, implying drag-and-drop, which does not exist.
  4. Once uploaded, thumbnails have **no delete (`✕`)** button (`desk.html:195`), only clicking-to-fill `.view` to overwrite into `_old/`.
  5. `Save to the script` (`desk.html:193`) gives only a transient 5s toast, not a dirty-state indicator or direct tie-in (`Make new prompts`).
- **Evidence**:
  - `empty_test`: uploaded `front.jpg` with blank `.view` -> `front.jpg` failed (`False` on disk while browser showed `front.jpg` selected). Re-selected after typing `front` -> `D:\video-review\ui-ux\empty_test\project\pictures\bhasuraka\front.jpg` appeared with `size` truncated UI and no delete icon.
- **Why it matters**: Creators generating character sheets spend clicks re-picking files after validation rejects them, have no quick `[front] [back] [left] [right]` view chips, and cannot remove a bad picture from the UI.
- **Smallest fix with an open-source tool**: Replace `type view` + bare `<input type="file">` with clickable preset view slots (`front`, `back`, `left`, `right`, `+ custom`), support HTML5 drag-and-drop onto each slot, reset `ev.target.value = ''` on validation failure, widen `.view` (`min-width: 190px`), and add a trash/remove button moving unwanted files to `_old/`.

### 9. External Editor Friction & Save Contradictions (`minor` -> `major`)
- **What is wrong**:
  - **Blender (`3 models`)**: Launching `Edit in Blender` opens Blender with its default Splash Screen blocking the model and title `(Unsaved) — Blender 5.3.1` even though `Ctrl+S` writes a `.blend` (and hook exports `.glb`). And `STAGE_HELP['models']` (`review_desk.py:74`) promises *"the edit is kept"* even when a character lacks `work/models/<name>/rigged.glb` (`desk.json:13-22` shows `bhasuraka.glb` fell back to non-persistent `editor: "blender"` whose card warns *"A later run of this stage rebuilds the model"*!).
  - **EffectCraft (`11 vfx`)**: Left stale `.s02.ecproj.lock` file in `project/vfx/` after closing cleanly, and launched `0.26.0` with a startup update popup (`0.27.0`).
  - **Stale `Edit` UI feedback**: `OPEN` chips stay blue indefinitely (`check`, `models`, `voice`, `godot`, `join`) whenever the user closes an app without saving, because there is no *"Dismiss / didn't edit"* button (`Keep as is` is only shown on asset rows, not `Made from:` rows, and leaves `KEPT` rather than clearing `OPEN`).
- **Evidence**:
  - `D:\video-review\ui-ux\out\review\desk.json:13-22, 113-118`; Blender 5.3.1 window title `(Unsaved)` + splash modal; `project\vfx\.s02.ecproj.lock`.
- **Why it matters**: A user learning Blender sees `(Unsaved)` and a contradictory persistence guarantee, creating fear of losing sculpt/rig work.
- **Smallest fix with an open-source tool**: Align `STAGE_HELP['models']` text dynamically when a character is editable via `models_edit/` vs raw `.glb`, pass `--no-splash` or open a temp `.blend` next to `out/` rather than `(Unsaved)` if desired, and replace permanent `OPEN` badges with a clear `"Opened in X (waiting for save) [Clear]"` state.

### 10. Timeline Comparison (`FilmCraft` vs `Shotcut` on `14 join`) (`minor`)
- **What is wrong / Trade-offs for a beginner**:
  - **`Edit in FilmCraft` (`filmcraft-0.21.1`)**: Clean, focused timeline (`V1` scene clips + `A1` voice lines + 10 cut transition markers), minimal chrome, Premiere-like layout, **far less intimidating** for a beginner trimming cuts or adding `"transition dissolve 0.5s"` markers. Downsides: proprietary/closed ArtCraft binary (`getartcraft.com`, not open source) with no guaranteed long-term open ecosystem, and `review_desk.py` does not point to it automatically without `FILMCRAFT` env setup.
  - **`Edit in Shotcut` (`shotcut-26.11.15`)**: Free/open-source GPL NLE whose `.mlt` exports cleanly (`10` clips on `V1`, `10` transition markers), **but** launches cluttered for a beginner: empty `Playlist` dock, multiple tracks (`V2`, `V1`, `A1–A3`), `Timeline` / `Keyframes` / `Properties` / `Filters` panels competing for space, and requires explicit guidance on Ripple Edit vs overwriting audio sync.
- **Evidence**: Launched both from `14 join`: `desk_run.log:1-16` (`filmcraft` & `shotcut` export both exited `0`: `scenes 10 clips 20 markers 10 88.71 s @ 24 fps`); inspected live FilmCraft and Shotcut windows.
- **Why it matters**: Choosing between them decides whether a beginner safely edits scene pacing or breaks audio sync on `A1` and gives up.
- **Smallest fix with an open-source tool**: Standardize on **Shotcut** (with a minimal beginner `.mlt`/layout dock preset) or **Kdenlive** (via existing `.otio` OpenTimelineIO export already emitted by `editor_export.py` at `desk_run.log:5`!), paired with a 3-bullet *"Before you drag a clip in Shotcut"* Lock-Track/Ripple diagram inside `How to save`.

### 11. Output Video & Composition Defects Visible in Desk & Final Render (`major`)
- **What is wrong**: Watching `how_it_travelled_1080p.mp4` (`88.71s`, `1920x1080`, `24fps`, `41.35 Mbps` bitrate -> `460.7 MB`) and contact sheets revealed visual bugs the Desk's current workflow makes easy to miss:
  1. **Left-edge text clipping on map callouts**: `00:38.80` (`join/sheet.jpg`: `...bout 570`) and `00:46.00` (`f_06_00-00-46.00.png`: `...lila wa Dimna · about 750` sliced off on left edge).
  2. **Broken split-screen framing (`s08`, `01:12.00` / `f_08_00-01-12.00.png`)**: Left 3D shot bisects the Lion cleanly down the middle of its face (`01:12.00`), right map clips its card off the right frame and puts `"Basra"` right on the split seam.
  3. **Empty end-screen dashed boxes (`01:26.00` / `f_10_00-01-26.00.png`)**: `"Which story next?"` shows two empty dashed rectangles in standalone MP4 playback.
  4. **Static 4s hold in `s02` (`00:22.12–00:26.42`) & huge 41.35 Mbps encode**: After the Lion speaks (`"Then I will fight him"`), characters freeze motionless for ~4s before the cut (`f_04_00-00-25.00.png`), and `deliver.py` encodes at `41.35 Mbps` (`460 MB` for 89s!).
- **Evidence**: `ffprobe` on `how_it_travelled_1080p.mp4` (`bit_rate: 41352245`, `duration: 88.708333`); extracted frames `f_04_00-00-25.00.png`, `f_06_00-00-46.00.png`, `f_08_00-01-12.00.png`, `f_10_00-01-26.00.png`.
- **Why it matters**: Even if a user approves every desk card at `small` preview scale, viewers immediately see clipped typography and half-cut characters in 1080p delivery.
- **Smallest fix with an open-source tool**: Enforce safe-margin checks (`x >= 96px` / `<= 1824px`) in `pages` (`Playwright` / Chromium layout) and add subtle `safe-title` overlay guides (`Toggle safe frame` button) inside Review Desk's `<video>` viewer (`desk.html`); cap `deliver.py` `ffmpeg` H.264 encode with `-crf 18 -maxrate 16M -bufsize 32M`.

---

## Ranked List of Changes + 3 Key Screen Sketches

### Ranked Changes (Impact x Beginner Relief)
1. **Generate playable H.264 MP4 browser proxies for `.mkv` (`join`/`grade`) + auto-open Contact Sheets when lossless.**
2. **Replace `mtime > opened_mtime` auto-save with SHA-256 hash tracking + pre-run `"Stages to re-run (~time)"` confirmation bar + preserve stage approval on unrelated upstream edits.**
3. **Fix `load_light()` incremental updates (stop destroying `#note`/playback every 2.5s; fix `__captions` frozen `#rerender` & `#log` auto-scroll).**
4. **Upgrade Captions page: decode `mix.wav` directly before preview MP4 exists, use `<textarea>`, zoomable waveform (`1x–5x` via Canvas/wavesurfer.js), edge-drag + `±0.1s` nudges, preserve scroll/playhead on save, move `#log` out from under the cue table.**
5. **Fix `Empty (0/20)` state, distinct sidebar colors (`Pending` vs `Needs Review` vs `Running spinner` vs `Approved`), and pin `★ Pictures and prompts` & `★ Captions` to top of sidebar.**
6. **Turn `Pictures and prompts` into preset view slots (`front`, `back`, `left`, `right`) with drag-drop, delete (`_old/`), and validate view BEFORE opening file picker.**
7. **Fix `WIN_GUESS` override bug (`review_desk.py:183-184`), add `studio.env` location + `Copy path` on missing editors, and warn explicitly about Audacity's `"Export to computer"` + sticky `Folder:` trap while showing `sound_edits/` audio directly on `voice`/`sfx` cards.**
8. **Add top-of-stage primary CTAs on `captions` & `plan`, show active highlight on `Look at:` layout tabs, hide `Look at:` on 0-asset steps, and add a `Safe-area overlay (16:9)` toggle on `<video>`.**

---

### Sketch 1: Main Stage Review Screen (`review_desk`)

```text
+---------------------------------------------------------------------------------------------------+
| [=] Review: How a Panchatantra story travelled      [Ready: 11/20 done · Grade ~14m]              |
|     After re-render: [Run through, then review v]   [ Plan: vfx -> deliver (~2m) ] [Re-render (1)]|
+------------------------+--------------------------------------------------------------------------+
| WORKFLOW TOOLS (Pinned)|  17  grade  -  Colour Grade        [ * RUNNING... 64% ]  [ Looks right ] |
|  [*] Pictures & Prompts|  +--------------------------------------------------------------------+  |
|  [*] Captions          |  | What this step does: Applies look.json (brightness, contrast,    |  |
|------------------------+  | warmth) to the silent master video.                                |  |
| PIPELINE STEPS (20)    |  +--------------------------------------------------------------------+  |
|  1 [v] check      0.1s |  Made from: [ Edit look.json in Notepad ] [ Copy path ] [ Folder ]      |
|  ...                   |                                                                          |
| 14 [!] join      43.2s |  Look at:  [(o) One]  [ Two side by side ]  [ Flip A/B (Space) ]        |
| 15 [v] sfx        0.3s |            [ ] Show 16:9 safe margins     [ Play A+B together ]         |
| 16 [v] mix        7.6s |  +--------------------------------------------------------------------+  |
| 17 (*) grade    ~14m.. |  | A: graded.mkv (Browser H.264 Proxy · Original FFV1 preserved)      |  |
| 18 [ ] captions        |  |                      [  16:9 Safe-Margin Preview  ]               |  |
| 19 [ ] deliver         |  |   |<  |> Play   00:18.92 / 01:28.71   ========o--------  [Vol] [FS]|  |
| 20 [ ] verify          |  +--------------------------------------------------------------------+  |
|                        |  Assets (1):                                                             |
|                        |  +----------------------------------+  [v] Contact Sheet (Auto-expanded) |
|                        |  | graded.mkv (lossless FFV1) [A][B]|  +------------------------------+  |
|                        |  | [Open folder] [Copy path]        |  | [00:02] [00:14] [00:38] ...  |  |
|                        |  +----------------------------------+  +------------------------------+  |
|                        |  Fix note: [ Type fix note (never cleared on poll)... ] [ Add note ]    |
+------------------------+--------------------------------------------------------------------------+
| [> Log (collapsible)]  [17/20] grade: frame 1140/2129 (54%, ETA 6m 20s)                            |
+---------------------------------------------------------------------------------------------------+
```

---

### Sketch 2: Captions Editor Screen (`★ Captions`)

```text
+---------------------------------------------------------------------------------------------------+
| [=] Captions Editor   (Source: captions_edit.json · Saved)        [ Re-render captions->deliver ] |
+-------------------------------------------------+-------------------------------------------------+
| VIDEO PREVIEW (H.264 + Live WebVTT Overlay)     | CUE LIST (48 cues · Search: [            ])   |
| +---------------------------------------------+ | #  | Start / End        | Caption Text         |
| |                                             | |----+--------------------+----------------------|
| |        [  Hare & Lion at the well  ]        | | 7  | 0:17.16 [-][+]    | Your fierce rival   |
| |           "my great king!"                  | |    | 0:18.92 [-][+]    | waits down in that   |
| |                                             | |    |                    | dark well,           |
| +---------------------------------------------+ |----+--------------------+----------------------|
| [|> Play/Pause (K)] 0:19.50 / 1:28.71           | >8 | 0:18.92 [-][+]    | [textarea auto-grow] |
| [ ] Make/Refresh 540p Preview (mix.wav ready!)  |    | 0:22.12 [-][+]    | my great king!       |
|                                                 |    |                    | (was: my king.) [Rst]|
| SOUND WAVEFORM (instant from out/mix.wav)       |----+--------------------+----------------------|
| Zoom: [(o)1x] [2x] [5x]   Scroll: [<====o====>] | 9  | 0:22.80 [-][+]    | Then I will fight    |
| +---------------------------------------------+ |    | 0:24.10 [-][+]    | him                  |
| | | | [Cue 7   ][Cue 8     ]  |    [Cue 9 ]   | +----+--------------------+----------------------+
| | |||||||||||||  |||||  ||   | <- playhead   | | [+ Add cue at playhead]  [ Reset all edits ]     |
| +---------------------------------------------+ |                    [ Save captions (Ctrl+S) ]   |
+-------------------------------------------------+-------------------------------------------------+
| [v Log collapsed by default - never overlaps cues or waveform]                                    |
+---------------------------------------------------------------------------------------------------+
```

---

### Sketch 3: Pictures & Prompts Screen (`★ Pictures and prompts`)

```text
+---------------------------------------------------------------------------------------------------+
| [=] Pictures & Prompts   1) Copy prompt -> 2) Generate PNG -> 3) Drop onto slot -> 4) Rebuild 3D  |
|                          [ Make new prompts ]      [ Rebuild & Re-render from models ]            |
+---------------------------------------------------------------------------------------------------+
| Character: Bhasuraka (Lion)   [3/4 slots filled · Currently using: pictures/bhasuraka/]           |
| +-------------------------------------------+ +-------------------------------------------------+ |
| | SCRIPT DESCRIPTION (saves to script.json) | | REFERENCE PICTURE SLOTS (drag & drop onto slot) | |
| | look:                                     | | +----------+ +----------+ +----------+ +------+ | |
| | [ golden-ochre lion, thick chestnut ... ] | | | [ img ]  | | [ img ]  | |  DROP    | | +    | | |
| | clothes: [ crimson tunic, gold crown    ] | | | front    | | back     | |  left    | | right| | |
| | notes:   [ rounded snout, friendly eyes ] | | |[Rep][Del]| |[Rep][Del]| |[Pick PNG]| |[Pick]| | |
| |                                           | | +----------+ +----------+ +----------+ +------+ | |
| | [* Unsaved text changes] [Save to script] | | Custom slot: [ side_paw     ] [ Drop/Pick PNG ] | |
| +-------------------------------------------+ +-------------------------------------------------+ |
| [v] Generation Prompts (4 ready)                                                                  |
|   `front.png`: [ Copy Prompt ]  Front orthographic T-pose turnaround of Bhasuraka on white...      |
+---------------------------------------------------------------------------------------------------+
```

---

## What Works Well Enough to Keep

- **Structured 20-step sidebar (`check` -> `verify`)** with plain-language *"What this step does"* boxes gives beginners a clear mental model of the pipeline order.
- **Explicit per-program *"How to save"* + `Copy path` / `Show in folder`** (especially Godot's `Project > Tools > Save shot edits` vs `Ctrl+S` warning) prevents silent loss of work.
- **Localhost token security + zero-internet runtime** keeps projects self-contained inside Chrome's `--app=` window.
- **Built-in Three.js `.glb` orbit viewer** and **live WebVTT caption overlay** (`desk.html:162-174, 243-246`) deliver immediate visual feedback without installing extra tools.
- **`verify.json` final checklist** cleanly summarizes exact pass/fail gates (`LUFS`, `true peak`, resolution, duration match, stand-in audit).

---

## What Could Not Be Checked, and Why

- **Blender, Godot, and EffectCraft full save -> re-render -> kept persistence round-trips**: I launched each external app cleanly from the Desk (`Blender 5.3.1` on `bhasuraka.glb`, `Godot 4.8` on `s02.tscn`, `EffectCraft 0.26.0` on `s02.ecproj`) and read their save instructions/desktop dialogs, but completed full manual GUI edit-save-re-render-persistence loops only in **Audacity** (`sfx_whoosh.wav`) and the **Captions page** (`captions_edit.json`) rather than authoring new 3D mesh cuts/Godot keyframes/EffectCraft layers inside those three GUI canvases.
- **FilmCraft & Shotcut timeline save-back via `editor_import.py`**: Both editors launched and displayed clean timelines (`how_it_travelled.fcproj` and `how_it_travelled.mlt`), but modifying cuts and re-importing back into `13 plan` / `14 join` was not executed to preserve the canonical story edit.
- **Generated 3D rigged models from custom pictures (`sheet3d` rebuild from `front.jpg`)**: I tested uploading `D:\tins-lms\video-sample\character-test\front.jpg` inside the isolated `empty_test` Desk's `Pictures and prompts` page, but did not trigger `models` rebuild on it, so `how_it_travelled_1080p.mp4` uses the default stand-ins (`"stand_ins": ["bhasuraka", "lion_crown", "shashaka"]`).
- **`IMAGE_EDITOR` (`Krita`/`GIMP`) button & missing-image-editor UI**: None of the 20 executed stages exposed an asset of `kind == 'image'` on its review cards, so `Edit in picture editor` was not surfaced in the UI.

---

## Supporting Proofs

Saved alongside this report in [ui-ux-proofs/](file:///C:/Users/user/work/video-lab-review-reports/ui-ux-proofs/PROOF_INDEX.md):
- [PROOF_INDEX.md](file:///C:/Users/user/work/video-lab-review-reports/ui-ux-proofs/PROOF_INDEX.md) — finding-by-finding map to screenshots and logs
- [cli-and-media-measurements.txt](file:///C:/Users/user/work/video-lab-review-reports/ui-ux-proofs/cli-and-media-measurements.txt) — `git`, SHA-256 hashes, `ffprobe`, `ffmpeg volumedetect`, and `.ecproj.lock` evidence
- `screenshots/` — 23 Review Desk and external editor screenshots
- `logs-and-state/` — copies of `desk.json`, `desk_run.log`, `verify.json`, `sfx_events.json`, `mix.report.json`, `captions_edit.json`, and `captions.srt`
