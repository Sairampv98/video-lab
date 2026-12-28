# video-lab

A code-first studio for making explainer videos on a laptop (Ryzen 5 5600H, Radeon iGPU, no NVIDIA GPU) with free
tools, plus a free Colab T4 for the AI audio and image models that need one. Everything here was measured in rounds
and kept as stage scripts, data files and notes: the picture methods (Godot 3D, browser pages, Manim, Blender,
Natron/numpy), Kokoro narration, Stable Audio music and SFX, the join/grade/mix/captions/deliver chain, the editor
bridges (Shotcut, VectorCraft/AniCraft, Effectcraft), the pinned toolchain and the tests.

Start with [`studio/REPORT.md`](studio/REPORT.md) for the consolidated findings (phase 1 to round 4), then the round
writeups below. `studio/PIPELINE.md` describes the wrapper that runs a whole job.

## Layout

| Path | What is in it |
|---|---|
| `studio/` | the studio: stage tools (`tools/`), catalogues and guides (`catalogue/`, `guides/`), samples (`samples/`), episode scripts (`scripts/`), tests (`tests/`), docs, machine config `studio.env` |
| `studio/round5/` | the FX bench harness (Godot vs Blender look effects) |
| `studio/round6/` | committed evidence for the round-6 tool tests (proofs, project files, reports; see its README) |
| `episode-04-queues/`, `episode-05-linked-lists/` | episode bundles (script, Godot project, scenes) |
| `youtube-dsa/` | the DSA episode kit |
| `duet/` | the Claude Duet tutorials kit (guide format, exemplar, fonts, practice files) |
| `GENERATE_VIDEOS-REVIEW.md`, `ROUND4-AUDIO-CHECK.md`, `ROUND4-MODEL-CHECK.md` | earlier reviews and round-4 checks |

## Quick start (Windows, this laptop)

Machine paths live in `studio/studio.env` (`STUDIO_OUT=D:/video-studio-out` and the tool paths); an environment
variable of the same name wins. Outputs (renders, caches, models) stay on D:, never in git.

Restoring a machine without internet for the tools: see [`studio/TOOLCHAIN-BUNDLE.md`](studio/TOOLCHAIN-BUNDLE.md) -
the pinned stack is attached to the GitHub release `toolchain-2026-12-19` (14 zips, 7.4 GB, sha256 manifest) and
`studio/tools/install_toolchain.ps1` extracts it to the pinned paths, then runs `check_pins.py`.

```powershell
$py = 'C:/Users/user/work/video-lab/.venv/Scripts/python.exe'

# 1. The toolchain is pinned: this must print PIN OK before a round
& $py -I studio/tools/check_pins.py            # add --deep to sha256 the Kokoro model files

# 2. Run a job through the pipeline meta-wrapper (the character reel, ~15-20 min; stages resume)
& $py -I studio/tools/pipeline.py run    studio/samples/character_reel/job.json
& $py -I studio/tools/pipeline.py status studio/samples/character_reel/job.json   # table + status.html board
& $py -I studio/tools/pipeline.py check  studio/samples/character_reel/job.json

# 3. Editor round trip: composition -> Shotcut -> edit by hand -> back -> re-render
& $py -I studio/tools/editor_export.py --scenes DIR/reel.scenes.v1.json --clips DIR/clips.json --out DIR/editor --name reel
& $py -I studio/tools/editor_import.py --project DIR/editor/reel.mlt --out DIR/edited --plan --validate --run

# 4. Tests (offline; the editor bridge needs melt.exe from the Shotcut pin)
Get-ChildItem studio/tests/test_*.py | ForEach-Object { & $py -I $_.FullName }
```

## Docs

| Doc | Topic |
|---|---|
| `studio/ENV.md` | machine and tool setup, measured timings |
| `studio/METHODS.md` | the 18 picture/audio methods (M01-M18) with measured costs |
| `studio/REPORT.md` | consolidated report, rounds 1-4: laptop, free T4 or paid L4 |
| `studio/ROUND4-PLAN.md` | round 4 runbook, results and the owner's picks (section 10) |
| `studio/COLAB-PLAN.md` | where each stage runs, free-T4 rules |
| `studio/PIPELINE.md` | the meta-wrapper: job file, handoff checks, status board |
| `studio/PINS.md` | version pinning policy and the deliberate-upgrade procedure |
| `studio/TOOLCHAIN-BUNDLE.md` | the offline toolchain bundle: 14 zips in release `toolchain-2026-12-19`, `tools/install_toolchain.ps1` restores a Windows machine with no downloads |
| `studio/ROUND5-FX-BENCH.md` | Godot 4.8 vs Blender 5.3 for look effects (measured) |
| `studio/VECTOR-SYNC.md` | VectorCraft/AniCraft masters synced to browser vector assets |
| `studio/EDITOR-TIMELINE-HANDOFF.md` | Shotcut editor bridge: `editor_timeline.v1`, export/import, MCP server |
| `studio/ROUND6-TOOLS-TEST.md` | round 6: Shotcut, Effectcraft, AniCraft, browser plugins (automated + manual) |
| `studio/VIDEO-LLM-INSTRUCTIONS.md` | the brief an AI assistant gets to make an episode |
| `studio/SAMPLE-PLAN.md`, `studio/ASSETS.md`, `studio/LEARN.md` | sample plan, third-party assets and licences, lessons |

## Rounds

| Round | Result |
|---|---|
| Phase 1-2 (2026-12-15) | 18 methods measured (M01-M18), 17 samples delivered, a guide per tool |
| Round 3 (2026-12-16) | pilot scene e01-01 end to end (low-poly and high-poly), web-game budgets, hand-animation setup, join-and-finish layer |
| Round 4 (2026-12-16 to 17) | 36 AI models on a free Colab T4: picks for speech, music, SFX and images; AI video failed review |
| Round 5 (2026-12-19) | FX bench (Godot vs Blender), pipeline meta-wrapper, version pins, vector bridge, character reel job |
| Round 6 (2026-12-19) | Shotcut editor bridge (export / edit / import / re-render), Effectcraft 0.26.0, AniCraft + VectorCraft + browser plugins |

## Rules that decide what ships

Only models and assets whose licence allows commercial use (Apache-2.0/MIT, or within the stated caps). Never ship
FLUX.1 dev, DUST, Ideogram 4.6, Qwen-Image 2.1 or YuE output. Voices: built-in or designed, or recorded with the
owner's consent; never imitate a real person. Credit CC BY assets and mark AI-generated uploads. GPL tools
(Blender, Shotcut, Natron, sculta, Friction) run as tools only. Details: `studio/VIDEO-LLM-INSTRUCTIONS.md`
section 2 and `studio/REPORT.md` section 5.

## On a new computer

    git clone -b linux-validation https://github.com/Sairampv98/video-lab

Then double-click `Start video-lab.cmd` (Windows) or run `bash start-video-lab.sh` (Ubuntu 24.04). The first time it says how much it
will download, asks, and sets everything up; after that it opens the desk. Windows: about 6 GB from this project's release, checked by
sha256, into `%USERPROFILE%\video-lab-data`; the paths go to `studio/studio.local.env`, which is not committed. Google Chrome and Git
have to be installed by hand. Details: `studio/tools/setup_windows.ps1`.

Trainings of neural networks (data, scripts, weights, results, plans) live in the private repo `Sairampv98/video-lab-training`. Only
networks that passed there come here, with the code that uses them. So far: none.

## Not in git

Media and model files stay in `D:/video-studio-out/` (renders, caches, models, third-party clones; see `.gitignore`).
`studio.env` holds machine paths only; no secrets.

## Branch linux-validation (19 Dec 2026)

- **Start here in a new chat or on a new machine:** `docs/GET_EVERYTHING.md` (every repo, release and model to download, and how to build and test) and `docs/DECISIONS.md` (every open choice for SAI).
- `studio/LINUX.md`: the studio on Ubuntu 24.04 with no GPU, what passed, the fixes, and `studio/tools/linux/setup_linux.sh`.
- `studio/samples/character_reel/linux_run/`: the character reel made on Linux, with the files it used and made.
- `sheet3d/`: the character-sheet to 3D model generator (sculta for props, Sculpta for rigged characters), its prompts and binaries.
- `docs/nebula/NEBULA_TESTS.md`: the nine wrong-nebula projects built and tested, their limits and their place in the pipeline.
- `docs/plan/VIDEO_LAB_PLAN.md`: the plan from script and pictures to a video with editable project files.

* Phase 2, steps 4 to 6: a video script (`studio/templates/VIDEO_SCRIPT.md`) now drives pictures, sheet3d models, rootcause places and Godot shots through `studio/tools/script3d.py`; first test in `studio/projects/lion_and_rabbit/` (see `docs/plan/PHASE2_STEPS_4-6.md`).
* Phase 2, step 8: effects and on-screen text in EffectCraft. A scene's `vfx` cues become layers in `studio/projects/<id>/vfx/<scene>.ecproj`, placed on the 3D shot; edits made in EffectCraft are kept on the next run (see `docs/plan/PHASE2_STEP8_VFX.md`).
* Phase 2, step 9: the story channel's stages in one pipeline. A scene can be a 3D shot, a hand-drawn page (map, words, sketch strip, end card) or a split screen; cards go on any scene, and a scene can have several voices (see `docs/plan/PHASE2_STEP9_STORY_STAGES.md`, example `studio/projects/how_it_travelled/`).
* Phase 3, step 10: review stops. `pipeline.py run --review stop` pauses after each stage with a contact sheet; `--review end` runs through and takes fix notes; `pipeline.py desk` opens a review window with Edit buttons for Godot, EffectCraft, Shotcut, Blender and Audacity, two assets side by side, and your pictures beside their prompts. 3D shots now render with Godot's faster Compatibility renderer (see `docs/plan/PHASE3_STEP10_REVIEW_STOPS.md`).
* Phase 3, step 11: the rebuild test. The How it travelled video was rebuilt from its project files alone into an empty folder and matched the first run frame for frame (`studio/tools/rebuild_check.py`, see `docs/plan/PHASE3_STEP11_REBUILD_TEST.md`).
* Phase 3, step 12: faces, fingers and bones. `tools/bones.py` adds, moves, removes and reweights joints from a small JSON spec kept in `projects/<id>/bones/`; the first build finds the eyes and mouth and adds a jaw and blinking eyes. Fingers curl in every clip, a held prop gets a grip, and the jaw follows each character's own words in the shots (see `docs/plan/PHASE3_STEP12_FACES_FINGERS_BONES.md`).
* Phase 3, step 13: the head bone starts at the chin in sheet3d, and `tools/model_edit.py` opens a character in Blender to cut its mouth, fingers or any surface and add bones; the models stage keeps the edit on every run, and `"moves"` in the bone spec animate the new bones (see `docs/plan/PHASE3_STEP13_HEAD_JOINT_AND_HAND_EDITS.md`).
* Phase 3, step 14: the review desk says what each step does, how to save in each program and where the file is; FilmCraft edits the timeline (OpenTimelineIO through `filmcraft-cli`), sound edits and mix levels last in `sound_edits/` and `mix.json`, captions are fixed on a page next to the video and its sound wave, and `docs/review/EXPERT_REVIEW_PROMPTS.md` lets another model review the branch as six experts (see `docs/plan/PHASE3_STEP14_REVIEW_DESK_FIXES.md`).
