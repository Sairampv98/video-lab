# The chain of tools: from a drawing to a film

Decided by SAI on 28 December 2026.

**sheet3d -> detail3d -> material3d -> anim3d -> scene builder -> film**

Every tool takes a GLB and gives back a GLB with the same bones, names and scale, so any step can be left out or used on a model from elsewhere.

| Tool | What it does | State |
|---|---|---|
| **sheet3d** | shape, bones and a first colour from drawings | works. Frozen after: check of scan p68, one coat on four characters, a list of what it can't do. After that only faults are mended |
| **detail3d** | folds, seams, stitching, soles, pores: the image model draws close-ups over the model's own views, and the tool turns them into normal and height maps | new, batches 67 and 68 |
| **material3d** | part by part: colour without shadows in it, roughness, metal, a small repeating weave | new, batch 64; the picture test on the T4 is prepared, not run |
| **anim3d** | for any GLB: checks bones and weights, mends them, adds bones where there are none, adds clips, tests bending | half exists (`rig_clips.py`, the joint work), batch 69 |
| **Scene builder** | a sentence becomes a checked layout, then a grey scene, then props, light and camera | new, batches 65 and 66 |
| **Shot check** | does each shot show what the script says; does anything float, clip or flicker | new, batch 70 |

**One command for the whole chain** (batch 81): `python -I tools/chain3d.py shot PERSON.glb --layout LAYOUT.json --out DIR [--standin]`
takes a built person through asset_parts, material3d, detail3d and anim3d, stands it in a scene_builder place as one shot of
10 seconds (it walks towards the camera and stops), lets Godot draw it and runs the shot check. Each step keeps its result and
runs again only when what goes in changed; `--off` leaves steps out. The films of script3d.py do not call it yet.

The wardrobe and the asset editor (`ASSET_EDITOR_PLAN.md`) use what these tools make. Order of building: material3d, detail3d, anim3d.

## Rules that keep it honest

- **A close-up that moves the outline is refused.** Pictures that disagree with each other already spoiled the 45 degree views.
- **Fine detail goes into maps;** real geometry only for large folds, collars and soles.
- **The aim is the look of a scanned person** (Renderpeople). Cloth, shoes and hair can come near. The face is the hardest and builds on GNM Head.
- **Finished means one film of 60 seconds** made through every step without hand work.

## Small neural networks

SAI wants NVIDIA's idea tried, trained by ourselves, not set aside because the demos need NVIDIA cards. First test: one material in two small grids and a network
of 1,959 weights (`studio/tools/neural_material`). It is trained on a free T4 and drawn by an ordinary shader in Godot (batch 72: the shader, its test and `bench_effects.gd -- neural`
are done, with a made-up material; a trained one is still to come).
It stays if, at the same look, it is faster or at least four times smaller than the ordinary maps, timed on the laptop's GPU, and better than ordinary maps
shrunk to the same number of bytes. If not, the numbers are kept and it is dropped. Next candidates: scaling up fire and light shafts drawn small; recorded fire.

## infHeartOS

Ideas only: plan first, grey blocks, then details; a visible list of steps; several products from one scene. Not used: it needs a Tripo account with credits, and
content goes to their service when something is generated.

## After video-lab

comic-lab first, then game-lab, both after the 60 second film. First each tool is marked shared, film, comic or game; then the shared part becomes a package
with a fixed version that all three use. The repo is not copied.
