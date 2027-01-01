# Now

Updated: 2027-01-01. Replaced at the end of every batch, never added to (spec/memory M2). At most 40 lines.

## Being built

- **The specs** (spec/INDEX.md): batches 84 to 95 on the cloud machine, one at a time, on the branch `desk-spec` (made from
  `linux-validation`). One session at a time on that branch; each batch waits for SAI's yes before the next.
- Done on `desk-spec`: batch 84 and 85 (desk-safe K1 to K11), batch 86 (memory M1 to M5: this file, docs/CAPABILITIES.md,
  rule 6 in AGENTS.md, the check in `studio/tools/newpc_check.py`), batch 87 (desk-script S1 to S5: dialogue in the Script form).
- Not merged: SAI's Windows computer tests `desk-spec` and merges. Nothing goes to `linux-validation` or `main` from the cloud.

## Next

- Batch 88: desk-script S6 to S12 (transitions, camera, one check for the form and the step). Then 89 to 95 in the order of
  spec/CLOUD_START.md.
- What the batches left open: spec/OPEN.md.

## Waits for SAI

- A yes before each batch.
- K12 (a Windows setup without a keyboard never starts a large download) and the Windows side of R1 and P1 to P8.
- The ten questions in spec/memory/questions.md, asked of a fresh session (the check of M1 and M3).
- The open questions in spec/OPEN.md marked "ask SAI".

## Not ours here

`sheet3d/`, the Godot plugin in `studio/tools/tinynedo`, the generators, look and colour: tests for those run elsewhere.
