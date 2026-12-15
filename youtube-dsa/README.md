# DSA channel: 3D assets for episodes 1 to 3

Scripts live in three Claude Docs (Episode 1, 2 and 3 scripts). This folder holds what goes with them.

| Folder | What's in it |
| --- | --- |
| `assets/` | `ep01_binary_search.glb`, `ep02_hash_table.glb`, `ep03_stack.glb`, the files you import into Blender |
| `previews/` | A still of each file as imported into Blender 5.3 and rendered with Cycles |
| `blender/setup_scene.py` | Imports one episode, adds a camera, a sun and a background, sets 1920x1080 at 30 fps; for Episode 1 it also keyframes the "find 63" walk-through as an example |
| `code/` | The Python code shown in each episode, tested |
| `threejs-source/` | The three.js code that builds the GLB files, so you can change a value or add an object and rebuild |

All three files pass the Khronos glTF validator with no errors or warnings, and each one was imported into Blender 5.3 headless to check names and positions.

## Importing into Blender

1. File > Import > glTF 2.0 (.glb/.gltf), pick the episode file. Leave the default options.
2. Everything arrives as named objects in the Outliner, grouped under parents such as `ArrayRow`, `HookRack` or `PlateDispenser`. The names match the shot lists in the scripts.
3. Units are metres. three.js is Y-up and Blender is Z-up; the importer converts this for you, so an object at height 0.95 in three.js is at Z = 0.95 in Blender.
4. Materials come in as Principled BSDF, named by role (`Mat_Cell_07`, `Mat_Bag_SAI`, `Mat_Glass`). They render in both Eevee and Cycles.

Or run `blender/setup_scene.py` from the Scripting tab after setting `GLB_PATH` at the top.

## Animating, object by object

**Episode 1 (binary search)**
- `Ptr_Low`, `Ptr_Mid`, `Ptr_High`: origin at the arrow tip. Cell `i` sits at X = -7.5 + i, so keyframe X only.
- `Cell_00` to `Cell_15`: each has its own material, so you can fade or tint one cell without touching the others (keyframe Base Color or Alpha).
- `RangeBar`: origin at its centre. Keyframe X scale and X location together to shrink the range to one side.
- `Book_Pages_Left` and `Book_Pages_Right`: slide one half away on X to show "throw half away".
- `Cell_Ghost` (see-through, value 50): shows where 50 would be inserted.

**Episode 2 (hash tables)**
- `Hook_0` to `Hook_10`: each hook's origin is the hook tip. Every `Bag_*` has its origin at the top of its handle, so snapping a bag's location to a hook's location hangs it. Hide `Hook_10` for the 10-hook part.
- Chaining: hang a second bag on the same hook and move it 0.8 down on Z.
- `HashMachine_DisplayDigit` is a mesh, not live text. For other digits, add a Text object in Blender in the same spot (or swap meshes).
- `ProbeArrow`: keyframe X across hooks 9, 0, 1, 2, 3 (hook `i` sits at X = -5.5 + 1.1 i).

**Episode 3 (stacks)**
- `Dispenser_Spring` and `Dispenser_Platform` share the tube's bottom as their origin. To press the spring, scale the spring on Z and move the platform down by the same amount.
- `Plate_1` to `Plate_6` are plain plates; `Plate_Curly`, `Plate_Square`, `Plate_Round` carry an opening bracket for the bracket-check beat.
- `Tray_Numbers` and `Tray_Ops`: origin on the inside floor. Tiles are 0.8 tall, so the n-th tile from the bottom sits at Z = 0.4 + 0.8 (n - 1).
- `Cellar_Door`: its origin is the hinge. Rotate on X to open the trapdoor.
- The font has no multiplication sign, so `Tile_Times` uses two crossed bars.

## Rebuilding after a change

```bash
cd threejs-source
npm install
npm run build      # writes the GLB files into ../assets
```

Values such as the array numbers (Episode 1) and guest names (Episode 2) are near the top of `ep01.mjs` and `ep02.mjs`.

## Tools

Everything here is free and open source: three.js (MIT), Blender (GPL), Python.

## Making the videos (added Dec 14)

The full step-by-step guide is the "Make a DSA episode on your laptop" page; a copy is in `guide/` (open `guide/index.html`).

| Folder | What's in it |
| --- | --- |
| `videos/` | The three finished episodes, 1920x1080 MP4 with voice, music and burned-in captions |
| `thumbnails/` | One 1280x720 thumbnail per episode |
| `captions/` | `ep01.srt` to `ep03.srt`, to upload to YouTube as subtitles |
| `tools/` | The scripts for each step: `parse_script`, `make_voice`, `make_music`, `make_cards`, `dump_objs`, `plan`, `render_shots`, `edit_video`, `thumb_render`, `make_thumbs`, `make_srt` |
| `fonts/` | Inter and DejaVu Sans Mono (free fonts) used by the tools |
| `work/` | In-between files: narration WAVs and timing, cards, 3D shot clips. The music isn't included (300 MB); `make_music.py` remakes it in a minute |
| `sculta/` | A Sculta example: `token.sculta`, its `.glb` and preview |
| `models/` | Not included: put the two Kokoro files here (see the guide) |

Run Blender tools with `blender -b -P tools/<name>.py -- <arguments>`; the rest with Python from the `venv`. Commands run from this folder.
