# Now

Updated: 2027-01-02. Replaced at the end of every batch, never added to (spec/memory M2). At most 40 lines.

## Being built

- **The specs** (spec/INDEX.md): batches 84 to 97 on the cloud machine, one at a time, on the branch `desk-spec` (made from
  `linux-validation`). One session at a time on that branch; each batch waits for SAI's yes before the next.
- Done on `desk-spec`: batch 84 and 85 (desk-safe K1 to K11), batch 86 (memory M1 to M5), batches 87 and 88 (desk-script
  S1 to S12), batches 89 and 90 (desk-run R1 to R11), batches 96 and 97 (learning T1 to T7), batch 91 (direction D1 to D3),
  batch 92 (desk-projects P1 to P3: the first page lists every project with title, picture, date, length and state, a
  broken one with its reason; Open turns the desk to another project without a restart, and a page still drawn for the
  old one saves nothing; a run going in the old one keeps going or is stopped, as you choose, with Stop on the list),
  batch 93 (desk-projects P4 to P8: Copy with its own id and out folder, Rename without new renders, Put away and Bring
  back, the disk each project uses and Free space, examples open as a copy; new projects go to ~/video-lab-projects),
  batch 94 (library A1, A2, A4, A5, A8, A11, A12: one library folder for all films, Keep in library on a step's page,
  a Library page with search that forgives typing mistakes, never kept twice, the list built again, `library.py find`).
- Batches 92 to 94 were done by one fresh session, started on SAI's yes after batch 91.
- Batches 84 to 91, 96 and 97 were merged into `linux-validation` on 2 January 2027 after the tests on Windows; batches 92
  to 94 wait for SAI's Windows computer. Nothing goes to `linux-validation` or `main` from the cloud.

## Next

- Batch 95 (library A3, A6, A7, A9, A10, A13) after SAI's yes. This session has done three batches (92, 93, 94): the
  batch rules ask for a fresh session for the next one.
- What the batches left open: spec/OPEN.md.

## Waits for SAI

- A yes before each batch. On SAI's computer: `VIDEO_LAB_LIBRARY=D:\video-studio-library` in studio.local.env (library question 1).
- The learning record is off after a fresh clone, SAI's computer too: one click on Set up ("Record my choices") turns it on.
- K12 (a Windows setup without a keyboard never starts a large download) and the Windows side of P1 to P8
  (`tests/test_desk_projects.py` runs there too). Stop on Windows (R1) was tested and mended there on 2 January 2027.
- The open questions in spec/OPEN.md marked "ask SAI" (new: should the desk open on the Projects list; is
  ~/video-lab-projects the right folder for new projects).

## Not ours here

`sheet3d/`, the Godot plugin in `studio/tools/tinynedo`, the generators, look and colour: tests for those run elsewhere.
