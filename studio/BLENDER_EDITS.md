# Editing a character by hand in Blender

Tried on 22 Dec 2026 with Blender 5.3 on two models: the drawn spider (`samples/sheet3d/many_legs`) and the sample person.
Everything here was done by script, not by clicking (DECISIONS rows 15b-17 to 15b-19).

For a character in a video project, `python -I tools/model_edit.py open SCRIPT.json CHARACTER --out OUT` opens it in Blender,
writes it back at every save, and later runs use your version. A plain `sheet3d build` overwrites its own `model.glb`, so
export your edit under another name.

## Paint

1. New scene, delete the cube, File > Import > glTF 2.0.
2. Select the body, open the Texture Paint tab, and paint on the model. The flat texture is a jumble of picture pieces.
3. Pick a clean colour beside a patch with the eyedropper and paint over it. Blur brush on seams.
4. Image Editor: Image > Pack, or the paint may be lost.
5. File > Export > glTF 2.0, format glTF Binary.

On 1 to 2% of the surface, paint also shows up in a second spot. Turn the model round before you export.

## Change the mesh

| Edit | In Blender | Result on the spider (164,036 triangles, 26 bones) |
|---|---|---|
| Reshape | Sculpt Mode, or Edit Mode with proportional editing (`O`) | texture and bones kept |
| Cut a hole | Boolean modifier, Difference | closed |
| Merge into one solid | Boolean, Union | a hat fused to the head, closed |
| Attach without fusing | `Ctrl+J` | kept its own bone weights; better for hats, teeth, a tongue |
| Slice in half | Edit Mode: Mesh > Bisect, with Fill | closed |
| Split off a part | Boolean with a shape round the part: Intersect for the part, Difference for the body | both closed |
| Fewer triangles | Decimate modifier, 0.1 | 16,402 triangles; colour score 71.0 to 70.9 |
| Even out the mesh | Voxel Remesh | destroys the texture; colours baked back from the old model gave 70.8 |

1. **Weld first:** Edit Mode, `A`, then `M` > By Distance. Without it the hole cut did nothing.
2. **Boolean and Decimate go above Armature** in the modifier list; then apply them.
3. **New surfaces have no bone weights.** Copy the body before you cut, then copy the weights back with a Data Transfer modifier
   (Vertex Groups, Nearest Face Interpolated).
4. **Cut surfaces can come out black.** Give the cutting shape its own material and set the Boolean's Materials to Transfer.
5. **Do not split by bone weights:** that left ragged, open edges.
6. **Hands are separate meshes** (`hand_l`, `hand_r`) on people. Do not delete them as leftovers: only stubs remain.

## A mouth on the belly

On the sample person with the head cut off at 1.2 m. About 153,000 triangles when done, no open edges, no point without a weight.

- Hole: a flat ball (14 cm deep, 21 cm wide, 5.6 cm high) cut out with a Boolean, with its own dark red material.
- `belly_jaw`: a bone from the back of the hole to its front, child of the nearest spine bone. Only the skin below the mouth
  follows it, fading out over 13 cm and towards the corners. Fault: the belt buckle there is squashed when it opens.
- Teeth: 9 above, 8 below; each takes the bone weights of the skin it stands on.
- Tongue: four bones in a row, `belly_tongue_1` to `_4`, the first a child of `belly_jaw`.
- Saliva: three thin strands; the top follows the spine bone, the bottom the jaw, in between by share, so they stretch.
- Teeth, tongue, saliva and hands are joined with `Ctrl+J`, not fused.
- Not built: strands that snap, drips, blood.

The scripts, models and pictures of these tests are on SAI's computer in `dl/sheet3d_tests/blender` and
`dl/sheet3d_tests/repaint`; they are not in git.
