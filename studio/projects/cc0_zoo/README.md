# CC0 test models

Eleven models from Mesh2Motion (https://github.com/Mesh2Motion/mesh2motion-app, art under CC0 except two, see the end: its README
and LICENSE-CC0.MD) to check sheet3d on things the CC0 walker sample doesn't cover: four-legged animals of different
builds (a big-headed cartoon cat, a dog, two horses), a bird with its wings out, and people of other builds and
clothes (a mannequin, a police officer, a doctor in a long coat, a woman with long hair, a round bunny, a thin monster).
Their pictures are not kept in the repo; make them once from a clone, then build as usual.

```
git clone --depth 1 https://github.com/Mesh2Motion/mesh2motion-app ../m2m
python -I tools/cc0_zoo_pictures.py ../m2m projects/cc0_zoo/pictures
python -I tools/script3d.py models projects/cc0_zoo/script.json --out out/cc0_zoo --pictures projects/cc0_zoo/pictures
```

Compare each build with its source model in any viewer (the source models face +Z; sheet3d's face +X).

What they showed on 22 Dec, and what changed:
- Long animals and the bird were cut off at the picture's edges: `tools/sheet_views.mjs` now frames by the widest the
  model can look, not only its height.
- Four-legged bodies came out as boxes as wide as their heads, with plank tails: sheet3d now works out the outline from
  above (`top_hull_mask.png`) from the front, back and side pictures.
- The people came out close to their source models.
- Four-legged bodies were boxes in section with fine horizontal lines: sheet3d now keeps the hull inside a round
  barrel along the body.
- Still open: heads and tails of four-legged characters are boxes in section; the bird with its wings out is neither of the two kinds
  sheet3d knows (two legs, four legs) and comes out as a block; the white bunny on a white background loses its ears.

**Licences (corrected 22 Dec):** two of these models are not CC0. Mesh2Motion marks the cat ("Carrot", by David Revoy) and the
bunny (by Blender Studio) as CC-BY: a video or picture that shows them must credit the maker.
