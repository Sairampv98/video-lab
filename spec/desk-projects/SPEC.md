# Desk-projects: more than one film

State: **approved** by SAI on 1 January 2027; P1 to P3 built in batch 92 and P4 to P8 in batch 93 (2 January); the Windows side waits for SAI's computer. Index: [../INDEX.md](../INDEX.md). Needs: K5, R1.

Batch 92: the list is the first entry of the menu, "Projects and New video" (`start_desk.list_projects`, the desk's `open_project`, `stop_project`); the length is the finished film's, or reckoned from the script's words; every page request names its project, and a page drawn for another project saves nothing (`tests/test_desk_projects.py`).

Batch 93: Copy gives the copy a new id (`<id>_copy`, an example's `my_<id>`) in script.json, job.json and every step's file
names, and a new out folder; Rename keeps the id, so no step runs again; Put away moves the folder to
`VIDEO_LAB_PROJECTS/put_away` (its out folder stays), Bring back moves it back; Free space removes the steps' outputs, their
`work` folder and logs in the out folder, never the project folder, `review/`, `thumbnails/`, an editor's project or a file
the desk opened for an edit. An example is a folder of `studio/projects` whose job.json git keeps; it is never renamed, put
away or freed in place. So that git status stays clean, VIDEO_LAB_PROJECTS now defaults to `~/video-lab-projects`.

## Why

The desk shows one project: the one it was started with. Another film needs a command.

## What already exists

`start_desk.py` opens the last project. `new_project.py` makes one. `Desk.__init__` in `review_desk.py` takes one job file and reads everything from it. Films and their outputs lie in different places: the project folder holds the script, the out folder holds the steps.

## Requirements

| No. | Requirement | Check |
|---|---|---|
| P1 | The first page lists all projects: title, a picture, date, length, state. | Every folder with a job file under `studio/projects` and in the user's project folder is listed, a broken one with its reason |
| P2 | "Open" changes the project without starting the desk again. | Open A, then B: every page shows B, nothing of A is saved into B |
| P3 | A run that is going keeps going, or is stopped, as you choose. It is never lost from sight. | Start a run in A, open B: the list shows A as running, with "Stop" |
| P4 | "Copy" makes a new project with its own name and its own out folder. | The copy runs to the end, also step "deliver" (the audit's copy failed there) |
| P5 | "Rename" changes the title and the folder, and the film still runs without new renders. | Renamed, run: steps that did not change are skipped |
| P6 | "Put away" moves a project to an archive folder that the page can bring back. The desk has no button that deletes for good. | Put away and brought back: the same files |
| P7 | The list shows how much disk space each project uses, and "Free space" removes only files that a run can make again. | Before and after: script, pictures, own sounds and edits are untouched; a run brings the film back |
| P8 | The examples that came with video-lab open as a copy. The copy has every model, picture and sound that the film uses. | Opening `last_ferry` and saving leaves `git status` clean, and the copy renders |

## What it cannot do

One person at a time. No sharing between computers; git does that.

## Done when

P1 to P8 pass on Linux and on Windows.

## Questions for SAI

Answered on 1 January 2027: examples open as copies, and the copy brings all its assets. Keeping assets for later films is the part [library](../library/SPEC.md).
