# tinyNeDO in Godot: cloth, hair and soft bodies

Our own Godot 4.8 plugin around [tinyNeDO](https://github.com/wrong-nebula/tinyNeDO), a small neural network that solves
cloth, hair and soft bodies on the GPU. tinyNeDO's own Godot add-on never runs a simulation step; this one does.

The same plugin has its own public repository, https://github.com/Sairampv98/godot-tinynedo, with a demo. This folder is where it
is worked on; `godot_addon/` is copied there as `addons/godot_tinynedo`.

| File in `godot_addon/` | What it is |
|---|---|
| `upstream/` | tinyNeDO's shaders, weights, LICENSE and NOTICE, unmodified, from commit `4add69b0a58375a8cace0a77036ca5d99e071dfa` (2026-12-15, Apache-2.0). `SHA256SUMS.txt` lists them |
| `fast/` | The plain GPU solver that takes over every `SoftBody3D`, with hair and fluids. No neural network |
| `soft_body.gd`, `strands.gd`, `fluid_area.gd` | Its nodes `FastSoftBody3D`, `FastHair3D` and `FluidArea3D` |
| `shaders/` | Our changed copies of three of its shaders: two that give the same results faster, one for a GPU without subgroups |
| `solver.gd` | Our solver loop, after `native/vulkan/src/tinynedo_vulkan.cpp` |
| `mesh_builder.gd` | Prepares meshes, after `mesh.js`; also fills a closed shape with tetrahedra |
| `cloth.gd`, `hair.gd` | The two node types; `soft_node.gd` is what they share |
| `surface.gd` | Where a mesh is at this moment, moved by its node, skeleton and blend shapes |
| `selftest.gd` | Physical facts, read by `tests/test_tinynedo.py` |
| `conformance.gd`, `tnpk.gd` | Run tinyNeDO's own test scenes through our solver |

The weights file has no licence of its own in tinyNeDO's repository; we take it as covered by the repository's Apache-2.0. A
related project is said to call the weights of the original NeDO non-commercial. tinyNeDO's are a different, smaller network.

`scenes/` has the bigger tests; start them with `python scenes/run_scenes.py`. How to go on with the plugin, and what is still
wrong: `docs/HANDOVER_GODOT_PLUGIN.md`. How to use it: `godot_addon/README.md`. What follows is about the tinyNeDO nodes.

## Use

1. Copy `godot_addon` to `addons/godot_tinynedo` in the Godot project. A shot does not need the plugin switched on; switching it
   on adds `TinyNedoCloth` and `TinyNedoHair` to the editor's list of nodes.
2. Give a `MeshInstance3D` the script `cloth.gd` (kind CLOTH for a sheet, SOFT for a closed shape that is soft all the way
   through) or `hair.gd`.
3. Name what it is held by (`held`, `held_by`) and what it collides with: `CollisionShape3D` nodes with a sphere or a
   capsule (the 32 nearest count), under a `BoneAttachment3D` to follow a body, or whole meshes, other cloths and soft bodies in `touch`.

The nodes are in the group `shot_time`, so `previz2godot/godot_addon/shot_driver.gd` drives them frame by frame, also through
the pre-roll of a shot that starts later. In a scene without a driver they run by themselves.

It needs a window and the Forward+ or Mobile renderer. With `--headless` there is no GPU device, and the node says so.

## Checked on 2026-12-23 (AMD Radeon integrated GPU, Godot 4.8, Vulkan)

- tinyNeDO's conformance suite: 92 of 92 checks in its 6 scenes, against its reference results.
- Cost for a frame at 24 frames a second: a sheet of 2,300 points about 0.1 s, a soft ball about 0.25 s, 500 strands of
  hair about 0.3 s. A shot of 120 frames with a cape rendered in 16 s.
- The same frames give the same places, bit for bit, on the same computer. Not checked between different GPUs.

To run the conformance suite, in a checkout of tinyNeDO at the commit above and with the plugin in a Godot project:

    node conformance/pack_scenes.mjs
    godot --path PROJECT --script res://addons/godot_tinynedo/conformance.gd -- CHECKOUT/conformance/out/packs CHECKOUT/conformance/out/results
    node conformance/compare.mjs --require vulkan-scalar_f16-godot

## Where we differ from tinyNeDO

- The network's activations are kept in 32 bits instead of 16. The shader text is changed when it is loaded; the files stay as
  they are. With 16 bits two of the six scenes missed a limit on this GPU, and 32 bits took no longer.
- Hair: the network's memory is cleared every frame, and no piece of a strand gets longer than 1.05 times its length.
  Without the first, 500 strands stood on end after about a second.
- Cloth takes more steps in a frame in which something is fast, because tinyNeDO limits how far a point goes in one step.

## Limits

- `script.json` cannot ask for cloth or hair yet: the nodes are put into a Godot scene by hand or by a script.
- Contact goes one way: what is in `touch` or `colliders` pushes the node and is not pushed back.
- `touch` works out skeletons and blend shapes in GDScript, every frame. Only the part near the cloth is
  solved, but tens of thousands of points that move are slow.
- In a steady wind a flag goes slack; `gusts` (0.4 by default) keeps it moving.
- A soft ball comes back to about 0.45 of the height it fell from. More `steps_per_frame` gives more.
- Not included: tearing, rigid bodies, collisions with any shape by a distance texture.
