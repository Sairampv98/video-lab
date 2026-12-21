# Phase 3, step 15: labels, voices and desk traps (expert-review fixes 8, 9 and 10)

SAI's choice 1 in `docs/DECISIONS.md` on 21 Dec 2026. The findings are in `docs/review/reports/2026-12-21/merged.md`.
The round started from nothing on a fresh Linux cloud machine (4 cores, no GPU), set up from the
`toolchain-linux-2026-12-19` release as `docs/GET_EVERYTHING.md` says, with SAI's pictures copied into
`projects/<id>/pictures/` (gitignored).

## Before the fixes: setup, tests and a draft run

| Check | Result |
|---|---|
| Setup from the release zips | passed; one fault: the script rewrote `studio.linux.env` without the review desk's `EFFECTCRAFT` key (fixed: it writes it, plus `BLENDER_PY`, `FILMCRAFT_CLI` and `AUDACITY` when they are installed) |
| Tests (10 files) | 88 pass, 1 skipped (FilmCraft CLI not built here) |
| Draft run of how_it_travelled | 20 of 20 steps, `verify.json` ok, 86.7 s video, -14.2 LUFS, -1.9 dBTP, no black, no silences, 4 models from pictures and no stand-ins. 16 min |

Chrome tried to reach `www.google.com` during the pages step and the tests (blocked by the network here, harmless).
`browser.mjs` now starts Chrome with the same "no calls home" flags as `capture.mjs`.

## Fix 8: frame edges

| Finding | What changed |
|---|---|
| Map callouts cut off at the left ("...lila wa Dimna · about 750") | `tools/story/page.html` keeps every callout box and pin label inside a 48 px margin, frame by frame as the camera moves. The box moves; its leader line still starts at the pin and stretches to reach it (`keepIn`) |
| The s08 split cuts the lion in half and slices both cards | A split or columns panel now shows its scene **as rendered, without its cards and effects** (`"with_fx": true` keeps them), and a 3D panel **frames its cast**: `vfx.py panel_frame` follows every character over the part the panel shows and puts their middle in the panel, made smaller (down to 0.55) when they are wider than the panel, never showing past the picture's edge. A panel can be framed by hand: `{"scene": "s02", "focus": 0.4, "zoom": 0.8}` |

In s08 the well scene now shows the hare, the well and the lion whole (zoom 0.69, with the night paper above and
below), next to the map without its "Kalila wa Dimna" card. A map panel keeps its middle; give it `"focus"` to show
another part of the map.

## The full run after the fixes

20 of 20 steps, `verify.json` ok: 85.0 s (1.7 s shorter, the new voices speak faster), -14.2 LUFS, -1.5 dBTP
delivered, no black, no silences over 1 s, no warnings. 1080p file 37 MB. Grade 411 s, deliver 152 s, render 241 s,
pages 328 s. The talk clip in s02 now starts on "Your" (the Hare) and on "Then" (the Lion).

## Fix 9: voices and word timing

**Word times are exact now.** Kokoro decides how many audio frames each phoneme gets before it makes the sound; the
published `kokoro-v1.0.onnx` only does not output them. `voice.py load_kokoro()` adds that tensor
(`/encoder/Clip_output_0`) as a second output of the graph, in memory, and kokoro-onnx 0.6.1 then reports when every
phoneme is spoken. The audio is the same to the last sample (tested). Phonemes are grouped into words at their spaces,
a word is timed from its first to its last sound (a comma's frames are the pause after it), and a word that is several
phoneme words ("750" is "seven hundred fifty") is matched by phonemizing it alone. No new download, no forced aligner.
`timing.json` says `"word_times": "model"`; without the onnx package it falls back to the old estimate.

The Hare's line, as a reviewer found it (old estimate) and now:

| Word | old start-end (s) | model start-end (s) |
|---|---|---|
| Your | 0.04-0.17 | 0.09-0.24 |
| rival | 0.17-0.32 | 0.29-0.99 |
| lives | 0.32-0.47 | 1.11-1.51 |
| down | 0.47-0.60 | 1.56-1.79 |
| there, | 0.60-0.75 | 1.84-2.14 |
| my | 1.06-1.70 | 2.27-2.42 |
| king. | 1.70-2.77 | 2.46-2.86 |

The old estimate picked the longest quiet gap as the comma, which was a pause inside "rival"; five words got 0.7 s and
"my king." got 1.7 s. Captions, the jaw and word-triggered cards all use these times.

**Levelled by loudness, not RMS.** Each line of a several-voice scene is set to -20 LUFS measured as in ITU-R
BS.1770-4 (K-weighting, 400 ms blocks, -70 and -10 gates; `voice.lufs`), so a breathy voice is no longer judged by
its peaks. Tested against the standard: a full-scale 997 Hz sine reads -3.01 LUFS.

**Voices.** The Hare was `af_nicole` (a whisper voice, also 30% slower) and is now `af_heart`; the Lion was `am_onyx`
(very dark, spectral centre about 1.1 kHz) and is now `am_fenrir` (about 2.1 kHz). Samples of five Hare and four Lion
candidates are in the round's zip (`voice_auditions/`); the choice is SAI's (DECISIONS.md 1a).

**Talk clip for every character.** `script3d.py voice_windows` reads the scene's word times for each character's own
lines, so a character without face joints starts and stops its talk clip on its words too (it started 0.5 to 1.3 s
late), and a character with two lines in a scene talks twice instead of through the other's line.

## Fix 10: desk traps

| Trap | What changed |
|---|---|
| Audacity's Ctrl+Shift+E offers audio.com first; Export remembers another project's folder | **How to save** says: choose Export to computer, set Folder to the one shown (Copy path), same name, WAV, replace, then Show in folder and check the file's time |
| A vfx run rewrote an open `.ecproj`, so one caption fix queued a 17-minute re-render | The desk compares **file hashes**, not only times: a save with no change is not an edit, and a file changed while a pipeline step ran (from the desk or a command line) is the run's, not yours |
| "Run on / re-render" starts without saying what | It first lists the steps it will run, how long each took last time, the total, and the saved edits that caused it; Cancel stops it |
| The sfx step's preview plays the sound from before your edit | An audio file with your copy in `sound_edits/` shows **your copy** (the one the mix uses) above what the step made |
| "Edit in Blender" on a stand-in opens a file the next run replaces | A stand-in (`models.json` source not "pictures") has no Blender edit; the row says it is a stand-in and which pictures folder to fill |

## Tests

96 tests pass (1 skipped: FilmCraft). New: `tests/test_voice.py` (7: loudness against the standard, word times from
phonemes, numbers, mismatched counts, the real model's times and unchanged audio, lines levelled within 1 LU) and two
desk tests in `tests/test_review.py` (touch without change, a run rewriting an open file, the run list, stand-ins).

## Still open from the reviews

See DECISIONS.md choice 1: the desk redrawing over a half-typed note, the Captions page, the s08 card over the
captions, the empty first 3.5 s, the end card's empty boxes, stale help text, `editor_import` markers, `bones.py` exit
codes and a triangle limit for very big models.
