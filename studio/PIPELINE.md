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
