---
title: Rig and animate a low-poly character with Mesh2Motion, run locally
summary: Mesh2Motion (MIT code, CC0 rigs and animations) fits a premade human skeleton to our sculta body, skins it, and exports a GLB with the chosen animations. We build it from its repo, serve it on 127.0.0.1 only, drive it with headless Chrome, and blend the clips in a Godot AnimationTree.
tool: Mesh2Motion (commit 342da149, 2026-11-29), built and served locally; Godot 4.8 AnimationTree
group: 3D characters (rigging and animation)
licence: Code MIT; rigs and animations CC0 1.0. Some ready-made character meshes ("variations") are CC-BY or CC-SA - not used
verdict: Good. A 1,852-triangle sculta body was rigged with 28 joints and five CC0 clips with seven scripted browser steps, no motion capture. The body's blocky shape limits skinning quality, not the tool.
hero: guide/img/m2m_skeleton_annotated.png
repo: https://github.com/Mesh2Motion/mesh2motion-app
---

## What it is

Mesh2Motion is a web app (TypeScript, three.js) that rigs a 3D model: load a mesh, choose a premade skeleton (human,
fox, bird, dragon and more), move the joints to fit, let it compute skin weights, try animations from its library of
about 250 human clips, and download a GLB with the skeleton, weights and the chosen clips. The code is MIT; the
skeletons, animations and most sample models are CC0.

## How it works from first principles

A skeleton is a tree of joints. Skinning ties every vertex to a few nearby joints with weights; when a joint turns,
its vertices follow in proportion. Mesh2Motion's animations are authored on one fixed skeleton per creature, so once
your mesh is fitted to that skeleton, every clip in the library plays on it without retargeting. Fitting means
moving the joints into the right places inside your mesh (it offers "mesh volume" snapping and mirroring left to
right).

## Install (local, offline)

Treat the repo as untrusted data: clone into a new empty folder, read `package.json`, `vite.config.js` and the
network calls before installing.

```bash
git clone https://github.com/Mesh2Motion/mesh2motion-app D:/video-studio-out/round3/src/mesh2motion/app
cd D:/video-studio-out/round3/src/mesh2motion/app
npm ci --ignore-scripts          # no install scripts run (esbuild, workerd, fsevents skipped)
npx vite build                   # static site in dist/
node C:/Users/user/work/video-lab/studio/tools/serve_static.mjs dist --port 8771    # 127.0.0.1 only
```

What we found when reading it: the dev server listens on all interfaces (`host: true` in vite.config.js), so we serve
the static build ourselves on 127.0.0.1 instead. The app posts a survey and animation requests to a Cloudflare worker
and loads Google Fonts; our headless Chrome blocks every request that is not local and logs it.

## Steps

### 1. Load the model

Open `http://127.0.0.1:8771/create.html`, choose **Use Your Model**, upload the GLB (here the sculta human,
`D:/video-studio-out/round3/models/human.glb`, standing in a T-pose, 1.75 m, facing +Z).

### 2. Choose and fit the skeleton

Pick **Human**. Move the joints into the body (Mesh volume mode, Mirror Left/Right on), then **Finish**.

![Fitting the human skeleton to the sculta body](guide/img/m2m_skeleton_annotated.png)

### 3. Test and choose animations

The library shows about 250 human clips. For the cold open we picked: Idle_Subtle and Idle_Listening (idle, look),
PickUp_Table (reach), Interact (flip a page) and Head_Nod.

![Testing PickUp_Table on the rigged body](guide/img/m2m_animations_annotated.png)

### 4. Download the GLB

**Download** exports one GLB with the skin and the selected clips: `reader_sculta_rigged.glb`, 210 KB, 1,852 triangles,
28 joints, 5 animations. The studio's steps are scripted for repeat runs (`round3/m2m/s0..s6`, run with
`node tools/browser.mjs run round3/m2m/s1_upload.mjs`).

### 5. Blend the clips in Godot

In the shot spec, name the clips and when each one plays:

```python
clips={'idle': 'Idle_Subtle', 'reach': 'PickUp_Table', 'flip': 'Interact', 'nod': 'Head_Nod', 'look': 'Idle_Listening'}, xfade=0.3
```

previz2godot builds an `AnimationTree` with one `AnimationNodeTransition` called `Clips` (0.3 s cross-fade) and a
discrete track that sets `parameters/Clips/transition_request`. The tree runs in manual mode, advanced exactly 1/24 s
a frame by the shot driver, so Movie Maker renders are repeatable.

### 6. A ready-made CC0 body (Explore page, used for the high-poly reader)

The **Explore** page shows each rig with ready-made bodies ("variations"). For the high-poly pass we took the Human rig's
**base** body ("Male", by Quaternius, marked CC0 on its card and in `dist/api/rigs/human/variations.json`). It comes with
the full human skeleton: 66 bones, with five fingers of three bones on each hand, so hands can pinch and point.

![Explore: the Human rig, the CC0 base body, the clip library](guide/img/m2m_explore_annotated.png)

Tick the clips (the same five as the low-poly reader), open the menu beside **Download** and keep the defaults: bone
names "Default" (not Mixamo), GLB, skeleton and animations. Scripted: `round3/m2m-h/e0_open.mjs`, then
`e1_human_base.mjs idle-subtle pickup-table interact head-nod idle-listening`, then `e2_export.mjs`.

![Download options: bone names, file format, contents](guide/img/m2m_download_annotated.png)

The export is `reader_base_m2m.glb`: 780 KB, 13,757 triangles, 66 joints, 5 animations. In the shot spec it gets a
uniform `scale` (1.7476 / 1.8292, the low-poly reader's height) and one skin-coloured `material`, because its own
texture is a blue and orange guide pattern.

## What the other editors can and cannot do

Checked for contact between a hand and a prop (round 3, part H). None of them makes contact; that is done after export,
by hand in Blender or with IK in Godot.

| Editor | What it does | What it cannot do |
|---|---|---|
| **Edit skeleton** (create page) | Move joints into the body: "Mesh volume" drag places a joint inside the mesh, or a transform widget moves and rotates it; "Move bone children" on or off; mirror left and right; a tip for A-pose bodies (rotate the upper arms down) | Change the bone list: the rig's bones are fixed (Human: 66) |
| **Weight skin** (create page) | Compute skin weights automatically when you finish the skeleton; a preview shows the weights on the mesh | Fix a bad crease by itself: the result depends on the body's loops at the joints |
| **Weight painting** (optional create step, "Add weight painting step") | Paint weights per bone with Add, Subtract and Smooth brushes, brush size and strength, mirror, undo stroke and clear all; painted vertices override the automatic weights and are kept in the export | Pose or animate; it only changes how the mesh follows the bones (the fix for a collapsing shoulder) |
| **Arm extension** slider (animation step, also in Retarget) | Raises or lowers both arms in every clip: it multiplies the upperarm_l and upperarm_r rotation tracks by a turn about Z (`AnimationUtility.apply_arm_extension_warp`) | Aim a hand at a place: one global offset for the body's shape, not per frame, not per hand |
| **Remix** (composer page) | A new clip from two: the upper-body tracks of one clip over the lower body (root motion, hip height) of another; the longer clip sets the length; 250 clips to pick from | Key a pose by hand or hold a hand on a prop |
| **Use Your Rigged Model** (retarget page) | Bring a model that already has a rig, map its bones to a Mesh2Motion skeleton (automatic mapping for human rigs), then use the clip library on it | Add contacts; the clips stay the stock clips |

![Remix: upper-body and lower-body slots, the clip library](guide/img/m2m_remix_annotated.png)

![Use Your Rigged Model: map your rig's bones to the Mesh2Motion skeleton](guide/img/m2m_retarget_annotated.png)

The create page can also import GLB or FBX animations and offers to retarget Mixamo animations onto the Human rig. We
do not use that: Mixamo is not allowed in the studio.

## Measured here

* Export: 210 KB GLB, 1,852 triangles, 28 joints, 5 clips (Head_Nod 0.79 s, Idle_Listening 1.63 s, Idle_Subtle
  2.54 s, Interact 2.46 s, PickUp_Table 1.0 s at 24 fps).
* The whole e01-01 plate (reader with its AnimationTree, six simulated pages, the set) rendered at 0.053 s a frame in
  Godot, so one rigged character adds no visible cost.
* Base body export (Explore page): 780 KB GLB, 13,757 triangles, 66 joints, the same 5 clips. With it and the
  high-poly set the 1080p plate rendered at 0.082 s a frame.

## What went wrong

* The single-bone hands of the human skeleton suit a low-poly mitten hand; separate fingers would need the finger
  skeleton and a body that has fingers.
* Blocky sculta limbs crease at the elbows and knees in big poses (PickUp_Table bends the knees). A body with a
  few more loops at the joints skins better; that is a model fix, not a Mesh2Motion fix.

## Licence

Code MIT (LICENSE-MIT.MD). Rigs and animations CC0 1.0 (LICENSE-CC0.MD and the README). Character variations each
carry their own licence in `src/lib/RigConfig.ts` and `variations.json`: Sophia is CC-SA 4.0; Jay, Sintel and Bunny
(Blender Studio) and Carrot (David Revoy) are CC-BY; those are not used. The low-poly reader is our own sculta body; the
high-poly reader is the CC0 "base" body by Quaternius. Every clip used is listed with
its manifest hash in ASSETS.md.

## Verdict

Use it for every low-poly character that needs stock motion. It needs no motion capture, no account and no network
once built. Keep to CC0 variations or your own meshes.
