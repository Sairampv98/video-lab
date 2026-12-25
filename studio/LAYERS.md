# Clothes and hair as their own pieces

A character built from pictures is one painted shell. `tools/layers.py` splits it into three meshes on the same
skeleton: **body**, **clothes** and **hair** (a hat or turban counts as hair). Every clip (walk, talk, point) moves
them together; each has its own material, so a garment can be hidden, recoloured, given a MaterialCraft cloth, or moved
by cloth later (BoneDry). The pieces are listed in the GLB's extras (`layers`).

## People come with their hair as a piece of its own

Since round 61 (25 Dec 2026) `sheet3d build` tells hair from skin by colour and builds a two-legged character's hair as the
node `hair`, over a skull that belongs to the body. `layers.py` keeps that node as it is and only splits the clothes off; parts named
with `--hair` are then left with the body. It needs a front and a back picture, and hair whose colour is clearly not the
skin's. A bald head, a mask, fur and animals stay one piece, and so does everyone built with `sheet3d build --one-piece-hair`.

## Two ways

**Before the build: the base body pictures (best).** Make the base body set with `sheet3d/prompts/CHARACTER_SHEET_PROMPT.md`
section 8: the same character in a plain grey bodysuit and bald, from the same cameras. Put them beside the normal
pictures as `base_front.png`, `base_back.png`, `base_left.png`, `base_right.png` (in `pictures/<character>/`, or as
`<character>_base_front.png`). The models step finds them and splits the character by itself:

* the body is built from the base pictures, at the same size and detail;
* clothes are what has a different colour from the grey suit, or stands off the body; hair is what stands off the
  bald head;
* the body takes the bone weights of the nearest point of the normal model, is pulled in under the clothes so it
  never shows through, and takes the normal model's skin colour where skin shows (arms, face, feet).

**After the build: colour parts.** `sheet3d build` also writes the model's colour parts (`model_regions.glb`). In the
review desk's **Models** page, choose "split by colour parts of the build" and mark each part body, clothes or hair.
No body was ever seen under the clothes, so the body stays whole (the clothes are painted on it) and the clothes are a
copy of those parts lifted a few millimetres off it.

## In a script

```json
{"id": "cyclops", "kind": "biped", "height_m": 2.4}                              base pictures there: split (auto)
{"id": "cyclops", "kind": "biped", "height_m": 2.4, "layers": "none"}            keep one piece
{"id": "cyclops", "kind": "biped", "height_m": 2.4, "layers": {"clothes": ["top", "bottom"], "hair": ["top_2"]}}
```

The desk's Models page writes the same field, and keeps the rest of `script.json` as you laid it out.

## By hand

```
python -I tools/layers.py split model.glb --base base_model.glb --out layered.glb
python -I tools/layers.py parts model_regions.glb
python -I tools/layers.py split model.glb --regions model_regions.glb --clothes top,bottom --hair top_2 --out layered.glb
python -I tools/layers.py show layered.glb
python -I tools/garment_sheet.py layered.glb --out with_sheets.glb
python -I tools/layers.py scalp model.glb --out with_scalp.glb
```

`garment_sheet.py` adds a light, open sheet of cloth for every node `clothes` or `clothes_NAME`; that sheet is what the Godot plugin moves.
`scalp` adds the node `scalp` to a model that came with its hair: the part of the skull under the hair, for strands to grow on. It lies
exactly on the body, so hide it when you draw the model.

## How well it works (the cyclops, 21 and 25 Dec)

The shirt and trousers come out whole, the body under them is clean grey with the green skin on the arms, face and
feet. The thin strips along the arms that used to count as clothes are gone since round 62: they were tunic painted on the
arms by the side pictures, so **build both sets again with the newer programs**. Left: ragged armholes, and no trousers behind
the tunic's hem, where no picture shows them. Tunic, belt and trousers are one piece. The pieces together have about one and a half times the triangles
of one shell (the cyclops at detail 1.26: body 214k, clothes 119k).
