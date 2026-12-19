# TOOLCHAIN-BUNDLE: the pinned toolchain, offline

`VERSIONS.lock.json` pins every tool by version, sha256 and path (`PINS.md`), but the programs and models live on
disk, outside git, and upstream releases can disappear. So the whole pinned toolchain (plus the Stable Audio ONNX
models, which sit beside the tools on disk) is packed into 14 plain `.zip`
archives (7.4 GB, each under GitHub's 2 GiB release-asset limit) and attached to the GitHub release
**`toolchain-2026-12-19`** of this (private) repository. `tools/install_toolchain.ps1` restores a Windows machine
from those zips alone - no internet download of any tool.

- Manifest (in the release assets **and** committed here): `studio/toolchain/toolchain_manifest.json`,
  `studio/toolchain/SHA256SUMS.txt`. It lists every archive, its sha256/size/entry count, and the root folder each
  one extracts under.
- Builder (re-runnable, reads `VERSIONS.lock.json` for the date): `tools/build_toolchain_bundle.py`.
- Installer: `tools/install_toolchain.ps1`.

## The 14 archives (lock 2026-12-19)

| id | file | zip MB | raw MB | extracts to `<root>/` |
|---|---|---|---|---|
| portable-tools | `vl-portable-tools.zip` | 1262.5 | 2834.0 | `<studio_out>/tools` (Godot 4.8, Natron RB-2.6, Shotcut 26.11.15 + melt 7.43, Friction 1.0.0, FilmCraft 0.21.1, VectorCraft 0.26.0, AniCraft 0.3.0, Effectcraft 0.26.0) |
| release-archives | `vl-release-archives.zip` | 903.8 | 911.9 | `<studio_out>/tools` (the original downloaded release archives + their SHA256/512 sums: `dl-*`, `src-friction`) |
| ffmpeg | `vl-ffmpeg-9.0.2.zip` | 130.4 | 329.2 | `<ffmpeg_tools>/ffmpeg` (ffmpeg + ffprobe 9.0.2 essentials, gyan.dev) |
| node | `vl-node-24.22.1.zip` | 210.6 | 609.0 | `<nvm_root>/nodejs` (Node.js 24.22.1 + npm 11.19.1) |
| blender | `vl-blender-5.3.1.zip` | 462.9 | 993.0 | `<blender_parent>/Blender 5.3` |
| mingw64 | `vl-mingw64.zip` | 717.1 | 2197.2 | `<mingw>` (g++ 16.1.0, clang 19.1.7, cmake 4.3.3, ninja 1.13.2 - cpp-motion-guide build only) |
| python312-base | `vl-python312-base.zip` | 23.8 | 56.7 | `<python_base>` (CPython 3.12.10 stdlib/DLLs the venvs link to; its own `Lib/site-packages` is excluded - the venvs use `include-system-site-packages=false`) |
| venv-main | `vl-venv-main.zip` | 224.8 | 507.8 | `<repo>/.venv` (kokoro-onnx, onnxruntime, numpy, scipy, soundfile, pillow, psutil) |
| venv-manim | `vl-venv-manim.zip` | 149.5 | 381.2 | `<studio_out>/venvs/manim` |
| venv-moviepy | `vl-venv-moviepy.zip` | 76.9 | 192.0 | `<studio_out>/venvs/moviepy` |
| models-kokoro | `vl-models-kokoro.zip` | 353.7 | 353.7 | `<studio_out>/models/kokoro` (kokoro-v1.0.onnx + voices-v1.0.bin; stored uncompressed) |
| models-stable-audio-music | `vl-models-stable-audio-music.zip` | 1402.3 | 1628.9 | `<tins_video_sample>` (Stable Audio 3 Small Music ONNX fp16: `fp16/{dit,decoder,text_encoder}.onnx`, `tokenizer.json`, `pipeline.py`, `config.json` + LICENSE/NOTICE/README; `SA_MUSIC_DIR` points at its `fp16/`) |
| models-stable-audio-sfx | `vl-models-stable-audio-sfx.zip` | 1401.6 | 1628.9 | `<tins_video_sample>` (Stable Audio 3 Small SFX ONNX fp16, same layout; `SA_SFX_DIR` points at its `fp16/`; the folder's `.git/` clone history is excluded) |
| node-modules | `vl-node-modules.zip` | 87.2 | 266.0 | `<repo>/studio/node_modules` (the `npm ci` result for `package-lock.json`) |

Total: 7407.4 MB zipped from 12889.5 MB raw. sha256 of every archive is in `studio/toolchain/SHA256SUMS.txt`.

Roots and their defaults (the owner's laptop; `studio/studio.env` and `VERSIONS.lock.json` assume them):

| root | default |
|---|---|
| `studio_out` | `D:/video-studio-out` |
| `repo` | the git checkout (`C:/Users/user/work/video-lab` here) |
| `blender_parent` | `C:/Program Files/Blender Foundation` |
| `ffmpeg_tools` | `C:/ProgramData/chocolatey/lib/ffmpeg/tools` |
| `nvm_root` | `C:/nvm4w` (holds the `nodejs` symlink nvm4w made; the zip extracts a plain `nodejs` folder) |
| `mingw` | `C:/mingw64` |
| `python_base` | `D:/Classroom/ExcalidrawClassroom/tools/python` |
| `tins_video_sample` | `D:/tins-lms/video-sample` (owner's folder holding the two `stable-audio-3-small-*` model folders; `SA_MUSIC_DIR` / `SA_SFX_DIR` in `studio.env` point inside them) |

## Restoring a machine (no internet for the tools)

```powershell
# 1. get the archives + manifest (one folder). Private repo: log in with gh once, or download the 14 assets from
#    https://github.com/Sairampv98/video-lab/releases/tag/toolchain-2026-12-19 in a browser
gh release download toolchain-2026-12-19 -R Sairampv98/video-lab -D "$env:USERPROFILE\Downloads\video-lab-toolchain"

# 2. clone the repo to the same path the lock expects, then restore
git clone https://github.com/Sairampv98/video-lab.git C:\Users\user\work\video-lab
cd C:\Users\user\work\video-lab
powershell -ExecutionPolicy Bypass -File studio\tools\install_toolchain.ps1 -BundleDir "$env:USERPROFILE\Downloads\video-lab-toolchain"
```

What the script does per archive: sha256 check against the manifest -> skip when the destination is already
populated (or is the `nvm4w` symlink) unless `-Force` -> extract with `tar.exe` (bsdtar; falls back to .NET
`ZipFile.ExtractToDirectory`) -> then run `studio\tools\check_pins.py` through the restored
`<repo>\.venv\Scripts\python.exe`. Success is the line
`PIN OK: VERSIONS.lock.json (2026-12-19) matches this machine.`

Flags: `-DryRun` (plan only), `-SkipVerify`, `-SkipCheckPins`, `-Force`, and one override per root
(`-StudioOut`, `-RepoRoot`, `-BlenderParent`, `-FfmpegTools`, `-NvmRoot`, `-MingwRoot`, `-PythonBase`,
`-TinsVideoSample`). If you
restore to different folders, the lock still lists the old paths: run `check_pins.py --update`, review the diff
and commit (`PINS.md`, "Deliberate upgrade").

On this laptop the script is a no-op apart from the hash checks and `check_pins.py` (everything already exists).

## Rebuilding or extending the bundle

```powershell
$py = 'C:/Users/user/work/video-lab/.venv/Scripts/python.exe'
& $py -I studio/tools/build_toolchain_bundle.py list                      # sources, entry counts
& $py -I studio/tools/build_toolchain_bundle.py build --out C:/Users/user/video-lab-toolchain-bundle --jobs 5 --level 1   # ~20 min, 14 archives
& $py -I studio/tools/build_toolchain_bundle.py verify --out C:/Users/user/video-lab-toolchain-bundle
```

`build` skips archives that already exist (use `--only id` or `--force` to redo one). Copy the new
`toolchain_manifest.json` + `SHA256SUMS.txt` to `studio/toolchain/`, upload the zips to a release with a new tag
(`toolchain-<date>`), and update the `release` field in the build script. Do this again after any deliberate tool
upgrade (`PINS.md`) so the bundle and the lock stay in step.

## Not in the bundle

- **Google Chrome** - proprietary and self-updating; install it separately. `check_pins.py` only reports its
  version (the one silent updater in the stack).
- Media renders, sample outputs, third-party clones and the owner's test inputs for the character reel
  (`D:/tins-lms/video-sample/character-test/*.bin`).

Licences: everything bundled is redistributable for personal use as shipped by its authors (MIT/Apache-2.0/BSD,
GPL/LGPL tools, CPython PSF, Kokoro Apache-2.0); the original release archives carry their own licence files.
Stable Audio 3 Small is under the Stability AI Community License (LICENSE.md in its folder): credit
"Powered by Stability AI", free commercial use only below USD 1M revenue (`REPORT.md` section 5). Its ONNX
weights are not in `VERSIONS.lock.json` (no pinned sha256); the zip sha256 is in `SHA256SUMS.txt`.

