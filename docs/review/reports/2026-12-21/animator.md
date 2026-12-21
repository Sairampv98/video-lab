# Character Animator & Rigger Review: video-lab

- **Repo:** `C:\Users\user\work\video-lab-review` (detached at `16b4f80`, `origin/linux-validation`)
- **Scratch project / output:** `D:\video-review\animator\project` -> `D:\video-review\animator\out`
- **Script change (Step A3):** `s02` Lion line changed from `"Then I will fight him!"` to `"Then I will fight this rival myself!"`
- **Unit tests (Step A1):** Initially `93 tests — FAILED (1)`: `test_review.Desk.test_the_server_needs_its_key` line 276 (`404 != 200` on `/three/build/three.module.js`) because `studio/node_modules` was absent. After `npm ci` (256 packages, 0 vulnerabilities), that test **passed** (`1 test in 1.519s — OK`).
- **Final delivery:** `D:\video-review\animator\out\how_it_travelled_1080p.mp4` (`87.583333 s`, `1920x1080`, `24 fps`, `-14.0 LUFS`, `-1.0 dBTP`, **`455.6 MB` / `41.6 Mbit/s`**).
- **Repo status after review:** clean except expected `M studio/catalogue/timings.jsonl`.

---

## 0. Step A Walkthrough Log & Edit Results

> **Note on desk checks:** All 20 steps were run with `--review stop` (exit code `3` confirmed via `$LASTEXITCODE`). Review desk web UI was verified in visible Chrome (`puppeteer-core`, `headless: false`, 0 console errors), including `three.js` rendering of `bhasuraka.glb`. `STAGE_HELP` was read from `Desk.snapshot()` ([review_desk.py:67-105](file:///C:/Users/user/work/video-lab-review/studio/tools/review_desk.py#L67-L105)).

| Step | Minutes | Understood from desk help? | Problem / confusion |
|---|---:|---|---|
| 1. `check` | 0.00 (0.1s) | Yes — validates `script.json`. | 0 outputs, never stops in `--review stop` (as documented). |
| 2. `pictures` | 0.01 (0.3s) | Yes — writes prompts & `PICTURES.md`. | Reports `0 of 3 assets have their pictures` and silently proceeds to stand-ins. Repo includes committed [bhasuraka.json](file:///C:/Users/user/work/video-lab-review/studio/projects/how_it_travelled/bones/bhasuraka.json) (real-lion face spec) with no matching pictures anywhere, even in `D:\video-studio-out\projects\how_it_travelled`. |
| 3. `models` | 0.01 (0.8s) | Misleading — promises "characters get a skeleton, a jaw and blinking eyes", or plain stand-in. | Built 3 rigid sculta stand-ins (`bhasuraka.glb`, `shashaka.glb`, `lion_crown.glb`). No skin, no jaw, no eyes, no fingers, no tail, no mane. `bhasuraka.json` (7 ops) shows on the sheet but is silently unused and has **no Edit button** in the desk (`edits: []`). `shashaka` height became `0.84 m` instead of `0.7 m` (ears above `0.7 m`). `bhasuraka` top of head is `2.058 m`, not `2.1 m`. `lion_crown` is `"loose"`. Desk shows `Edit in Blender` as `ready: True`, silently routing to throwaway raw `.glb` edit (`editor: 'blender'`), not `model_edit.py`. |
| 4. `env` | 0.03 (2.0s) | Confusing / inaccurate — says "with rootcause and loverocks", though docs say loverocks is not used. | Contact sheet shows zero image/preview of terrain or well — only raw JSON keys (`ground.z[]: 65`, `objects[]: 51`). |
| 5. `vo` | 0.00 (0.1s) | Yes — collects lines for `voice`. | Contact sheet shows only `format`, `episode`, `fps: 24`, `scenes[]: 10` — no dialogue text, no speaker map. |
| 6. `voice` | 0.41 (24.4s) | Yes — Kokoro TTS + word timings. | [s02.timing.json](file:///D:/video-review/animator/out/voice/s02.timing.json) top level says `"voice": "am_michael"` despite 3 voices. **Word timings are badly uneven**: Hare's `"rival lives down there,"` (4 words) = `0.583s`, `"my king."` (2 words) = `1.710s` (`"rival"` `0.152s`, `"king."` `1.069s`). `s02.wav` peaks at `-0.1 dB` vs `-0.9/-1.0 dB` for all other scenes. |
| 7. `shots` | 0.00 (0.1s) | Yes — builds shot specs & `scenes.v1`. | Sheet shows metadata numbers only — no blocking diagram or talk-window check. [s02.shotspec.json](file:///D:/video-review/animator/out/shots/s02.shotspec.json) puts `shashaka` talk at `5.259–8.937s` (0.48s late start, 1.30s late end vs voice `4.777–7.636s`) and `bhasuraka` talk at `9.427–12.247s` (1.17s late start, 1.22s late end vs voice `8.255–11.028s`). Emits **9 redundant camera keys** with uneven time spacing (`2.132s`, `1.533s`, `2.233s`) for equal `0.072 m` Y steps. `bhasuraka__lion_crown` is parented to character root, not head. |
| 8. `godot` | 0.10 (6.2s re-run; 4.9s first) | Yes — builds Godot project & `.tscn` scenes. | Sheet and desk show raw `.tscn` text header — zero framing preview. `EditKeys` reports `0 animated objects`; clip tracks are not editable there. Correctly detected `s02.tscn changed` after camera edit. |
| 9. `render` | 0.35 (21.0s re-run; 19.2s first) | Yes — Godot Movie Maker renders `s02.mp4` (`14–16s`, `0.04–0.05 s/frame` on Radeon iGPU). | Sheet badges `s02.mp4` as **`+ sound`**, but its AAC stream is pure digital silence (`-91.0 dB`). Characters look like peg toys; arms poke sharp tan wedges through top rim of lion's red cylinder torso; original framing had a tree trunk tangent behind lion's head. |
| 10. `pages` | 4.19 (251.6s) | Yes — browser 2D scenes. | Failed initially on missing `studio/node_modules` (`puppeteer-core`); after `npm ci`, ran cleanly (`PAGES 9 filmed, CARDS 3 drawn`). **Contact sheet only displays 2 of 9 clips** (`s01`, `s10`), hiding all 5 map scenes and `s09`. Also triggers an **infinite ping-pong loop** with `vfx` (below). |
| 11. `vfx` | 1.02 (61.2s) | Yes — EffectCraft overlays. | **Infinite `--review stop` loop with `pages`**: `vfx` writes `clips.json` (input to `pages`), causing `pages` to re-run (`0.2s`), which invalidates `vfx`, repeating endlessly until forced past with `--from validate`. **Severe bug:** `s02_fx.mp4` drops its entire 3D background to **pure black** from frame `304` (`12.67s`) through the splash. `s08_fx.mp4` split screen crops both characters and half of the `Kalila` card. |
| 12. `validate` | 0.00 (0.1s) | Yes — checks scene list. | Exit 0, 0 outputs. Note: `--only validate,vfx` ran `vfx` first and aborted before `validate`. |
| 13. `plan` | 0.00 (0.2s) | Yes — computes timeline (`87.58 s`, `2102 f`, 5 blends). | Numbers only, no visual timeline strip. |
| 14. `join` | 0.72 (43.1s) | Yes — joins lossless `joined.mkv` (`1887.3 MB`). | Clean stitch; frame sheet exposes `about 570` clipped at left edge (`38.3s`) and `s08` split-screen cropping (`71.2s`). |
| 15. `sfx` | 0.01 (0.3s) | Yes — procedural cut sounds. | `2 sound(s) on 9 cut(s)` -> two `90.08s` stems (`34.6 MB`). |
| 16. `mix` | 0.13 (7.5s) | Yes — 2-pass loudnorm (`-14.0 LUFS`, `-1.0 dBTP`). | Clean sheet with waveform and loudness numbers. |
| 17. `grade` | 14.16 (849.3s) | Yes — applies `look.json` (`0.4033 s/frame`). | Long pole as documented; writes `2763.3 MB` lossless `graded.mkv`. |
| 18. `captions` | 0.00 (0.2s) | Yes — `26 cues, 6 chapters`. | Sheet only shows cues 1–2 (never our edited `s02` line). Desk `Captions` page shows solid brown blocks with **no waveform** until "Make the preview video" is clicked. |
| 19. `deliver` | 1.79 (107.2s) | Yes — writes 1080p, 720p, manifest, EDL. | **`how_it_travelled_1080p.mp4` is `455.6 MB` (`41.6 Mbit/s`)** for an 87.6s mostly static video. Sheet middle frame clips `Kalila wa Dimna - about 7` at left edge and orphans `jackals.` on line 2. |
| 20. `verify` | 0.00 (0.2s) | Yes — checks duration, resolution, audio, loudness. | Reports `"ok": true` even with `"models_from_pictures": []` and all 3 assets as `"stand_ins"`. |

**Review Desk visual check (visible Chrome via `puppeteer-core`, 0 JS errors):**
- [desk_models_3d.png](file:///D:/video-review/animator/desk_models_3d.png): `three.js` viewer renders `bhasuraka.glb` cleanly (tan arm wedge clipping through red torso clearly visible), **no animation clip playback/scrubbing** controls.
- [desk_godot.png](file:///D:/video-review/animator/desk_godot.png): shows `s02.tscn` raw text; confirms `xfade_time = 0.25`, `input_0/reset = true`, `input_1/reset = true`.
- [desk_captions.png](file:///D:/video-review/animator/desk_captions.png): confirms rewritten line #8 (`"Then I will fight this rival myself!"` at `0:20.63–0:23.40`); no waveform drawn before preview generation.

### Step A5 Edit Results

| Edit | Made | Saved | Reached the video | Kept on next run |
|---|---|---|---|---|
| **Models: Blender edit on `bhasuraka`** (`model_edit.py` — Knife mouth cut, add bone + weights, add `"moves"` in `bones\bhasuraka.json`) | **Failed (on `how_it_travelled`)**: `model_edit.py open ... bhasuraka` exited `1`: `no built model at ...\work\models\bhasuraka\rigged.glb; run the models stage first` (stand-in has no skin). Desk's `Edit in Blender` silently fell back to raw `blender` (`editor: 'blender'`). Live Blender 5.3.1 GUI (`windows-desktop` MCP) confirmed splash screen covers the viewport on launch, `rig_root` imports as an Empty (**0 bones / 0 armature**, Quaternion mode, keyframe diamond at `Z: 0.0007` frame 1) with 7 rigid meshes (`arm_l`, `arm_r`, `head`, `head_nose`, `leg_l`, `leg_r`, `torso`). | **Could not check** on `how_it_travelled` (no skinned `bhasuraka`; `models_edit` not created). *Synthetic headless Blender 5.3 test ([test_synth_blender.py](file:///D:/video-review/animator/test_synth_blender.py))*: `bmesh.ops.bisect_plane` cut 99 elems, added `ear_l` bone, assigned 15 verts (weight `1.0`), `save_post` handler wrote `edited.glb`, `rig_clips.py --moves` reported `moves 1` — **BUT** `bones.py list` falsely reported `ear_l ... moves 0 vertices` because Blender normalized `head=0.5, ear_l=0.5` and [bones.py:545](file:///C:/Users/user/work/video-lab-review/studio/tools/bones.py#L545) counts `w > 0.5`. | **Could not check** on `how_it_travelled` (no skinned `bhasuraka`; `models_edit` not created). | **Could not check** on `how_it_travelled`. |
| **Godot: move `s02` camera** (`EditKeys/Camera/K00..K08` shifted `+1.10 m` X, `-1.50 m` closer in Z) | **Worked (headless marker edit)** — Live Godot 4.8 editor GUI (`windows-desktop` MCP) visually confirmed `s02.tscn` loaded in Compatibility mode (`bhasuraka > StandIn (hidden) > Shape0`, `Model > rig_root > arm_l / arm_r / head`) and `Project > Tools` shows both **`Save shot edits (and rebuild)`** and **`Save shot edits (no rebuild)`**. Edited all 9 `K00..K08` markers via [patch_cam.py](file:///D:/video-review/animator/patch_cam.py). Note: had to edit 9 markers for a simple linear push. | **Worked (backend CLI)** — `export_edits_cli.gd` + `godot2spec.py --rebuild` exited `0`, wrote [s02.json](file:///D:/video-review/animator/project/edits/s02.json) (`EDITS s02: 1 changes`). (Menu item click via MCP missed firing `godot2spec.py`; `s02.edited.json` mtime stayed `23:43:04`.) | **Worked** — reached both `s02.mp4` (`render/sheet.jpg`) and final [how_it_travelled_1080p.mp4](file:///D:/video-review/animator/out/how_it_travelled_1080p.mp4) (`f325–f595` in [final_1080p_grid.jpg](file:///D:/video-review/animator/final_1080p_grid.jpg)). Note: closer push cropped lion's feet and put right well post behind his nose (`f540`, `00:22.50`). | **Worked** — re-running `script3d.py shots` printed `1 edits from Godot kept`; `K00` stayed `[1.15, -3.72, 1.964]` and `K08` stayed `[1.15, -3.143, 1.964]`. |

---

## Verdict

No character animator or rigger in games, TV, or 3D shorts would accept either this output or this workflow today. Even after completing all 20 stages, the sample ships rigid peg-toy stand-ins with broken prop attachment, out-of-sync talk timing, fake hash-driven lip sync, uneven camera spacing, a black-background VFX failure during the splash, an infinite `pages <-> vfx` review-stop loop, no brows/eye-direction/visemes, and a dead-end `model_edit.py` workflow on the sample character.

---

## Findings (Most Serious First)

### 1. [BLOCKER] Sample ships stand-in peg toys, deadlocking the rigging, face, and Blender-edit workflows
- **What is wrong:** Because pictures are gitignored and absent, `how_it_travelled` builds `bhasuraka`, `shashaka`, and `lion_crown` as rigid sculta primitives with no skin, no jaw, no eyes, no mouth, no hands/fingers, no feet, no tail, and no mane. Committed `bones/bhasuraka.json` is ignored. `bones.py list`, `bones.py picture --bones --jaw 1 --blink 1`, and `model_edit.py open` all exit `1`. `model_edit.py open` prints a misleading error ("run the models stage first") right after `models` finished. The desk still marks `Edit in Blender` as `ready: True`, silently routing to throwaway raw `blender` (`editor: 'blender'`), which imports 7 rigid meshes and 0 bones.
- **Evidence:**
  - [models.json](file:///D:/video-review/animator/out/models.json): `"source": "stand-in"`, `"jaw": false`, `"eyes": 0`, `"fingers": []` (same in `D:\video-studio-out\projects\how_it_travelled\models.json`).
  - `bones.py list D:\video-review\animator\out\models\bhasuraka.glb` -> exit `1`: `no skin (a rigid stand-in has no bones to edit)`.
  - `model_edit.py open ... bhasuraka` -> exit `1`: `no built model at ...\work\models\bhasuraka\rigged.glb; run the models stage first`.
  - [review_desk.py:318-327](file:///C:/Users/user/work/video-lab-review/studio/tools/review_desk.py#L318-L327): silently falls through from `model_edit` to `blender`.
  - Blender 5.3.1 import log on `bhasuraka.glb`: `arm_l`, `arm_r`, `head`, `head_nose`, `leg_l`, `leg_r`, `torso` — 0 bones.
  - [verify.json](file:///D:/video-review/animator/out/verify.json): `"ok": true` despite `"models_from_pictures": []` and all 3 assets as `"stand_ins"`.
- **Why it matters:** A creator or reviewer cannot inspect faces, weights, finger curls, or Blender hand-edits on the flagship sample, and clicking "Edit in Blender" risks losing work on the next rebuild.
- **Smallest fix (open-source):** Include one CC0 rigged biped sample (e.g., Quaternius / Mesh2Motion CC0 GLB, already approved in [VIDEO-LLM-INSTRUCTIONS.md:44](file:///C:/Users/user/work/video-lab-review/studio/VIDEO-LLM-INSTRUCTIONS.md#L44)), fix `model_edit.py:121-123` to explain the stand-in has no skin, and disable or loudly warn on raw `blender` fallback in `review_desk.py`.

### 2. [BLOCKER] Infinite `--review stop` ping-pong loop between `pages` and `vfx`
- **What is wrong:** In [job.json](file:///C:/Users/user/work/video-lab-review/studio/projects/how_it_travelled/job.json#L16-L17), `pages` lists `{out}/clips.json` as an **input** and `{out}/work/cards/cards.json` as an **output**, while `vfx` lists `{out}/work/cards/cards.json` as an **input** and `{out}/clips.json` as an **output**. Approving `vfx` immediately invalidates `pages`; re-running and approving `pages` immediately invalidates `vfx`.
- **Evidence:** After approving `vfx` (step 11), `pipeline.py run --review stop` re-ran `pages` (`0.2s`) and paused back at `pages`. Approving `pages` re-ran `vfx` (`59.5s`, even falsely reporting `changed: s02_fx.mp4 changed`) and paused back at `vfx`. Only `--from validate` escaped the loop.
- **Why it matters:** The documented `--review stop` workflow literally cannot finish `how_it_travelled` without manual CLI intervention.
- **Smallest fix (open-source):** Remove `{out}/clips.json` from `pages`'s `inputs` (or split `vfx`'s output into `clips_vfx.json` so stages form a strict DAG).

### 3. [MAJOR] `s02_fx.mp4` drops the entire 3D background to pure black during the splash
- **What is wrong:** At the end of `s02_fx.mp4`, the Godot `s02.mp4` plate disappears completely and only the white splash particles render over pure black. That black section carries straight into the final `1080p.mp4` (`f605`, `00:25.05`).
- **Evidence:**
  - [s02_fx_splash.jpg](file:///D:/video-review/animator/s02_fx_splash.jpg): frames `306–318` (`12.75–13.25s`) show splash droplets over pure black.
  - Pixel stats on `D:\video-review\animator\out\clips\s02_fx.mp4`: `f300 (12.50s): mean=96.82 max=255` -> `f304 (12.67s): mean=3.95 max=255` -> `f305: mean=3.81` -> `f306: mean=3.35`.
  - [final_1080p_grid.jpg](file:///D:/video-review/animator/final_1080p_grid.jpg) `f605 (25.21s)`: pitch black.
- **Why it matters:** Rewriting one narration line (Step A3) changed `s02.mp4`'s length while the EffectCraft footage layer kept a shorter out-point or dropped frames at the tail, destroying the scene's VFX climax.
- **Smallest fix (open-source):** Update the `auto_` footage layer's `outPoint` / duration in `tools/vfx.py` whenever the underlying clip's duration changes, and add a `blackdetect` sanity check in `verify`.

### 4. [MAJOR] Lip sync is fake (hash amplitude + regex vowels on badly interpolated word timings) with zero visemes
- **What is wrong:** Kokoro's `s02.timing.json` shows severe character-proportional distortion rather than forced alignment. On top of those timestamps, `script3d.py:face_track` drives jaw height with a SHA-1 hash of the word text and splits vowels evenly via regex `[aeiouy]+` (miscounting silent trailing `e` in `"lives"` as 2 syllables). There are no visemes, lip closures on M/B/P, rounding on O/U, brows, or eye-direction targets.
- **Evidence:**
  - [s02.timing.json:85-119](file:///D:/video-review/animator/out/voice/s02.timing.json#L85-L119): `"rival"` = `4.344–4.496s` (`0.152s` for 2 syllables), `"lives"` = `0.152s`, `"down"` = `0.127s`, `"there,"` = `0.152s`, while `"my"` = `5.237–5.878s` (`0.641s`) and `"king."` = `5.878–6.947s` (`1.069s`).
  - [script3d.py:919-920](file:///C:/Users/user/work/video-lab-review/studio/tools/script3d.py#L919-L920): `n = max(1, len(re.findall(r'[aeiouy]+', w['w'].lower())))`, `amp = 0.6 + 0.4 * (int(hashlib.sha1(...)))`.
  - [rig_clips.py:518](file:///C:/Users/user/work/video-lab-review/studio/tools/rig_clips.py#L518): `talk` clip bakes a separate 4.5 Hz sine jaw, diverging from Godot's `face_player.gd`.
- **Why it matters:** On any jaw-rigged character, speech chatters on `"rival lives down there"` and yawns for over a second on `"king."`.
- **Smallest fix (open-source):** Replace regex/hash jaw with **Rhubarb Lip Sync** (MIT, CPU CLI) reading WAV audio for real phoneme/mouth-shape timings (A–H, X), plus add blendshapes in Blender for 6–8 visemes, brows, and eye aim bones.

### 5. [MAJOR] `talk` clip timing falls far out of sync with the voice after script edits (and on stand-ins)
- **What is wrong:** `script3d.py` only replaces hardcoded `script.json` `"talks": [start, end]` fractions with actual voice timing when `info.get('face')` is truthy ([script3d.py:1146-1149](file:///C:/Users/user/work/video-lab-review/studio/tools/script3d.py#L1146-L1149)). Without face joints, it falls back to stale fractions — contradicting [VIDEO_SCRIPT.md:102](file:///C:/Users/user/work/video-lab-review/studio/templates/VIDEO_SCRIPT.md#L102).
- **Evidence:**
  - Hare voice (`head_s = 0.6`): `4.777–7.636s` (`00:04.19–00:07.15`). Actual `shashaka` `talk` track ([s02.shotspec.json:1693-1699](file:///D:/video-review/animator/out/shots/s02.shotspec.json#L1693-L1699)): `5.259–8.937s` (**0.48s late start, 1.30s late end**, still gesturing 0.68s into Lion's line).
  - Lion voice: `8.255–11.028s` (`00:08.06–00:11.01`). Actual `bhasuraka` `talk` track ([s02.shotspec.json:1675-1681](file:///D:/video-review/animator/out/shots/s02.shotspec.json#L1675-L1681)): `9.427–12.247s` (**1.17s late start, 1.22s late end**).
  - Motion diff in `s02_orig.mp4`: `lion_a` jumps `0.517` (`f226`) -> `1.272` (`f231`) -> crashes to `0.617` (`f233`) during the 0.25s cross-fade (`input_0/reset = true`, `input_1/reset = true` confirmed in `desk_godot.png`).
- **Why it matters:** Rewriting one narration line (Step A3) desyncs body acting from the voice by over a full second.
- **Smallest fix (open-source):** Compute `spoken` from `voice/<scene>.timing.json` for **all** characters regardless of `info.get('face')`, and ease `talk` in/out from `idle` instead of starting at `g = 0.5` ([rig_clips.py:486](file:///C:/Users/user/work/video-lab-review/studio/tools/rig_clips.py#L486)).

### 6. [MAJOR] Worn prop (`lion_crown`) detaches from the lion's head during animation
- **What is wrong:** [script3d.py:1160-1163](file:///C:/Users/user/work/video-lab-review/studio/tools/script3d.py#L1160-L1163) parents `"loose"` props to the character **root** (`bhasuraka`), not the `head` bone/node. When the head nods or turns, the crown stays frozen and the head slides out from under it.
- **Evidence:** [s02.shotspec.json:215-226](file:///D:/video-review/animator/out/shots/s02.shotspec.json#L215-L226) (`"parent": "bhasuraka"`). Measured in `s02_orig.mp4` ([crown_vs_head.jpg](file:///D:/video-review/animator/crown_vs_head.jpg)): `f226` -> `f258`, crown moves `+5.8 px X / -1.6 px Y` (camera push only) while nose moves `-9.5 px X / +12.6 px Y` (`dy`: `109.9 -> 124.1 px`, dark gap opens on right rim at `00:10.18`).
- **Why it matters:** Floating, sliding props immediately break silhouette integrity and believability.
- **Smallest fix (open-source):** Attach loose props via Godot `BoneAttachment3D` (skinned rigs) or parent to the `head` MeshInstance node (stand-ins).

### 7. [MAJOR] Procedural clips lack weight, arcs, contact grounding, anticipation, and believable locomotion
- **What is wrong:**
  - **Idle / Talk ([rig_clips.py:466-489](file:///C:/Users/user/work/video-lab-review/studio/tools/rig_clips.py#L466-L489)):** `arm_down()` returns identity for rigid single-part arms (`386-388`), leaving A-pose arms splayed `±25°`. `talk` forearm gesture requires `len(chain) > 1`. No weight shift, pelvis counter-tilt, or phase lag/overlap. `talk` snaps from `idle` at `g = 0.5`.
  - **Walk ([rig_clips.py:440-462](file:///C:/Users/user/work/video-lab-review/studio/tools/rig_clips.py#L440-L462)):** Vertical bob `0.018*H*cos(2p) - 0.01*H` sinks the character **into the ground by `0.028*H` (~5.9 cm on a 2.1 m lion)** and floats `0.008*H` at apex. Single half-sine knee bend (`448`) lacks double-knee contact/passing bend. Zero pelvis twist/sway, ankle roll, or IK foot lock (sliding admitted in [VIDEO_SCRIPT.md:173](file:///C:/Users/user/work/video-lab-review/studio/templates/VIDEO_SCRIPT.md#L173)). Quadruped walk (`444`) uses diagonal-pair **trot**, not a 4-beat walk.
  - **Stand-in geometry ([bhasuraka_closeup.jpg](file:///D:/video-review/animator/bhasuraka_closeup.jpg), [desk_models_3d.png](file:///D:/video-review/animator/desk_models_3d.png)):** Flat arm cylinders poke sharp tan wedges through the top rim of the red torso cylinder in every frame. No elbows, knees, hands, feet, or tail.
  - **Eye-lines:** Neither character pitches head/eyes toward the other (`shashaka` 0.7 m vs `bhasuraka` 2.1 m both stare dead level).
- **Why it matters:** Characters read as wind-up pegs with clipping shoulders, ground penetration, and zero acting intent.
- **Smallest fix (open-source):** Clamp lowest foot/heel to `y >= 0`, add double-knee bend + pelvis roll/twist + phase lag (`0.15–0.25 rad`), recess stand-in arm pivots inside rounded shoulders, and retarget CC0 mocap/authored clips (Mesh2Motion / CMU BVH in Blender).

### 8. [MAJOR] `bones.py` silently misreports Blender-assigned weights, adds floating mouth geometry on 0 cuts, and eye blink scales hardcoded local Y
- **What is wrong:**
  1. **`bones.py list` reports `0 vertices` for valid Blender-assigned bones:** Blender's glTF exporter normalizes `head=1.0, ear_l=1.0` to `0.5 / 0.5`. [bones.py:545](file:///C:/Users/user/work/video-lab-review/studio/tools/bones.py#L545) counts `int((w > 0.5).sum())`, so `ear_l` (20 vertices at weight `0.5`) printed `moves 0 vertices`.
  2. **Silent 0-vertex / 0-cut failures in `bones.py apply`:** `jaw`, `eye_l`, `eye_r` matched `0` vertices and `mouth` cut `0` triangles, yet it exited `0` and injected a **360-vertex floating dark `mouth_inside` oval** ([face_open_blink.png](file:///D:/video-review/animator/synth_rig/face_open_blink.png)).
  3. **Hardcoded local-Y eye squash:** [face_player.gd:78](file:///C:/Users/user/work/video-lab-review/studio/tools/previz2godot/godot_addon/face_player.gd#L78) and [rig_clips.py:516](file:///C:/Users/user/work/video-lab-review/studio/tools/rig_clips.py#L516) squash eyes along local Y without transforming world UP into the bone's local rest frame (unlike `jaw`), so any rotated Blender eye bone blinks diagonally.
- **Why it matters:** Humans and LLMs trusting `bones.py list` falsely conclude weight painting failed; misplaced `mouth` ops hide floating geometry; rotated eye bones deform sideways.
- **Smallest fix (open-source):** Count `w > 0.05` (or dominant weight owner) in `bones.py:545`; warn/error on `0` cuts or `0` vertices; transform world UP into eye bone local frame (or use blendshapes/eyelid bones).

### 9. [MAJOR] `"moves"` in the bone spec is too primitive to animate added bones convincingly
- **What is wrong:** [rig_clips.py:524-527](file:///C:/Users/user/work/video-lab-review/studio/tools/rig_clips.py#L524-L527) implements `"moves"` as one single-axis pure sine wave (`hold + deg * sin(2*pi*cycles*t/L + phase)`). No multi-axis combos, easing curves, spring lag, one-shot cues, or shot-level overrides. `bones/bhasuraka.json` has no Edit button in the review desk (`edits: []`).
- **Why it matters:** Secondary motion (tail, ears, mane, cape) needs asymmetric timing, damped follow-through, and beat-reactive accents.
- **Smallest fix (open-source):** Add keyframe arrays (`[[t, deg], ...]`) with easing + Godot `SpringBoneSimulator3D` (MIT, built into Godot 4.4+), and add a text Edit button for `bones/*.json` in the desk.

### 10. [MAJOR] Camera key spacing accelerates unexpectedly and forces editing 9 markers for a simple push-in
- **What is wrong:** [script3d.py:1030-1037](file:///C:/Users/user/work/video-lab-review/studio/tools/script3d.py#L1030-L1037) emits **9 camera keys** for `s02`'s static `two_shot`, then stretches `t[0]` and `t[-1]` to handle bounds (`0.0` and `13.56`) while keeping equal `0.072 m` Y steps. Speed jumps from `0.034 m/s` (`K00->K01`, `2.132s`) to `0.047 m/s` (`K01..K07`, `1.533s`, **+39%**) then drops to `0.032 m/s` (`K07->K08`, `2.233s`).
- **Evidence:** [s02.shotspec.json:21-156](file:///D:/video-review/animator/out/shots/s02.shotspec.json#L21-L156); measured `Bg_tree` motion diff in `s02_orig.mp4` (`0.097` -> `0.167` -> `0.132`).
- **Why it matters:** Unintentional speed surging looks amateurish, and 9 redundant markers slow down Godot camera blocking.
- **Smallest fix (open-source):** Emit `2` keys when subjects do not translate, and compute `d` from `t / total` (or explicit easing).

### 11. [MINOR] Composition, layout, caption, bitrate, and review-sheet defects across the delivered video
- **What is wrong:**
  - `s08` split screen ([final_1080p_grid.jpg](file:///D:/video-review/animator/final_1080p_grid.jpg) `f1660`, `f1710`): center-crops both panels, removing **both** characters from the left panel and half the `Kalila` card from the right; burned-in caption `"The same trick."` overlaps the `"Same story. New lands."` card.
  - Map labels clipped off left edge: `about 570` (`join/sheet.jpg` `38.3s`) and `Kalila wa Dimna - about 7` (`deliver/sheet.jpg`); caption orphans `jackals.` on line 2.
  - `how_it_travelled_1080p.mp4` is **`455.6 MB` (`41.6 Mbit/s`)** for 87.6s of mostly static video.
  - `render/sheet.jpg` badges silent `s02.mp4` (`-91.0 dB`) as **`+ sound`**.
  - `pages/sheet.jpg` displays only **2 of 9** filmed pages (`s01`, `s10`).
  - `env`, `vo`, `shots`, `godot` sheets have zero visual previews; `STAGE_HELP['env']` falsely names `loverocks`; `s02.timing.json:2` lists `"voice": "am_michael"` on a 3-voice scene; `shashaka` stand-in is `0.84 m` instead of `0.7 m`.
  - Desk 3D viewer has no animation clip playback/scrubbing; `Captions` page shows solid brown boxes with no waveform until "Make the preview video" is clicked; `--only validate,vfx` ran `vfx` before `validate` and aborted.
- **Smallest fix (open-source):** Reframe/scale split-screen panels to fit full frame; clamp map label screen margins; check CRF/preset in `deliver.py` (target ~8–12 Mbit/s for 1080p24); check `volumedetect` > `-60 dB` for `+ sound`; add `clips/*.mp4` to `pages` `review_files`; add a tiny clip selector/play button to `desk.html`'s `three.js` viewer.

---

## Performance Direction: What's Needed Next & Godot vs Blender

To direct a performance shot by shot, an animator needs:
1. **Real rigs + facial blendshapes:** Biped/quadruped rigs with elbows, knees, ankles, clavicles, tail chains, eye aim bones, and shape keys (visemes A–H/X, brows, blink/squint, smile/scowl/surprise).
2. **Blocking -> spline workflow:** Shot-level keyframe curves (stepped/tangent/bezier), graph editor, ghosting, live audio waveform scrubbing next to keys, IK/FK limb locking (feet planted, hands locked to props).
3. **One-shot performance cues:** Beat-triggered gestures (point, recoil, bow, laugh, gasp) layered over base idle/walk, plus head/eye look-at constraints.
4. **Rhubarb Lip Sync + real forced alignment** driving editable viseme curves.

**Where to do it — Blender, not Godot:**
- **Blender** should be the **performance and rigging tool** (pose library, Action/NLA strips, Graph Editor, Dope Sheet, IK/FK rigs, Rigify, shape keys, Timeline audio scrubbing). Exporting baked `.glb` actions per shot gives exact playback in Godot.
- **Godot** should stay the **layout, lighting, camera assembly, and fast Movie Maker renderer** (`14–16s` for 325 1080p frames on Radeon iGPU), plus procedural secondary physics (`SpringBoneSimulator3D`) and camera framing via `EditKeys` -> `godot2spec.py`.

---

## What Works Well Enough to Keep

- **Godot `EditKeys` -> `godot2spec.py` two-way persistence:** Our camera move wrote [s02.json](file:///D:/video-review/animator/project/edits/s02.json), reached final `how_it_travelled_1080p.mp4`, and survived regenerating `shots` and `godot` (`1 edits from Godot kept`).
- **Godot Compatibility render speed:** `325` frames at `1920x1080` in `14–16 s` (`0.04–0.05 s/frame`) on Radeon iGPU.
- **All-20-stage determinism, `mix` loudness (`-14.0 LUFS` / `-1.0 dBTP`), and `review_desk.py` UI:** `desk` serves cleanly with 0 JS errors and a working `three.js` viewer once `npm ci` runs.
- **Blender `model_edit.py` `save_post` handler (synthetic Blender 5.3):** `bone_heuristic="BLENDER"` preserved `jaw`/`eye_l`/`eye_r` `face` extras and identity orientations, writing `edited.glb` on save.
- **`rig_clips.py` compacting on re-run:** Rewriting clips drops stale buffer views/accessors cleanly.

---

## Update: Real `sheet3d` Lion (`bhasuraka`) & Requested Gemini Loopback Check

After the user supplied `D:\tins-lms\video-sample\character-test` (`narsimha\*.jpg` + `cyclops\crown\*.jpg`), `bhasuraka` and `lion_crown` were rebuilt with real `sheet3d` (`30.0 s` and `8.0 s`), rendered in `s02.mp4` (`16 s` for 325 1080p frames, `0.05 s/frame`), edited in headless Blender 5.3.1, and verified with `"moves"` + `script3d.py models`.

### Real Rig, Face, Hand, and Edit Findings (`bhasuraka`, `224,111 verts`, `53 -> 54 bones`)

1. **[MAJOR] Double mouth + floating whisker/lip shards ([real_bhasuraka_face_open_blink.png](file:///D:/video-review/animator/real_bhasuraka_face_open_blink.png), [real_lion_blink.jpg](file:///D:/video-review/animator/real_lion_blink.jpg)):** Committed [bhasuraka.json](file:///C:/Users/user/work/video-lab-review/studio/projects/how_it_travelled/bones/bhasuraka.json) cuts `y = 1.7331` (~1.8 cm above the real dark mouth line `~1.715`). When `--jaw 1` opens (and in `s02.mp4` at `f200` `00:08.08` and `f250` `00:10.10`), a jagged dark triangle hole opens **above** the still-closed painted mouth crease, leaving floating stretched shards across the muzzle. No teeth or tongue.
2. **[MAJOR] Torn forearm skin ribbon & rubber-glove hand ([real_lion_hand.jpg](file:///D:/video-review/animator/real_lion_hand.jpg), `f220` `00:09.04`):** A detached strip of forearm skin hangs straight down off the right wrist; harsh flat-orange hand texture clashes against pale furry forearm; white untextured patch sits on the outer knuckle/ring finger; palm is a stiff paddle with tiny sausage fingers, minimal curl, and no thumb opposition or wrist roll. Left arm hangs rigid and clips flank/thigh fur.
3. **[MAJOR] Zero-weight torso/neck/clavicle bones & asymmetric eyes (`bones.py list`):** On the real lion, `spine_2` (`0` verts), `neck` (`0` verts), `clavicle_l` (`0` verts), and `clavicle_r` (`0` verts) move **no vertices directly** — all `50,972` torso/chest verts belong to `spine_1`. `eye_l` (`253` verts, `x=0.1946`) vs `eye_r` (`132` verts, `x=0.1687`) differ by `2.6 cm` depth and nearly `2x` vertex count. (Blink itself reads cleanly as a closed eye from 3/4 view at `f195`, `real_lion_blink.jpg` — credit where due.)
4. **[MAJOR] `bones.py list` hides 91.5% of Blender-assigned `ear_l` weights (confirmed on real lion):** In `run_real_blender_edit.py` (Blender 5.3.1), `bisect_plane` cut `1,636` mouth elems (`224,111 -> 224,931` verts), added `ear_l` (`54` bones), and assigned **`2,841`** vertices at weight `1.0`. `bones.py list` printed **`ear_l ... moves 241 vertices`** — hiding **2,600 verts** because Blender normalized `head=1.0, ear_l=1.0` to `0.5/0.5` and [bones.py:545](file:///C:/Users/user/work/video-lab-review/studio/tools/bones.py#L545) checks `w > 0.5`.
5. **[MAJOR] Hard horizontal mane seam & dead acting stare ([real_s02_head_grid.jpg](file:///D:/video-review/animator/real_s02_head_grid.jpg)):** Sharp flat shading/geometry cutoff slices horizontally across the chest mane in all frames (`f0–f265`). Zero brows, squint, nostril flare, or eye direction — calm drowsy stare while shouting `"Then I will fight this rival myself!"`.
6. **[CONFIRMED WORKING] Real Step A5 `model_edit.py` + `"moves"` + `lion_crown` attachment:** `script3d.py models` printed `MODEL bhasuraka: hand edit bhasuraka.glb (the bone spec is already in it)`, `ATTACH lion_crown -> bhasuraka (head)` (crown stays welded to head during nods!), and `CLIPS bhasuraka__clips.glb: ... fingers lr, jaw yes, eyes 2, moves 1` — verified `ear_l` channel exists in **all 7 clips** (`idle`, `walk_slow`, `walk`, `walk_fast`, `talk`, `point`, `blink`). Review desk button correctly switched to `editor: 'model_edit'`.
7. **[SIDE-BY-SIDE PROOF] `talk` desync bug:** In the same `s02.shotspec.json`, `bhasuraka` (`face` track YES) ran `talk` at `7.795–10.665 s`, matching Lion's voice, while stand-in `shashaka` (`face` track NO) stayed on stale `5.259–8.937 s` (**overlapping Lion speaking by `1.14 s`**).

### Requested 5 s Loopback Gemini Audio Check (`gemini-helium`)

Ran in isolated scratch venv (`D:\video-review\animator\audio_venv` with `google-genai`, `soundcard`, `soundfile`; `video-lab\.venv` kept untouched) via [audio_check.py](file:///D:/video-review/animator/audio_check.py), playing `s02.wav` over `Speakers (Realtek(R) Audio)` (`48 kHz`, `peak=0.3274`, `rms=0.0392`; Windows Media Foundation emitted `SoundcardRuntimeWarning: data discontinuity in recording`). Both `D:\video-review\animator\temp_listen.wav` and remote File API upload `files/49c7p5m5xj2j` were deleted immediately afterward.

- **`gemini-helium` summary:** No audible clipping, harmonic distortion, or clicks/pops; virtually dead-silent noise floor. **Primary issue:** severe speaker balance, tonal, and performance mismatch — polished close-mic baritone male narrator (`00:00.00–00:03.20`) vs noticeably quieter, softer, heavily breathy/whispered female Hare (`00:03.65–00:04.40`, whisper so soft Gemini transcribed `"Your rival"` as `"You're right"`), separated by complete dead silence (`00:03.20–00:03.65`) with tight head/tail trims.

---

### Real `shashaka` (Hare) Build — Total `sheet3d` Visual-Hull Collapse (`308,463 tris`, `15.1 MB`)

Built from the clean, symmetrical studio turnaround sheets added at `D:\tins-lms\video-sample\character-test\cyclops\hare\` (`27.3 s`, **all 3 assets now built from pictures, 0 stand-ins**, totaling **`1,378,332 triangles` / `70.4 MB`** across `bhasuraka.glb` `817,313 tris / 41.9 MB`, `shashaka.glb` `308,463 tris / 15.1 MB`, `lion_crown.glb` `252,556 tris / 13.4 MB`):

1. **[BLOCKER] `sheet3d` destroyed `shashaka` into a hollow, headless needle-spike ([models/sheet.jpg](file:///D:/video-review/animator/out/review/models/sheet.jpg), [real_hare_s02_zoom.jpg](file:///D:/video-review/animator/real_hare_s02_zoom.jpg)):** Despite clean input sheets (`front.jpg`, `left.jpg`), the torso collapsed into thin hollow struts, the head disappeared leaving a detached floating half-muzzle chunk, and one ear collapsed into a vertical needle spike.
2. **[BLOCKER] Silent face-detection failure in `bones.py face` ([shashaka.json](file:///D:/video-review/animator/project/bones/shashaka.json), [shashaka_face_open_blink.png](file:///D:/video-review/animator/shashaka_face_open_blink.png)):** Both eyes returned **`"score": -1.0`** — placed at `z = ±0.1097` (**22 cm apart, outside the 9.4 cm head, in empty black space, `0` vertices**). `jaw` was clamped to **`"open_deg": 45.0`** and placed (with the brown `mouth_inside` blob) **on top of the tip of the ear spike** at `y = 0.6443` — visibly flapping as a black dot on top of the spike in `s02.mp4` (`real_hare_s02_zoom.jpg`). `sheet3d`, `bones.py`, and `script3d.py` all exited `0` with no warning.
3. **[MAJOR] Extreme triangle / file-size bloat:** `817k` tris (`bhasuraka`), `308k` tris (`shashaka`), and **`253k` tris for a 20 cm crown prop** (`lion_crown.glb`, `13.4 MB`) — `70.4 MB` total for 3 assets.
4. **[MINOR] Stale log tail in `models/sheet.jpg`:** Rebuilding the review sheet (`pipeline.py review --stage models`) kept `"last lines of the tool": MODELS 0 built from pictures, 3 stand-ins` from the very first run, contradicting the sheet's own `models.json` panel (`source: pictures`).
5. **Smallest fix (open-source):** Reject/warn in `bones.py face` when `score < 0` or eyes fall outside mesh bounds / `0` vertices; add a mesh sanity gate (bounding-box fill / connected-components / ear-head volume ratio) after `sheet3d`; add optional Blender/meshoptimizer decimation in `models` (e.g., target 20–50k tris hero, 5k prop); refresh saved log tail or omit it on `pipeline.py review`.

---

## Audio Listening Review (Native Audio Inspection)

Listened directly to [s02.wav](file:///D:/video-review/animator/out/voice/s02.wav) and [mix_full.mp3](file:///D:/video-review/animator/mix_full.mp3) (encoded from `mix.wav`, 87.6 s) via built-in `read_file` audio support — no external upload and no `pip install` into the pinned venv (`google-genai` and `soundcard` are not installed in `video-lab\.venv` or `C:\Python315\python.exe`).

- **Voice quality & artifacts:** Narration (`am_michael`) is clean and clear across the whole 87.6 s video; no obvious digital clipping, crackle, pops, or distortion on speech.
- **Performance mismatch for animation (`s02`):**
  - `Hare` (`af_nicole`, `00:17–00:20` in `mix.wav` / `00:04.2–00:07.0` in `s02.wav`): breathy, intimate **near-whisper** with a long dramatic pause before `"lives"` and drawn-out `"my king."` Listening confirms actual speech hits `"Your rival"` (`~4.2–5.0s`), `"lives down there"` (`~5.0–5.8s`), `"my king."` (`~6.1–7.0s`), proving `s02.timing.json` (`"rival lives down there"` stuffed into `4.344–4.927s`) is badly misaligned against the real audio.
  - `Lion` (`am_onyx`, `00:20–00:23` in `mix.wav` / `00:07.6–00:10.4` in `s02.wav`): **flat, mild, conversational** delivery on `"Then I will fight this rival myself!"` — zero roar, menace, or exclamation energy for an animator to act against.
- **SFX / balance:** Harsh white-noise **whoosh** bursts at `00:24–00:25` right after Lion's pause before `"Then the book did something remarkable"`. Clean low-end **boom** at `01:26–01:27` after ~3 s of dead silence (`01:23–01:26`), cutting off slightly tight. Between lines there is **total dead silence** (no music bed, no ambient forest tone, no well-splash SFX at `s02`).

---

## What Could Not Be Checked, and Why

1. **Original `how_it_travelled` hare/crown pictures:** `D:\tins-lms\video-sample\character-test` supplied `narsimha` (lion), `cyclops\crown` (reused for `lion_crown`), and `cyclops\hare` (tested for `shashaka`, which collapsed in `sheet3d`).
2. **Triggering `godot2spec.py` directly from Godot's `Save shot edits (no rebuild)` click & interactive mouse edits inside Blender 5.3.1:** Live Blender 5.3.1 and Godot 4.8 GUIs were visually inspected via `windows-desktop` MCP. The MCP click on `Save shot edits (no rebuild)` did not trigger `s02.edited.json` rewrite (mtime stayed `23:43:04`); backend round-trip was verified via `export_edits_cli.gd` + `godot2spec.py`. Real `bhasuraka` Blender edit (`bisect_plane`, `ear_l`, weights, `save_post`, `"moves"`) was executed headlessly in Blender 5.3.1.
3. **Human headphone pass:** Automated audio listening ran via both built-in `read_file` (`s02.wav`, `mix_full.mp3`) and the requested `gemini-helium` 5 s loopback check (`temp_listen.wav` + remote upload deleted).
4. **Walk, `point`, and quadruped clips visually in `s02.mp4`:** `s02` has no `move_to`, no `point` cue, and two bipeds only. Walk/quad/point defects come from `rig_clips.py` and `models.json`.
