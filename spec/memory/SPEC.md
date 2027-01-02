# Memory: a new session knows what exists

State: **approved** by SAI on 1 January 2027. Index: [../INDEX.md](../INDEX.md)

## Why

SAI: after clearing a session the progress seems lost, and new sessions start building before they read what is there and think about why.

## What already exists

`AGENTS.md` with five rules, loaded in every session. Private notes on SAI's computer, which the cloud machine cannot see. Long hand-over files that nobody reads to the end. Since today: the audit and these specs.

Since batch 86: `docs/CAPABILITIES.md` (M1), `docs/NOW.md` (M2), rule 6 in `AGENTS.md` (M3), check 6 in `studio/tools/newpc_check.py` with `studio/tests/test_memory.py` (M4), the rule in `spec/CLOUD_START.md` (M5). The fresh-session checks of M1 and M3 use [questions.md](questions.md). On 2 January 2027 the session of batch 88 answered 9 of the 11 from these files alone, one partly (it could not name `keep_version`); answer 2 was stale after batch 87 and was corrected. It said what exists before building (M3).

## Requirements

| No. | Requirement | Check |
|---|---|---|
| M1 | `docs/CAPABILITIES.md`, at most 150 lines: each ability, its file, its limit, in the desk or not. Made from the audit's section 6. | Ten questions of the kind "can it ...?" are answered right by a fresh session that read only this file |
| M2 | `docs/NOW.md`, at most 40 lines: what is being built, by whom, on which branch, what is next, what waits for SAI. Replaced, not added to. | It is at most one working day old when a batch ends |
| M3 | `AGENTS.md` gets rule 6: before building, read `docs/NOW.md`, `spec/INDEX.md` and the part; then say in the chat what exists, why this is needed, what it will not do. | The rule is in the file, and the first answer of a fresh session does it |
| M4 | A check in `newpc_check.py` or a test: files named in `CAPABILITIES.md`, `NOW.md` and `spec/` exist; the length limits hold; each tool in `studio/tools` is named once or listed as internal. | Remove a tool's line: the check fails and names it |
| M5 | A batch is done only when `NOW.md` and, if something new can be done, `CAPABILITIES.md` are changed in the same commit. | Written in the batch rules |

No private matter goes into these files: the repo is public.

## What it cannot do

It cannot force a model to think. It makes the right reading short, and M4 keeps it true.

## Done when

M1 to M5 pass, and a fresh cloud session is asked for something that already exists and says so instead of building it.

## Questions for SAI

Answered on 1 January 2027: rule 6 may be added to `AGENTS.md`. Finding old assets again also belongs to memory, in SAI's words; it has its own part, [library](../library/SPEC.md).
