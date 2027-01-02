# Splats: characters and places made of Gaussian splats

State: **recorded, not approved**. SAI asked for it on 2 January 2027, perhaps for the next version. Index: [../INDEX.md](../INDEX.md)

## Why

A splat is a cloud of soft coloured points. It can look more like a photo than a mesh, above all hair, cloth edges, plants and real places. Today video-lab only takes meshes (`.glb`).

## Is it only the 3D model that changes?

No. Writing, voice, camera choice, cutting and sound stay the same. These parts change:

| Part | What changes |
|---|---|
| Import and library | a second kind of model, `.ply`, with size, scale and which way is up |
| Movement | bones must carry points, not a skin; each point also has to turn and stretch with its bone |
| Drawing in Godot | Godot has no splats of its own; a plugin is needed, and meshes and splats must hide each other correctly |
| Light | the light is baked into the points, so time of day and lamps work only in part |
| Faces, cloth, hair, breaking | our face shapes and the tinyNeDO plugin work on meshes; splats get none of it at first |
| Checks | sinking, floating and limb checks read mesh points; they need a simple hidden mesh for each splat |

## Candidates (READMEs read on 2 January 2027, nothing installed)

| Repo | Licence | For |
|---|---|---|
| **[gvrm](https://github.com/naruya/gvrm)** (the one SAI remembered) | MIT, its Blender reader GPL | a file format for splat people on a VRM 1.0 skeleton, moved by Mixamo `.fbx` or `.vrma`; readers for three.js, Unity, Unreal, Blender and more, none for Godot; 100,000 points in 2.8 MB |
| [gaussian-vrm](https://github.com/naruya/gaussian-vrm) | MIT | by the same author, makes such people; not read yet |
| [godot-gaussian-splatting](https://github.com/ReconWorldLab/godot-gaussian-splatting) | MIT | drawing in Godot; also without Forward+; some relighting and shadows. Moving characters not checked |
| [GSGD](https://github.com/GSGD-MotionTransfer/GSGD) | Apache-2.0 | motion transfer from videos of several sides onto a still splat, without bones; learning a new motion takes hours |
| [blender-splat-rig](https://github.com/LemiSt24/blender-splat-rig) | GPL-3.0 | bones for splats, Mixamo round trip, export as a `.ply` series; separate program only |
| [Gsplat-unity-virtual-human](https://github.com/uhhhci/Gsplat-unity-virtual-human) | code MIT, its figures research only | how bones drive splats while playing; for Unity, so a pattern to rebuild |
| Budget3D | MIT | makes a splat from one picture; good figure in our test, 412 s on an L4 |

## The short way for people

video-lab already films three.js pages (`capture.mjs`), and gvrm has a three.js reader. So a splat person can dance or walk in a browser shot before Godot can draw one. Mixing with a Godot place would then be done by laying one picture over the other. Its speed on the laptop is not measured; the author's numbers are from an RTX 4090.

## Draft requirements

| No. | Requirement | Check |
|---|---|---|
| Y1 | A splat place stands behind a mesh character in a film. | One shot; the character hides it and is hidden by it correctly |
| Y2 | A splat prop can be put in a scene from the desk. | No file edited by hand |
| Y3 | A splat character plays our walk, using our bones. | No tears at shoulders and hips in six stills |
| Y4 | The checker names what a splat cannot do (face shapes, cloth, breaking, full relighting). | One test for each |
| Y6 | A gvrm person plays one of our walks in a three.js shot. | Filmed by `capture.mjs`, same picture twice |
| Y5 | 30 frames a second or more on the laptop, or the render time is told before the run. | Measured |

Order: Y6 first as a test, then Y1 and Y2 (places need no bones), then Y3.

## Questions for SAI

1. Answered on 2 January 2027: the repo is gvrm.
2. After Y6, places first, or characters first? Proposed: places.
