# Sound Designer Review — video-lab (`linux-validation`, commit `16b4f80`)

**Role:** Sound designer for online video and animation
**Scratch project:** `D:\video-review\sound-designer\project` (copy of `studio\projects\how_it_travelled`, `out` set to `D:/video-review/sound-designer/out`)
**Story edit (step A3):** Scene `s02`, Lion's line changed from `"Then I will fight him!"` to `"Show me this rival, and I will fight him right now!"`
**Pre-flight (step A1):** `git log --oneline -1` → `16b4f80 Expert prompts: name the commit that has the walkthrough fixes`; `git status --short` → `M studio/catalogue/timings.jsonl` (expected). Unit tests via `C:\Users\user\work\video-lab\.venv\Scripts\python.exe -m unittest discover -s tests`: `Ran 93 tests in 92.832s — OK (skipped=1)`. Note: the prompt listed `C:\Users\user\work\video-lab.venv\Scripts\python.exe` (missing backslash before `.venv`).

---

## 0. Step A Walkthrough Log & Sound Edit Result

First-pass stage total: **23.1 min** (1,384.6 s); with the forced `pages`↔`vfx` loop rerun: **24.1 min**.

| # | Step | Minutes | Understood? | Problem / observation |
|---|---|---|---|---|
| 1 | `check` | 0.00 (0.1 s) | Yes | No review stop (`outputs: []`). |
| 2 | `pictures` | 0.01 (0.3 s) | Yes | `0 of 3 assets have their pictures`; `sheet.jpg` clips every text line horizontally with no word wrap. |
| 3 | `models` | 0.02 (1.1 s) | Yes | All 3 assets built as stand-ins, yet repo's `bones/bhasuraka.json` (`found.mouth_y: 1.7331`) was shown on the sheet and applied to the stand-in. Last log lines clipped horizontally. |
| 4 | `env` | 0.04 (2.3 s) | Partly | Help box says `with rootcause and loverocks`, contradicting `PHASE2_STEPS_4-6.md` ("loverocks is not needed"). Sheet shows only JSON numbers — no preview image of terrain, trees or well to plan outdoor ambience. |
| 5 | `vo` | 0.00 (0.1 s) | Yes | Sheet shows only counts (`scenes[]: 10`), no narration text. |
| 6 | `voice` | 0.51 (30.8 s) | Yes | Sheet shows waveforms with length and `peak` only — no RMS or LUFS (contradicts `PIPELINE.md:56`). `s02.wav` shows `peak -0.1 dB` (true-peak overshoot on `0.89` sample peak) vs `-1.0 dB` elsewhere. `s02.timing.json` claims `voice: am_michael` despite using 3 voices, and packs `"and I will fight him right now!"` into 10 ms (`10.825–10.835 s`). Scene voices swing 3.6 LU (`-21.7` to `-18.1 LUFS`). |
| 7 | `shots` | 0.00 (0.1 s) | Yes | `clips.json` box stops after `s04` (`s05–s10` truncated). `s02.dur_s: 12.83` reflects rewritten line. |
| 8 | `godot` | 0.08 (4.8 s) | Partly | Sheet shows 10 truncated lines of `s02.tscn` text, zero preview render. |
| 9 | `render` | 0.34 (20.3 s) | Yes | Sheet says `s02.mp4 ... + sound`, but `ffprobe` + `volumedetect` show a silent 48 kHz stereo AAC track (`mean_volume: -91.0 dB`, `max_volume: -91.0 dB`). Lion stand-in has a dark circle on its cheek (from `bhasuraka.json` applied to stand-in). Characters never walk to or jump into the well despite narration and splash VFX. |
| 10 | `pages` | 4.14 (248.2 s) | Partly | `PAGES 9 filmed, CARDS 3 drawn`, yet contact sheet shows only `s01` and `s10` (`s03–s09` omitted). Later re-triggered in an infinite loop by `vfx` (0.2 s rerun). |
| 11 | `vfx` | 1.00 (60.2 s) | No | `VFX 3 scenes`, yet sheet shows only `s02_fx` and `s08_fx` (`s05_fx` missing). `s08_fx` middle frame clips the yellow note on the left and lion on the right. After approving `vfx`, `--review stop` looped back to `pages` (because `vfx` updates `clips.json`, an input of `pages`) and then re-ran `vfx` (another 60.2 s, reporting `changed: s02_fx.mp4 changed`). Had to bypass with `--from validate`. Also `s02_fx.mp4` cuts to black at `12.7 s` (`mean_luma=0.0`), leaving the splash over solid black. |
| 12 | `validate` | 0.00 (0.1 s) | Yes | No review stop (`outputs: []`). |
| 13 | `plan` | 0.00 (0.2 s) | Yes | Sheet shows counts only (`boundaries[]: 9`, `5 blends`, `total_s: 88.166667`), no visual timeline or cut list with timestamps. |
| 14 | `join` | 0.72 (43.2 s) | Yes | `joined.mkv` is 1,895.2 MB lossless FFV1. Frame at `38.6 s` clips `"about 570"` at left edge. |
| 15 | `sfx` | 0.01 (0.3 s) | Yes, disappointed | Only **2** procedural sounds emitted across 88.17 s / 9 cuts: `sfx_whoosh.wav` (90.67 s, 17.4 MB, 99.36% silence) and `sfx_boom.wav` (90.67 s, 17.4 MB, 98.26% silence). Both are dual-mono (`stereo_corr=1.0000`) and 2.5 s longer than the video. Sheet shrinks the entire 90.67 s into one strip so the 0.6 s whoosh is ~3 px wide, with no event timestamps shown on the waveform. Help box says `sound_edits/extra_<name>.wav`, with no desk button to add one. |
| 16 | `mix` | 0.13 (7.6 s) | Yes | Desk tail confirmed `MIX uses your sound edits: sfx_whoosh.wav, extra_.wav`, though `mix.report.json` lists neither stems nor gains. `loudnorm` fell back to `dynamic` mode silently (`LRA: 8.00 → 6.30`). Output is `88.1333 s` vs `88.1667 s` timeline. Dead digital silence (`-240 dB`) between lines. |
| 17 | `grade` | 14.22 (853.0 s) | Yes | Slowest step (`0.4027 s/frame`). `graded.mkv` is 2,771.8 MB. |
| 18 | `captions` | 0.00 (0.1 s) | Yes | Sheet truncates `captions.ass` horizontally and cuts `captions.srt` after cue 3's timestamp. Cue 8 holds our rewritten line (`00:00:20,628 --> 00:00:23,968`). |
| 19 | `deliver` | 1.86 (111.6 s) | Yes | `how_it_travelled_1080p.mp4` is **452.6 MB** (41.1 Mbps) for an 88.2 s video. Sheet shows zero audio metadata (no codec, LUFS, or peak). Middle frame crops `"Kalila wa Dimna"` at left edge. |
| 20 | `verify` | 0.00 (0.2 s) | Yes | `VERIFY OK` (`-14.1 LUFS`, `-1.0 dBTP`). Did not catch dead-silence gaps, truncated outro boom click, 10 ms word-timing collapse, `s02_fx.mp4` black-out at `12.7 s`, or dynamic loudnorm fallback. |

### Step A5 Edit Result (`sfx` step, `sound_edits/`)
- **Desk Edit-in-Audacity action (live Chrome GUI + Audacity GUI):** **worked** — launched the real Review Desk window (`review_desk.py --port 8781`), clicked **Edit in Audacity** on `sfx_whoosh.wav` via `windows-desktop` MCP, which opened `Audacity.exe` (PID 4160) on `D:\video-review\sound-designer\project\sound_edits\sfx_whoosh.wav`. Pressed `Ctrl+Shift+E` → **Export to computer** → corrected the **Folder** field → **Export** → **Yes** (overwrite). File mtime updated from `04:47:37.61` to `05:31:51.32` (same 17,408,044 bytes, identical PCM hash `5C4647C0...` — export round-trip verified; no new DSP edit applied inside Audacity GUI). Review Desk recorded `"opened_at": "2026-12-21 05:27:19"`, `"saved_at": "2026-12-21 05:31:53"`, `"status": "saved"` in `out/review/desk.json`.
- **Made & saved (earlier Python/numpy edit inside `sound_edits/`):** Modified [sfx_whoosh.wav](file:///D:/video-review/sound-designer/project/sound_edits/sfx_whoosh.wav) (replaced `25.575–26.175 s` with a stereo 1600→~80 Hz pitch-drop swoop at `-6 dBFS` peak, keeping exact length) and created [extra_.wav](file:///D:/video-review/sound-designer/project/sound_edits/extra_.wav) (48 kHz stereo 880+1320 Hz bell chime at `0.5–1.1 s`).
- **Reached the final video (`how_it_travelled_1080p.mp4`):** **worked** — decoded AAC audio from the 1080p MP4 measured:
  - `extra_.wav` chime at `00:00.50–00:01.10`: `rms=-13.3 dB`, `pk=-1.0 dB`, `top_f=880 Hz`, `share=60.2%`.
  - Replaced `sfx_whoosh.wav` at `00:25.57–00:26.17`: `rms=-8.5 dB`, `pk=-1.0 dB`, `side=-20.5 dB` (stereo movement preserved), `top_f=358 Hz`, `share=68.1%`.
  - Rewritten Lion line at `00:20.60–00:24.00`: `rms=-16.9 dB`, `pk=-1.0 dB`.
- **Kept on the next run (`--only sfx --force` and `--only mix --force`):** **worked** — SHA-256 hashes of both files matched before and after (`WHOOSH_KEPT=True EXTRA_KEPT=True`), though `pipeline.py run` did not echo `MIX uses your sound edits:` to stdout (only inside `mix/sheet.jpg`).

---

## Verdict

A professional sound designer would **not** accept this output or this workflow today. The soundtrack is essentially dry narration floating over `-240 dB` digital silence with one nasal dual-mono noise whoosh overlapping speech, one sub-bass-only outro boom hard-chopped mid-waveform, zero ambience/foley/splash/card-pop cues, and a broken per-stem `mix.json` contract.

---

## Findings (most serious first)

### 1. [blocker] `VIDEO_SCRIPT.md` documents a `mix.json` schema that crashes `script3d.py`
- **What is wrong:** `studio/templates/VIDEO_SCRIPT.md:37` tells creators to put `{"music_db": -20, "sfx_db": -9, "stem_db": {"sfx_whoosh.wav": -12}}` in `projects/<id>/mix.json`. Passing that exact file crashes `cmd_mix` with a `TypeError`. Per-stem gain control does not exist at all in `mix.py`.
- **Evidence:** Running `script3d.py mix` on the exact documented JSON exited `1`:
  `studio/tools/script3d.py:1368`: `cmd += [f'--{k}', str(float(v))]` → `TypeError: float() argument must be a string or a real number, not 'dict'`.
  Also `studio/tools/mix.py:119` defines `--stem_db` as a single global `float`. (Bonus: `script3d.py:95` uses `encoding='utf-8'`, so a Windows PowerShell 5.1 / Notepad UTF-8 BOM also crashes with `JSONDecodeError`.)
- **Why it matters:** A sound designer's very first mixing task — turning one loud SFX stem down without lowering every other stem — crashes the pipeline using the project's own documentation.
- **Smallest fix:** In `script3d.py:95`, decode JSON with `utf-8-sig`. In `mix.py`, accept repeatable `--stem PATH@dB` (like `--sfx` already does on line 89), and in `script3d.py:1367`, accept `stem_db` as either a global number or `{filename: db}` dict.

### 2. [blocker] Infinite `--review stop` loop between `pages` and `vfx`
- **What is wrong:** `studio/projects/how_it_travelled/job.json:16-17` declares `clips.json` as an input to `pages` and as an output of `vfx`, while `work/cards/cards.json` is an output of `pages` and an input of `vfx`.
- **Evidence:** After approving `vfx`, the next `pipeline.py run ... --review stop` bounced back to `pages` (`done in 0.2s`), paused for approval, and then forced `vfx` to re-run for another 60.2 s (printing `changed: s02_fx.mp4 changed`). Had to escape with `--from validate`.
- **Why it matters:** Any creator using `--review stop` as documented cannot get past step 11 without knowing to pass `--from validate`.
- **Smallest fix:** Have `vfx` write a separate `clips_fx.json` (or remove `clips.json` from `pages`'s inputs and pass `clips.base.json` from `shots` → `pages` → `vfx` → `clips.json`).

### 3. [major] Total absence of ambience, room tone, foley, well splash, and UI/card sounds
- **What is wrong:** Every gap between narration lines is dead digital zero (`-240.0 dB` RMS). Visual events with obvious sound — the well water splash (`s02`, `t=0.95`), 3 rough-drawn card pops (`s02` at `00:14.97`, `s05` at `00:46.00`, `s08` at `01:09.28`), 3 sketch strip stamps (`s01`), map pin drops and route ink draws (`s03–s07`), footsteps, and forest/parchment ambience — have **zero** sound. `sfx_on_cut` exists in `sfx_cuts.py:140`, but `script3d.py` never writes it from `script.json`.
- **Evidence:** Decoded `how_it_travelled_1080p.mp4` audio:
  - `gap s01->s02 (00:11.90–00:12.90)`: `rms=-240.0 dB`, `pk=-240.0 dB`
  - `gap s02->s03 (00:24.75–00:25.50)`: `rms=-240.0 dB`, `pk=-240.0 dB`
  - `end-card hold (01:24.80–01:27.00)`: `rms=-240.0 dB`, `pk=-240.0 dB`
  - `out/sfx/sfx_events.json`: only 2 events (`fadeblack into s03`, `outro`). `Select-String sfx_on_cut script3d.py` returned 0 hits.
  - `script.json:215-223` defines `vfx: [{"type": "splash", "at": "well", ...}]`, which is completely ignored by audio.
- **Why it matters:** Dead `-240 dB` gaps make the mix sound broken/unplugged on headphones, and silent splashes/cards strip energy and physical grounding from the story.
- **Smallest fix:** Emit an `audio_cues.json` sidecar from `pages.py` / `vfx.py` (cards, stamps, splashes, scene ambience tags), add an `sfx_cue` field to `video_script.v1` + `script3d.py`, and layer looped CC0 ambience beds (e.g. Freesound CC0 forest wind/birds + subtle room tone at `-34` to `-40 LUFS`) plus mapped CC0/ffmpeg-placed one-shots (splash, paper pop, ink scratch, stamp thud) via `mix.py --sfx t:file@dB`.

### 4. [major] Hard-cut non-zero final sample on outro boom (audible click/pop)
- **What is wrong:** The outro `boom` starts at `01:27.1667` with `dur_s: 1.6` (ends `01:28.7667`), **0.60 s past the end of the 88.1667 s video**. `mix.py:99` truncates stems via `amix=...:duration=first` with no fade-out, and `mix.wav` ends at `88.1333 s` mid-waveform.
- **Evidence:**
  - `out/mix.wav` last 5 samples (L): `[-0.0337, -0.0337, -0.0338, -0.0340, -0.0340]` (`tail50ms_rms=-30.62 dB`, step `-29.4 dBFS`).
  - `how_it_travelled_1080p.mp4` decoded audio last 5 samples (L): `[-0.0325, -0.0351, -0.0321, -0.0359, -0.0319]`.
  - Also `mix.wav` is `88.1333 s` while `timeline.json` and H.264 video are `88.1667 s` (33 ms short).
- **Why it matters:** A hard cut at `-29 dBFS` low-frequency amplitude creates an audible click/thump when playback stops or loops, and cuts the outro ring off awkwardly. Confirmed by ear via `gemini-helium` (`diagnostic_reel.wav`, `00:35.5–00:37.17`): audible mid-decay truncate/pop.
- **Smallest fix:** Cap outro boom duration or apply a `0.15–0.3 s` `afade=t=out` ending at `tl['total_s']` in `mix.py` (and `apad=whole_dur=tl['total_s']` after `aresample` so audio duration matches `total_s`).

### 5. [major] Procedural whoosh and boom are tonally poor, dual-mono, and poorly translated on real speakers
- **What is wrong:**
  - Original `sfx_whoosh.wav` (`fadeblack` downward sweep `5200→400 Hz`, `sfx_cuts.py:82`) puts **81.2% of energy in 1–4 kHz** (centroid `2270 Hz`), **0.0%** below 250 Hz, and **0.1%** above 10 kHz — a thin, nasal bandpass-noise hiss right inside the vocal clarity band.
  - Original `sfx_boom.wav` (`f = 34 + 96*exp(-t/0.05)` + noise LP at `220 Hz`, `sfx_cuts.py:98-101`) puts **83.9% in 20–80 Hz**, **16.0% in 80–250 Hz**, and **0.0% above 250 Hz** (peak at `34 Hz`).
  - Both files are stereo WAVs with `stereo_corr = 1.0000` (identical L and R channels — dual-mono), wasting 2× disk space for zero stereo image.
  - `sfx_cuts.py:185` applies `pan_gains(0, 0) = sqrt(0.5) = -3.01 dB`, so `sfx_events.json` claims `gain_db: -14.0` while the WAV peaks at `-17.01 dBFS`.
- **Evidence:** Numpy FFT + correlation on `out/sfx/sfx_whoosh.wav` (`25.575–26.175 s`) and `out/sfx/sfx_boom.wav` (`87.167–88.767 s`).
- **Why it matters:** On phones and laptops, a 34 Hz boom disappears completely while its sub energy steals headroom from `loudnorm`. A 2.3 kHz mono hiss masks speech instead of feeling cinematic. Confirmed by ear via `gemini-helium` (`diagnostic_reel.wav`): original whoosh sounds like a *"cheap, thin, band-passed white-noise sweep"*; original boom sounds like a *"dull, muddy sine-drop thump"* with no punch or upper harmonics. And `sfx_cuts.py:179` has only 4 fixed formulas, so repeating transitions sound identical.
- **Smallest fix:** Replace pure numpy noise/sine synthesis with a small curated CC0 sample pool (multi-variation whooshes, hits, booms, pitched subtly per use with `sox`/`scipy` and slight stereo decorrelation/width). If keeping procedural synthesis temporarily, add a 120–250 Hz body + stereo air layer to `whoosh`, add 2nd/3rd harmonics + transient click to `boom`, and report actual post-pan peak in `sfx_events.json`.

### 6. [major] J-cut `lead_s: 0.35` slams incoming narration straight into the cut whoosh (and no SFX ducking)
- **What is wrong:** `timeline.json` hardcodes `voice.lead_s: 0.35` on `s02–s10`. At `s02→s03`, the `fadeblack` transition window is `25.583–26.167 s`, the `sfx_whoosh` sits at `25.575–26.175 s` (peaking at `25.873 s`), and `s03`'s narration starts at **`25.817 s`** (first caption cue `00:26.047`) — right on top of the 2.27 kHz whoosh peak. `mix.py:82` only ducks `--music`, never SFX stems or `extra_*.wav` beds.
- **Evidence:** `out/timeline.json:103-114`, `out/sfx/sfx_events.json:9-15`, `out/captions.srt:37`, `studio/tools/mix.py:82-99`.
- **Why it matters:** Transition SFX collide with the first syllable of the incoming scene, harming intelligibility. With our replaced whoosh (`-8.5 dB` RMS at `25.57–26.17 s`), `mix.wav` had zero ducking to protect the narrator.
- **Smallest fix:** Zero `lead_s` on `fadeblack`/`whip`/`flash` cuts (or place `whoosh` before voice onset), and route `extra_*.wav` ambience beds plus non-hit SFX through a light sidechain ducker (`ratio=3`, `-4` to `-6 dB`) keyed from the voice bus in `mix.py`.

### 7. [major] Word-timing heuristic collapses an entire clause into 10 ms on `s02`
- **What is wrong:** `voice.py:44-92` splits clauses by picking the longest gap above `floor_db=-38.0`. On our rewritten Lion line (`"Show me this rival, and I will fight him right now!"`), `am_onyx` finished speaking at `~10.35 s` and left a quiet trailing breath/bump (`-49` to `-60 dB`) at `10.40–10.85 s`. `word_times()` picked that trailing pause as the comma break.
- **Evidence:** `out/voice/s02.timing.json:150-183` puts all 7 words `"and I will fight him right now!"` between `10.825 s` and `10.835 s` (**10 ms total**; `0.001–0.002 s` per word), while `"Show me this rival,"` spans `7.695–10.395 s`. RMS scan confirmed speech energy drops to `-51.7 dB` at `10.40 s`.
- **Why it matters:** Destroys word-synced SFX cues, jaw lip-sync, word-triggered cards, and word-level captions.
- **Smallest fix:** Trim trailing quiet tails before gap picking (or clamp minimum gap-split position inside the actual speech envelope), or better, replace the RMS heuristic with an open-source forced aligner (`faster-whisper` / `whisperx`, MIT/BSD, or Montreal Forced Aligner, MIT) on CPU.

### 8. [major] `mix.py` silently falls back to `dynamic` loudnorm and pumps the outro boom
- **What is wrong:** `mix.py:138-154` passes `linear=true` to ffmpeg `loudnorm`, which quietly falls back to `dynamic` mode whenever linear gain would exceed `-1.0 dBTP`. Because dynamic mode landed at `-14.1 LUFS` / `-1.0 dBTP`, `mix.py:150` skipped pass 3 and marked `ok: true` with zero warnings.
- **Evidence:** `out/mix.report.json:12-22`: `input_i: "-22.60"`, `normalization_type: "dynamic"`, `input_lra: "8.00"` → `output_lra: "6.30"`. Our `-17 dBFS` outro boom got boosted to **`-13.9 dB RMS` / `-4.1 dB peak`**, and both `extra_.wav` and the edited whoosh hit `-1.0 dBFS` peak.
- **Why it matters:** Dynamic loudnorm creates audible pumping on sparse dialogue+SFX mixes and destroys intended balance between SFX edits, booms, and narration.
- **Smallest fix:** Check `j['normalization_type'] == 'dynamic'` in `mix.py:150` (and log a warning), and apply gentle peak control on the voice bus (`alimiter` at `-3 dBFS` before `loudnorm`) so linear two-pass normalization fits inside `-1.0 dBTP` without falling back to dynamic mode.

### 9. [major] `s02_fx.mp4` cuts to black at `12.7 s` after lengthening narration — splash floats on black
- **What is wrong:** After rewriting one line in `s02` (A3), `s02.mp4` grew to `14.125 s`, but the repo's saved `vfx/s02.ecproj` left the background plate ending around `12.6 s`.
- **Evidence:** `s02_fx.mp4` mean luminance drops from `100.6` (`12.5 s`) to `0.0` (`12.7 s`), `2.1` (`13.0 s`, white splash drops on black), `0.1` (`13.5 s`), `0.0` (`14.0 s`). Verified in extracted frames `scratch/s02_12_9.jpg`..`s02_13_8.jpg`.
- **Why it matters:** A creator who rewrites a single line of narration gets a black screen right on the story's climax splash.
- **Smallest fix:** In `tools/vfx.py`, extend the `auto_` footage layer's `outPoint`/duration (and comp duration) whenever the underlying `clips/sNN.mp4` duration grows.

### 10. [major] SFX editing workflow forces editing 90 s silent full-length stems with dangerous Audacity export defaults and no cue sheet
- **What is wrong:** To change one 0.6 s whoosh, the desk copies and opens a **17.4 MB, 90.67 s** file that is **99.36% dead silence** in Audacity (visually verified: one tiny blue blip at `0:25.6` on an empty 1:30 timeline with zero markers, voice track, or picture). On real GUI export (`Ctrl+Shift+E`), two traps hit immediately:
  1. Audacity first shows **"How would you like to export?"** with **"Share to audio.com"** focused by default (accidental `Enter` risks uploading private project audio!). The desk's **How to save** text omits clicking **Export to computer**.
  2. Audacity's **Export Audio** dialog remembers the *last* export folder — here it pre-filled **`D:\video-review\mixing-engineer\project\sound_edits`** (a completely different project!), so pressing `Export` silently saves into the wrong project while leaving the active project untouched. Pasting **Copy path** (a full file path) does not fit the separate `Folder:` box.
  3. On `16 mix`, the desk offers `Edit in Audacity` on `out\mix.wav` (overwritten on rerun) with **no button to edit `projects/<id>/mix.json`**, and switching stages keeps the scroll offset so `What this step does:` is clipped off-top.
  4. On both `15 sfx` and `16 mix`, the audio player sits inside a huge empty black video-sized box (~400 px tall) with just a tiny HTML `<audio>` pill (`0:00 / 1:30`), no waveform, and `► Contact sheet` collapsed below the fold — pushing `Edit in Audacity`, `How to save`, and `Copy path` below the fold on 1080p.
  5. There is no button to add `extra_<name>.wav`, no way to position an extra sound at a timecode without manually padding it with silence from `0.0 s` to `t`, and no `mix` music-bus hook in `script3d.py:1360` (never passes `--music`).
- **Evidence:** Live GUI screenshots via `windows-desktop` MCP (`Review desk - video-lab`, `sfx_whoosh` in Audacity PID 4160, `How would you like to export?`, `Export Audio` pre-filled with `D:\video-review\mixing-engineer\project\sound_edits`); `review_desk.py:282-289, 564-566`; `out/sfx/sfx_whoosh.wav` (17,408,044 bytes, 0.64% non-silent); `script3d.py:1340-1363`.
- **What workflow/layout I want instead:**
  - Keep **short one-shot assets** in `sound_edits/cues/<id>.wav` (just the 0.6 s whoosh, not 90 s of zeros) and a human-readable `sound_cues.json` (or `.csv`/EDL) listing `{id, t_s, file, gain_db, pan, fade_in_s, fade_out_s, duck_group, scene}`.
  - Offer a single **Open full session in Ardour / Audacity** export (multi-track: V1 reference video preview, A1 voice lines, A2 music, A3 ambience, A4 SFX clips at their real timecodes) using OpenTimelineIO or Audacity `.aup3` / Ardour session (GPL open-source) so a sound designer can audition every sound **against picture** instead of editing silent stems blind.
  - Shrink the Review Desk audio player height, render the waveform inline (not hidden in collapsed `► Contact sheet`), reset scroll position when changing stages, add a `mix.json` button on `16 mix`, add an "Add sound cue at current timecode" button, and update Audacity's **How to save** to warn: pick **Export to computer** and verify the **Folder:** matches this project's `sound_edits\`.

### 11. [minor] Contact sheets and review UI mislead or hide critical audio/visual info
- **What is wrong:**
  - `render/sheet.jpg` labels `s02.mp4` as `+ sound` even though its AAC track is pure silence (`-91.0 dB`).
  - `voice/sheet.jpg` omits RMS/LUFS (promised in `PIPELINE.md:56`), labels true peak simply as `peak` (`-0.1 dB` vs `-1.01 dBFS` sample peak), and reports `voice: am_michael` for multi-voice `s02.timing.json`.
  - `sfx/sheet.jpg` hides event timestamps (`25.575 s`, `87.167 s`) on a shrunk 90.67 s strip.
  - `pages/sheet.jpg` shows only 2 of 9 clips (`s01`, `s10`); `vfx/sheet.jpg` omits `s05_fx.mp4`; `deliver/sheet.jpg` shows zero audio metrics.
  - Text boxes in `pictures`, `models`, `godot`, `captions`, and `deliver` sheets truncate lines horizontally with no wrapping.
  - `pipeline.py run` omits `mix.py`'s `MIX uses your sound edits:` line from terminal output (only appears in `sheet.jpg`).
- **Evidence:** Contact sheets in `out/review/*/sheet.jpg`; `ffprobe`/`volumedetect` on `clips/s02.mp4`; `voice.py:162`; `how_it_travelled/job.json:16-17`.
- **Smallest fix:** Gate `+ sound` in `tools/review.py` on non-silent RMS (`> -70 dBFS`), label `dBTP` vs `dBFS`, print LUFS on `voice` waveforms, draw vertical event markers + `t_s` on `sfx` waveforms, include `s03–s09` and `s05_fx.mp4` in `review_files`, and wrap long lines in text panels.

### 12. [minor] Stand-in model inherits real lion's `bones/bhasuraka.json`, leaving a dark spot on the cheek, and `deliver` bitrate is bloated
- **What is wrong:** `bones/bhasuraka.json` (built for the real pictured lion) is applied to the untextured stand-in, producing a dark circle on its cheek (`s02.mp4`, `00:00.9–00:13.2`). Separately, `how_it_travelled_1080p.mp4` is `452.6 MB` (`40.9 Mbps` H.264) for an 88 s flat-shaded explainer/map video.
- **Evidence:** `out/review/models/sheet.jpg`, `out/review/render/sheet.jpg`, `ffprobe` on `how_it_travelled_1080p.mp4` (`size=452615342`, `bit_rate=41069066`).
- **Smallest fix:** Skip `bones/<id>.json` when `source == 'stand-in'`. Check `deliver.py` H.264 CRF/grain settings so 1080p delivery stays closer to standard YouTube upload sizes (8–15 Mbps).

### 13. [major] Jarring vocal mismatch in `s02`: whispered Hare (`af_nicole`) and flat Lion (`am_onyx`)
- **What is wrong:** Heard directly via `gemini-helium` (clean `diagnostic_reel.wav`) and built-in `read_file` (`audio/wav`). In `s02`, the three voices sound like they came from different rooms and different performances: Narrator (`am_michael`) is dry, flat, and mid-forward; Hare (`af_nicole`) drops into a **quiet, overly breathy, sibilant ASMR-like whisper** for an outdoor well scene; Lion (`am_onyx`) is warmer/deeper yet reads `"Show me this rival, and I will fight him right now!"` flat and conversational with zero anger or regal weight. Zero shared room tone or subtle glue reverb ties them together.
- **Evidence:** Direct listening via `gemini-helium` (`files/440elfod1q3g`, deleted after review) and `read_file` on `D:\video-review\sound-designer\out\voice\s02.wav` (`00:00–00:11.7`). Also confirms the Lion line is spoken cleanly in full — proving the 10 ms collapse in finding #7 is strictly a `word_times()` bug, not Kokoro truncation.
- **Why it matters:** Pure FFT/RMS checks passed `s02.wav` as normal speech, yet by ear the whispered Hare and bone-dry voice switches immediately break immersion.
- **Smallest fix:** Replace `af_nicole` with a fuller, non-whispered Kokoro voice (e.g., `af_heart` or `af_bella`), match per-speaker loudness with EBU R128 instead of simple RMS, and glue dialogue stems with subtle shared outdoor/room tone plus a touch of matched early reflections.

### 14. [minor] `PROMPT` / docs drift: Python path, `extra_.wav` naming, `env` help text, and `s02` staging
- **What is wrong:** The prompt had `video-lab.venv` instead of `video-lab\.venv`. `STAGE_HELP['env']` (`review_desk.py:76`) still mentions `loverocks` though `PHASE2_STEPS_4-6.md:38` dropped it. The desk says `extra_<name>.wav`, the review prompt says `extra_.wav` (both match `extra_*.wav`, so `extra_.wav` worked, though it's confusing). Also `how_it_travelled` `s02` says "a hare leads a proud lion to a well" and fires a splash, yet neither character moves (`render/sheet.jpg`), making foley planning awkward.
- **Smallest fix:** Update `STAGE_HELP['env']` and prompt text.

---

## What works well enough to keep

- `sound_edits/` persistence is solid: `--only sfx --force` and `--only mix --force` kept both `sfx_whoosh.wav` and `extra_.wav` byte-for-byte intact and mixed both into the final `how_it_travelled_1080p.mp4`.
- Desk's `Desk.open_edit` cleanly copies the stem into `sound_edits/` on first open and flips status to `saved` automatically when the file's mtime advances.
- `mix.py`'s `voices` placement report, scene J/L overlap checker, and final `-14.1 LUFS` / `-1.0 dBTP` loudness verification work reliably (aside from the silent dynamic-mode fallback).
- Plain JSON handoff files (`timeline.json`, `sfx_events.json`, `cards.json`, `s02.timing.json`) make debugging, measuring, and automating checks fast and transparent.
- Pipeline stage resume and the `status.html` / `verify.json` outputs ran cleanly on Windows CPU-only hardware (23 min total, 93/93 unit tests green).

---

## What I could not check, and why

- **Direct human headphone listening:** Automated listening ran via both built-in `read_file` (`audio/wav`) and the Gemini API (`gemini-helium`) on clean extracted WAV clips (`diagnostic_reel.wav` confirmed the thin white-noise whoosh, muddy sine-drop boom, dead silence gaps, audible outro truncate/pop, whoosh-over-speech collision, opening chime masking, and whispered Hare voice). Note: the 5 s Windows speaker loopback recording (`soundcard` Media Foundation `temp_listen.wav`, deleted after upload) hit `SoundcardRuntimeWarning: data discontinuity in recording`, so its glitches were capture underruns — clean source review came from `diagnostic_reel.wav` (both remote File API uploads were deleted immediately).
- **Applying a new DSP edit directly inside Audacity's GUI:** I completed the real Review Desk **Edit in Audacity** → `Ctrl+Shift+E` → **Export to computer** → **Folder:** fix → overwrite WAV → desk `saved` round trip via `windows-desktop` MCP, keeping the edited PCM intact rather than running an Audacity DSP effect.
- **Windows OCR in `windows-desktop` MCP:** `win-ocr.exe` exited asking for `.NET 10.0` (only `8.0.13` installed), so GUI inspection used PrintWindow screenshots + native UIA (`desktop_discover`, `click_element`, `desktop_act`, `keyboard`) instead.
- **`riser` and `impact` procedural sounds:** `how_it_travelled` uses only `dissolve`, `fadeblack`, `cut`, and outro `fadeblack`, so `sfx_cuts.py` emitted only `whoosh` and `boom` (I did not judge `riser` or `impact` output because they were never generated).
- **Music bus and sidechain ducking in `mix.py`:** The sample has no music track and `script3d.py:1360` never passes `--music`, so music ducking was not exercised end to end.
- **Real pictured characters:** The repository's `how_it_travelled` folder contains no pictures, so all three 3D assets ran as stand-ins.
