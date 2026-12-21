# video-lab Review — Re-Recording Mixer for Online Video

## 0. Step A Walkthrough Log & Edit Check

Walkthrough executed on a scratch copy at `D:/video-review/mixing-engineer/project` (`out` = `D:/video-review/mixing-engineer/out`), with `s02` narrator text rewritten in `script.json` (`"In one famous fable, a clever hare leads a proud lion to a deep well."`). Timings below are exact recorded wall durations from `D:\video-review\mixing-engineer\out\review\desk_run.log`.

| Step | Minutes | Understood? | Problem |
|---|---:|---|---|
| 1. `check` | 0.00 (0.1s) | Checks `script.json` schema and asset references. | Never validates `mix.json` or `sound_edits/`, letting invalid audio configs pass silently until `mix`. |
| 2. `pictures` | 0.00 (0.2s) | Writes image generation prompts (`PICTURES.md`, `pictures/*.md`). | Clear enough; sample runs with geometric stand-ins because no rendered character sheets exist. |
| 3. `models` | 0.01 (0.7s) | Generates `.glb` character/prop rigs (`models.json`, `models/*.glb`). | Clean for visual geometry; irrelevant to audio. |
| 4. `env` | 0.04 (2.1s) | Builds 3D environment config (`env/old_well/env.json`). | No acoustic/room metadata (e.g., open forest vs. stone well vs. indoor room) is passed forward to `mix`. |
| 5. `vo` | 0.00 (0.2s) | Extracts scene lines into `how_it_travelled.vo.json`. | Drops scene acoustic context and carries no emotion, accent, or pronunciation override fields for dialogue lines. |
| 6. `voice` | 0.42 (25.0s) | Generates 24 kHz mono Kokoro TTS (`voice/*.wav`, `*.timing.json`) and exposes `Edit in Audacity` (`sound_edits/voice_<scene>.wav`). | Pronounces "hare" as "hair" (`s01`, `s02`); `af_nicole` is breathy and sibilant; editing duration in Audacity fails to propagate back to `shots` or `captions`. |
| 7. `shots` | 0.00 (0.1s) | Plans 3D camera shots against `{out}/voice/*.wav` lengths. | Reads only `{out}/voice/*.wav`, ignoring `sound_edits/voice_*.wav` timing edits. |
| 8. `godot` | 0.09 (5.6s) | Builds Godot `.tscn` scenes from shot specs. | None for audio; built cleanly. |
| 9. `render` | 0.34 (20.5s) | Renders 3D clips (`s02.mp4`, `s08.mp4`). | Clean CPU render; outputs silent video clips. |
| 10. `pages` | 0.00 (0.1s) | Renders 2D map/card pages (`clips/s01.mp4`..`s10.mp4`, `cards.json`). | **Circular dependency bug (`job.json:16-17`):** inputs `{out}/clips.json` written by `vfx`, creating a mutual invalidation loop under `--review stop`. |
| 11. `vfx` | 1.09 (65.5s) | Composites EffectCraft overlays (`s02_fx.mp4`, `s05_fx.mp4`, `s08_fx.mp4`) and writes `clips.json`. | Triggers the `pages <-> vfx` infinite re-run cycle in `--review stop` mode. |
| 12. `validate` | 0.00 (0.1s) | Validates `how_it_travelled.scenes.v1.json`. | Clean pass; performs no audio sanity checks. |
| 13. `plan` | 0.00 (0.2s) | Schedules transitions and J/L voice leads/trails in `timeline.json`. | Locks outro `fadeblack` and SFX cut cues strictly to frame counts with zero audio tail padding after the final boom. |
| 14. `join` | 0.78 (47.0s) | Assembles visual clips and transitions into `joined.mkv`. | Produces picture-only MKV; zero audio sync preview until `mix`. |
| 15. `sfx` | 0.01 (0.4s) | Synthesizes procedural numpy SFX stems (`sfx_whoosh.wav`, `sfx_boom.wav`, `sfx_events.json`). | Only 2 sparse transition sounds across 88s; outro boom hits after `2.45s` of dead silence and gets clipped cleanly short at `88.05s`. |
| 16. `mix` | 0.13 (7.7s) | Mixes voices, optional music, and SFX stems, compresses voice bus, normalizes to `-14 LUFS`, writes `mix.wav` + `mix.report.json`. | `sfx_db` and `music_db` in `mix.json` do nothing; documented `stem_db` dict crashes `script3d.py`; `job.json:22` omits `mix.json`, `sound_edits/`, and `sfx/*.wav` so CLI `--from mix` skips edits; outputs `88.05s` WAV (`75 ms` short of picture); exports no stems. |
| 17. `grade` | 15.23 (914.0s) | Applies CPU film/color LUT grade (`joined.mkv` + `look.json` -> `graded.mkv`). | Slowest step (~15 min CPU); audio-unrelated but blocks final check cleanly after first pass. |
| 18. `captions` | 0.00 (0.2s) | Builds `.ass`/`.srt`/`.vtt` subtitles from `voice/*.timing.json`. | Reads original `voice/*.timing.json`; ignores any timing shift made in `sound_edits/voice_*.wav`. |
| 19. `deliver` | 2.23 (133.9s) | Encodes 1080p/720p MP4s with `aac -b:a 192k`, manifest, contact sheet, CMX3600 EDL. | AAC encode overshoots YouTube true-peak ceiling (`-0.9 dBFS` TP); actual AAC stream bitrate is `144.3 kb/s`; EDL is video-only (`V`), containing zero audio tracks. |
| 20. `verify` | 0.01 (0.4s) | Checks output resolution, duration, and `mix.report.json`. | False pass (`ok: true`): never measures actual `ebur128` loudness/true-peak on the delivered MP4s and ignores the `75 ms` audio-shorter-than-video mismatch. |

### Step A5 Edit Results (`mix.json` + Audacity `sound_edits/voice_s02.wav`)

- **`mix.json` (`{"music_db": -22, "sfx_db": -10}`):**
  - **Made:** Yes — created `D:\video-review\mixing-engineer\project\mix.json` with `{"music_db": -22, "sfx_db": -10}`.
  - **Saved:** Yes — persisted cleanly in the scratch project root.
  - **Reached the video:** **Failed (silent no-op).** Re-running `mix` had no effect: `how_it_travelled` has no music track (`music_db` had nothing to scale), and `script3d.py:1362-1363` passes procedural `sfx_*.wav` via `--stems` rather than `--sfx`, leaving `--stem_db 0` untouched (`mix.py:97`).
  - **Kept on the next run:** **Partial / Broken auto-trigger.** `mix.json` stayed on disk and `--from mix --force` preserved it (identical `out/mix.wav` SHA256 `E1BB7FB970B105F9588D80B1B76374AA74C7B4439AC39012B8B2428512AE636B`), **but** running `pipeline.py run D:\video-review\mixing-engineer\project\job.json --from mix --only mix` after touching `mix.json` printed `[16/20] mix: skipped (outputs up to date)` because `job.json:22` excludes `mix.json` from `inputs`.
- **Audacity voice edit (`sound_edits/voice_s02.wav`, `-6.0 dB` Amplify):**
  - **Made:** Yes — opened `6 voice -> s02.wav` via the review desk `Edit in Audacity` button (creating `sound_edits\voice_s02.wav`), applied `Effect -> Volume and Compression -> Amplify (-6.0 dB)` across the full `11.713s` clip, and confirmed real playback through VB-Audio Virtual Cable (`Playing`, `Playback Meter Active`).
  - **Saved:** **Worked with GUI friction.** Audacity 3.x defaulted `Ctrl+Shift+E` to the "Share to audio.com" prompt and pointed `Folder:` at `C:\Users\user\Documents\Audacity` instead of `D:\video-review\mixing-engineer\project\sound_edits`. After manually redirecting the path to `D:\video-review\mixing-engineer\project\sound_edits\voice_s02.wav` (24 kHz mono WAV) and overwriting, desk status updated to `SAVED`.
  - **Reached the video:** **Partial (fought by auto-mastering).** Desk `Run on / re-render` copied `sound_edits\voice_s02.wav` into `work\mix_voice\s02.wav` (`mix.report.json` pass-1 `input_i` measured `-23.81 LUFS`), **but** `mix.py` global voice `acompressor` + dynamic `loudnorm` pulled `s02` back up: inside `how_it_travelled_1080p.mp4`, `s02` (`-15.9 LUFS` / `-20.097 dB RMS`) sits only `1.8 LU` (`1.79 dB RMS`) below `s01` (`-14.1 LUFS` / `-18.307 dB RMS`) rather than `-6.0 dB`.
  - **Kept on the next run:** **Partial / Broken auto-trigger.** `sound_edits\voice_s02.wav` remained intact and `--from mix --force` re-used it identically, **but** CLI `--from mix` without `--force` skips `mix` when `sound_edits/voice_*.wav` is modified directly because `job.json:22` excludes `sound_edits/` from `inputs`.

### Audio Measurements (`ffmpeg` `ebur128=peak=true` and `astats`)

| Asset / Window | Duration (s) | Integrated (`I`) | `LRA` | True Peak (`ebur128`) | Sample Peak (`astats`) | RMS Level (`astats`) | RMS Peak (`astats`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `out/voice/s02.wav` (orig TTS) | 11.713 | — | — | — | -1.012 dB | -20.194 dB | -10.688 dB |
| `sound_edits/voice_s02.wav` (`-6 dB`) | 11.713 | -25.1 LUFS | 3.8 LU | -6.9 dBFS | -7.012 dB | -26.194 dB | -16.688 dB |
| `s02` Narrator (`am_michael`, orig) | 4.779 | -18.8 LUFS | 1.8 LU | -0.9 dBFS | -1.012 dB | -18.761 dB | -10.688 dB |
| `s02` Hare (`af_nicole`, orig) | 2.859 | -19.2 LUFS | 0.0 LU | -1.6 dBFS | -1.856 dB | -20.098 dB | -13.573 dB |
| `s02` Lion (`am_onyx`, orig) | 1.856 | -18.1 LUFS | 0.0 LU | -3.6 dBFS | -3.589 dB | -19.569 dB | -13.182 dB |
| `out/sfx/sfx_whoosh.wav` | 90.625 | -28.6 LUFS | 7.1 LU | -17.0 dBFS | -17.012 dB | -54.797 dB | -29.195 dB |
| `out/sfx/sfx_boom.wav` | 90.625 | -28.4 LUFS | 6.4 LU | -17.0 dBFS | -17.012 dB | -46.513 dB | -21.862 dB |
| `out/mix.wav` (48kHz stereo PCM) | 88.050 | -13.9 LUFS | 6.5 LU | -1.0 dBFS | -0.999 dB | -18.546 dB | -9.521 dB |
| `how_it_travelled_1080p.mp4` (AAC) | 88.050 (vid 88.125) | -14.0 LUFS | 6.5 LU | **-0.9 dBFS** | -0.972 dB | -18.560 dB | -9.521 dB |
| `how_it_travelled_720p.mp4` (AAC) | 88.050 (vid 88.125) | -14.0 LUFS | 6.5 LU | **-0.9 dBFS** | -0.972 dB | -18.560 dB | -9.521 dB |
| MP4 `s01` (`0.00–13.33s`) | 13.333 | -14.1 LUFS | 3.4 LU | -1.0 dBFS | -1.001 dB | -18.307 dB | -11.259 dB |
| MP4 `s02` (`13.33–26.12s`, post `-6 dB`) | 12.792 | -15.9 LUFS | 2.5 LU | -1.2 dBFS | -1.266 dB | -20.097 dB | -12.725 dB |
| MP4 `s03` (`26.12–31.79s`) | 5.667 | -12.7 LUFS | 4.9 LU | **-0.9 dBFS** | -0.992 dB | -18.241 dB | -9.746 dB |
| MP4 `s04` (`31.79–39.92s`) | 8.125 | -13.1 LUFS | 4.9 LU | **-0.9 dBFS** | -1.011 dB | -17.653 dB | -11.528 dB |

---

## Verdict

No — a professional re-recording mixer cannot accept either the delivered audio or this mixing workflow today. The tool chain silently breaks its own `mix.json` level controls and CLI dependency tracking, fights manual level edits with dynamic auto-leveling, provides no stems/EQ/reverb/automation/audio-EDL, and stamps `"ok": true` on an AAC encode that overshoots `-1.0 dBTP` and stops `75 ms` before picture ends.

---

## Findings (Most Serious First)

### 1. Dynamic Mastering Erases Hand-Mix Levels, Truncates Audio at 88.05s, and Overshoots `-1.0 dBTP` on Final AAC
- **Severity:** `blocker`
- **What is wrong:**
  1. `mix.py` pushes the entire voice bus through a fixed compressor (`threshold=-20dB:ratio=3`) and runs `loudnorm=linear=true` which silently falls back to `normalization_type: "dynamic"`, partially erasing manual per-scene level edits.
  2. `deliver.py` encodes lossy AAC straight from `-1.0 dBFS` `mix.wav` with zero inter-sample ceiling headroom, producing `-0.9 dBFS` true peak (`>-1.0 dBTP`) in both `1080p` and `720p` MP4s (`-b:a 192k` also yields only `144.3 kb/s` via FFmpeg's native AAC encoder), while `verify.py` reports `ok: true` because it only checks `mix.report.json`.
  3. `out/mix.wav` is `88.050s` (`4,226,400` samples) instead of `timeline.json`'s `88.125s` (`4,230,000` samples), leaving `75 ms` of silent video at the end and cutting off the outro `boom`.
- **Evidence:**
  - `studio/tools/mix.py:77,140-153` (`acompressor` before `[v]` + `linear=true`); `D:/video-review/mixing-engineer/out/mix.report.json:11-22` (`"passes": 2`, `"normalization_type": "dynamic"`, `"output_i": "-13.86"`, `"output_tp": "-1.00"`).
  - Measured `sound_edits/voice_s02.wav` (`-7.012 dB` Peak, `-26.194 dB` RMS vs `-1.012 dB` / `-20.194 dB` original = `-6.000 dB` exact cut), yet in `how_it_travelled_1080p.mp4`, `s02` (`-15.9 LUFS` / `-20.097 dB RMS`) sits only `1.8 LU` below `s01` (`-14.1 LUFS` / `-18.307 dB RMS`) — `4.2 dB` of the creative cut was eaten by `acompressor` + dynamic `loudnorm`.
  - `studio/tools/deliver.py:102` (`-c:a aac -b:a 192k`); `ebur128` on `how_it_travelled_1080p.mp4` and `_720p.mp4` prints `Peak: -0.9 dBFS`, `Peak level dB: -0.971896`, `audio bit_rate: 144300`; `studio/tools/script3d.py:1396` & `D:/video-review/mixing-engineer/out/verify.json:7,15` (`"mix_loudness_ok": true`, `"true_peak_dbtp": -1.0`).
  - `ffprobe` duration: `mix.wav` = `88.050000` s vs `timeline.json:8` `"total_s": 88.125` and `1080p.mp4` video stream = `88.125` s.
- **Why it matters:** A mixer's balance decisions get undone automatically by the master bus, YouTube / broadcast QC flags `-0.9 dBTP` inter-sample overs, and the last `75 ms` of the video goes dead while truncating the ending boom.
- **Smallest fix (open-source):** Target `-1.5` to `-2.0 dBTP` headroom in `mix.py` (`TARGET['TP'] = -1.5`), use true linear gain (`volume=<offset>dB`) paired with a gentle `alimiter` when dynamic `loudnorm` would crush a user's `sound_edits/`, pad `mix.wav` after `loudnorm` (`apad=whole_dur=tl['total_s']`) so audio matches `88.125s`, encode with `libfdk_aac` or `-b:a 256k` native `aac`, and make `cmd_verify` run `ffmpeg -af ebur128=peak=true` directly on the delivered `_1080p.mp4`.

### 2. `mix.json` Controls Silently Fail (`sfx_db`, `music_db`), Documented `stem_db` Syntax Crashes, and CLI Skips Mix Edits
- **Severity:** `blocker`
- **What is wrong:**
  1. Writing `{"music_db": -22, "sfx_db": -10}` in `mix.json` silently produces zero change: `script3d.py` passes procedural SFX as `--stems` instead of `--sfx`, so `--sfx_db` never applies to them (`--stem_db` defaults to `0`), and `how_it_travelled` passes no `--music` at all.
  2. Following `VIDEO_SCRIPT.md:37`'s own documented example (`"stem_db": {"sfx_whoosh.wav": -12}`) crashes `cmd_mix` because `script3d.py` blindly calls `float(v)` on every value.
  3. `job.json` omits `mix.json`, `sound_edits/`, and `out/sfx/*.wav` from `mix`'s `inputs`, so running `pipeline.py run ... --from mix` from CLI skips `mix` unless `--force` or the desk UI's hidden `rerun` flag is set.
- **Evidence:**
  - `studio/templates/VIDEO_SCRIPT.md:37`: `projects/<id>/mix.json: {"music_db": -20, "sfx_db": -9, "stem_db": {"sfx_whoosh.wav": -12}}`.
  - `studio/tools/script3d.py:1345,1362-1368`: collects `sfx_*.wav` into `stems` (`cmd += ['--stems', ...]`), passes no `--music`, and loops `if k in ('music_db', 'sfx_db', 'stem_db'): cmd += [f'--{k}', str(float(v))]`. Verified live in `D:/video-review/mixing-engineer/scratch_tests/stem_dict_proj`: running `script3d.py mix` with the exact `VIDEO_SCRIPT.md:37` `mix.json` crashed with `TypeError: float() argument must be a string or a real number, not 'dict'` (`EXIT=1`). Saving `mix.json` with UTF-8 BOM (Windows PowerShell 5.1 default) also crashed `script3d.py:95` (`jload`) with `json.decoder.JSONDecodeError: Unexpected UTF-8 BOM (decode using utf-8-sig): line 1 column 1 (char 0)` (`EXIT=1`).
  - `studio/tools/mix.py:93,97`: `--sfx_db` applies only to `--sfx` items; `--stems` uses `--stem_db` (`0` default).
  - `D:/video-review/mixing-engineer/project/job.json:22`: `"inputs": ["{out}/timeline.json", "{out}/voice/*.wav"]`. Running `PY -I tools\pipeline.py run D:\video-review\mixing-engineer\project\job.json --from mix --only mix` after touching `mix.json` outputs `[16/20] mix: skipped (outputs up to date)`.
- **Why it matters:** Every knob documented to the creator and mixer in `mix.json` either does nothing or throws a `TypeError`, and CLI re-renders after hand sound/mix edits silently ship stale audio.
- **Smallest fix (open-source):** Pass `{out}/sfx/*.wav` with `-af volume` honoring per-stem dict entries in `mix.py` (`--stem_db sfx_whoosh.wav=-12` or JSON arg) plus fallback to `--sfx_db` for `sfx_*.wav`, fix `script3d.py:1368` to serialize dicts instead of `float(v)`, and add `{here}/mix.json`, `{here}/sound_edits/*.wav`, and `{out}/sfx/*.wav` to `job.json` stage `mix` `inputs` (or track missing optional paths cleanly in `pipeline.py`).

### 3. No Deliverable Stems (`DX`/`MX`/`FX`), No Per-Scene/Per-Character Processing, No Spatial Reverb, and a Video-Only EDL
- **Severity:** `blocker`
- **What is wrong:**
  1. `mix.py` collapses everything into a single stereo `mix.wav` without saving pre-master dialogue (`DX.wav`), music (`MX.wav`), or effects (`FX.wav`) stems or exporting an OMF/AAF/Reaper project (`.rpp`).
  2. There is no per-character EQ, de-essing, or room/ambience reverb: all voices hit one hard-coded `highpass=f=70` + `acompressor`. Noticeable sibilance bites at `00:18` (`af_nicole` `"lives down there"`) and `01:02` (`"A story only lasts this long"`), and outdoor well scenes (`00:13–00:25`) sound completely identical acoustically to the indoor writer's desk (`01:08`) and abstract motion cards (`00:00`, `01:20`).
  3. `deliver.py` outputs a video-only CMX3600 EDL (`V`), containing zero audio track cuts (`A1`/`A2`) or SFX cues, and editing durations in `sound_edits/voice_*.wav` leaves `shots` and `captions` out of sync.
- **Evidence:**
  - `studio/tools/mix.py:73-100,143-146` (only `a.out` is written; `[v]`, `[m]`, `[s*]` intermediate pads are discarded).
  - `D:/video-review/mixing-engineer/out/how_it_travelled.edl` / `studio/tools/deliver.py:61` (`{i:03d}  {reel} V     C ...` — no `A`/`AA` audio channels).
  - Listening to `how_it_travelled_1080p.mp4` at `00:18.30` (hare dialogue at the outdoor well has studio-close dry sibilance with zero outdoor air/ambience), `01:02.00` (sharp sibilance on `"lasts this long"`), `01:08.00` (`"A writer's desk in Basra"` split-screen switches spaces with zero acoustic shift), and `01:24.67–01:27.12` (`2.45s` pure digital silence).
  - `job.json:13,24` read `{out}/voice/*.wav` and `{out}/voice/*.timing.json`, bypassing `sound_edits/voice_*.wav` completely if a mixer tightens pauses in Audacity.
- **Why it matters:** A mixer cannot hand-mix per-scene EQ, de-ess harsh voices, place characters inside 3D spaces, automate swells, or conform audio edits into Reaper/Ardour/DaVinci Resolve without stems or an audio EDL/session file.
- **Smallest fix (open-source):** Have `mix.py` write `stems/dx.wav`, `stems/mx.wav`, `stems/fx.wav` alongside `mix.wav`, support per-scene/per-voice FFmpeg chains (`deesser` / `highshelf` cut, `acompressor`, convolution `afir` impulse response keyed to environment), generate an OpenTimelineIO (`.otio`) or `.rpp` (Reaper) template referencing the stems and cuts, and copy `sound_edits/voice_*.wav` timing upstream cleanly before `shots` and `captions`.

### 4. Sample Pipeline Ships Zero Music Bed, and `sidechaincompress` Ducking Pumps Audibly When Tested
- **Severity:** `major`
- **What is wrong:**
  1. Despite `mix.report.json` printing `duck` sidechain parameters (`threshold: 0.03, ratio: 6, attack: 30, release: 400`), `how_it_travelled` has no music bed at all, leaving `[key]` wired into `anullsink` and exposing awkward empty pauses (notably `2.1–2.45s` of dead silence at `01:24.67–01:27.12`).
  2. When a synthetic stereo music pad (`220/277.18/329.63 Hz`) is fed through `mix.py`'s exact `sidechaincompress` chain (`--music_db -20` vs `-22`), the `400 ms` release pumps overtly in short phrase gaps and low-mid energy masks the narrator's chest range.
  3. Only 2 transition sounds exist in 88 seconds (`sfx_whoosh` at `25.5333s` and `sfx_boom` at `87.125s`), and both procedural stems are generated at `90.625s` length while `mix.wav` cuts off at `88.050s` — truncating the `1.6s` outro boom after only `0.925s`–`1.2s`. Meanwhile the `fadeblack` `whoosh` runs right across the start of `s03` voice (`25.775s`) due to the `0.35s` J-cut (`timeline.json:111`).
- **Evidence:**
  - `studio/tools/mix.py:79-85` (`else: chains.append('[key]anullsink')`); `D:/video-review/mixing-engineer/out/mix.report.json:24-29`.
  - Live synthetic ducking test (`D:/video-review/mixing-engineer/scratch_tests/duck_test`): `mix_m20.wav` (`-14.1 LUFS`, `TP -1.0 dBFS`, `RMS -17.928 dB`) vs `mix_m22.wav` (`-14.0 LUFS`, `TP -1.0 dBFS`, `RMS -18.280 dB`). On the `84.8–87.0s` gap, lowering `--music_db` by `2.0 dB` dropped level from `-23.1 LUFS` (`-25.311 dB RMS`) to `-24.7 LUFS` (`-26.915 dB RMS`) — only `1.60 dB` net reduction after `loudnorm`. On `isolated_ducked_music.wav`, speech (`2.0–5.0s`) measured `-41.922 dB RMS` vs pause (`12.1–13.5s`) `-37.790 dB RMS` (`4.13 dB` duck depth).
  - Native audio listening via `gemini-helium` (direct WAV `mix_m20.wav` `10.0–15.0s`): clip-free, intelligible, no zipper/click noise, and steady inside phrases — **but** overt phrase-level pumping where the chord bed surges right back up in the `~1.4s` gap between `"hare."` (`~0:01.2`) and `"In one famous fable,"` (`~0:02.7`) and slams back down on `"In"`, plus low-mid competition with the narrator's voice body.
  - `D:/video-review/mixing-engineer/out/sfx/sfx_events.json:7-26` (2 events total); `sfx_whoosh` `t_start_s: 25.5333, dur_s: 0.6` overlaps `s03` voice `start_s: 25.775` (`timeline.json:111`); `sfx_boom` `t_start_s: 87.125, dur_s: 1.6` ends at `88.725s` while `mix.wav` ends at `88.050s`.
  - Native audio listening via `gemini-helium` (direct WAV `how_it_travelled_1080p.mp4` `83.2–88.125s`): clean/unclipped, zero ticks/pops, `~2.1–2.2s` lifeless dead digital silence between `"next."` and the boom; boom enters cold with a dark/boxy low-mid thud lacking air/stereo width for small speakers, and tail cuts short after `~1.0–1.2s`.
- **Why it matters:** A viewer experiences dead air and abrupt sound cutoffs instead of glued pacing, and when music is added, the hard-coded `ratio=6, release=400` ducking curve pumps noticeably during natural sentence breaks.
- **Smallest fix (open-source):** Include an open-licensed (CC0 / FluidR3 / procedural) underscore stem + subtle biome room-tone bed in the sample project, slow `DUCK` release in `mix.py:29` to `900–1200 ms` with lower ratio (`2.5–3.0`) and a gentle low-mid EQ dip (`200–400 Hz`) on the music bus, add ambient tails on `sfx` cuts (`timeline` extend by `+1.5s` or start outro `boom` on speech completion `85.0s`), and duck or exclude `whoosh` during `vo_lead_s` J-cuts.

### 5. Kokoro CPU TTS Suffers Mispronunciations, Mismatched Quiet/Sibilant Casting (`af_nicole`), Flat Emotion, and Robotic Pauses
- **Severity:** `major`
- **What is wrong:**
  1. Kokoro mispronounces the homograph **`"lives"` as `/laɪvz/` (plural noun, rhyming with *"hives/drives"*) instead of `/lɪvz/` (verb, rhyming with *"gives"*)** in the Hare's `s02` line (`"Your rival lives down there, my king."`). It also renders `"hare"` as `/hɛər/` (indistinguishable from `"hair"`, flat emphasis) in `s01`/`s02`, and clips phrasing on `"Kalila wa Dimna"` (`s05`).
  2. Multi-voice casting in `s02` puts whispery/breathy `af_nicole` as the Hare (`RMS peak -13.573 dB`, `-19.2 LUFS`) against loud full-bodied `am_michael` (`RMS peak -10.688 dB`, `-18.8 LUFS`) and heavy/boomy `am_onyx` (`-18.1 LUFS`) — `voice.py`'s crude unweighted RMS normalizer fails perceptual loudness matching by ~`3 dB` on dynamic peaks and leaves thin upper-mid whisper noise with phasey/metallic shimmer on `af_nicole`.
  3. `am_onyx` delivers angry dialogue (`"Then I will fight him!"` at `00:22.4`) in calm, bored monotone with a tightly cut `/m/` tail on `"him"`, and `voice.py` inserts rigid `0.28s` / `0.34s` digital zeros (`0.0` float samples) between every sentence and speaker turn.
- **Evidence:**
  - Native audio listening via `gemini-helium` (direct WAV excerpts from `how_it_travelled_1080p.mp4` and raw `out/voice/s02.wav`):
    - `s02` Hare (`18.3–23.3s` MP4; re-verified raw on `out/voice/s02.wav` `5.5–8.7s`): **`"lives"` pronounced `/laɪvz/`** (rhyming with *"hives/drives"*), soft unvoiced whisper with pronounced close-mic `/v/`, `/z/`, `/ð/` breath friction, phasey/metallic shimmer in high air, awkward pauses after `"rival"` and `"there"`, dead digital silence (`0:02.8–0:03.2`), flat monotone Lion reply with tightly trimmed `/m/` tail on `"him"`.
    - `s02` Narrator (`13.2–18.2s` MP4): no clipping/clicks, mild `"s"` sharpness on `"famous"`/`"leads"`, `"hare"` pronounced `/hɛər/`, sterile digital-silence pause after `"fable."`, uniform synthetic cadence.
  - Audible in `how_it_travelled_1080p.mp4` at `00:10.50` (`"A lion fooled by a hare"`), `00:15.10` (`"a clever hare"`), `00:18.30–00:21.20` (`af_nicole` whispery `"Your rival lives down there, my king."`), `00:22.10–00:24.00` (`am_onyx` flat `"Then I will fight him!"`), and `00:42.80` (`"Kalila wa Dimna"`).
  - `studio/tools/voice.py:26,103,116-117,126`: hard-coded `GAP_SENTENCE=0.28`, `0.34` zero arrays (`np.zeros`), unweighted thresholded RMS scaling `0.1 / rms`.
  - Measured `astats` / `ebur128` inside `out/voice/s02.wav`: Narrator `RMS peak -10.688 dB` vs Hare `af_nicole` `RMS peak -13.573 dB` (`-2.89 dB` gap).
- **Why it matters:** A listener notices wrong word pronunciations immediately, struggles with tonal/level whiplash between the narrator and characters, and hears synthetic cut-off gaps instead of continuous dialogue presence.
- **Smallest fix (open-source):** Replace unweighted RMS line leveling in `voice.py:116-117` with `ffmpeg` `ebur128`/ITU-R BS.1770 integrated loudness + gentle de-esser (`ffmpeg` `deesser`), fill inter-sentence gaps with low-level room tone rather than `0.0` digital silence, swap `af_nicole` for a clearer mid-forward Kokoro voice (`bm_george` or `af_heart`), and add a per-project IPA/phoneme pronunciation map (`phonemes` dict passed to `kokoro-onnx` `is_phonemes=True`) for proper nouns and homographs (`hare` -> `/hɛər/`).

### 6. `pages` <-> `vfx` Circular Dependency Loops Under `--review stop`
- **Severity:** `major`
- **What is wrong:** Stage `10 pages` declares `{out}/clips.json` as an input and produces `{out}/work/cards/cards.json`, while stage `11 vfx` declares `{out}/work/cards/cards.json` as an input and overwrites `{out}/clips.json`, triggering endless invalidation loops during step-by-step `--review stop` execution.
- **Evidence:** `D:/video-review/mixing-engineer/project/job.json:16-17`:
  - `pages`: `"inputs": ["{here}/script.json", "{out}/clips.json", "{out}/voice/*.timing.json"]`, `"outputs": [..., "{out}/work/cards/cards.json"]`
  - `vfx`: `"inputs": [..., "{out}/work/cards/cards.json"]`, `"outputs": [..., "{out}/clips.json"]`
- **Why it matters:** Running the recommended `--review stop` creator workflow cannot proceed linearly past stage 11 without switching to `--review end` or `--from` workarounds.
- **Smallest fix (open-source):** Separate stage manifests so `shots` writes `shots_clips.json`, `pages` reads `shots_clips.json` and writes `pages_clips.json`, and `vfx` merges them cleanly into final `clips.json`.

### 7. Audacity 3.x Export Modal & Default Folder Trap Silent-Break Desk Edits
- **Severity:** `minor`
- **What is wrong:** Launching `Edit in Audacity` opens `sound_edits/voice_s02.wav`, but Audacity 3.x defaults `Ctrl+Shift+E` to an `audio.com` cloud modal and defaults local WAV export folder to `C:\Users\user\Documents\Audacity` instead of the opened file's path, risking silent no-op saves unless the editor manually fixes the directory every time.
- **Evidence:** Observed live in Audacity GUI during Step A5 on `sound_edits\voice_s02.wav`: `Ctrl+Shift+E` opened `"Share Audio"` (`Export to computer` -> `Folder: C:\Users\user\Documents\Audacity`) rather than `D:\video-review\mixing-engineer\project\sound_edits`.
- **Why it matters:** Non-expert creators or fast editors lose edits in `Documents\Audacity` while the review desk waits on `sound_edits/`.
- **Smallest fix (open-source):** Document `File -> Export Audio -> Export to computer` (with exact target folder copy button) in the desk's "How to save" panel, or launch Audacity via a generated `.aup3`/Reaper `.rpp` wrapper / add an "Import from Documents\Audacity" fallback watcher button on the desk.

---

## What Works Well Enough to Keep

- `sfx_cuts.py` clean 48 kHz constant-power L/R panning (`pan_gains`) tied to visual transition direction (`whip`, `slide-*`, `fadeblack`) is solid and lightweight.
- Kokoro's J-cut / L-cut timeline alignment (`vo_lead_s` / `vo_trail_s` + `check_overlaps` guard in `mix.py:103-111`) keeps narration flowing naturally across visual cuts.
- Non-destructive `sound_edits/voice_<scene>.wav` + `extra_*.wav` copy-on-edit isolation keeps generated TTS pristine while staging human overrides.
- Two-pass `loudnorm` architecture (`mix.py:134-154`) with pass-3 `alimiter` fallback is sound broadcast theory once headroom and mix-preservation fixes are added.

---

## What Could Not Be Checked, and Why

- **Completed in follow-up verification (no longer unchecked):**
  - **Music bed levels (`--music_db -20` vs `-22`) & `sidechaincompress` ducking:** Verified live in `D:/video-review/mixing-engineer/scratch_tests/duck_test` with a synthetic stereo chord bed (`music_bed.wav`) through `mix.py` and listened natively via `gemini-helium` (see Finding #4). Note: `how_it_travelled` itself still ships no music stem.
  - **`stem_db` dict crash live:** Verified live in `D:/video-review/mixing-engineer/scratch_tests/stem_dict_proj` — crashed with `TypeError: float() argument must be a string or a real number, not 'dict'` (`EXIT=1`), plus UTF-8 BOM `JSONDecodeError` (see Finding #2).
  - **Native qualitative audio listening (`gemini-helium` via `google-genai`):** Completed on direct clean WAV excerpts from `how_it_travelled_1080p.mp4`, `out/voice/s02.wav`, and `mix_m20.wav` (deleting `temp_listen.wav` after each call). *Capture note:* the 5-second Windows `soundcard` speaker loopback test on `Speakers (Realtek(R) Audio)` worked (non-silent capture, peak `0.366–0.434`), **but** `soundcard 0.4.6` emitted repeated `SoundcardRuntimeWarning: data discontinuity in recording` warnings that heavily distorted the recorded loopback audio (`pitch-shift`/fuzz artifacts absent from the clean WAVs), so qualitative findings rely solely on the clean direct WAV uploads to `gemini-helium`.
- **Still not checked:**
  - **Interactive multitrack mixing in Shotcut / FilmCraft:** Not checked because Step A5 targeted `mix.json` and Audacity per role instructions. (Dedicated GPU is not applicable here: `video-lab`'s audio stages — `mix.py`, `sfx_cuts.py`, `deliver.py` AAC, and `voice.py` Kokoro ONNX — run entirely on CPU, so a cloud GPU VM/Colab run was intentionally skipped.)
