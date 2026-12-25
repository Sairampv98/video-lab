# One editor for any character, prop and place: the plan

25 Dec 2026. SAI's goal: something like Humanoit, but for any character, prop and environment, solving the problems Humanoit solves for
people. SAI's question: build it on Godot or on Blender? Nothing here is built yet, except where it says so.

## Answer: on neither. The window is our review desk

| Part | Where it runs | Why there |
|---|---|---|
| **The window**: look, drag sliders, put parts on and off, undo | the review desk, a web page on this computer | it already opens every model in 3D (three.js), lists the edits and removes one. Nothing to install, and Claude drives the same commands |
| **The maker**: shape, fit, weights, bakes | programs without a window: sheet3d, Blender, the cloth solver, a generator | Blender has the mesh tools and add-ons, but a person who only wants a longer coat should not have to learn it |
| **The stage**: live cloth, hair, soft skin, light, camera | Godot, as now | the film is made there. An editor inside Godot would need our whole model code written again |

Humanoit is built the same way: a page, and solvers on the computer behind it. Blender and Godot stay one click away for whoever wants them
(`model_edit.py`, the plugin).

**What joins them: one recipe and one GLB for each thing.**
- The recipe is a small JSON file, the edit file we have (`CHARACTER_EDIT_FILE.md`) made wider: where the thing comes from, then a list of steps. Undo takes a step out.
  The GLB is made again from the recipe, so a better sheet3d or a new picture doesn't lose the work.
- The GLB keeps the names the plugin knows: `body`, `clothes_NAME`, `hair`, `scalp`, `eye_l`, `eye_r`, one skeleton, metres, facing +X. A prop has `part_NAME` nodes, a joint
  where something turns, and a place to hold it. A place has ground, plants and pieces as nodes of their own.

## The problems Humanoit solves, for all three

| Problem | Humanoit, people only | Characters | Props | Places |
|---|---|---|---|---|
| Start from something good | one body with sliders | pictures (sheet3d), words (MakeHuman, **works**), a fitted GNM head | pictures, a generator, a Sculpta script | rootcause and set pieces |
| Change the shape without breaking it | sliders | sliders on bones: length, girth; the face's shapes | size of each part | ground, trees, water: the numbers `env` takes |
| Parts on and off | a wardrobe in layers | clothes, hair, shoes as nodes; MakeHuman's CC0 wardrobe | lids, wheels, handles | set pieces, plants |
| A part fits another body | sewing patterns fitted again | a garment follows the body's skin; the solver takes the rest out of the body | a prop at a grip | a piece stands on the ground |
| Cloth that behaves | learned cloth solver, baked | bake for a close shot, live in Godot otherwise | flags, bags | curtains, tents |
| Materials by region | skin, fabric | `materials.py`, by node | the same | the same |
| It moves | skeleton, 51 face shapes | clips, 52 face shapes (**works** on MakeHuman people) | joints: a door, a wheel | wind |
| See what is wrong | strain and contact colours | the same picture for cloth inside the body and stretched skin | holes, thin walls | things in the air |
| Undo, and nothing lost | history | the recipe | the recipe | the recipe |
| An assistant can do it too | its own server | every button is a command, as in the desk | the same | the same |

## Replace, or use as it is

SAI, 25 Dec: after testing we should reach the same output ourselves; learn from these tools, make our own where that is needed, use as is where that is needed. The rule taken from it:
**free data and trained models are used, the programs around them are replaced.** The tool stays as the yardstick: ours takes over only when it gives the same result in a test, and until then the tool
stays the option in the desk.

| What | Keep as it is | Make our own | Ours is good enough when |
|---|---|---|---|
| **MakeHuman people** | the data: body mesh, about 1,500 shape files, skeleton weights, clothes, hair, skins (their files say CC0) | the program: mixing the shapes, fitting clothes, skeleton, GLB. It is adding and weighting points, no Blender needed, so sliders can answer at once | 20 random people: body and clothes within 0.1 mm of MPFB's, same bones; then MPFB is only a test tool |
| **Likeness to a picture** | nothing does it for a whole person | fit those same sliders to our pictures, as was done with GNM for the face, and hand over to sheet3d's shape and colours | closer to the true surface than round 64 on the four measured people |
| **GNM head** | the model (Apache-2.0): trained on data nobody here has | fitting, neck, skin, weights | the face figures in `CHARACTER_REQUIREMENTS.md` hold on the finished character |
| **Garments on another body** | the CC0 wardrobe | fitting by the nearest skin, for any body; layers; thickness | one coat on four of our characters, no skin through it |
| **Cloth bake** | the NeDO solver, run as a program, for now | the plugin's own cloth solver, run without a live scene | the same skirt and walk: nothing inside the body, stretch at most 6%, looks as good side by side |
| **Humanoit's window** | nothing; its code is MIT, so parts may be reused with its notice, never Epic's files | the page in our desk | steps 1 to 5 below |
| **TRELLIS** | the model (MIT) | no replacement: sheet3d is nearer to the true shape. Use it as a hint for what outlines can't show (pouches, hair length, heels) | that detail shows up without the surface figures getting worse |
| **Blender, Godot** | both | nothing | |

Our own code is written from the file formats and from what goes in and comes out, not from MPFB's source, which is GPL-3.0.

## Order, each step useful by itself

1. **See the parts.** The desk's 3D view gets a list of nodes to show and hide, a slider for each face shape and a choice of clip. For any GLB of a project. *Done when* the
   MakeHuman man can lose his hat, blink and walk in the page.
2. **The recipe.** The edit file for characters, props and places, with the source in it (`pictures`, `makehuman` and its words, a generator). *Done when* deleting a GLB and building again
   gives the same thing.
3. **Our own people maker** on MakeHuman's CC0 data, checked against MPFB, and **sliders** on it (gender, age, weight, height, face), then bone length and girth on characters from pictures, then parts of props.
4. **The wardrobe.** A garment from one character put on another. MakeHuman's garments go on MakeHuman bodies already. For our bodies: the nearest skin gives the weights,
   and the cloth solver settles it. *Done when* one coat fits four of the nine characters with nothing of the body showing through.
5. **Cloth bake as a step**, with the colours that show strain and contact.
6. **Places**: the numbers of `env` as sliders, pieces moved with the mouse.

The fitted GNM head (the next step for realistic people) fits in as a source for the head, and is not held up by this.

## What I would not copy

- Epic's character files. They can't go into this public repo, and models made from them carry Epic's terms. Humanoit stays an option each person sets up
  (`studio/tools/humanoit.py`); our own bodies are MakeHuman's (CC0), GNM's (Apache-2.0) and sheet3d's.
- A sewing-pattern editor. Garments come from pictures of each piece, or from the CC0 wardrobe.

## Licences

- `studio/gen3d/adapters/makehuman_blender.py` is GPL-3.0-or-later (SAI, 25 Dec), because it calls MPFB from inside Blender. The people it makes stay CC0. `makehuman.py` only starts it.
- The cloth solver Humanoit uses (NeDO for Blender) is GPL-3.0 too. It is started as a program of its own.
- The repo as a whole still has no licence file.
