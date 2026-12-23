# Cloth, hair and soft bodies for Godot (tinyNeDO)

Three things that bend, for Godot 4.8, solved on the GPU by [tinyNeDO](https://github.com/wrong-nebula/tinyNeDO), a small
neural network that takes the place of the usual solver:

- **Cloth**: any triangle mesh, such as a cape, a flag or a sheet. It collides with itself.
- **Soft bodies**: any closed mesh, such as a rubber ball or a cushion. It is squashed and bounces.
- **Hair**: strands that grow from a mesh and are drawn as thin ribbons.

This is an unofficial plugin. tinyNeDO is by wrong-nebula, and NeDO, which it is made from, by Jingyu Zhou and others.

## Install

1. Copy `addons/godot_tinynedo` into your project's `addons` folder.
2. Switch it on in Project > Project Settings > Plugins. This adds `TinyNedoCloth` and `TinyNedoHair` to the list of nodes. A
   scene that has them runs in the editor without the plugin switched on too, but an exported game needs it: it puts the
   shaders and the weights into the export.

It needs the Forward+ or Mobile renderer and a Vulkan or Direct3D 12 driver with compute shaders; 16-bit floats and subgroups are not needed. With the
Compatibility renderer or `--headless` there is no such device, and the node reports an error.

## Use

**Cloth.** Add a `TinyNedoCloth`, give it a mesh with edges of 2 to 4 cm (a `PlaneMesh` with subdivisions will do) and a
material with `cull_mode` set to Disabled. Boxes in `held` say which of its points are held; `held_by` says by which node.

**Soft body.** The same node with `kind` set to Soft and a closed mesh. `stiffness` runs from jelly (5,000) to rubber (50,000).

**Hair.** Add a `TinyNedoHair` and point `grow_on` at the mesh it grows from. Boxes in `parts` limit where. `comb` lays it
back from a face.

**Collisions.** List `CollisionShape3D` nodes with a sphere or a capsule in `colliders`; of more than 32, the 32 nearest count in each frame. To follow a character, put
them under `BoneAttachment3D` nodes. `floor_y` is the height of a flat floor. `touch` takes whole meshes, also while a skeleton
or blend shapes move them, and other cloths and soft bodies. Only the part near
it is solved, but all of it is looked at every frame: tens of thousands of triangles are fine, a landscape is not.

**Skinned meshes.** Cloth on a mesh with a skeleton starts in the pose of the first frame, and its held points follow the
skeleton. Hair grows from a skinned mesh and follows it.

**Wind.** `gusts` makes `wind` uneven, the same way every time. In a steady wind a flag goes slack.
`wind_along` is how much it also pulls along the surface: 0.5 for a flag, 0.05 for a sheet that lies loose.

**Rendering a film.** Set `shot_time` on every node in the group `shot_time` once for each frame, after the characters have
moved. The same frames then give the same picture, however long the computer needs. `settle_s` lets cloth settle first, and
`start_s` holds a thing in the air until then.

The demo in the repository has one of each.

## Speed

Measured on an AMD Radeon integrated GPU, for one frame at 24 frames a second: a sheet of 2,300 points 0.1 s, a soft ball
0.25 s, 500 strands of hair 0.3 s. That is fine for rendering and too slow for a game on such a computer. When the computer
cannot keep up, the motion gets slower. Every frame is read back from the GPU to draw it,
which costs time that a faster GPU does not win back.

## Checked

- tinyNeDO's own conformance suite: 92 of 92 checks in 6 scenes, with Godot 4.8 and Vulkan, on Windows with
  the GPU above, on Linux with an NVIDIA Tesla T4, and on Linux without a GPU (Mesa lavapipe, slow). On the first two also with
  the shaders for a GPU without subgroups (add `plain` at the end of the command).
- Two runs of the same scene give the same places, bit for bit, on the same computer.

- The demo runs from an exported pack.

Nothing was tested on Intel GPUs, macOS or phones, nor with Godot's release export templates.

`selftest.gd` checks physical facts on your computer:
`godot --path PROJECT --script res://addons/godot_tinynedo/selftest.gd -- sheet` (or `ball`, `drop`,
`hair`, `comb`, `bone`, `touch`, `skin`, `flag`, `pull`, `crowd`).

To run tinyNeDO's suite, in a checkout of tinyNeDO at the commit below:

    node conformance/pack_scenes.mjs
    godot --path PROJECT --script res://addons/godot_tinynedo/conformance.gd -- CHECKOUT/conformance/out/packs CHECKOUT/conformance/out/results
    node conformance/compare.mjs --require vulkan-scalar_f16-godot

## Limits

- Contact goes one way. What is in `touch` or `colliders` pushes the node and is not pushed back, also when it is another cloth or
  a soft body.
- `touch` works out skeletons and blend shapes in GDScript, every frame. A character of 10,000 points or more is slow: use
  capsules for it, or a simpler mesh.
- Blend shapes of the node's own mesh are not used; those of a mesh in `touch` or `grow_on` are.
- No tearing and no rigid bodies, although tinyNeDO has them.

## Where it differs from tinyNeDO

- The network's activations are kept in 32 bits instead of 16. The shader text is changed when it is loaded; the files stay as
  they are. With 16 bits, two of the six conformance scenes missed a limit on the GPU above, and 32 bits took no longer.
- Hair: the network's memory is cleared every frame, and no piece of a strand gets longer than 1.05 times its length. Without
  the first, 500 strands stood on end after about a second.
- Cloth takes more steps in a frame in which something is fast, because tinyNeDO limits how far a point goes in one step.

## Licence

Apache-2.0, see `LICENSE` and `NOTICE`. The shaders and the network's weights in `upstream/` are tinyNeDO's own, unmodified, from
commit `4add69b0a58375a8cace0a77036ca5d99e071dfa` (2026-12-15); `SHA256SUMS.txt` lists them. `solver.gd` follows tinyNeDO's
Vulkan solver, `mesh_builder.gd` its `mesh.js` and `demo.js`.

The weights file has no licence of its own in tinyNeDO's repository. It is taken here as covered by the repository's Apache-2.0.
