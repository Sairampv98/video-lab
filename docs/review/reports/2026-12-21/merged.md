# video-lab: six expert reviews, merged (Part 3)

Producer's merge of the six reports in this folder. All six reviewed commit `16b4f80` of `linux-validation` on the same CPU-only Windows laptop. Merged by Claude, not by the model that wrote the reviews. I checked the top three findings against the code at `16b4f80`: they hold (details in fixes 1, 2 and 3).

How far to trust the evidence:

- Each reviewer rewrote a different line in scene s02, so run lengths differ (80.96 to 88.71 s). Step times, bitrates and defects agree across all six.
- Audio taste findings (whispery Hare, thin whoosh, a mispronounced word) rest partly on an AI listener (Gemini). Measurements (silence gaps, LUFS, true peak, durations) are solid. Taste needs one human listen.
- Several editor edits were done through scripts or command lines (Director: `filmcraft-cli`; Animator: headless Blender and a patch script for Godot markers; Sound designer: numpy, then a GUI export). "Worked" there means the file round trip works, not that a person used the window.
- Three reviewers (Animator, Sound designer, Mixing engineer) installed `google-genai` in a scratch folder and sent short audio clips to the Gemini API for listening checks. They say they deleted the uploads. The Animator labels it "requested"; check that this was what you wanted.

---

## 0. Walkthrough logs side by side

Roles: D = director, A = animator, V = VFX, S = sound designer, M = mixing engineer, U = UI/UX.
Run time of a full run: 22 to 24 minutes. Slow steps: `pages` 4.1 to 4.2 min, `grade` 13.1 to 15.2 min, `deliver` 1.7 to 2.2 min.

Steps that more than one expert found confusing or broken:

| Step | Who | What went wrong |
|---|---|---|
| 1 check, 12 validate | D A V S U | Never stops for review; U: "Looks right" is offered on an empty project. M: never checks `mix.json` or `sound_edits/`. |
| 2 pictures, 3 models | all six | The sample ships no pictures, so everything runs on stand-ins. D S: the stand-in carries the real lion's `bhasuraka.json` (dark spot on the cheek). A U: help says "the edit is kept", the card says the next run rebuilds. |
| 4 env | D A S U (V) | Help text still says "rootcause and loverocks"; the sheet is JSON numbers with no picture. |
| 5 vo, 7 shots, 8 godot, 13 plan | D A V S U | Contact sheets show counts or raw text (`.tscn`, JSON), not a picture. D S: the `shots` sheet stops at s04. |
| 6 voice | D A S M | s02 word timings are uneven (D A) or collapse into 10 ms (S); `s02.wav` peaks at -0.1 dB; the file says `am_michael` for a three-voice scene; the Hare reads as a whisper (D S M). |
| 9 render | D A S V | s02 is one static wide shot with a tree trunk through the crown (D A V). The sheet badges the silent clip "+ sound" (A S). |
| 10 pages, 11 vfx | all six | `pages` and `vfx` re-trigger each other forever under `--review stop`. The `pages` sheet shows 2 of 9 clips (D A V S U); `s05_fx` is missing from the `vfx` sheet (D V S). |
| 11 vfx | A V S | After a longer narration line, `s02_fx` goes black for about 1 s (VFX measured 12.63 to 13.71 s). |
| 11 vfx | D A V U | The s08 split screen cuts the lion in half and slices both cards. |
| 14 join, 17 grade | D V U | The `.mkv` masters show as a black 0:00 box in the desk's player. |
| 15 sfx | D A V S M | Only 2 sounds on 8 or 9 cuts, in 90 s stems that are 99% silence. S M U: Audacity export traps (below). |
| 16 mix | S M (D) | `mix.json` crashes or does nothing; no music bed (D V M); loudnorm falls back to dynamic (S M); D: "Made from" opens `script.json`, not `mix.json`. |
| 19 deliver | D A V S U | 420 to 460 MB, 41 to 46 Mbit/s for 81 to 89 s of video. Map label cut off at the left edge in the delivered picture (D A V S U). |
| 20 verify | D A V S M | Says `"ok": true` despite black frames, long silences, clipped labels and the 43 Mbit/s file. |

Edits at step A5:

| Role | Edit | Made | Saved | Reached the video | Kept on next run |
|---|---|---|---|---|---|
| D | FilmCraft on `join`: move, shorten, delete | yes (CLI) | yes | yes, but a dissolve became a hard cut and a marker was orphaned | yes |
| D | Caption text | yes | yes | yes | yes |
| A | Blender edit on the lion | **failed** on the sample (stand-in has no skin; `model_edit.py` says "run the models stage first") | not possible | not possible | not possible |
| A | Godot camera move | yes (9 markers by script) | yes (CLI export; the menu click did not fire) | yes | yes |
| V | EffectCraft: change layer, add layer | yes | yes | yes, but the new text also leaked into the s08 split | yes |
| S | Audacity: change a whoosh, add an extra sound | yes | yes (after the export-folder trap) | yes | yes (hashes match) |
| M | `mix.json` levels | yes | yes | **no, silent no-op** | file stays, but `--from mix` skips it |
| M | Audacity voice edit (-6 dB) | yes | yes (folder trap) | partly: the compressor and dynamic loudnorm gave back 4.2 dB of the cut | only with `--force` |
| U | Caption text | yes | yes | yes, but it queued a 17-minute re-render | yes |
| U | Audacity: change a whoosh | yes | yes (after the folder trap) | yes | mixed: the `sfx` step's preview still plays the unedited sound |

Six of ten edits worked end to end (three of those with a side effect). Four did not: the Blender edit on the sample, `mix.json`, the voice level, and the Audacity preview.

---

## 1. The ten fixes that matter most

Severities are the merged view. "Raised by" uses the role letters above.

**1. Break the `pages` <-> `vfx` loop.** Raised by: all six. Severity: blocker.
`pages` lists `{out}/clips.json` as an input (job.json line 16, which I checked) while `vfx` writes it, and `vfx` reads the `cards.json` that `pages` writes. Under `--review stop` you can never get past step 11 without `--from validate`.
Smallest fix: remove `{out}/clips.json` from `pages.inputs`, or have `vfx` write its own `clips_fx.json`. One line in `job.json`.

**2. A longer narration line leaves a black tail in the scene.** Raised by: A V S. Severity: blocker.
`vfx.py` sets the new composition length and reloads the footage, but never extends the footage layer's out-point (no out-point update appears anywhere in `vfx.py`; I checked). The last second of `s02_fx.mp4` is black, `plan` and `join` carry it into the cut, and `validate` and `verify` pass.
Smallest fix: extend the footage layer's out-point when the clip grows (`effectcraft-cli` `layer.timing`), and add an ffmpeg `blackdetect` to `validate` and `verify`.

**3. `mix.json` crashes or does nothing, and `mix` does not re-run when it changes.** Raised by: S M (D for the wrong "Made from" file). Severity: blocker.
`VIDEO_SCRIPT.md` line 37 documents `"stem_db": {"sfx_whoosh.wav": -12}`. `script3d.py` runs `float(v)` on every value, so that exact file crashes with `TypeError` (checked). `sfx_db` and `music_db` never reach the procedural stems, because they are passed as `--stems`. The `mix` stage in `job.json` (line 22) watches only `timeline.json` and `voice/*.wav`, so changes to `mix.json`, `sound_edits/` and `sfx/*.wav` are skipped without `--force`. A UTF-8 BOM from PowerShell also crashes the reader.
Smallest fix: read JSON with `utf-8-sig`, accept a per-stem dict in `mix.py`, route `sfx_db` to the stems, add the three missing inputs to `mix`.

**4. The review desk cannot show what the stages made.** Raised by: D A V S U. Severity: blocker for the desk, major elsewhere.
`joined.mkv` and `graded.mkv` (FFV1) play as a black box in Chrome (D V U). The `pages` sheet shows 2 of 9 clips and the `vfx` sheet omits `s05_fx` (D A V S U), because `review_files` in `job.json` lists too few files.
Smallest fix: write a small H.264 proxy next to each `.mkv` for the desk; list `{out}/clips/s*.mp4` and `*_fx.mp4` in `review_files`.

**5. The delivered file is huge and every tweak costs 15 minutes.** Raised by: D A V S U (M). Severity: major.
1080p is 420 to 460 MB at 41 to 46 Mbit/s for 81 to 89 s. `look.json` has `grain: 0.08` and `deliver.py` uses CRF 16, which also leaves visible snow on dark cards (D V). `grade` takes 13 to 15 of the 22 to 24 minutes.
Smallest fix: grain 0.01 to 0.02, CRF 18 to 22 with a `maxrate`, and a draft flag that skips `grade`.

**6. Dead silence and almost no sound design.** Raised by: D A V S M. Severity: major.
About 25 of 81 s sit below -38 dB, in eight gaps over 2.15 s (D, ffmpeg `silencedetect`); the gaps are digital zero (S). Only 2 sound events cover 8 to 9 cuts. The splash, card pops, pin drops and stamps make no sound, and there is no music or ambience. The outro boom runs 0.6 s past the end and the mix stops mid-waveform at about -29 dBFS, an audible click (S, M).
Smallest fix: a looped CC0 room-tone or ambience bed under the gaps, shorter `hold_s` and lead gaps (0.3 to 0.6 s), a cue file written by `pages` and `vfx` for splash and card sounds, and a 0.15 to 0.3 s fade-out plus padding so the mix ends exactly at the timeline length.

**7. Mastering is not what it reports, and `verify` rubber-stamps.** Raised by: S M (mastering); D A V S M (verify). Severity: major (Mixer: blocker).
`loudnorm` with `linear=true` silently falls back to `dynamic` (`mix.report.json` says so). A -6 dB hand cut came back as only -1.8 LU between scenes (M). The AAC in the final MP4 measures -0.9 dBTP, above the -1.0 ceiling (M). `mix.wav` is 33 to 75 ms shorter than the picture (S, M). `verify` reads only `mix.report.json`, so it never sees any of this.
Smallest fix: target -1.5 dBTP, put `alimiter` before `loudnorm`, warn when it goes dynamic, `apad` to the timeline length, and make `verify` run `ebur128`, `blackdetect` and `silencedetect` on the delivered MP4.

**8. Frame-edge defects in the picture.** Raised by: labels D A V S U; split screen D A V U. Severity: major (Director: blocker for the split).
Map callouts are cut off on the left ("...lila wa Dimna · about 750", at about 00:38 to 00:46). The s08 split screen centre-crops two full frames, slicing the lion and both cards. `vfx.py` lines 359 to 362 (per VFX) place full clips in half-width masks with no recentring.
Smallest fix: clamp the label box inside a 48 px margin in `tools/story/page.html`; give each split panel a crop centre, or feed it the clean plate without cards.

**9. Voices and word timing.** Raised by: D A S M. Severity: major.
Four words of the Hare's line fit in 0.58 to 0.71 s while "my king." takes 1.7 s (D A). On another reviewer's line, seven words collapsed into 10 ms (S), which breaks captions, jaw timing and word-triggered cards. The Hare reads as a whisper and the Lion as flat (D S M, with the AI-listener caveat above). Characters without face joints start their "talk" 0.5 to 1.3 s late (A).
Smallest fix: swap `af_nicole` for a brighter Kokoro voice; trim quiet tails before picking the gap, or use a CPU forced aligner (`faster-whisper`/`whisperx`, or Montreal Forced Aligner); level voices by BS.1770 loudness, not RMS; compute talk windows from `timing.json` for every character.

**10. Edit round trips in the desk have traps.** Raised by: S M U (Audacity); U (re-render); A U (Blender). Severity: major.
Audacity's `Ctrl+Shift+E` opens "Share to audio.com" first, and Export Audio remembers the last folder, which was another project's `sound_edits` (three reviewers). The desk calls any file whose mtime advanced "saved", so a `vfx` run that rewrote `s02.ecproj` turned one caption fix into a 17-minute re-render (U). The `sfx` step's preview plays the unedited sound after you edit it (U). On a stand-in, "Edit in Blender" silently opens a throwaway `.glb` that the next `models` run replaces (A U).
Smallest fix: list the stages and time before "Run on / re-render"; compare file hashes, not mtimes; put "Export to computer, then check the folder" in How to save; show the `sound_edits` copy on the `sfx` card; disable the Blender edit on stand-ins and say why.

Also worth doing, below the top ten:

- The sample has no pictures, so the whole face, bone and Blender workflow cannot be tried on it (all six noticed; A rated it blocker). Ship one CC0 character, or make the desk and `verify` say "stand-in" plainly.
- The first 3.5 s are an empty background, and there is no thumbnail stage (D).
- The end card shows two empty dashed boxes (V U); in s08 a card collides with the captions (V).
- Captions page: single-line fields clip long cues, the waveform has no zoom, saving resets scroll and playhead, and "Run on / re-render" stays disabled after a re-render (U D).
- The desk redraws every 2.5 s during a run and wipes a half-typed fix note and playback (U).
- `bones.py list` undercounts weights that Blender normalised to 0.5/0.5, and `bones.py` exits 0 on zero-vertex jaw, eye or mouth operations and on face score -1. `sheet3d` turned the real hare sheets into a headless needle shape, and a lion came out at 817k triangles (A, follow-up with your pictures). Add a mesh sanity check and decimation.
- `editor_import.py` keeps transition markers at old timestamps when scenes move (D).
- Stale text: `env` help ("loverocks"), duplicated headings ("models models"), `mix` "Made from" (D A S U).

---

## 2. Findings I think are wrong, overrated or out of scope

Wrong:

- **Mixer: "hare" is pronounced "hair".** Those are the same sound in English, so this is not a defect, and the proposed phoneme map for it would change nothing.
- **Sound designer: "the prompt had `video-lab.venv`".** The prompt files I generated have `video-lab\.venv`. This looks like a paste slip, not a repo problem.

Unverified until a person listens:

- **Mixer: "lives" read as /laɪvz/.** One reviewer, AI listener only; nobody else noticed it.

Severity too high:

- **Mixer: stems, per-scene EQ and de-essing, reverb per space, OMF/AAF/Reaper, audio EDL (marked blocker).** That is a professional hand-mix wishlist. For a solo CPU setup keep the cheap part: write `dx`, `mx` and `fx` stems that `mix.py` already builds before the final sum.
- **UI: the desk's fallback to a default install when `BLENDER` points to a missing path (marked major).** The comment and the behaviour disagree, but it is a minor mismatch.

Out of scope for a CPU-only, solo, open-source setup:

- **Director: Qwen3-TTS "when a GPU is available".** There is no GPU here.
- **Animator: Rigify, IK/FK, graph editor, ghosting, NLA, viseme blendshapes, spring bones.** A wishlist. Only Rhubarb or a forced aligner is cheap. The walk, trot and foot-slide critique is also unverified in action: the reviewer notes s02 has no walk.
- **Animator: the crown detaches from the head.** True only for stand-ins. With the real lion, the same reviewer saw `ATTACH lion_crown -> bhasuraka (head)` working.
- **VFX: depth, matte and OpenEXR passes from Godot, and a depth holdout for the splash.** Needs renderer changes that this setup is not suited to. A hand-drawn mask in EffectCraft is the cheap route. "Grade after cards" is a design choice; the real cost (grain on text) is covered by fix 5.
- **Mixer: ducking pump.** Tested with a synthetic chord pad, and the sample has no music. Retest with real music before changing the ducker.
- **Director: FilmCraft `timeline.move insert:true` splits a clip.** That is FilmCraft behaviour, so report it to FilmCraft. The marker bug in `editor_import.py` is ours (listed above).
- **UI: replace FilmCraft with Shotcut or Kdenlive because FilmCraft is closed source.** An owner's decision, not a defect; the Director found the FilmCraft round trip clean.
- **Real-pictures findings (jaw seam, forearm texture patches, hare collapse, 817k triangles).** They depend on your own pictures and `sheet3d`. They belong to the character tool, not the sample pipeline.
- **Mixer: `libfdk_aac`.** It is a non-free build; use the native `aac` at 256k or Opus instead.

---

## 3. What to do first

Three fixes that most improve the next video a viewer sees:

1. **Frame-edge defects (fix 8).** Visible in every run, and both fixes are small.
2. **The sound floor (fix 6).** About a third of the runtime is dead air, and the ending clicks.
3. **Voices and word timing (fix 9).** Heard in every scene, and a timing collapse also breaks captions and the jaw.

Three fixes that most improve the creator's workflow:

1. **Break the `pages` <-> `vfx` loop (fix 1).** Without it, the documented `--review stop` workflow cannot finish. One line.
2. **Make the desk show the work (fix 4).** After a 14-minute grade, the creator now sees a black box.
3. **A draft mode that skips `grade` and drops grain (fix 5).** It removes 13 to 15 minutes from a 22 to 24 minute run.

Fixes 2 and 3 (black tail, `mix.json`) are not in the picks only because they hit when a creator revises a line or a level. They corrupt the output silently and are one-file fixes, so do them in the same pass as fix 1.
