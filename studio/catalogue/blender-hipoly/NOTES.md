---
title: A high-poly pass by script in Blender, swapped into the shot by object name
summary: Blender 5.3 used as a tool: one Python script builds the high-poly dictionary, desk and props with the same object names, pivots and places as the low-poly sculta parts, draws their textures with numpy and exports three GLB files. The shot spec swaps the models by name, so the staging, camera, timing and reader clips stay exactly as they were.
tool: Blender 5.3.1 (bmesh, glTF 2.0 exporter), numpy inside Blender; Godot 4.8 pretty look; Natron finish
group: 3D modelling (hand edits)
licence: Blender GPL-2.0-or-later, run as a tool; the script, the models and their textures are ours; the reader is the CC0 Mesh2Motion "base" human (Quaternius)
verdict: Good. The swap kept every pivot, so the page simulation, the camera and the clips needed no change. The models are 10 to 34 times heavier in triangles, and textures make most of the file size. The Godot render costs about 55 percent more per frame.
hero: guide/img/hipoly_compare_annotated.png
repo: https://projects.blender.org/blender/blender
---

## What it is

The low-poly cut of e01-01 was built from sculta parts: simple boxes, cylinders and lofts. The high-poly pass replaces
those parts with detailed ones, made by a Python script that runs inside Blender with no window. Each new part has the
same name, pivot and place as the part it replaces. The shot spec names its models by part name, so switching the
spec's model folder from `models/` to `models-hi/` is the whole swap.

What the script adds:

- **Dictionary.** Bevelled boards; a gilt frame, two gilt rules and the embossed title on the front board; a rounded
  spine with four raised bands and an embossed spine title; page blocks with a concave fore-edge, a gutter curl and page
  lines on three edges; a ribbon with a notched end.
- **Desk.** A rounded top and shelf with oak grain, tapered bevelled legs with foot pads, rails with a bead moulding,
  and a drawer front with a brass knob.
- **Props.** A lathe-turned lamp base, collar and bell shade with a rolled rim and a socket, a curved arm with
  knuckles; a mug with a rolled rim, a foot, a curved handle and coffee; a bevelled hexagonal pencil cup; pencils with
  sharpened wood and graphite tips; sticky notes with a lifted corner; three hardbacks with boards, rounded spines and
  page blocks.
- **Reader.** The CC0 Mesh2Motion "base" human (by Quaternius), exported from Mesh2Motion with the full 66-bone human
  skeleton (five fingers of three bones on each hand) and the same five CC0 clips as the low-poly reader. It is scaled to
  the low-poly reader's height and painted the same skin colour.

## How it works from first principles

A shot spec object can point at one named mesh inside a GLB (`{"glb": "models-hi/dictionary.glb", "node":
"Book_Cover_Front"}`). Godot takes that mesh and puts it under the spec object, whose origin is the pivot that the
spec animates (the cover turns about the spine). The mesh's own coordinates must therefore be relative to that pivot.
The script builds each part in the sculta's coordinates (metres, Z up, the desk's origin on the floor), then moves the
part's origin to the sculta pivot and subtracts the pivot from every vertex. The glTF exporter turns Z up into Y up,
the same way sculta does.

Each part is built from pieces. A piece is made in its own small mesh (a bevelled box, a profile swept along a line, a
profile turned on a lathe, a tube along a curve, or extruded text), given one material, and then merged into the part.
Building pieces apart matters: Blender's mesh tools reuse freed slots and clear marks, so in one shared mesh the new
faces cannot be told apart reliably.

The textures are drawn with numpy inside Blender. Noise is blurred in the frequency domain, which makes every texture
tile without seams. The leather is two scales of noise shaped into pebbles, turned into a normal map. The page edges
are one texture row per sheet, each with its own brightness, so mipmapping averages them at a distance instead of
flickering. The oak is rings along the grain, warped by low-frequency noise, plus fine pores.

The page simulation (phys-presets) reads only the bounding box and the material of each loose sheet, so the six sheets
stay plain thin boxes with exactly the low-poly size. The page block under them curls down toward the gutter instead.

## Install

Nothing new: Blender 5.3 from ENV.md. The fonts for the embossed titles are the Inter files already in
`round3/pilot/fonts` (OFL). Blender runs with `--factory-startup`, so the user's own settings are not read or changed.

## Steps

### 1. Build the models

```
"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup \
    --python round3/e01-01/hipoly/build_hipoly.py -- D:/video-studio-out/round3/models-hi
```

This writes `dictionary.glb`, `desk.glb` and `props.glb`, the textures in `tex/` and `hipoly_build.blend` (for looking
at the result in Blender). It takes about 2 seconds.

![The high-poly dictionary in Blender (Workbench, textures on)](guide/img/hipoly_dictionary_annotated.png)

### 2. Look at them before the shot

```
blender -b D:/video-studio-out/round3/models-hi/hipoly_build.blend \
    --python round3/e01-01/hipoly/review_stills.py -- D:/video-studio-out/round3/models-hi/review
```

Five Workbench stills: the closed dictionary, the spine, the page edges, the desk with the props and the props close up.
Workbench shows the first image of each material, so the hardbacks look grey there (their only image is a normal map);
Godot shows their colours.

### 3. Swap them into the shot

```
cp D:/video-studio-out/round3/models-hi/*.glb round3/pilot/models-hi/
python -I round3/e01-01/make_spec.py --models hi
godot --headless --path round3/pilot --import
python -I tools/previz2godot/previz2godot.py round3/e01-01/shotspec.json --project round3/pilot --models
godot --headless --path round3/pilot --script res://addons/phys_presets/tools/bake_shot.gd -- --scene res://shots/e01-01.tscn
```

`--models hi` changes only the model paths, adds the reader's `scale` and skin `material`, and leaves out the three
cover and spine labels (their text is now embossed in the model). With `--models lo` the script writes a spec identical,
byte for byte, to the low-poly one.

![Low-poly (left) and high-poly (right): same frame, same camera, same clip](guide/img/hipoly_compare_annotated.png)

### 4. Render and finish

```
python -I tools/previz2godot/render.py --project round3/pilot --shot e01-01 --look pretty --from 0 --to 693 \
    --res 1920x1080 --out D:/video-studio-out/round3/e01-01-hi --name plate
python -I catalogue/flagship/comp.py --plate "D:/video-studio-out/round3/e01-01-hi/plate/frame########.png" \
    --overlay "D:/video-studio-out/round3/e01-01/overlay/frame#####.png" --first 0 --last 693 \
    --out D:/video-studio-out/round3/e01-01-hi/comp --look round3/e01-01/comp_look.json --extra round3/e01-01/comp_extra.json
bash round3/e01-01/encode.sh highpoly
```

The overlay frames and the audio mix are the low-poly cut's own: the camera and the timing did not change.

![The open book in the last shot: page text, gutter, fore-edges](guide/img/hipoly_closeup_annotated.png)

## Measured here

![Triangles and file sizes, low-poly against high-poly](guide/img/term_models.png)

| Model | Low-poly (sculta) | High-poly (Blender; reader from Mesh2Motion) |
|---|---|---|
| dictionary | 220 triangles, 21.6 KB | 7,496 triangles, 1,070 KB (textures about 0.75 MB) |
| desk | 248 triangles, 14.6 KB | 3,860 triangles, 550 KB (oak textures about 0.43 MB) |
| props (lamp, mug, pencils, notes, hardbacks) | 2,186 triangles, 74.6 KB | 20,408 triangles, 1,147 KB |
| reader | 1,852 triangles, 210 KB, 28 bones | 13,757 triangles, 780 KB, 66 bones |
| all four | 4,506 triangles, 321 KB | 45,521 triangles, 3,547 KB |

| Step (694 frames, 1920x1080) | Low-poly | High-poly |
|---|---|---|
| build the models (Blender, no window) | - | about 2 s of script, 4 s with Blender's start |
| Godot import + scene build + page bake | 6 s + 6 sheets at about 200 ms | the same |
| Godot plate, pretty look | 0.053 s a frame, peak 0.8 GB | 0.082 s a frame (56.9 s in all), peak 0.79 GB |
| Natron finish | 1.79 to 1.89 s a frame, peak 1.5 GB | 1.72 s a frame (19.9 min in all), peak 1.54 GB |
| encode (1080p, 720p, contact sheet) | not timed | 29 s |
| 1080p file / 720p file | 26.3 MB / 5.1 MB | 26.0 MB / 5.5 MB |

The equivalence check (`tools/previz2godot/compare.py`, stand-ins only, before the page bake) still gives an IoU of
1.000 on 116 frames: the spec's objects move exactly as before. The page bake gives the same motion (see below).
Machine: Ryzen 5 5600H, AMD Radeon integrated graphics, 15.4 GB RAM; lowest free RAM during the Natron run 3.1 GB.

## What went wrong

- The first build painted the whole front board gold. Blender's `bm.from_mesh` (used to merge the embossed text)
  clears the face marks that told new faces from old ones. Marking by face index failed next, because bevels reuse freed
  slots. Building every piece in its own mesh and merging it fixed both.
- The first review stills of the dictionary were empty: the dictionary is built at its own origin, not on the desk. The
  review script moves it onto the desk.
- The page bake hashes differ from the low-poly bake although the sheets have the same size: the new bounds differ by
  about a millionth of a millimetre, and the simulation hash is bit exact. The pages move the same.

## Licence

Blender is GPL-2.0-or-later and runs only as a tool; the GPL does not cover what it outputs. The script, the models and
their textures are ours (nothing downloaded). The embossed titles use Inter (SIL OFL 1.1). The reader is the Mesh2Motion
"base" human by Quaternius, CC0 1.0 (variations.json: "license": "CC0"); the clips are Mesh2Motion's CC0 clips.
Other Mesh2Motion variations are CC-BY or CC-SA and are not used.

## Verdict

Good, and cheap where it matters. Keeping every object name and pivot made the swap a one-word change in the spec
(`models/` to `models-hi/`): the camera, the timing, the clips and the page simulation needed nothing new, and the
equivalence check still passes exactly. The Godot render costs about 55 percent more per frame, but the Natron finish
dominates the total and costs the same, so the whole high-poly cut took about as long as the low-poly one. The models
are 10 to 34 times heavier in triangles and about 11 times larger on disk, mostly because of the textures, so they
belong in videos, not in shipped web games (see the D-96 proposal in PROGRESS.md). Use this script as the template for
other scenes: write each part in sculta coordinates, keep the names and pivots, and check the result with the review
stills before rendering. The reader's shape is still the cause of the remaining weaknesses (the back fills the right
third of the frame and the hand never touches the book); those are staging and animation problems, handled in the
hand-animation guide.
