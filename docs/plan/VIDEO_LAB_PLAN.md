# Plan: script and pictures in, video and editable project files out

Written 2026-12-19 for SAI. Status on 19 Dec, night: phase 1 done on branch `linux-validation` (see
`docs/nebula/NEBULA_TESTS.md`, `studio/LINUX.md` and the `toolchain-linux-2026-12-19` release). Phase 2 steps 4 to 6
done and tested on a 62-second story (see `docs/plan/PHASE2_STEPS_4-6.md`); step 7, Godot two-way editing, done (see
`docs/plan/PHASE2_STEP7_GODOT_TWO_WAY.md`), then walk and talk clips (`docs/plan/PHASE2_WALK_CLIPS.md`) and step 8,
the VFX layer in EffectCraft (`docs/plan/PHASE2_STEP8_VFX.md`), and step 9, the story channel's pages, cards and
split screens (`docs/plan/PHASE2_STEP9_STORY_STAGES.md`). Phase 2 is done. Phase 3, step 10, review stops and
the review desk, done on 20 Dec (`docs/plan/PHASE3_STEP10_REVIEW_STOPS.md`); step 11, the rebuild test, done the same day
(`docs/plan/PHASE3_STEP11_REBUILD_TEST.md`). Phase 3 is done; phase 4 is not started.

## 1. The vision, as I understand it

1. SAI writes a script from a template, and can edit it by hand.
2. The same template lists every character, prop and environment with a picture prompt. SAI makes those pictures in
   an image model.
3. An LLM with video-lab takes the script and the pictures and makes the video one stage at a time. Two modes:
   - review each stage before the next one starts, or
   - run to the end first, then rounds of fixes after SAI watches it.
4. Alongside the video come **project files** for each layer: Godot animation and cameras, SVG art, VFX, and the edit
   (composition). Each layer syncs both ways: an edit in the tool flows back into the project file, and a change to
   the file shows up in the tool.
5. From the project files alone, SAI can rebuild the video without an LLM.

## 2. The rule that makes this work

The LLM only writes **data files**. Every stage is a plain script that reads data files and writes outputs, so the
same files always give the same video. Then "rebuild without an LLM" is just `pipeline.py run <project>`.

One folder per video:

| Layer | Project file (the source of truth) | Edited by hand in | Two-way today? |
|---|---|---|---|
| Script and cast | `script.md`, `cast.json` | any text editor | yes (it is the source) |
| Scenes and timing | `scenes.v1.json` | text editor, Shotcut | yes (Shotcut bridge) |
| Characters and props | sheets + `*.sculpta` / `*.sculta` + GLB | Blender for touch-ups | one way (sheet3d writes them) |
| Environments | rootcause / loverocks scene files + GLB | Godot | not built |
| 3D shots: animation and cameras | `shots/*.shotspec.json` | Godot | **one way** (spec to Godot only) |
| 2D art and motion | `.vectorcraft`, `.anicraft` masters | VectorCraft, AniCraft | yes (vector bridge) |
| VFX | `projects/<id>/vfx/<scene>.ecproj` (EffectCraft 0.26), made from the script's `vfx` cues | EffectCraft | yes: your layers and changes are kept; untouched `auto_` layers follow the script |
| Edit / assembly | `composition.json`, `.mlt` | Shotcut | yes (editor bridge) |
| Audio | voice lines + timing JSON, music and SFX lists | Shotcut | partly |

## 3. What to build, in order

**Phase 1 (now, as SAI asked on 19 Dec):**
1. Build and stress-test the nine wrong-nebula projects on this Linux machine: how each works, its limits, how it
   helps the pipeline and how it would be bundled. Report per project.
2. Run video-lab's pipeline on Ubuntu 24.04. Fix what breaks on a new branch (`linux-validation`), never on `main`.
3. Package a Linux setup like the Windows one (same version locks), for the repo's Releases section.

**Phase 2: the missing layers**
4. One script template that also holds the cast, props, environments and picture prompts (merges
   CHARACTER_SHEET_PROMPT.md, SCENARIO_TO_SHEETS.md and video-lab's script format).
5. A `sheet3d` stage in `pipeline.py`: sheets in, rigged GLB out, with handoff checks.
6. An environment stage: rootcause for outdoors and loverocks for hero rocks, driven by a short environment spec. The
   environment picture is used as a reference for colours and biome; nothing turns a picture into a full scene yet.
7. **Godot two-way:** an editor addon that writes camera and object keyframes and animation-track edits made in Godot
   back into the shot spec, plus a check that re-renders and compares. This is the biggest missing piece.
8. VFX layer: test EffectCraft as the VFX project file; if it can't round-trip, pick another.
9. Move the story channel's own stages (Rough.js cards, d3-geo map pages, their grade and joins) into video-lab, so
   every video goes through one pipeline.

**Phase 3: running it**
10. Review gates in `pipeline.py`: stop after each stage with a contact sheet, or run to the end and take fix notes.
11. Rebuild test: delete every render, run `pipeline.py` from the project files only, and compare frame hashes.

**Phase 4: the desktop app**
12. A wrapper app that bundles every tool in one install: a Tauri shell (MIT/Apache, Rust; most of these tools are
    Rust CLIs or WASM), per-OS binaries in `tools/` checked against `VERSIONS.lock.json`, nen-icons for the buttons.
    GPL tools (Blender, Shotcut, ffmpeg, Natron) run as separate programs, not linked, with their sources named.

## 4. What I can't do or test here

- Hugging Face, download.blender.org and naciscdn.org are blocked here: no Kokoro or Stable Audio model download and
  no Blender install, unless SAI uploads them.
- No GPU: coevolution's AI parts and tinyNeDO's WebGPU path can't run; tinyNeDO's Vulkan path can try software Vulkan.
- potemkin3D's generation uses paid APIs: I'll test only its free parts.
- A release in a public repo is public: I'll show SAI exactly what goes in before publishing it.

## 5. What phase 1 would install on this cloud machine (needs SAI's yes)

Nothing goes on SAI's own computer.

| For | What gets installed | Where from |
|---|---|---|
| jolteon, clipen, rootcause | the Rust crates their `Cargo.lock` lists | crates.io |
| loverocks | npm packages in its `package-lock.json` (three, meshoptimizer, xatlas, MCP SDK, Playwright, Vite) and the Rust wasm32 target | npm, rustup |
| tinyNeDO | CMake, Vulkan headers and shader compiler, software Vulkan (lavapipe); npm packages for its checks | Ubuntu apt, npm |
| coevolution | its Python packages (numpy, scipy, OpenCV, trimesh, xatlas, manifold3d, CoACD, MuJoCo, scikit-image) and npm packages; not torch, not the paid fal.ai client | PyPI, npm |
| potemkin3D | npm packages in its lock file, used without API keys | npm |
| nen-icons, BoneDry | nothing new (BoneDry is already built) | |
| video-lab | Godot 4.8 Linux, ffmpeg, Node 24, the studio npm packages, the three Python environments in `studio/pins/`, Shotcut and melt (AppImage), Natron, Friction, VectorCraft, AniCraft, FilmCraft and EffectCraft (built from source), clang, CMake, Ninja | GitHub releases, apt, npm, PyPI |
