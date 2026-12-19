# Ideas for building scene environments (free, CPU-friendly)

These fit your pipeline: models from sheet3d, sculta and Sculpta, then Godot for scenes and video.
Your laptop's Ryzen 5 5600H has built-in Radeon graphics, which is enough for Godot's
"Compatibility" renderer. Everything below is free and open source or CC0.
I have not tested these on your laptop; treat them as a plan to try, smallest first.

## 1. A modular "kit" built in sculta (best fit, start here)

Game studios build rooms from a small kit of pieces that snap on a grid.

- Write one sculta script per piece: floor tile 2x2 m, wall 2 m wide and 3 m high, wall with a
  door hole, wall with a window hole, corner, stairs, pillar, crate, table, shelf.
  sculta's boolean cut (wall minus box) makes the door and window holes, and `array` repeats
  planks or bricks. Export each to GLB.
- Bring them into Godot as a MeshLibrary and paint rooms with a GridMap, like tiles.
- Because every piece is a script, changing the wall height once changes every room.
- The new `text3d(..., font="file.ttf")` makes shop signs, door numbers and titles in any
  TrueType font (use OFL-licensed fonts from Google Fonts, for example).

## 2. Props from sheets

Every prop in a scene (a lamp, a cart, a well) can be its own small prop sheet, made with the
prompt in CHARACTER_SHEET_PROMPT.md and built with `sheet3d build --prop`. It takes under a second
per prop, so a market street of 20 props is an afternoon of generating and checking sheets.

## 3. Floor plan to rooms (a feature I can add next)

The same outline tracer that builds props could read a top-down floor plan (black walls on white)
and extrude the walls to 3 m, leaving door gaps. You would draw the plan in Excalidraw, which you
already use, and get a room shell in one step. This is not built yet; say if you want it.

## 4. Outdoor ground and sky

- Ground: a large plane in Godot with a CC0 texture from Poly Haven or ambientCG
  (grass, dirt, stone). For hills, Godot's free terrain plugins work; check each plugin's licence
  (most are MIT) before you use it.
- Sky: a CC0 HDRI from Poly Haven as Godot's sky gives both the background and soft lighting
  without any light baking.
- Trees and rocks: Kenney's CC0 asset packs, or simple low-poly trees made in Sculpta
  (a trunk and blob leaves are a few lines of script).

## 5. 2.5D and painted backdrops (cheapest on the CPU)

For your Panchatantra and Vikram-Betal style stories, a stage set often reads better than a full
3D world: 3D characters in front of 2 to 4 flat painted layers (far hills, mid trees, near bushes)
placed at different depths in Godot, so they move at different speeds when the camera pans.
The layers can be CC0 photos, your own drawings, or images from an image model whose licence
allows your use. This renders fast even on modest hardware.

## 6. Rendering video on a slow laptop

Godot's Movie Maker mode (Project Settings, then Editor, then Movie Writer; or run with
`--write-movie out.avi`) records every frame at a fixed frame rate, however slowly your laptop
draws it. So the video is smooth even when the live preview is not. Use the Compatibility renderer
and keep shadows to one light.

## Suggested first scene to try

A small room for a DSA or story episode: 4 floor tiles, 6 walls (one with a door), a table and a
chalkboard from sculta, a CC0 wood floor texture, a CC0 HDRI for light, and the fox or human from
sheet3d standing in it. This tests the whole chain end to end in one evening.
