# PIPELINE: the meta wrapper — one job, many separate tools, a live status board

`tools/pipeline.py` runs a **job file** through the studio's separate programs and shows where the job is:
which tool is running, what it hands to the next one, how long it took, and which outputs exist.
It does not replace any stage script; each stage is still the real CLI (`render_shot.py`, `voice.py`,
`join.py`, `mix.py`, `grade.py`, `captions.py`, `deliver.py` ...) run as a subprocess.

## Job file (`pipeline_job.v1`)

```jsonc
{
  "format": "pipeline_job.v1", "name": "character_reel", "title": "...",
  "out": "D:/video-studio-out/round5/char_reel",
  "stages": [
    { "id": "join", "tool": "ffmpeg / numpy", "title": "Join the picture ...",
      "handoff": "timeline + clips -> joined.mkv (FFV1 lossless master)",
      "cmd": ["{py}", "-I", "{studio}/tools/join.py", "{out}/timeline.json", "--out", "{out}/joined.mkv", ...],
      "inputs": ["{out}/timeline.json"], "outputs": ["{out}/joined.mkv"] }
  ]
}
```

- Tokens expanded by the wrapper: `{py}` (this interpreter), `{studio}` (studio folder), `{out}` (the job's out
  folder), `{here}` (folder of JOB.json). Inputs and outputs may be **globs** (`{out}/clips/*.mp4`).
- **Handoff check (before a stage runs):** every listed input must exist; a missing one fails the stage at once
  with `handoff missing: <path>` — the handoff between tools is checked, not assumed.
- **Output check (after):** every promised output must exist (and be non-empty if `*`); a missing one fails the stage.
- **Resume:** a stage whose outputs exist and whose record is newer than its newest input is skipped
  (`--force` re-runs; `--from ID` / `--only a,b` select stages).
- `outputs: []` is allowed for check-only stages (e.g. `validate_scenes.py`): they run and record an exit code.

## Commands

```bash
PY=<venv python>
$PY -I tools/pipeline.py run    samples/character_reel/job.json [--from ID] [--only a,b] [--force] [--keep-going]
$PY -I tools/pipeline.py status samples/character_reel/job.json      # table + rewrite status files
$PY -I tools/pipeline.py check  samples/character_reel/job.json      # verify done stages' outputs
```

## Review stops and the review desk

```bash
$PY -I tools/pipeline.py run JOB --review stop     # pause after each stage with a contact sheet (exit code 3)
$PY -I tools/pipeline.py run JOB --review end      # run through, then build every sheet and OUT/review/index.html
$PY -I tools/pipeline.py approve JOB [STAGE|--all] # accept; run --review stop again to go on
$PY -I tools/pipeline.py note JOB STAGE "text"     # a fix note in OUT/review/notes.md (also editable by hand)
$PY -I tools/pipeline.py notes JOB [--json]        # open notes, for the person or the LLM making the fixes
$PY -I tools/pipeline.py resolve JOB STAGE [N|--all]
$PY -I tools/pipeline.py fix JOB [--review stop]   # re-run from the first stage with untried notes, forcing those stages
$PY -I tools/pipeline.py review JOB [--stage S]    # rebuild sheets without running anything
$PY -I tools/pipeline.py desk JOB                  # the review desk window (tools/review_desk.py)
```

A contact sheet (`tools/review.py`) shows what the stage left: 8 frames of one video or the middle frame of each clip,
waveforms with length, peak, RMS and loudness, a clay render of each GLB from three sides, picture thumbnails, the
numbers in each JSON and the first lines of text files. A rebuilt sheet keeps the last one as `prev.jpg` and lists what
changed (files by content hash, numbers by value). A stage with `"review": false`, or with nothing to show, never stops.
`"review_files": [...]` adds files to look at beyond the stage's outputs.

A stage that re-runs after it was accepted becomes `stale` and asks for a new look in stop mode. `fix` remembers which
notes it already tried, so it does not loop; `--again` re-runs them anyway.

The review desk serves a page on 127.0.0.1 with a one-time key and opens it in Chrome's app mode. Each stage's assets
play or turn in 3D (three.js), one or two at a time (side by side or flipped with the space bar). Edit buttons open the
program that owns the file: Godot on the shot scene, EffectCraft on the scene's `.ecproj`, Shotcut on the exported edit
(read back with `editor_import.py` on save), Blender on a GLB (saving the .blend writes the GLB back), Audacity on a
sound, a text editor on `script.json` or `look.json`. Programs come from studio.env: `GODOT_EDITOR` or `GODOT`,
`EFFECTCRAFT`, `SHOTCUT`, `BLENDER`, `AUDACITY`, `IMAGE_EDITOR`, `TEXT_EDITOR`. The desk sees a saved file change, or
you press Keep as is; "Run on / re-render" runs the pipeline from the first stage your edits feed, or, with no saved edits, carries on from where it stopped. Pictures and prompts shows your
pictures beside the prompts that asked for them, saves a changed description to the script (the old one stays as
`script.json.bak`) and takes new pictures, keeping the old ones in `pictures/<id>/_old/<time>/`.

## The board

Every run writes two files into the job's out folder:

- `status.html` — open in a browser: progress bar, headline (`running / next: 'grade'`, `stopped at 'x'`,
  `complete`), one card per stage with a state chip (`done`, `running`, `failed`, `pending`, `drift`), a tool badge,
  the handoff sentence, wall time, output file names with sizes and the last log lines. It refreshes itself every
  20 s while a job is unfinished.
- `pipeline_status.json` — the same data machine-readable: per-stage state, timings, tail, output paths,
  `job` snapshot and `status` block (`progress`, `headline`, `current`).
- `status` also prints a table to the terminal.

## Status meanings

| state | meaning |
|---|---|
| `pending` | not run, no outputs present |
| `running` | started, no end yet (if the wrapper was killed, the board shows the stale start time) |
| `done` | exited 0 and every promised output exists |
| `failed` | exited non-zero, or outputs missing after the run (with `exit`, or `handoff missing: ...`) |
| `drift` | recorded done but an output has since disappeared (e.g. deleted by hand) |
| `present` | outputs exist but this wrapper has no record (e.g. built before the job file) |

## First real job: `samples/character_reel/job.json`

A ~60 s end-to-end film ("Character reel: one minute through the studio") that exercises every handoff:

| # | stage | tool | handoff |
|---|---|---|---|
| 1 | `models` | owner pack | `character-test/model.bin` + `monkey.bin` (glTF binaries) → `models/{girl,monkey}.glb` |
| 2 | `clips` | Godot 4.8 | 6 shots (girl ×4, monkey ×2, `pretty` look, 30 fps, 180 frames each) → `clips/*.mp4` |
| 3 | `scenes` | python | 6 Godot clips + 4 sample clips → `character_reel.scenes.v1.json` + `clips.json` |
| 4 | `validate` | validate_scenes | scene list against the schema/rules |
| 5 | `plan` | plan_timeline | → `timeline.json` (10 scenes, 10 blends, 60.0 s @ 30 fps) |
| 6 | `join` | join.py | → `joined.mkv` (FFV1, only blend windows re-encoded) |
| 7 | `sfx` | sfx_cuts | → `sfx/sfx_*.wav` (whoosh/riser/boom/impact) |
| 8 | `voice` | Kokoro 82M | 10 narration lines → `voice/*.wav` + `.timing.json` |
| 9 | `mix` | mix.py | voice + stems, ducked, −14 LUFS / −1 dBTP → `mix.wav` |
| 10 | `grade` | grade.py | look: warm multiply, bloom, vignette, grain → `graded.mkv` |
| 11 | `captions` | captions.py | → `captions.{srt,vtt,ass}`, `chapters.txt`, `description.txt` |
| 12 | `deliver` | deliver.py | → `character_reel_1080p.mp4`, `_720p.mp4`, sheet, manifest, EDL |
| 13 | `verify` | build.py | → `verify.json`: duration vs timeline, 1920×1080, audio, loudness ok, sidecars |

The stage glue for this job (model copy, Godot shot/camera definitions, scene list, mix argument list, final
checks) lives in `samples/character_reel/build.py`; the look in `samples/character_reel/look.json`.

Notes that came up building it:
- The sheet3d characters face **+X** in Blender coordinates (not −Y), so every camera in `build.py` sits on +X.
  A preview still per shot (`build.py clips OUT --preview`, one frame each) is the quick way to check framing;
  measured foreground height at frame 45: front 0.65, orbit 0.85, close-up 0.90, low 0.66 (girl 1.6 m) and
  front 0.74 / orbit 0.71 (monkey 1.0 m).
- `grade.py` is the long pole (~0.41 s/frame at 1080p: ~12 min for 1800 frames), so the whole 60 s job takes
  about 15–20 min on this laptop, run detached while the board is polled.
