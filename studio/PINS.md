# PINS: no tool in the video-lab stack is updated casually

Rule: **every program, Python package, npm package and model the pipeline uses is pinned by exact version and
sha256 in `VERSIONS.lock.json`.** An automatic update that changes a build silently breaks measured timings, golden
frames and the render outputs, so an upgrade is a deliberate, reviewed event (and re-runs the checks below).

**Locked until the release candidate** (decided 2026-12-22): no version moves before the video-lab release candidate is
ready. We do not maintain, patch or fork the programs themselves. What is ours are the scripts and plugins round them, and
they hand data over in standard files (glTF, JSON, SVG, video), so that a later upgrade needs small changes on our side only.

## The check

```bash
<venv python> -I tools/check_pins.py          # verify this machine against VERSIONS.lock.json; exit 1 on drift
<venv python> -I tools/check_pins.py --deep   # also sha256 the Kokoro model files (slow)
<venv python> -I tools/check_pins.py --json   # machine-readable
```

Run it **before every round** (it takes a few seconds). It checks, per pinned tool: path exists, sha256 equals the
lock, version probe matches (`godot --version`, `blender --version`, `melt --version`, `ffmpeg -version`, `node -v`,
`npm -v`, `g++ --version`, `clang --version`, `cmake --version`, `ninja --version`). Per Python venv: python version
and `pip freeze` against `pins/requirements-<env>.lock.txt`. Node: node/npm versions, `package.json` and
`package-lock.json` hashes, the dependency map and the installed versions in `node_modules`. Chrome: its
`ProductVersion` (it updates itself silently). Models: size (and sha256 with `--deep`). Mesh2Motion's clips (in
`MESH2MOTION_CLIPS`, default `dl/anim/cc0_clips`, which git ignores): every file's sha256 against
`pins/mesh2motion-clips.sha256.txt`, always (21 MB, under a second); a machine without them passes.

`PIN OK: VERSIONS.lock.json (2026-12-19) matches this machine.` is the expected line.

## What is pinned (19 Dec 2026)

`VERSIONS.lock.json` is the truth; summary:

| Kind | Pinned |
|---|---|
| Render / 3D | Godot 4.8 (`4.8.stable.official.6b1d9928d`), Blender 5.3.1, Natron RB-2.6 weekly 20261212-75d0ad9 |
| Editors / comp | Shotcut 26.11.15 + MLT melt 7.43.0, Friction 1.0.0, VectorCraft 0.26.0 (+ CLI), AniCraft 0.3.0 (+ CLI), Effectcraft 0.26.0 (+ CLI), FilmCraft 0.21.1 (unpacked, not wired) |
| Media tools | ffmpeg 9.0.2 essentials (gyan.dev) + ffprobe |
| Runtimes | Node.js 24.22.1 / npm 11.19.1 + `package.json` + `package-lock.json`; Python 3.12.10 x3 venvs with freeze files (`pins/requirements-*.lock.txt`) |
| Compilers | MinGW g++ 16.1.0, clang 19.1.7, cmake 4.3.3, ninja 1.13.2 (only to rebuild cpp-motion-guide) |
| Browser | Chrome 159.0.8154.58 - **the one silent auto-updater**; the check flags it, re-test `tools/capture.mjs` if it moves |
| Models | `models/kokoro/kokoro-v1.0.onnx`, `voices-v1.0.bin`; UniMate's files in `models/unimate`, optional (size + sha256) |
| Clips | Mesh2Motion's 343 files (9 bodies, commit 342da149, CC0), optional; the list of names and hashes is in the repo, the clips are not (added 22 Dec 2026) |
| Wired in round 6 | Effectcraft 0.26.0 (portable zip sha256 f644a1b6..., matched SHA256SUMS), VectorCraft 0.26.0, AniCraft 0.3.0 |

Portable tools live under `D:/video-studio-out/tools/<name>-<version>/` (no installers that update themselves).
Installed versions from official releases were verified against published SHA256/512 sums before pinning
(VectorCraft and AniCraft zips matched their release `SHA256SUMS.txt`).

## Things that must not be run

- **ArtCraft Launcher** - it is designed to keep apps "up to date". Use the standalone portable zips only (as done for
  VectorCraft 0.26.0, AniCraft 0.3.0, FilmCraft 0.21.1). Do not install the Launcher for pinned apps.
- **chocolatey**: no `choco upgrade` (it owns the ffmpeg install; upgrading breaks the ffmpeg 9.0.2 pin and the
  measured quoting/timing notes in `ENV.md`).
- **nvm / winget / Windows Store / pip install -U / npm update / npm install**: they move node, npm or packages off the
  lock. `npm ci` against the committed `package-lock.json` is the only safe install. `nvm use 24.22.1` only.
- **Blender**: do not run its installer again. The exe sha256 in the lock will catch an in-place update.
- **Shotcut**: turn its update check off; the portable folder is the pin.

## Deliberate upgrade (the only way to move a version)

1. Put the new build in its own `tools/<name>-<newversion>/` folder (keep the old one until the upgrade is signed
   off). Verify the published checksum before unzipping.
2. Update the spec in `tools/check_pins.py` (`tool_specs`) if the path or version string changed.
3. Run `<venv python> -I tools/check_pins.py --update` (rewrites `VERSIONS.lock.json` and the freeze files).
4. Re-run the affected checks: `tests/*`, the FX bench (`round5/fx_bench/run_bench.py`), a Godot smoke shot, a Shotcut
   export/import, a `vector_bridge.py` new+sync, and the grade/join golden tests. Fix measurements or golden data only
   with a note in the commit message.
5. Commit the lock + `pins/*.lock.txt` + changed code together, message: `pin upgrade <tool> <old> -> <new>`.

## Adding a new Python package (main venv)

Add it to the venv with an exact pin (`pip install "pkg==1.2.3"`), run `check_pins.py --update`, commit the changed
`pins/requirements-venv-main.lock.txt` and lock. The check will fail if the venv drifts later.

## Offline copy: the toolchain bundle

Upstream release pages can change or vanish, so the whole pinned stack (portable tools + original release archives,
ffmpeg, Node, Blender, MinGW, the CPython base and the three venvs, Kokoro models, Stable Audio ONNX models,
`studio/node_modules`) is zipped
into the GitHub release **`toolchain-2026-12-19`** of this repository: 14 archives, 7.4 GB, sha256 in
`toolchain/SHA256SUMS.txt`, manifest in `toolchain/toolchain_manifest.json`. `tools/install_toolchain.ps1` restores
a Windows machine from those zips alone and then runs `check_pins.py` (expect `PIN OK`); `tools/build_toolchain_bundle.py`
rebuilds the zips. Details and what is not bundled (Chrome, owner test inputs): `TOOLCHAIN-BUNDLE.md`.
After every deliberate upgrade (step 5 above) rebuild the bundle and upload it to a new `toolchain-<date>` release so
the bundle and `VERSIONS.lock.json` stay in step.

## Notes

- `check_pins.py --update` re-hashes model files: it is the slow step (~2 s for 325 MB here).
- `studio.env` holds machine paths (no secrets); `VERSIONS.lock.json` holds absolute paths as of the last update, so if
  a drive letter or STUDIO_OUT changes, `--update` is the right response (then review the diff).
- The pins cover the tools; the **workspace code** is pinned by git. `catalogue/timings.jsonl` keeps the old
  measurements so a tool change is visible as a shift even after an upgrade.
