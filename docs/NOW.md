# Now

Updated: 2027-01-02. Replaced at the end of every batch, never added to (spec/memory M2). At most 40 lines.

## Being built

- **The specs** (spec/INDEX.md): batches 84 to 95 on the cloud machine, one at a time, on the branch `desk-spec` (made from
  `linux-validation`). One session at a time on that branch; each batch waits for SAI's yes before the next.
- Done on `desk-spec`: batch 84 and 85 (desk-safe K1 to K11), batch 86 (memory M1 to M5), batch 87 (desk-script S1 to S5:
  dialogue), batch 88 (desk-script S6 to S12: transitions and camera in the form, one check for form and step, Shotcut
  transitions back into script.json), batches 89 and 90 (desk-run R1 to R11: Stop, stopped steps, half-made files, the
  reason first, the top line, one step or from a step, notes run again or closed, approvals taken back, the live line,
  no invented times, --only exit code), batches 96 and 97 (learning T1 to T7: the learning record of choices, `tools/learn.py`, the mark after a render, the export
  split by film), batch 91 (direction D1 to D3: blur gets a renderer that can blur, lens and focus
  refused, a person inside a set piece warned).
- The fresh-session check of memory passed on 2 January (9 of 11; a stale answer in spec/memory/questions.md fixed).
- Merged into `linux-validation` on 2 January 2027 after the tests on Windows. Nothing goes to `linux-validation` or `main` from the cloud.

## Next

- Batches 92 to 95 in the order of spec/CLOUD_START.md, each after SAI's yes. This session has done three batches (96, 97, 91):
  the batch rules ask for a fresh session for the next one. The merge of origin/linux-validation is in (7ebe359).
- What the batches left open: spec/OPEN.md.

## Waits for SAI

- A yes before each batch.
- The learning record is off after a fresh clone, SAI's computer too: one click on Set up ("Record my choices") turns it on.
- K12 (a Windows setup without a keyboard never starts a large download) and the Windows side of P1 to P8. Stop on Windows
  (R1) was tested and mended there on 2 January 2027.
- The open questions in spec/OPEN.md marked "ask SAI" (new: S10 saves with the problem named, or refuses to save).

## Not ours here

`sheet3d/`, the Godot plugin in `studio/tools/tinynedo`, the generators, look and colour: tests for those run elsewhere.
