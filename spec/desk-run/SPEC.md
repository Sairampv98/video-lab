# Desk-run: a person controls the run

State: **approved** by SAI on 1 January 2027. Index: [../INDEX.md](../INDEX.md). Needs: K7.

## Why

Today a run cannot be stopped in the desk. When it stops by itself, the reason is only in a small log. An open note blocks the film while the top line says "complete".

## What already exists

| Ability | Where |
|---|---|
| Run, draft, stop after each step | `review_desk.py`: `rerender`; `pipeline.py`: `run_job` |
| `--from`, `--only`, `--force`, notes, `fix`, `fix --again`, approvals | `pipeline.py`, by command only |
| State of each step | `pipeline.py`: `build_status`, status file in the out folder |

The desk starts `pipeline.py` as its own program. Keep it that way: everything below must also work by command.

Since batch 89: each step runs as a group of its own (`pipeline.py`: `run_step`); `stop_run` and `end_tree` end the run and every program it started, found through their parents (Linux) or `taskkill /T` (Windows); `pipeline.py stop JOB`; the desk's Stop (`review_desk.py`: `stop`, `/api/stop`). `reconcile` marks a step whose run ended as stopped and `drop_half_made` takes away what it wrote in that run. `reason_of` keeps a failed step's reason; `waits_for` writes the top line. Tests: `studio/tests/test_desk_run.py`.

Since batch 90: `run --redo STEP` and the desk's `run_step` (R6), `stage_view`'s `out_of_date`; `fix --stage S --again` and the desk's `fix_note`, Close the note through `resolve` (R7); `pipeline.py unapprove` (R8); each step's log in `OUT/run_logs/` while it runs and `live` for the top line, the desk asks every 2 s (R9); `run_plan` gives `last_s` None for a step never run (R10); `--only` asks only about the chosen steps (R11).

## Requirements

| No. | Requirement | Check |
|---|---|---|
| R1 | "Stop" ends the run and all programs that it started, and no others. | Stop during "render": no Godot, browser or ffmpeg of this run is left. One that was open before still runs |
| R2 | A stopped or killed step is shown as "stopped", never as "running" or "done", and runs again next time. | Kill the run from outside, open the desk: "stopped" (fault 31) |
| R3 | Half-made files of a stopped step are not used. | Stop in "render", run on: the film equals one made without a stop |
| R4 | When a step fails, its page shows the reason first: one sentence, then the last lines of the log. | The script of fault 1, made by hand: the reason is on the page of "validate" |
| R5 | The top line says what the film waits for: a failure, an open note, your look, or nothing. | An open note: the top line names the step and the note (fault 23) |
| R6 | Each step page has "Run only this step" and "Run from here". | Both work, and say which later steps are now out of date |
| R7 | Each note has "Run again with this note" and "Close the note". | The same result as `pipeline.py fix` and `fix --again` |
| R8 | An approval can be taken back. | "Looks right", then "Take back": the step waits again |
| R9 | While it runs, the page shows the step, the time so far and the newest log line. | Seen in the browser test, renewed at least every 2 s |
| R10 | The plan before a run does not invent a time. | No earlier run: "not known yet", not "about 1 s" (fault 11) |
| R11 | `pipeline.py run --only` ends with 0 when the chosen steps worked. | Exit codes for a good and a bad step (fault 28) |

## What it cannot do

It does not make steps faster. A step has no time limit: a long render is not a fault. R9 shows that it is alive.

## Done when

R1 to R11 pass on Linux and on Windows. R1 needs a test on each, because programs are stopped in different ways there.

## Questions for SAI

None.
