# sheet3d: character sheet to 3D model

sheet3d turns a multi-view sheet (front, back, left, right, top, bottom) into a 3D model.
It first asks whether the sheet shows a **prop** or a **character**:

- **Prop** (hard-surface object): built with **sculta**, textured from the sheet.
- **Character** (person or animal): built with **Sculpta**, coloured from the sheet, with a skeleton
  and test poses. It works out whether it has two legs or four.

Everything runs on the CPU. A model takes about 0.3 to 3 seconds.

## Files (in video-lab, branch linux-validation)

| Folder or file | What it is |
|---|---|
| `bin/windows/` | `sheet3d.exe`, `sculta.exe`, `sculpta.exe`, plus `rootcause.exe` (land, trees and rocks for `studio/tools/script3d.py`) and `gltfpack.exe` (lighter copies of models, for `studio/tools/mesh_quality.py`). Keep them in one folder. No install. |
| `bin/linux/` | The same five programs for Linux (x86_64). |
| `bin/licences/` | Licences of the engines: Sculpta (MIT or Apache-2.0), sculta (GPL-3.0), rootcause (MIT, wrong-nebula/rootcause at 3c993c5, 2026-12-11), gltfpack (MIT, meshoptimizer v1.3 at 9e1f07b, 2026-09-25). |
| `src/`, `Cargo.toml` | sheet3d's own source (`cargo build --release`). |
| `engine-patches/`, `engine-source/` | The changes made to the two engines, and their full source (sculta's GPL needs the source next to its binary). |
| `prompts/CHARACTER_SHEET_PROMPT.md` | System prompt for image models, to get sheets this tool reads well. |
| `prompts/SCENARIO_TO_SHEETS.md` | System prompt that turns a story into a cast list; `sheet3d prompts cast.json` turns that into picture prompts. |
| `depth/` | Optional depth maps from Depth Anything V2 Small (the model file is not included). |
| `examples/` | A human test sheet, a reference script, a font example, a sample cast and its prompts. |
| `docs/` | Stress-test results, feedback rounds and environment ideas. |
| (in `studio/tools/`) `rig_clips.py` | Adds idle, walk (three speeds) and talk clips to a character this tool built, from its skeleton. |

Test models and their pictures are not in git (they are large); they stay in the project files.

## Using the browser page (easiest)

1. Double-click `bin\bin\windows\sheet3d.exe`. A black window opens and your browser opens
   `http://127.0.0.1:8765`. Windows may show a SmartScreen warning the first time, because the
   program is not signed: choose "More info", then "Run anyway".
2. Pick **Prop** or **Character** (and, for a character, Work it out, Two legs or Four legs).
3. Drop your sheet on the page, or several separate pictures at once (one view each, made with
   the prompts in `CHARACTER_SHEET_PROMPT.md`). It shows each panel or picture with a drop-down
   for its view. Pictures named front, back, left, right, top, a45, a-45, a135 and a-135 are
   filled in for you; the a-names are the 45-degree views (front-left, front-right, back-left,
   back-right).
   Check that FRONT, BACK, LEFT, RIGHT, TOP and BOTTOM are right; each can be used once.
   Leave out any view the sheet does not have.
4. Set the height in metres (a person 1.75, a fox 0.5, a prop 0.4) and press **Build**.
5. You get the notes, a 3D view you can turn with the mouse, preview pictures, and the folder the
   files were saved to (`sheet3d_work` next to the exe). `model.glb` is the model.
6. To change the shape, edit the script shown on the page and press **Rebuild with my edits**.

The page only listens on your own computer (127.0.0.1). Close the black window to stop it.

## Using the command line

```
sheet3d build my_sheet.png --character --height 1.75
sheet3d build crate_sheet.png --prop --height 0.6 --out crate
sheet3d panels my_sheet.png                  (numbers the panels, to use with --views)
sheet3d build my_sheet.png --character --views front=1,back=2,left=3,top=5
sheet3d build --front f.png --left l.png --top t.png --prop     (separate pictures)
sheet3d build --character --front front.png --back back.png --left left.png --right right.png --angled a45.png:45 --angled a-45.png:-45
sheet3d build my_sheet.png --character --views front=1,left=3,back=5,a45=2,a-45=8   (angled panels on a sheet)
sheet3d preview model.glb
```

Pictures can be PNG or JPG. Leave out `--prop` and `--character` and it asks you. Other options:

- `--kind auto|biped|quadruped|legless|many-legs` to set the body plan yourself. `legless` is for fish and snakes: `auto` does not
  pick it, and a fish needs the picture from above for its side fins. `many-legs` is for spiders, crabs, insects and
  octopuses: `auto` does not pick it either, and it needs the picture from above, where every leg shows on its own.
- `--engine sculta|sculpta` for props: sculta cuts straight outlines through each other (boxy
  props such as tables and crates), Sculpta gives smooth round sections and a picture texture (vases,
  lamps, bottles). Without it, sheet3d picks from how round the top view is.
- `--close-gaps` for props with see-through parts open on one side (glass the background shows
  through). Off by default, because it also fills real gaps such as the space under a table. Holes
  that the prop surrounds are always filled.
- `--detail N` for the mesh: 1 = normal, 2 = finer (slower, bigger file). Two-legged characters
  get 2 unless you say otherwise, so the face and fingers keep their shape (about 10 s, a 17 MB file
  for the schoolgirl); everything else gets 1.
- `--hand-back FILE --hand-side FILE` for hand close-ups (wrist at the top, fingers down): the
  built hands take their palm and finger lengths, finger widths and thickness from them. In the
  browser page, name the files hand_back and hand_side.
- `--keep-holes` for props with a hole you can see through, like a mug's handle: a region that shows
  the plain background is cut out. Off by default, because a white part of a subject can look like
  background.
- `--angled FILE:DEGREES` adds a picture taken part way round a character: 0 is the front, 90 its
  own left side, 180 the back, -90 its right side, 45 front-left, -45 front-right, 135 back-left,
  -135 back-right. Give it once per picture. Each one carves the body closer and adds colour.
- `--shadow 30` if a shadow stays stuck under the feet; `--shadow 50` if the model loses pale parts.
  A soft grey floor shadow that joins the feet needs a higher value: the monkey sheet needed `--shadow 100`.
- `--no-run` to write the engine script and pictures without building.

Each build folder holds `model.glb`, the engine script (`model.sculpta` or `model.sculta`),
`report.txt` (what it decided and why), `views_used.png` (the outlines it used), `preview_colour.png`
and, for characters, `poses.png`.

## Hats, swords and other attached props

Build the prop on its own (from its pictures, with `--prop`), then put it on the character:

```
sheet3d attach girl/model.glb hat/model.glb --bone head --out girl_with_hat.glb
sheet3d attach girl/model.glb sword/model.glb --bone grip_r --out girl_with_sword.glb
```

- The prop becomes its own object, a child of that bone, so it moves with the bone and doesn't bend.
- On `head`, the hat is placed by the head's shape: the crown sits where the head is as wide as it.
  Nudge it with `--offset 0,0,-0.01` (metres: X front, Y the character's left, Z up), or place it
  exactly with `--at x,y,z`.
- Two-legged characters have `grip_l` and `grip_r` bones just off each palm, for held props.
- Taking a hat off and putting it back: in Blender, give the hat a Child Of constraint and switch it
  from the head bone to `grip_r` and back with keyframes; in Godot, switch its BoneAttachment3D's
  bone in the animation. sheet3d doesn't make animations yet.

## From a scenario to picture prompts

`SCENARIO_TO_SHEETS.md` has a system prompt for a chat model: give it your scene, and it lists
every character and prop the scene needs as a cast list (JSON), described the way the builder
works best. Then `sheet3d prompts cast.json` writes one file per character and prop, with the
messages to paste into the image model, the picture file names, and the commands to build and
attach them. There's a worked example in `examples/` (the lion and the clever rabbit).

## Material regions and recolouring

Character builds also write `model_regions.glb` (one material per part: skin, top, bottom, hair,
feet, band, ...) and `model_regions_tint.glb`, where each part's colour is its material's base
colour: change it in Blender (Base Color) or Godot (Albedo) to recolour that part. From the command
line: `sheet3d recolour model_regions_tint.glb top=#1f4f9a skin=#7f6a9a`. For an older model:
`sheet3d regions model.glb`. Details and examples are in `material_regions/README.txt`.

## Hair as a piece of its own

A two-legged character whose hair has another colour than the face gets its hair as a node of its own, `hair`, on the same
skeleton. Under it the body ends in a skull whose size follows from the width of the face, so a face between long hair is
no wider than it is, and the hair can move over a head. The outline round both stays the one in the pictures. `report.txt`
says whether hair was found, and `_hair_zone`, `_skull` and `_cap` in the script are the shapes to edit. With
`--one-piece-hair` head and hair stay one piece, as before.

## Depth from the pictures (optional)

The `depth` folder has two Python scripts that work out depth from a build's front and back
pictures with Depth Anything V2 Small (Apache 2.0, runs on a CPU) and turn it into depth limits
the engine reads (`depth_front=`, `depth_back=`, `depth_range=` in the hull line). They cut in
small hollows the outlines miss, like the dip between a mane and the chest. Steps are in
`depth/README.txt`; the model file isn't included (about 27 MB, from the ONNX version of the model).

## Touching up

- **In the script**: the script is plain text and reruns in about a second. For characters you can
  change `round` (how soft the joins are), the skeleton points, or add Sculpta shapes (an extra ear
  tip, a nose) on top of the fitted body. For props you can add sculta parts and cuts.
- **The texture**: characters come with a picture texture made from your pictures (`model.glb`
  carries it inside). In Blender it shows in Material Preview; Texture Paint fixes a spot directly.
  To get colours only on the points (the older look), remove `, texture=1` from the script.
- **In Blender**: import `model.glb`. Use Sculpt mode to bring out faces and hollows the outlines
  cannot show (armpits, between the legs, eye sockets), and Texture Paint to clean up colour stripes.
  The skeleton comes with the character, so weights stay usable after small edits.
- **In Godot**: drag `model.glb` into the project; the skeleton and poses come through.

## The two new engine features

Both are in our own copies of the engines only. Nothing was sent to the original projects.

**Loose specks:** `mesh(crumbs=0.01)` in Sculpta leaves out loose pieces with less than that share of the largest
piece's surface. sheet3d writes it for every character.

**Multi-view reference fitting**
- Sculpta: `hull(size=..., front=..., left=..., top=...)` builds a body that fits every outline, and
  `paint_views` colours it from the pictures. sheet3d writes these scripts for you.
  - `section=2` gives every cross-section an oval shape fitted between the front and side outlines
    (sheet3d uses it for two-legged characters). 0 keeps the plain hull.
  - `angled=[("a45_mask.png", 45), ...]` adds outlines taken part way round (degrees as for `--angled`).
  - `oval=` (0 to 1.5) rounds each section in proportion to its thickness; 0 gives the boxy shape.
  - `soften=` (mask pixels) blurs the outlines first, so the steps of an enlarged sheet don't become ridges.
  - `round=` (metres) rounds every edge by the same amount.
  - In `paint_views`, `power=` sets how sharply each view wins where it faces the surface, and
    `edge=` (metres) how far inside a view's outline its colours are fully trusted, and `hidden=`
    (0 to 1) how much a view still counts where another body part is in its way (a little stops streaks).
  - `texture=1` in `paint_views` bakes a picture texture from your pictures, so faces, prints and
    lines stay sharp. Each patch of the surface takes the picture that faces it best.
  - `face=` (metres, a height) in `paint_views`: above it, where the surface looks forward, the
    texture is taken from the front picture only (no seams across the face). sheet3d sets it
    from the neck for two-legged characters.
  - Face relief: for two-legged characters, sheet3d finds the eyes and chin in the front picture
    and adds a few sculpt strokes after the hull (`deflate` for the eye sockets, `ridge` for the
    nose), marked with a comment in `model.sculpta`. Delete those lines to leave the face flat.
  - Built hands: for slim arms, sheet3d carves the hull's hand away and adds a hand of its own
    (palm, fingers with three bones each, thumb), parented to the forearm bone.
  - Without 45-degree pictures sheet3d leaves `texture=1` off, because blended colours look
    better on the body's sides than a texture stretched from the front picture.
  - `limbs=[[shoulder, elbow, wrist, fingertip], ...]` in `hull` gives arms round cross-sections
    from the front picture alone. Pictures taken at an angle rarely hold the arms exactly as the
    front does, and would cut them thin. sheet3d fills this in for two-legged characters.
- sculta: `project_views` textures a prop from a 3x2 picture of its six views.

**Fonts for 3D text (sculta)**

```
units("m")
title = text3d("Bagh @ 2026", height=0.08, depth=0.02, font="DejaVuSerif.ttf")
```

- `height` is the height of the capital letters, `depth` the thickness.
- Put the `.ttf` file next to the script (or in the folder given with `--fs-root`).
- TrueType (.ttf, and the first font of a .ttc) works, including letters with holes such as
  a, e, 8 and @. OpenType fonts with CFF outlines (.otf) are not supported yet; the error says so.
- Without `font=` it uses the built-in blocky font as before. See `examples/fonts_example.sculta`.
- Use fonts whose licence allows your videos, for example OFL fonts from Google Fonts.

## Licences

- sheet3d (the wrapper and page): MIT or Apache-2.0, your choice. It reads JPG pictures with the
  jpeg-decoder library (MIT or Apache-2.0).
- Sculpta: MIT or Apache-2.0 (licence files included).
- sculta: GPL-3.0-or-later. Because we changed it and share the program, its full changed source
  is in `source/sculta-src.tar.gz` and the change list in `patches/sculta-changes.patch`. If you
  pass `sculta.exe` to anyone, pass the source with it. Models you make with it are yours.
- The fox and capsule sheets are your own uploads; the stress-test models made from them are for
  your use under whatever terms those images came with.

## Building from source (only if you want to change the code)

Install Rust from rustup.rs, unpack the three source archives side by side, and run
`cargo build --release` in each. The patches apply to the upstream commits listed in
`patches/BASE_COMMITS.txt`.
