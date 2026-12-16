---
title: Hand rigging and animation by hand: Mesh2Motion rig, Blender keys, Godot preview
summary: A beginner's path from a body mesh to a hand that really takes the dictionary's cover and turns its pages. Mesh2Motion fits the CC0 human skeleton with all fingers and paints the shoulder weights; a ready-made Blender file holds the rigged reader, arm IK, hand shapes, contact points, the shot camera and the voice-over; one command exports the animation, rebuilds the Godot shot, bakes the pages to follow the hand and renders a preview with sound.
tool: Mesh2Motion (commit 342da149), Blender 5.3.1, Godot 4.8 with previz2godot and phys-presets, ffmpeg
group: 3D characters (rigging and animation)
licence: Mesh2Motion code MIT, its human rig and clips CC0 1.0; the "base" body by Quaternius CC0 1.0; Blender GPL-2.0-or-later and Godot MIT, run as tools; the handoff file and scripts are ours
verdict: Ready for the owner to animate. The handoff file opens with everything locked except the rig, its controls and the contact points; the timeline already carries the voice-over words and the grab and release markers; and the preview loop needs no AI: save in Blender, run one command, watch the MP4 about a minute later.
hero: guide/img/blender_layout_annotated.png
repo: https://github.com/Mesh2Motion/mesh2motion-app
---

## What it is

The low-poly cut of e01-01 had a problem the owner spotted at once: the reader's hand never touches the book. The
cover opens by itself, the pages turn by themselves, and the hand only waves near them. A computer can push a hand
towards a point (inverse kinematics), but a believable reach, grip and page turn needs an animator's eye. So the
reader is now animated by hand, by a person, in Blender, and everything around that work is automated:

- **Part 1, Mesh2Motion:** put a skeleton with five three-bone fingers into a body, check that it bends well, repair
  the shoulders with weight painting, and export a rigged GLB.
- **Part 2, Blender:** open the handoff file `round3/anim/e01-01_anim.blend` and key the reader's arms, hands and
  head against the voice-over, using the IK controls, the hand shapes and the contact points.
- **Part 3, the preview loop:** one command takes the saved .blend to a half-size MP4 with sound, with the cover and
  the pages following the hand in Godot.
- **Part 4, common problems** and their fixes.

You do not need to know Godot or Python. You need Blender 5.3 and a terminal for one command.

## How it works from first principles

**A skeleton moves a mesh.** A rigged character is two things: a mesh (the skin) and an armature (the bones). Every
vertex of the mesh has weights, one number per bone, that say how much that bone pulls it. A vertex on the forearm
belongs 100 % to `lowerarm_r`; a vertex in the elbow crease belongs half to `upperarm_r` and half to `lowerarm_r`.
Bad weights are what made the old shoulders collapse: the vertices at the top of the shoulder followed the upper arm
when they should have stayed with the collarbone (`clavicle_r`).

**Animation is keys on bones.** A key stores a bone's rotation (and for the root, its position) at one frame. Blender
fills the frames between keys with curves. The Dope Sheet shows the keys as diamonds on a timeline; the Graph Editor
shows the curves.

**IK turns a hand position into arm rotations.** Rotating the shoulder, then the elbow, then the wrist until the
fingers land on a page corner is slow (forward kinematics). With inverse kinematics you move one control and Blender
works out `upperarm_r` and `lowerarm_r` (a chain of 2 bones). In the handoff file the control is the small cube
`IK_Hand_R`, and it sits at the hand's **pinch point**: the spot between the thumb tip and the index tip when the hand
pinches. Put the cube on a page corner and the pinch is on the corner. Turn the cube and the hand turns about the
pinch. (The arm's real IK target is the cube's hidden child `IK_Wrist_R` at the wrist.) The sphere `Pole_Elbow_R`
says which way the elbow points.

**Contacts are points on the book.** The file holds empties named `Grip_Cover`, `Grip_Page_01` to `Grip_Page_06`,
`Entry_Quokka` and others, parented to the cover, the pages and the page block, so they move when the cover opens and
a page turns. Snapping the cube to one of them puts the pinch exactly on the book at that frame.

**Godot follows the same point.** In the Godot shot, a `BoneAttachment3D` on the bone `hand_r` carries a point
`Pinch_R` at the same pinch point. When the pages are baked, each page's grab handle (the edge that the cloth
simulation pulls) moves with `Pinch_R` between the markers `grab_page_01` and `release_page_01`. The cover turns about
its spine so that its edge stays at `Pinch_R` between `grab_cover` and `release_cover`. You place those markers in
Blender; the preview loop exports them to `round3/pilot/shots/e01-01-hands.markers.json`.

## Install

Nothing to install for Parts 2 and 3 beyond Blender 5.3 (its path is in `studio.env`, line `BLENDER`). Part 1 uses
the local Mesh2Motion build from the Mesh2Motion guide (`D:/video-studio-out/round3/src/mesh2motion/app`).

## Part 1: rig the body in Mesh2Motion

### 1. Start Mesh2Motion on this computer only

In a terminal:

```
node C:/Users/user/work/video-lab/studio/tools/serve_static.mjs D:/video-studio-out/round3/src/mesh2motion/app/dist --port 8771
```

Open `http://127.0.0.1:8771/create.html` in Chrome. The server answers only on 127.0.0.1, so nothing outside this
computer can reach it. Leave the terminal open while you work; press Ctrl+C in it when you are done.

### 2. Load the model

Choose the tab **Use Your Model**, then drop the body GLB on **Drop your 3D model here or click to browse**. The guide
uses the CC0 "base" body that ships with Mesh2Motion,
`D:/video-studio-out/round3/src/mesh2motion/app/static/assets/human/variations/base.glb` (by Quaternius). Any body
works if it stands upright, faces the front and has its arms out (a T-pose or an A-pose). If it faces the wrong way,
the X, Y and Z buttons under **Rotate Model to face front** turn it.

![The body loaded; next, pick a skeleton](guide/img/m2m_create_annotated.png)

### 3. Pick the Human skeleton with all fingers

Set **Skeleton template** to **Human** and **Hand Options** to **All Fingers**. The other hand options give fewer
finger bones: no hand shapes later. All Fingers gives each hand `thumb_01..03`, `index_01..03`, `middle_01..03`,
`ring_01..03` and `pinky_01..03` (plus a `_04_leaf` tip bone each), 66 bones in all. Click **Edit Skeleton**.

![Human skeleton, All Fingers](guide/img/m2m_skeleton_choice_annotated.png)

### 4. Fit the joints, fingers included

The **Position Joints** step shows the joints as circles inside the body. Drag each one to where the body bends: the
shoulder joint inside the top of the arm, the elbow at the elbow crease, the wrist at the wrist. Keep **Mirror
Left/Right Joints** ticked so the left side copies the right. Zoom on one hand (mouse wheel) and put the finger joints
on the knuckles: `index_01_r` at the big knuckle, `index_02_r` and `index_03_r` at the next two creases. A joint
between two knuckles makes the finger bend in the middle of a bone, which looks broken.

### 5. Skin and turn on weight painting

Tick **Add weight painting step**. The button at the bottom changes to **Weight painting**; click it. Mesh2Motion
computes the weights (the skin) and opens the **Weight painting** step.

![Position Joints: the finger joints, mirror and the weight painting step](guide/img/m2m_edit_skeleton_annotated.png)

### 6. Repair the shoulder with weight painting

Choose `clavicle_r` in **Select Bone**. The body turns into a heat map of that bone's weights: red is 1 (the vertex
follows the bone fully), blue is 0. Use the **Test** tab to play clips on the body and watch the shoulders. If the top
of the shoulder caves in when the arm rises, it follows `upperarm_r` too much: go back to **Paint**, keep `clavicle_r`,
choose the **Add** brush, a **Brush size** of about 40 px and a **Strength** of about 30 %, and paint over the top of
the shoulder until it stays up. **Smooth** across the armpit softens the step between `clavicle_r` and `upperarm_r`;
**Remove** takes weight away. With **Mirror L/R** on, the left shoulder gets the same paint. Painted vertices replace
the automatic weights. The undo arrow at the top of the view takes back a stroke. Click **Continue**.

![Weight painting on clavicle_r](guide/img/m2m_paint_annotated.png)

### 7. Test with a clip

The **Test animations** step lists 250 CC0 clips. Click a picture to play that clip on your body; **PickUp Table**
and **Interact** lift the arms and show the shoulders and the hands best. **Expand / Contract Arms** widens or narrows
the arms for every clip if the hands cut into the body.

![Test animations: a clip plays on the new rig](guide/img/m2m_test_clip_annotated.png)

### 8. Export

Tick the clips to keep (the e01-01 cut uses Idle Subtle, PickUp Table, Interact, Head Nod and Idle Listening). Open
the arrow next to **Download**: keep **Bone Naming Pattern** on **Default** (not Mixamo: the handoff file uses the
default names such as `hand_r`), **File Format** on **GLB** and **Contents** on **Default**. Click **Download**. The
file lands in Chrome's download folder as `exported-model.glb`. To use it for the handoff file, copy it to
`D:/video-studio-out/round3/models-hi/reader_base_m2m.glb` and rebuild the handoff file (Part 3, step 3).

![Download options](guide/img/m2m_download_annotated.png)

## Part 2: animate in Blender

### 1. Open the handoff file and find your way around

Open `C:/Users/user/work/video-lab/studio/round3/anim/e01-01_anim.blend` and pick the **Animation** workspace (tab at
the top). It has the 3D view (top), the Dope Sheet (bottom) and the Properties editor (right). The scene runs at 24
frames a second from frame 0 to 693; frame f is shot time f / 24 s. The current frame shows in the 3D view's corner,
with the name of a marker if one sits on that frame.

- The timeline already has markers. `vo:quokka` and the other `vo:` markers are the voice-over words; the sound is in
  the sequencer, so playing (Space) or scrubbing plays the voice. `grab_cover`, `release_cover`, `grab_page_01` ...
  `release_page_06` are the contact markers.
- Everything except the rig, its controls and the contact empties is locked: you cannot select the desk or the book
  by mistake.
- The Text Editor holds `README_anim`, a one-page summary of these rules.
- The action `e01-01_reader` on `Reader_Rig` holds only the rest pose at frame 0: the performance is yours to key.

![The handoff file in the Animation workspace](guide/img/blender_layout_annotated.png)

### 2. The controls

- `IK_Hand_R` and `IK_Hand_L` (small cubes, collection "Reader controls"): the hand controls at the pinch points.
  Select one in **Object mode**, press G to move it, R to turn it. The arm follows; the hand turns with the cube.
- `Pole_Elbow_R` and `Pole_Elbow_L` (spheres): move them to swing the elbow out or in.
- The bone constraint **Arm IK** on `lowerarm_r` (Properties, Bone Constraints tab) has **Chain Length 2**: it bends
  `upperarm_r` and `lowerarm_r` only. Its **Influence** slider turns the IK off (0) if you want to rotate the arm bones
  by hand. The pole angle is already set so that the rest pose does not move.
- The bone constraint **Hand follows IK empty** on `hand_r` copies the cube's rotation.
- Fingers, head, neck and spine are posed directly: click `Reader_Rig`, press Ctrl+Tab for **Pose mode**, select a bone
  and press R (R twice turns freely). Bone collections (Properties, Object Data tab) show or hide `Body`, `Head`,
  `Arm.R`, `Arm.L` and one collection per finger, such as `Finger.R.Index`.

![Arm IK on lowerarm_r, with the cube and the pole](guide/img/blender_ik_annotated.png)

### 3. Block the performance on the voice-over

Blocking means placing only the main poses first, with no in-betweens. In the Dope Sheet choose **Key > Interpolation
Mode > Constant** after keying, so the poses hold and jump.

1. Go to frame 0. Put the reader in a calm start pose: select the controls and the posed bones and press I to key.
2. Step through the voice-over markers (**Marker > Jump to Next Marker** in the Dope Sheet). At each beat that needs a
   change (the reach before "dictionary", the cover lift, each page turn, the finger on "quokka"), pose and press I.
3. Play (Space) and watch only the timing. Fix the timing now, before any polish.

![Blocking: the cube keyed at the grab_cover marker](guide/img/blender_blocking_annotated.png)

### 4. Make contact with the book

Two ways, both good:

- **Snap at a key.** Go to the marker frame (for example `grab_cover`). Select the contact empty (`Grip_Cover`), press
  Shift+S and choose **Cursor to Selected**; select `IK_Hand_R`, Shift+S, **Selection to Cursor**. The pinch is now on
  the cover's corner. Turn the cube (R) until the hand meets the book naturally, look through the camera, press I.
- **Child Of for a hold.** When the hand must stay on a page while the page moves, add a **Child Of** constraint to
  `IK_Hand_R` (Properties, Object Constraints tab) with the target `Grip_Page_01`. At the `grab_page_01` frame press
  **Set Inverse**, then key its **Influence**: 0 the frame before `grab_page_01`, 1 at it, 1 at `release_page_01`, 0 the
  frame after. Between those keys the hand rides with the page. Use one Child Of per page.

At each `grab_` marker the pinch point must be within 30 mm of the page's edge or the cover's edge; the preview loop
says how far it is and ignores a grab that misses.

![Child Of with keyed influence holds the hand on page 01](guide/img/blender_childof_annotated.png)

### 5. Finger shapes from the pose library

In Pose mode, select the finger bones of one hand (show only its `Finger.R.*` collections, then press A). The asset
shelf at the bottom of the 3D view holds four pose assets: **Hand_relaxed**, **Hand_pinch**, **Hand_point** and
**Hand_flat** (hover over a tile to see its name). Click one to apply it to the selected bones, then press I to key
them. Use relaxed between actions, pinch to take a page corner (the cube sits where that pinch closes), point for the
word "quokka", flat to press a page down. Tweak single knuckles afterwards.

![Hand shapes in the asset shelf](guide/img/blender_poses_annotated.png)

### 6. Polish: easing, arcs and the head leading

1. Select all keys in the Dope Sheet and choose **Key > Interpolation Mode > Bezier**. The jumps become moves.
2. Open the **Graph Editor** (Ctrl+Tab in the Dope Sheet). A move that starts and stops softly has flat handles at
   both ends. A hand that lands on the book needs a quick, soft stop: make the curve flatten just before the grab key.
3. Hands move in arcs, not straight lines. With `IK_Hand_R` selected, use **Motion Paths** (Properties, Object tab,
   Motion Paths, Calculate) and add a key in the middle of a reach to lift the path into a curve.
4. The head leads: key the head turning towards the book 3 to 5 frames before the hand starts to move.
5. Offset the fingers by 1 or 2 frames from the wrist so they settle after the hand stops (overlap).

![Graph Editor: the reach eases in and out](guide/img/blender_graph_annotated.png)

### 7. Check through the shot camera

Press Numpad 0 to look through `ShotCamera`, which already moves exactly as in the shot. Only what the camera sees
matters: a hand that is perfect from the side and wrong in camera is wrong. Scrub the cover lift and every page turn.

### 8. Move the grab and release markers, then save

If your grab happens at another frame, move the marker: click it in the Dope Sheet's marker row, then **Marker > Move
Marker** (or G with the mouse over that row). Godot reads only the markers whose names start with `grab_` and
`release_`; keep the names. **Marker > Rename Marker** renames one. Save with Ctrl+S. The preview loop bakes what the
constraints do (IK, Copy Rotation, Child Of) into plain bone keys when it exports; the .blend keeps your controls.

![The contact markers on the Dope Sheet](guide/img/blender_markers_annotated.png)

## Part 3: the preview loop

### 1. Run one command

Double-click `C:/Users/user/work/video-lab/studio/round3/anim/preview.cmd`, or in a terminal:

```
cd C:/Users/user/work/video-lab/studio
python -I tools/anim_preview.py
```

It runs six steps and prints each one's time:

1. Blender (no window) exports `Reader_Rig` and `Reader_Body` with the action sampled on every frame to
   `round3/pilot/models-anim/e01-01_reader.glb` (this exact path; the shot reads it), and the markers to
   `round3/pilot/shots/e01-01-hands.markers.json`.
2. Godot imports the new GLB.
3. previz2godot rebuilds the shot `e01-01-hands` from `round3/anim/shotspec.json`.
4. phys-presets bakes the pages with the markers (pinch-point grab handles, the cover's hinge follow).
5. Godot renders the frames in the plain look.
6. ffmpeg writes a 960x540 MP4 with the am_michael voice-over.

The last line is the MP4 path: `D:/video-studio-out/round3/anim-preview/e01-01-hands_preview.mp4`. For a file with
another name: `python -I tools/anim_preview.py --blend D:/somewhere/my_take.blend`.

![The preview loop on a test file with three snapped grabs](guide/img/term_preview.png)

### 2. Read the step 4 lines

Step 4 prints one line for the cover and one per page, with the pinch point's distance from the edge at the grab. A
line ending in "too far: rigid path used" means the hand missed: that page turned on its own, along its track. Go back
to Blender, snap the hand at that marker (Part 2, step 4), save, and run the loop again.

![Loop test: the cover rises with the hand, page 01 lifts towards it](guide/img/looptest_annotated.png)

### 3. Rebuild the handoff file (only after a new rig)

The handoff file is made by a script; run it again only if the reader's GLB or the shot spec change. It overwrites
the .blend, so save your animation first under another name, and bring the action back afterwards with **File >
Append** (the action `e01-01_reader` and the `IK_Hand_*` actions). Then write the shot spec again, because the pinch
points come from the new rig (`round3/anim/grip_points.json`). In a Windows terminal, from the studio folder:

```
"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python round3/anim/make_handoff.py -- ^
    --spec round3/anim/shotspec.json --paths round3/pilot/shots/e01-01-hands.paths.json ^
    --reader D:/video-studio-out/round3/models-hi/reader_base_m2m.glb --set-dir round3/pilot/models-hi ^
    --voice D:/video-studio-out/round3/audio/voice/e01-01.wav --timing D:/video-studio-out/round3/audio/voice/e01-01.timing.json ^
    --export-glb C:/Users/user/work/video-lab/studio/round3/pilot/models-anim/e01-01_reader.glb ^
    --markers C:/Users/user/work/video-lab/studio/round3/pilot/shots/e01-01-hands.markers.json ^
    --out round3/anim/e01-01_anim.blend
python -I round3/anim/make_spec_contact.py --models hi --handoff
```

(In Git Bash, end the lines with `\` instead of `^`.)

## Part 4: common problems

| What you see | Why | Fix |
|---|---|---|
| The shoulder collapses when the arm goes up | the top of the shoulder is weighted to `upperarm_r` | Part 1 step 6: paint `clavicle_r` over the top of the shoulder, smooth the armpit, export again |
| The hand slides on the page while holding it | the cube is keyed at the grab and the release only, and the page moves between them | hold with a Child Of on `IK_Hand_R` with keyed influence (Part 2 step 4) |
| The arm pops or flips at one frame | the cube went out of reach (arm fully straight) or crossed the pole's plane | keep the cube a little closer than full reach; move `Pole_Elbow_R` further out and behind the elbow |
| A page does not follow the hand | its `grab_page_xx` marker is missing or renamed, or the pinch point is over 30 mm from the edge at that frame | check the marker names; read the step 4 line; snap the cube at the marker |
| The reader is lying down, tiny or huge in Godot | the export axis or scale changed | export only through the preview loop (it writes +Y up, scale 1, the armature at the origin); never apply a scale to `Reader_Rig` |
| The reader stands in a T-pose in the preview | the action is not named `e01-01_reader`, or the file was not saved | keep the action's name; save before running the loop |

## Measured here

| Step | Time | Notes |
|---|---|---|
| build the handoff file (`make_handoff.py`, Blender with no window) | 4 s | 64 objects, 80 markers (66 voice-over words, 14 contact), 2.55 MB .blend |
| preview loop, all six steps | 50 s | export 6.0 s, import 3.5 s, rebuild 1.2 s, bake 1.9 s, render 35.4 s, encode 1.9 s |
| exported GLB (66 bones, 694 sampled frames) | - | 2.17 MB with the rest pose only; 2.25 MB with test keys |
| preview MP4 | - | 960x540, 28.9 s with sound, 1.2 MB |
| equivalence check of the shot `e01-01-hands` (stand-ins, before the bake) | 2.5 min | IoU 1.000 on 116 frames |

Loop test on a scratch copy (not the delivered file): the cube was snapped to `Grip_Cover` at `grab_cover` and
`release_cover`, and to `Grip_Page_01`, `Grip_Page_05` and `Grip_Page_06` at their grab markers. The bake found the
pinch point 4 mm from the cover's edge and 10 to 12 mm from the page edges; the cover rose with the hand and the pages
lifted towards it. Pages 02 to 04 were not snapped and reported "too far", as they should. Peak RAM of the loop
0.7 GB. Machine: Ryzen 5 5600H, AMD Radeon integrated graphics, 15.4 GB RAM.

## What went wrong

- The first contact attempt drove the arms with Godot IK towards the pages; the hand stayed 12 to 21 cm off and the
  owner chose to animate by hand instead. That code is kept for reference (`round3/anim/make_spec_contact.py` without
  `--handoff`, `tools/previz2godot/godot_addon/contact_check.gd`).
- The IK control first sat at the wrist, so snapping it to a page corner put the wrist on the corner and the fingers
  18 cm past it. The control now sits at the pinch point, with the wrist target as its hidden child, and Godot follows
  the same point.
- Godot updates a `BoneAttachment3D` only on the next idle frame, so the bake's first recording of the hand never
  moved. The bake now computes the point from the skeleton's pose directly.
- The glTF exporter named the sampled animation after the armature (`Reader_Rig`); the shot plays `e01-01_reader`, so
  the reader stood in a T-pose. The export script renames the animation.
- The best of four pole angles still twisted the rest arm by 6.7 degrees; a 1-degree search brought it to 0.3.
- Blender 5 keeps F-curves in action layers and channel bags (`Action.fcurves` is gone); the scripts read them there.
- Godot's Movie Maker records at the project's 1920x1080 whatever `--resolution` says; the loop renders 1080p and
  encodes at half size.
- Importing printed `Nonexistent function 'frame_positions'`: the cache player is a tool script but its cache resource
  was not. Both are tool scripts now.

## Licence

Mesh2Motion's code is MIT; its human skeleton and animation clips are CC0 1.0. The "base" body is CC0 1.0 by
Quaternius (Mesh2Motion's `variations.json`: "license": "CC0"). Other Mesh2Motion bodies are CC-BY or CC-SA and are not
used. Blender (GPL-2.0-or-later) and Godot (MIT) run as tools. The handoff file, the scripts and the screenshots are
ours. No motion capture and no Mixamo.

## Verdict

Ready to use. The owner gets one Blender file in which only the useful things can be selected, a control that puts the
pinch exactly on a contact point with two snaps, hand shapes one click away, and the voice-over words on the timeline.
The preview loop closes the gap between Blender and the final shot in under a minute without any AI, and its step 4
lines say plainly when a grab misses. The loop test shows the chain works end to end: Blender keys, a baked GLB, the
Godot attachment point, the cover turning with the hand and the pages pulled by it. What it cannot do is judge the
performance: whether the reach reads as curious and the page turn as careful is the animator's call, made by watching
the preview.
