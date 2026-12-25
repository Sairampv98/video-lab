# Get everything: repos, downloads and models, for a new machine or a new chat

Start here when you pick up video-lab (or comic-lab and game-lab) on a machine or in a chat that has nothing yet.
It lists every repo to clone, every release and model to download, what is not in git, and how to build and test.
Open choices for SAI are in [DECISIONS.md](DECISIONS.md). Last updated: 2026-12-21 (round 15: set up again from
nothing on a fresh cloud machine with these steps; everything passed).

## 0. Prompt for a new Claude task that carries on this work

SAI starts a new task with this message (also kept in the project files as `phase2/NEW_TASK_PROMPT.md`):

```
Carry on video-lab from the task "Build a character-sheet to 3D model tool on sculta and Sculpta". Read, in order: that task's working notes (in the project files, the .task-notes folder of that task, working-notes.md), then on GitHub Sairampv98/video-lab, branch linux-validation: docs/GET_EVERYTHING.md, docs/DECISIONS.md and docs/review/reports/2026-12-21/merged.md. Set up the Linux toolchain the way GET_EVERYTHING.md says, copy my pictures from the project files' pictures folder into studio/projects/<project>/pictures/, run the tests and one draft run of how_it_travelled, and tell me if anything fails. Then do choice 1 in DECISIONS.md. Rules: CPU only, open-source tools, every fix on linux-validation (never main), my pictures stay out of git, zip each round into the project files, and keep CHARACTER_SHEET_PROMPT.md, DECISIONS.md and GET_EVERYTHING.md up to date.
```

A session on SAI's own computer (the desktop app) starts from `docs/HANDOVER_DESKTOP.md` instead: it has the first
message to give it and the rules.

## 1. The four repos

| Repo | Visibility | Branch to use | What it holds |
|---|---|---|---|
| `Sairampv98/video-lab` | public | **`linux-validation`** for all of Claude's work (never push to `main`) | the studio pipeline (`studio/`), sheet3d (`sheet3d/`), docs, expert reviews |
| `Sairampv98/video-lab-pictures` | public for now, private later (SAI, 24 Dec) | `main` | SAI's reference pictures, laid out like video-lab; `sheet3d/devtools/setup.sh` puts them in place |
| `Sairampv98/comic-lab` | private | `main` | plan only: `docs/PLAN.md`, `docs/FROM_VIDEO_LAB.md`, `docs/REPO_REVIEWS.md` |
| `Sairampv98/game-lab` | private | `main` | plan only, same three docs |

`main` of video-lab is SAI's Windows line (paths like `D:/video-studio-out`). `linux-validation` adds the Linux
setup and every Claude round since 19 Dec 2026.

## 2. Toolchain downloads (GitHub releases of video-lab)

| Release | For | Holds | Install |
|---|---|---|---|
| `toolchain-linux-2026-12-19` | Linux | Node 24.22.1, Godot 4.8, Shotcut 26.11.15 + melt, ffmpeg 9.1 (libass), Kokoro v1.0, uv + Python 3.12.13, all pinned wheels, `node_modules`, sheet3d bins | `VL_BUNDLE=<folder> bash studio/tools/linux/setup_linux.sh` (40 s), see `studio/LINUX.md` |
| `toolchain-2026-12-19` | Windows | 14 zips, 7.4 GB: Godot, Natron, Shotcut, Friction, FilmCraft 0.21.1, VectorCraft, AniCraft, EffectCraft 0.26.0, ffmpeg 9.0.2, Node, Blender 5.3.1, MinGW, Python venvs, Kokoro, Stable Audio music + SFX | `studio/tools/install_toolchain.ps1`, see `studio/TOOLCHAIN-BUNDLE.md` |

Every file is pinned by sha256 (`studio/VERSIONS.lock.json`, `studio/PINS.md`). Run `tools/check_pins.py` before a round.

Fetching the Linux release from a machine or chat that has `gh` signed in (the assets are about 1.26 GB):

```bash
mkdir -p ~/dl/toolchain-linux-2026-12-19 && cd ~/dl/toolchain-linux-2026-12-19
for a in SHA256SUMS.txt toolchain_manifest_linux.json video-lab-linux-release-part1.zip video-lab-linux-release-part2.zip video-lab-linux-release-part3.zip; do
  id=$(gh api repos/Sairampv98/video-lab/releases/tags/toolchain-linux-2026-12-19 --jq ".assets[] | select(.name==\"$a\") | .id")
  gh api -H "Accept: application/octet-stream" repos/Sairampv98/video-lab/releases/assets/$id > $a
done
```

`SHA256SUMS.txt` lists the files inside the zips; the setup script checks them after unzipping.
Chrome for Testing 159 is fetched from Google by the setup script (not redistributed).

## 3. Added since the releases (not in either release yet)

| What | Where it comes from | Licence | Needed by | How |
|---|---|---|---|---|
| EffectCraft 0.26.0 for Linux | `github.com/storytold/effectcraft` releases, `effectcraft-0.26.0-linux-x86_64` | see its repo | `vfx` stage | unpack, set `EFFECTCRAFT_CLI` and `EFFECTCRAFT` in `studio.linux.env` |
| FilmCraft CLI | `github.com/storytold/filmcraft` at `c4e987c`, built from source | MIT or Apache-2.0 | timeline round trip in the desk (optional) | `cargo build --release` (about 13 min), set `FILMCRAFT_CLI` to `target/release/filmcraft-cli` |
| SoundCraft CLI 0.21.0 | `github.com/storytold/soundcraft` at `d96681d`, built from source | MIT or Apache-2.0 | sound edits in the desk as SoundCraft sessions, bounced back without a window (optional; Audacity stays the default) | `cargo build --release -p soundcraft-cli` (about 4 min after FilmCraft in the same target folder), set `SOUNDCRAFT_CLI`; the app itself is `SOUNDCRAFT` |
| TextureCraft CLI 0.7.4 | `github.com/storytold/texturecraft` at `3102cd1`, built from source | MIT or Apache-2.0 | paint a model's colours in the desk, both ways (`studio/tools/texture_paint.py`, optional) | `cargo build --release -p texturecraft-cli` (about 7 min after the others in the same target folder), set `TEXTURECRAFT_CLI`; the app itself is `TEXTURECRAFT` |
| bpy 5.3.1 (Blender as a Python module) | PyPI `bpy==5.3.1`, needs Python **3.13** | GPL-3.0 | `tools/model_edit.py` tests, Blender edits without the app | separate venv, set `BLENDER_PY` |
| rootcause | `github.com/wrong-nebula/rootcause` at `3c993c5` | MIT | `env` stage (trees, ground) | already in `sheet3d/bin/{linux,windows}` |
| Sculpta and sculta engines | `github.com/klmz/sculpta` (MIT or Apache-2.0) and `github.com/wrong-nebula/sculta` (GPL-3.0) | as named | sheet3d | **use our patched copies**: `sheet3d/engine-source/*.tar.gz` and `sheet3d/engine-patches/`; bins in `sheet3d/bin` |
| VectorCraft CLI 0.26.0 for Linux (no Linux release) | `github.com/storytold/vectorcraft` tag `v0.26.0`, built from source | MIT or Apache-2.0 | `thumbnail` stage: `master.vectorcraft` files and the sync back from the editor (optional: without it the step makes `art.svg` only) | `cargo build --release -p vectorcraft-cli` (Rust 1.100, about 30 min on 4 cores), set `VECTORCRAFT_CLI` to `target/release/vectorcraft-cli`; see `studio/THUMBNAILS.md` |
| TripoSR (optional, Windows and Linux) | `github.com/VAST-AI-Research/TripoSR` + weights from `huggingface.co/stabilityai/TripoSR` | MIT | `models` step and the desk's Models page: one picture to a 3D model | clone into `GEN3D_DIR/triposr`, weights in `weights/`, a `.venv` with the PyTorch for your GPU; see `studio/GEN3D.md` |
| Stable Fast 3D (optional) | `github.com/Stability-AI/stable-fast-3d` + weights from `huggingface.co/stabilityai/stable-fast-3d` (gated) | Stability AI Community License (free under US$1M revenue a year) | same as TripoSR, textured | clone into `GEN3D_DIR/sf3d`; see `studio/GEN3D.md` |
| MakeHuman (optional, people from words) | `python -I tools/makehuman.py setup`: MPFB 2.0.18 from `extensions.blender.org`, `makehuman_system_assets_cc0.zip` and `faceunits01.zip` from `makehumancommunity.org` (checked by sha256) | MPFB GPL-3.0, packs CC0 | a dressed person with bones and a face from words | needs Blender; 282 MB into `GEN3D_DIR/makehuman`; see `studio/GEN3D.md` |
| Humanoit (optional, an editor for people) | `python -I tools/humanoit.py setup --accept-terms`: `github.com/azakhary/humanoit` at `31ebd49` | code MIT, character files Epic Games' | making a person by hand | each person accepts Epic's agreement; see `studio/GEN3D.md` |
| TRELLIS from pictures (optional, NVIDIA or CPU) | `github.com/microsoft/TRELLIS` + `huggingface.co/microsoft/TRELLIS-image-large` + `github.com/facebookresearch/dinov2` | MIT; DINOv2 Apache-2.0 | pictures to a 3D model with vertex colours | 3.9 GB, into `GEN3D_DIR/trellis_text/weights_image`; see `studio/GEN3D.md` |
| TRELLIS (optional, NVIDIA 16 GB+) | `github.com/microsoft/TRELLIS` + `huggingface.co/microsoft/TRELLIS-text-xlarge` | MIT | text to 3D, and changing a model with words | clone into `GEN3D_DIR/trellis_text`; see `studio/GEN3D.md` |
| anthropic Python package (optional) | `pip install anthropic` into the studio's Python | MIT | the review desk's Driver page with `LLM_PROVIDER=anthropic` (studio/DRIVING.md); a local model needs nothing extra | sign in with `ant auth login` or set ANTHROPIC_API_KEY |
| Playwright + its Chromium | npm `playwright` | Apache-2.0 | browser checks of the review desk (testing only) | `npx playwright install chromium` |

## 4. Model files

| Model | Get it from | Licence | Used by | Put it |
|---|---|---|---|---|
| Kokoro-82M v1.0 ONNX (`kokoro-v1.0.onnx`, `voices-v1.0.bin`) | `github.com/thewh1teagle/kokoro-onnx` release `model-files-v1.0` (also in both toolchain releases) | Apache-2.0 | `voice` stage | `KOKORO_DIR` |
| Stable Audio 3 Small, music and SFX, ONNX fp16 | Windows release zips `vl-models-stable-audio-music.zip`, `-sfx.zip` (from `huggingface.co/stabilityai`) | Stability AI Community License: free under US$1M revenue a year, free registration for commercial use, credit "Powered by Stability AI" | the `sounds` stage (`tools/sa_library.py`): the music track and the sound samples. Without it the video has synthesised sounds and no music. Needs about 4 GB of memory while it runs. Linux: `VL_STABLE_AUDIO=1` in the setup script | `SA_MUSIC_DIR`, `SA_SFX_DIR` (the `fp16` folders) |
| Depth Anything V2 **Small** ONNX | `huggingface.co/onnx-community/depth-anything-v2-small` (folder `onnx/`) | Apache-2.0 (**only Small**; Base and Large are non-commercial) | `sheet3d/depth/` (optional depth from pictures) | next to `make_depth.py`, or `--model` |

Not downloaded, waiting on SAI's yes (see DECISIONS.md): TripoSR, UniMate weights (CC BY-NC 4.0).
Never use: FLUX.1 dev, DUST, Ideogram 4.6, Qwen-Image 2.1, YuE.

## 5. Not in git: copy these by hand

| What | Why it is not in git | Where it goes |
|---|---|---|
| SAI's pictures (characters, props) | the repo is public and the pictures are SAI's | `studio/projects/<id>/pictures/<name>/front.jpg ...` (folder is gitignored). Copies: the private repo `video-lab-pictures`, SAI's PC, and the `pictures/` folder of SAI's Claude project files (with a README of what each folder is) |
| Blender hand edits of models | made from SAI's pictures | `studio/projects/<id>/models_edit/` (gitignored) |
| Sound edits | made in Audacity on SAI's PC | `studio/projects/<id>/sound_edits/` |

Without pictures the pipeline still runs: every character and prop gets a stand-in.

## 6. Build and test on Linux

```bash
git clone -b linux-validation https://github.com/Sairampv98/video-lab.git && cd video-lab
VL_BUNDLE=~/dl/toolchain-linux-2026-12-19 bash studio/tools/linux/setup_linux.sh
cd studio && export STUDIO_ENV=$PWD/studio.linux.env PATH=~/video-lab-linux/bin:$PATH GODOT_BIN=~/video-lab-linux/bin/godot-bin
# tools for working on sheet3d, with the pictures: sheet3d/devtools/README.md
# sheet3d, only after changing its source (the bins in sheet3d/bin are of round 61 on Windows and of round 59 on Linux, both with Sculpta of round 54; sheet3d/devtools/mk.sh builds Sculpta as well)
(cd ../sheet3d && cargo build --release && cp target/release/sheet3d bin/linux/)
# tests (about 3 minutes)
python -m unittest tests.test_stages tests.test_review tests.test_voice tests.test_bones tests.test_rig_clips tests.test_vfx \
  tests.test_pages tests.test_plan_timeline tests.test_editor_bridge tests.test_scenes_and_handles tests.test_godot_twoway \
  tests.test_thumbnail tests.test_vector_bridge tests.test_gen3d tests.test_makehuman tests.test_layers tests.test_hair tests.test_materials tests.test_driver tests.test_loverocks tests.test_cc0_sample tests.test_crafts tests.test_floorplan tests.test_quad_body tests.test_mesh_quality tests.test_wings tests.test_tail tests.test_legless tests.test_crumbs tests.test_many_legs tests.test_repaint tests.test_arm_middle tests.test_body_section tests.test_armpit tests.test_body_parts tests.test_script_check
python -I tests/test_vector_bridge.py    # a plain script: unittest finds no tests in it
# a whole video: draft first (skips the colour grade), then the final
python -I tools/pipeline.py run projects/how_it_travelled/job.json --draft
python -I tools/pipeline.py run projects/how_it_travelled/job.json
python -I tools/pipeline.py desk projects/how_it_travelled/job.json    # the review desk
```

A full run takes about 25 minutes on a 4-core CPU, a draft run about 16 (measured 21 Dec 2026: models 74 s, voice 31 s,
render 236 s, pages 374 s, vfx 88 s, join 77 s, draft grade 92 s, deliver 94 s). `verify.json` in the output folder says
whether it passed. Without `VL_ROOT` everything goes under `~/video-lab-linux` (on a machine that runs as root that is
`/root/video-lab-linux`), and the run's files under its `out/projects/<id>/`.

The setup script rewrites `studio/studio.linux.env` with this machine's paths; do not commit that file from a new
machine (`git checkout studio/studio.linux.env` before a commit). It also writes the review desk's `EFFECTCRAFT` key,
and `BLENDER_PY` and `FILMCRAFT_CLI` when those are installed (section 3).

## 7. Build and test on Windows

Follow `studio/TOOLCHAIN-BUNDLE.md` (restore from the 14 zips), then add EffectCraft and FilmCraft from section 3 if
they are not in your `tools` folder, check out `linux-validation`, and run the same tests and pipeline commands with
`studio\studio.env`.

## 8. Other repos that were tested (optional, not needed to run anything)

All reviewed in `comic-lab/docs/REPO_REVIEWS.md` and `docs/nebula/NEBULA_TESTS.md`.

| Repo | At | Licence | Verdict |
|---|---|---|---|
| `wrong-nebula/loverocks` | `2b0d00c` | MIT | hero rocks: a set piece with `"loverocks": {"form": 1, "seed": "..."}`, exported without its window by `studio/tools/loverocks_export.mjs` (about 15 to 30 s, 290k triangles); `git clone`, `npm ci`, `npm run build`, set `LOVEROCKS_SITE` to its `dist` folder (its WebAssembly is prebuilt in the repo) |
| `wrong-nebula/clipen` | `c9d92b1` | Apache-2.0 | 2D vectors, title cards, comic lettering |
| `wrong-nebula/jolteon` | `211fdc4` | see repo | CPU still renders; no vertex colours or skinning |
| `wrong-nebula/nen-icons` | `f21fda9` | see repo | icons for apps |
| `wrong-nebula/tinyNeDO` | `4add69b` | see repo | neural cloth; later |
| `wrong-nebula/coevolution` | `86a1dc2` | see repo | needs a GPU or paid APIs |
| `wrong-nebula/potemkin3D` | `bb8b003` | see repo | painting needs a GPU or paid API |
| `wrong-nebula/bonedry` | 0.2.0 | MIT or Apache-2.0 | cloth and IK; later |
| `storytold/materialcraft` | `6c107ab` (0.5.1) | MIT or Apache-2.0 | materials on models: exports a material's maps (`MATERIALCRAFT_CLI`), the desk opens it to edit (`MATERIALCRAFT`); see `studio/MATERIALS.md` |
| `lyonsno/kaminos` | `902b168` | no root licence | ideas only; UniMate weights non-commercial |
| `azakhary/humanoit` | `29ef3b4` | MIT, but needs Epic MetaHuman files | not used |
| `google/GNM` | `69a73d4` | Apache-2.0, models too | faces of realistic humans: lids, eyeballs, teeth, tongue, face shapes. Get it with `python -I tools/gnm_head.py setup` (code, a Python of its own, 3 model files from Google's Hugging Face page, checked by sha256; about 0.9 GB, `GNM_DIR` in `studio.env`); see `docs/CHARACTER_REQUIREMENTS.md` |
| MPFB (MakeHuman for Blender) | 2.0.18 | GPL-3.0-or-later, core assets CC0 | reserve: toe bones, wardrobe; same document |
