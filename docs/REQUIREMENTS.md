# What video-lab must do for the person who uses it

SAI, 25 Dec 2026: the tool gives the same result every time, a person can make a video with it without an LLM, and it checks
what it needs and guides the person to what is missing. This page says what is true today and what is still to be built.
Characters have their own page: `CHARACTER_REQUIREMENTS.md`.

## 1. The same files give the same video

| | State |
|---|---|
| Whole video made twice on one Linux machine | **Tested in December:** both final videos the same frame for frame, 61 of 64 files the same. One real fault was found and mended (`plan/PHASE3_STEP11_REBUILD_TEST.md`). Tool: `studio/tools/rebuild_check.py` |
| Programs and models | Pinned by version and sha256 (`studio/VERSIONS.lock.json`); `studio/tools/check_pins.py` reports any change |
| Windows against Linux, one graphics card against another | **Not tested.** Some pixels may differ |
| Steps added since that test (cloth and hair on the graphics card, MakeHuman people, new characters) | **Not tested as a whole.** The test has to be run again |
| Pictures, 3D models or words made by an AI model | Can't be promised. Rule: the result is saved in the project as a file, and the video is made from the file |

To build: **R1** run the rebuild test again with the newer steps; **R2** the same project on Windows and Linux, with the difference written down.

## 2. A person can make a video without an LLM

Works today: `script3d.py new`, a checker in plain sentences, 34 ready characters, and the desk with a form for the script,
pictures, models, voices, pauses, captions and thumbnail. A one-scene video was made from the desk alone (`studio/WITHOUT_AN_LLM.md`).

Missing:

- **R3** Starting without a command line: one file to double-click that opens the desk, with "New video" on its first page.
- **R4** A test by a person who has never seen the tool. So far only Claude has tried it.
- **R5** The editor for characters, props and places (`ASSET_EDITOR_PLAN.md`).

## 3. What the computer needs

The list exists only in pieces (`GET_EVERYTHING.md`, `studio/ENV.md`), written for Claude or a developer. `check_pins.py` compares
versions with the lock file; it doesn't explain what a program is for, whether you need it, or how to get it. The Windows installer
defaults to the folders of SAI's laptop. A missing setting stops the run with "NAME is not set".

| Kind | What |
|---|---|
| **Computer** | Windows 11 or Linux (tested on Ubuntu 24.04). No NVIDIA card needed for a normal video. The least memory, disk space and graphics card: **not measured yet** (tested with 16 GB on Linux; the Windows downloads alone are 7.4 GB) |
| **Always** | Python with the pinned packages, Node, Chrome, ffmpeg, Godot 4.8, the Kokoro voice, the repo with its own sheet3d programs |
| **For some steps** | EffectCraft (effects), Blender (edits, MakeHuman people), Natron, Shotcut, Stable Audio (music), Audacity (sound edits) |
| **Optional, large** | TRELLIS, TripoSR, Qwen pictures: an NVIDIA card or a free Colab T4 |
| **From the person** | A story. Pictures only for an original character. No paid account |

To build:

- **R6** `studio/tools/setup_check.py`: one line for each item of the table: found or not, what it is for, needed or optional, and the exact
  next step. It also checks free disk space, memory and the graphics card. It changes nothing. With `--job` it names only what that video needs.
- **R7** The pipeline runs R6 before its first stage and stops with those sentences, not in the middle of a long run.
- **R8** The same list as a "Set up" page on the desk, green and red.
- **R9** An installer that asks for the folder and needs no knowledge of the repo; licences are shown, and the person accepts them.
- **R10** One guide for a new person, `docs/START_HERE.md`: from an empty computer to the first video, tried on a clean machine.

Order: R6, R7, R8, R10, R3, R1, R2, R9, R4. R6 with R7 is batch 13 of `CLOUD_BATCHES.md`, R8 is batch 14.
