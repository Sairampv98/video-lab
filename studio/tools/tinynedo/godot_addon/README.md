# Cloth, hair and soft bodies for Godot 4.8, on the GPU

Switch the plugin on and every `SoftBody3D` in your project is simulated on the GPU, without a change to your scenes. Cloth
then lies on cloth, stretches less and covers what it lies on. New nodes add fur and hair, clothes on animated characters,
wetness and drying, fire, smoke and explosions, moving water, and things that break. Where the GPU cannot do it, Godot's own physics carries on.

![Left: plugin off, the ball shows through the cloth. Right: plugin on](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/off_on.gif)

The same scene and the same `SoftBody3D` nodes. Left, plugin off: the ball shows through, and the blue and yellow sheets run
into each other. Right, plugin on: the sheets lie on top of each other.

**It is not a way to make simple cloth faster.** With Jolt, Godot's default, a single sheet costs less without the plugin. Read
[Performance](#performance) before you decide.

## Contents

[When to use it](#when-to-use-it) · [Install](#install) · [Quick start](#quick-start) · [Walkthrough](#walkthrough-from-an-empty-project-to-a-wet-fox) ·
[Walkthrough without a script](#the-same-walkthrough-in-the-editor-without-a-script) ·
[On and off](#on-and-off) ·
[What changes](#what-changes-when-it-is-on) · [Performance](#performance) · [Nodes and options](#nodes-and-options) ·
[In code](#in-code) · [Limits](#limits) · [Problems](#problems) · [tinyNeDO nodes](#the-tinynedo-nodes) · [Tests](#tests) ·
[Licence](#licence)

## When to use it

| You have | Use |
|---|---|
| Layers of cloth, or cloth that must not go through itself | the plugin |
| Clothes on a skinned, animated character | the plugin, `FastSoftBody3D` with `body_meshes` |
| Fur or hair that moves | the plugin, `FastHair3D` |
| Hair in a flat, inked anime look | the plugin, `FastHair3D.cel()` on computed or replayed hair: two or three tones, one line round the whole hair |
| Skin that dents where something touches it | the plugin, `FastFlesh3D`; for plain wobble Godot's `SpringBoneSimulator3D` |
| A painted character whose clothes should move, come off and go on again | the plugin, `FastOutfit3D` |
| Skin that glows with a light behind it | the plugin, `FastSkin3D`, which sets up what Godot has |
| Cloth in water or oil, that gets wet and dries | the plugin, `FluidArea3D` |
| Wet cloth in a flat, inked anime look | the plugin, `fast/wet.gd` `cel()`: each flat tone one darker step, with a clear edge |
| Cloth that is light in one place and heavy in another | the plugin, `heaviest` |
| GodotPhysics3D and one fine sheet | the plugin; it was about three times as fast in our test |
| One or a few simple flags or sheets, with Jolt | **Godot alone.** It is faster and looks nearly as good |
| Many soft bodies on a weak or integrated GPU | **Godot alone** |
| The Compatibility renderer, web, or a server without a GPU | **Godot alone.** The plugin can do nothing there |
| A game that must behave the same on every computer, such as lockstep multiplayer | **Godot alone.** GPUs round differently |
| Fire, smoke, explosions | the plugin, `FastFire3D` |
| Water that splashes, pours or carries things, in a box of a few metres | the plugin, `FastWater3D` |
| Light under water: bright lines on the bottom and shafts of light that move with the waves, the bright underside of the surface | the plugin, `FastWater3D` with a `DirectionalLight3D` (`caustics`, `shafts`) |
| Light on water: the glittering path of a low sun, long broken reflections of lamps at night | the plugin, `FastWater3D` (`glitter`, `stars`) with a low `DirectionalLight3D` or `OmniLight3D` lamps |
| The shore, figures and fire mirrored in water, more at a flat angle, or still water as a mirror broken up by waves | the plugin, `FastWater3D` (`reflect_scene`, `mirror`); Godot's screen-space reflections and reflection probes put nothing into this see-through water |
| Smooth metal and glass that show the room and the fire | the plugin, `shine.gd` (`Shine.metal`, `Shine.glass`, `Shine.room`): a reflection probe drawn once that follows the fires' light |
| A torch that is carried, a flame blown at or out, a jet of fuel into a fire | the plugin, `FastFire3D` (`trails`, `air_jet`, `fuel_jet`, `lit`) |
| Glass, walls, beams that break | the plugin, `FastBreakable3D`; it needs no GPU |
| Tearing cloth, an open sea | neither; this plugin has none of them |

## Install

Needed: Godot 4.8, the Forward+ or Mobile renderer, and a Vulkan or Direct3D 12 driver with compute shaders.

1. Copy the folder `addons/godot_tinynedo` into the `addons` folder of your project.
2. Project > Project Settings > Addons > Plugins: tick **On** in the column Enabled.
3. Run the game. There is no panel: everything is in the Inspector, the Project Settings and the Create New Node window.

**From version 1.1 or older:** replace the folder, then switch the plugin off and on once in Project Settings > Addons > Plugins. Only that adds the
part that takes over `SoftBody3D` nodes.

Leave the plugin switched on when you export. It puts its shaders into the game.

**To remove it:** change every `FastSoftBody3D` back to `SoftBody3D` (right-click > Change Type), delete the `FastHair3D`,
`FluidArea3D`, `FastFire3D`, `FastWater3D`, `FastBreakable3D`, `TinyNedoCloth` and `TinyNedoHair` nodes, switch the plugin off, and delete the folder.

## Quick start

**A sheet on a ball**
1. Add a `StaticBody3D` with a `CollisionShape3D` (sphere, radius 0.4) and a mesh to see it.
2. Add a `SoftBody3D` 0.6 m above. Give it a `PlaneMesh` of 1.2 m with 46 subdivisions each way, and a material with Cull Mode
   Disabled.
3. Run. That is an ordinary Godot scene; the plugin takes the sheet over by itself.

**A skirt on a character.** Put the skirt, skinned to the same `Skeleton3D` as the body, into a `FastSoftBody3D`. Paint the red
of its vertex colour 0 at the waistband and 1 at the hem, and set `max_distance` to how far the hem may swing, in metres.

**A cape.** The same, with all its weight on the upper back bone, only the upper edge pinned (`set_point_pinned`, no attachment), and
`pull_limit` 4. It goes along when the character is put elsewhere, also by a clip that moves it with its bones.

**Animation on twos.** A character that is drawn in a new pose only every second frame should have clothes that wait as well. In each frame that
only repeats the pose, call `get_tree().set_meta("tinynedo_hold", true)`, in the others `false`. Clothes, hair and skin then stand still too, and the next
frame computes the time of both.

**Fur.** Add a `FastHair3D` as a child of the animal's `MeshInstance3D`. Set `strands` and `length`; `only_bones` and
`bald_bones` say where it grows.

**Water.** Add a `FluidArea3D` with a `CollisionShape3D`. `density` 1000 is water. Cloth and hair float or sink in it and come out
wet.

## Walkthrough: from an empty project to a wet fox

An animal with fur and a cape tied around its neck runs through a pool. The cape lies on the moving body, floats in the
water, comes out heavy and dries. Godot alone has no fur that moves, no water for cloth, and no cloth that rests on a skinned mesh: you would have to
build shell fur, put collision capsules on every bone, and script the water yourself.

![Left: the cape falls through the animal. Right: it lies on it and floats in the pool](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/walkthrough.gif)

1. **New project** in Godot 4.8, with the Forward+ renderer.
2. **Install and enable** the plugin as described in [Install](#install).
3. **Import a model.** Drag a rigged and animated `.glb` of an animal, about 1 m long, into the FileSystem dock and name it
   `animal.glb`. The model in the picture is not part of this plugin; any with a `Skeleton3D` and an `AnimationPlayer` will do.
4. **Make the scene.** New scene with a `Node3D` called `Main`. Drag `animal.glb` onto it and call that node `Animal`.
5. **Add the script** below to `Main` and save the scene as `main.tscn`.
6. **Fit it to your model** in the Inspector of `Main`: `clip` is the name of an animation, `neck` and `head` are bones (double-click
   the `.glb` to see the names), `collar_at` says how far up the neck the cape is tied, `ahead` is the direction the model looks in.
   The script measures the neck and makes the collar to fit it.
7. **Run** with F5.
8. **Compare.** Switch `tinynedo/soft_bodies_on_gpu` off in the Project Settings and run again: the cape falls through the animal
   and does not notice the water. The fur stays, as it belongs to the plugin.

```gdscript
extends Node3D
## A furry animal in a cape walks through a pool. Fur and cape float in it, come out heavy, and dry.

@export var clip := "run"                        # an animation of your model
@export var neck := "neck_1"                     # the bone the cape is tied to
@export var head := "head"                       # the bone at the other end of the neck
@export var collar_at := 0.5                     # where it is tied: 0 at the first of the two, 1 at the second
@export var ahead := Vector3(1, 0, 0)            # where your model looks
@export var speed := 1.0

@onready var animal: Node3D = $Animal
var camera := Camera3D.new()


func _ready() -> void:
	var skeleton: Skeleton3D = animal.find_children("*", "Skeleton3D", true, false)[0]
	var body: MeshInstance3D = skeleton.find_children("*", "MeshInstance3D", true, false)[0]

	# 1. fur, on the skin that the skeleton moves
	var fur := FastHair3D.new()
	fur.strands = 15000
	fur.length = 0.035
	fur.comb = -ahead + Vector3.DOWN * 0.4
	fur.dry_seconds = 6.0
	body.add_child(fur)                          # grows on its parent

	# 2. a collar tied around the neck, and a cape sewn to it
	var red := StandardMaterial3D.new()
	red.albedo_color = Color(0.7, 0.1, 0.1)
	red.cull_mode = BaseMaterial3D.CULL_DISABLED
	var hook := BoneAttachment3D.new()
	hook.bone_name = neck
	skeleton.add_child(hook)
	var low := _bone(skeleton, neck).origin
	var axis := (_bone(skeleton, head).origin - low).normalized()
	var centre := low.lerp(_bone(skeleton, head).origin, collar_at)
	var nape := (-ahead).slide(axis).normalized()    # from the middle of the neck to its back
	var ring := _outline(body, centre, axis, nape)

	var band := PackedVector3Array()
	for way in ring:
		band.append_array([centre + way - axis * 0.015, centre + way + axis * 0.015])
	band.append_array([band[0], band[1]])
	var collar := MeshInstance3D.new()
	collar.mesh = _grid(band, 2)
	collar.material_override = red
	hook.add_child(collar)
	collar.global_transform = Transform3D.IDENTITY
	var knot := MeshInstance3D.new()
	knot.mesh = SphereMesh.new()
	knot.mesh.radius = 0.022
	knot.mesh.height = 0.036
	knot.material_override = red
	hook.add_child(knot)
	knot.global_position = centre + ring[ring.size() / 2]    # at the throat

	var points := PackedVector3Array()
	for row in 25:
		for column in 25:                        # from one side of the neck over its back to the other
			var way := ring[posmod(column - 12, ring.size())]
			points.append(centre + way + (way.normalized() * 0.5 - ahead) * 0.4 * row / 24.0)
	var cape := FastSoftBody3D.new()
	cape.mesh = _grid(points, 25)
	cape.total_mass = 0.15
	cape.dry_seconds = 6.0
	cape.material_override = red
	add_child(cape)
	cape.body_meshes = [cape.get_path_to(body)]
	for i in 25:                                 # its first row is sewn on
		cape.set_point_pinned(i, true, cape.get_path_to(hook))

	# 3. the pool
	var pool := FluidArea3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = Vector3(2, 1, 3)
	pool.add_child(shape)
	pool.position = ahead * 2.5 + Vector3.UP * 0.5
	add_child(pool)
	var water := MeshInstance3D.new()
	water.mesh = BoxMesh.new()
	water.mesh.size = shape.shape.size
	var blue := StandardMaterial3D.new()
	blue.albedo_color = Color(0.2, 0.5, 0.8, 0.35)
	blue.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	water.material_override = blue
	pool.add_child(water)

	# 4. something to see it with
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 30, 0)
	add_child(sun)
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(0.85, 0.89, 0.93)
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color.WHITE
	world.environment.ambient_light_energy = 0.5
	add_child(world)
	camera.fov = 40
	add_child(camera)

	# 5. everything is in place: let it run
	var player: AnimationPlayer = animal.find_children("*", "AnimationPlayer", true, false)[0]
	player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	player.play(clip)


func _physics_process(delta: float) -> void:
	animal.position += ahead * speed * delta
	camera.look_at_from_position(animal.position + Vector3(0.6, 1.5, 2.6), animal.position + Vector3.UP * 0.5)


## Where a bone is while the model stands still.
func _bone(skeleton: Skeleton3D, bone: String) -> Transform3D:
	return skeleton.global_transform * skeleton.get_bone_global_rest(skeleton.find_bone(bone))


## The neck where the collar goes: 40 ways from its middle to just outside the skin, starting at the nape.
func _outline(body: MeshInstance3D, centre: Vector3, axis: Vector3, nape: Vector3) -> PackedVector3Array:
	var far := PackedFloat32Array()
	far.resize(40)
	for v: Vector3 in body.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
		var way := body.global_transform * v - centre
		if absf(way.dot(axis)) < 0.02 and way.length() < 0.25:
			var k := roundi(nape.signed_angle_to(way.slide(axis), axis) / TAU * 40.0)
			for near in [-1, 0, 1]:
				far[posmod(k + near, 40)] = maxf(far[posmod(k + near, 40)], way.slide(axis).length())
	var ring := PackedVector3Array()
	for k in 40:
		ring.append(nape.rotated(axis, TAU * k / 40.0) * ((far[k - 1] + far[k] + far[(k + 1) % 40]) / 3.0 + 0.015))
	return ring


## A mesh from rows of points.
func _grid(points: PackedVector3Array, columns: int) -> ArrayMesh:
	var made := SurfaceTool.new()
	made.begin(Mesh.PRIMITIVE_TRIANGLES)
	for p in points:
		made.add_vertex(p)
	for i in points.size() - columns:
		if i % columns < columns - 1:
			for k in [i, i + 1, i + columns, i + 1, i + columns + 1, i + columns]:
				made.add_index(k)
	made.generate_normals()
	return made.commit()
```

The next section makes the same scene without a script. On the AMD integrated GPU of the tables below, this scene took about 10 ms for a whole frame, with 15,000 strands and 625 points of cloth.

## The same walkthrough in the editor, without a script

The same fox with nodes and the Inspector only. The numbers in the pictures are explained under each of them. The values fit the
model in the pictures, which is about 1 m long and looks along +X. For another model, change the bone, the collar and the place of the cape.

![The scene made in these steps, running](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/editor/result.gif)

### 1. Switch the plugin on

Copy `addons/godot_tinynedo` and your `animal.glb` into a new Forward+ project. Open Project > Project Settings > Addons > Plugins and tick **On**.

![Step 1: Switch the plugin on](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/editor/01.jpg)

### 2. Let the run repeat

Double-click `animal.glb` in the FileSystem dock. Choose the animation `run`, set **Loop Mode** to Linear and press **Reimport**. The names of the bones are in this window too.

![Step 2: Let the run repeat](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/editor/02.jpg)

### 3. Make the scene

Choose **3D Scene** as the root and call it `Main`. Drag `animal.glb` onto it and call it `Animal`. Right-click `Animal` and tick **Editable Children**, so that its skeleton and its mesh show in the tree.

![Step 3: Make the scene](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/editor/03.jpg)

### 4. Add the fur

Select the mesh `body`, press **+**, type `FastHair3D` and press **Create**. Every other node below is added the same way.

![Step 4: Add the fur](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/editor/04.jpg)

### 5. Set the fur

`Strands` 15000, `Length` 0.035, under Shape `Comb` (-1, -0.4, 0), and under Movement `Dry Seconds` 6. The fur is made when the game runs, so the editor does not show it.

![Step 5: Set the fur](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/editor/05.jpg)

### 6. Add a holder that follows the neck

Add a `BoneAttachment3D` under `Skeleton3D` and choose the bone `neck_1`.

![Step 6: Add a holder that follows the neck](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/editor/06.jpg)

### 7. Make the collar

Under the `BoneAttachment3D` add a `MeshInstance3D` called `Collar`. Its mesh is a New TorusMesh with `Inner Radius` 0.18 and `Outer Radius` 0.2; its position is (-0.01, 0.165, 0) and its rotation (0, 0, -22). Give the mesh a New StandardMaterial3D with a red albedo and **Cull Mode** Disabled. For the knot add a second one with a SphereMesh, `Radius` 0.022 and `Height` 0.04, at (0.17, 0.09, 0).

![Step 7: Make the collar](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/editor/07.jpg)

### 8. Make the cape

Add a `FastSoftBody3D` called `Cape` under `Main`. Its mesh is a **New GarmentMesh**, which comes with this plugin: `Top Radius` 0.2, `Bottom Radius` 0.6, `Height` 0, `Arc` 160, and the same red material. Set `Total Mass` 0.15, the position (0.33, 0.62, 0) and the rotation (-22, -90, 0).

![Step 8: Make the cape](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/editor/08.jpg)

### 9. Tie it to the neck

Save the scene as `main.tscn`, then close and reopen it: Godot works out the offsets of the pins from the points it had when the scene was opened. Then add 0, 6, 12, 18 and 24 to `Pinned Points`. Under Attachments choose the `BoneAttachment3D` as **Spatial Attachment Path** in each of the five. Godot fills in the offsets.

![Step 9: Tie it to the neck](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/editor/09.jpg)

### 10. Keep it outside the body

Under GPU only set `Dry Seconds` 6, add one element to `Body Meshes` and choose `body`.

![Step 10: Keep it outside the body](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/editor/10.jpg)

### 11. Add the pool

Add a `FluidArea3D` called `Pool` under `Main` at (2.5, 0.5, 0). Give it a `CollisionShape3D` with a BoxShape3D of (2, 1, 3), and a `MeshInstance3D` called `Water` with a BoxMesh of the same size. The material of the water has a blue albedo with an alpha of 0.35 and **Transparency** Alpha.

![Step 11: Add the pool](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/editor/11.jpg)

### 12. Add light and a camera

Under `Main` add a `DirectionalLight3D` with the rotation (-50, 30, 0) and a `WorldEnvironment` with a New Environment: background Custom Color, ambient light from Color, white, energy 0.5. Under `Animal` add a `Camera3D`: position (0.6, 1.5, 2.6), rotation (-20, 13, 0), `FOV` 40.

![Step 12: Add light and a camera](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/editor/12.jpg)

### 13. Move the animal

Add an `AnimationPlayer` called `Mover` under `Main`. In the Animation panel make a new animation, 7 seconds long, with a property track for the `position` of `Animal`: (0, 0, 0) at the start and (7, 0, 0) at the end. Press **Autoplay on Load**.

![Step 13: Move the animal](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/editor/13.jpg)

### 14. Let it run

Select the animal's own `AnimationPlayer`, choose `run` in the Animation panel and press **Autoplay on Load**. Save, and run with F5.

![Step 14: Let it run](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/editor/14.jpg)

## Soft skin

Add a `FastFlesh3D` as a child of the character's `MeshInstance3D`. The skin then gives way to physics bodies and to tight clothes that lie on
this mesh (`body_meshes`), comes out a little around them, and swings when the character lands. Mesh, skeleton, animations and materials stay.

- **How soft each part is** comes from the names of the bones: belly and thighs are soft, a head nearly hard, hands, feet, paws and an insect's legs hard. `parts` changes
  that, for example `{"head": 0.6}` for softer cheeks. `painted` takes it from a colour of the vertices as well.
- **`max_depth`** is how deep something can press in, 4 cm. **`firmness`** makes that harder, **`swing`** and **`damping`** are for the wobble.
- **`cell`** is the distance between the computed points. On an AMD integrated GPU a whole person takes 0.5 ms at 2.5 cm and 0.9 ms at 1.5 cm.
- The character's own capsule, its ragdoll and hit boxes on its bones do not press into it.
- **A face that talks and blinks** with blend shapes (shape keys) works, also when the skin is recorded: dents stay whole, lids and lips do not swing after
  their own movement, and a beard of `FastHair3D` goes with the chin. Measured with a head of 12,466 points and 68 shapes: up to 1.4.0 a dent of 10.6 mm vanished when the
  shapes added up to 1 and stood out by 12.9 mm at 2, and the roots of a beard were up to 31 mm off; now 10.6 mm throughout and under 0.1 mm.
  All 68 at once add 0.01 ms of GPU time here and 0.4 ms in Godot's own drawing. Reading them takes 0.05 to 0.14 s at the start.
  Without compute shaders hair follows the bones only.

There are no muscles, and the volume is not kept exactly: the bulge is an approximation. A heavy ball that lies on it creeps a few millimetres.
Characters of 185,000 vertices take about 1.7 s to start. `FastReplay3D` records the skin too, and plays it on the same character.

## Light in the skin

Add a `FastSkin3D` as a child of the character's `MeshInstance3D`. Shadows on the skin get soft, reddish edges, and thin skin glows red when a light is
behind it: fingers, ears that stand free of the head, the edge of the nose. The palm stays dark. No neural network does this: it is Godot's own subsurface scattering, with settings that fit a
body in metres. Your materials are not changed, the node works on copies.

| Option | |
|---|---|
| `softness` 0.3 | how far light spreads. It also blurs what is painted on the skin: a painted face lost about 30 % of its finest detail at 0.3 and 40 % at 0.5 |
| `glow` 0.033 | how thick skin can be, in metres, and still glow a little |
| `glow_energy` 1 | how bright it glows |
| `surfaces`, `mask` | where the skin is: some surfaces of the mesh, or a picture in its UVs, white for skin. Without them clothes and hair of a mesh in one piece get it too |
| `fit_lights` on | Godot's own `shadow_transmittance_bias` of 0.05 spoils thin parts; lights that still have it get 0.002 |

- **Forward+ only.** In the other renderers the node says so and leaves the character as it is. (In Mobile, Godot 4.8's own transmittance turns skin white.)
- The light needs shadows. The sun and `OmniLight3D` shine through; **`SpotLight3D` does not** in 4.8.
- The sun needs a fine shadow: with `directional_shadow_max_distance` up to 20 m fingers were clean, from 35 m on they got steps, and at Godot's 100 m patches.
- It took 1.2 to 1.5 ms of the integrated GPU at 900×720, nearly all of it for the soft edges and next to nothing for the glow.

## Clothes of a painted character

A character that was made as one painted shell has clothes that bend only with its bones. `FastOutfit3D` puts real cloth in their place, in the
colours of the paint. Add it as a child of the imported character; nothing else is needed.

It looks for skinned meshes called **`sheet_NAME`**, on the same skeleton as the character: one layer of a garment with 1,000 to 5,000 points, a few
millimetres off the skin. The red of the vertex colour says how far a point may swing: 0 is held by the body, 1 goes as far as `max_distance`.
A painted garment called `clothes_NAME` is hidden while its cloth is there. The tool
[`garment_sheet.py`](https://github.com/Sairampv98/video-lab/blob/linux-validation/studio/tools/garment_sheet.py) makes such sheets from the painted garment.

```gdscript
var outfit := FastOutfit3D.new()
character.add_child(outfit)
await outfit.dressed
outfit.cloth("skirt").wind = Vector3(0, 0, -3)   # each garment is a FastSoftBody3D
outfit.take_off("skirt")                         # shows what is under it
outfit.put_on("skirt")                           # in whatever pose the character is now
```

- **`take_off()` and `put_on()`** work while the character moves. The other garments do not notice it. What is off costs nothing.
- `weight` in kg/m², `bend_give`, `wind`, `gusts`, `max_distance` and `pull_limit` are for all garments; `cloth(NAME)` is for one.
- Files and materials are not changed. Without the node the character is as it was.
- **What it cannot do:** it does not invent the body under the clothes. If the model has none there, `take_off()` shows the painted shell. Sleeves and
  tights stay on the arm or leg and only their folds follow the bones. A sleeve that was painted onto the side of the trunk opens in the armpit
  when the arm goes up: make the character with its arms away from the body.
- Tested with a made-up figure in skirt and shirt (2,150 points) and with a painted man in an open coat (1,687 points), walking and turning. No point of
  the skirt was in a leg, also not after dressing again in the middle of a step. The shirt went up to 3.2 mm into the trunk. The open coat
  swings from the collar down: in 12 moments of a walk with turns, 0.05 % of its points were deeper than 2 mm in the body, all at the inner corner of the
  front hem, which swings in under the lower edge of the body, up to 61 mm: that model's body is the coat, one solid block from there up. A flap that swings away shows it. The figure's shirt, painted onto the side of its trunk, stretches to 4.7 times its length in the armpits.
- On an AMD integrated GPU the coat takes 3.2 ms for each tick, skirt and shirt together 4.6 ms. Getting dressed takes 1 to 2 s once.

## Quality

One number for everything the plugin computes and draws, from 0.1 to 2. **Project Settings > Tinynedo > Quality**: 1 is what the nodes say, 0.25 is
for a weak GPU or none, 2 for a strong one. Like every project setting it can differ for each platform. In a game's own options menu:

```gdscript
FastQuality.value = 0.5          # 0: what the project settings say
FastQuality.automatic = true     # or let it find its own way
```

A node with its own `quality` goes by that. Cloth, skin and hair follow at once, though hair grows anew; fire and water follow when they start the next time.

| | What changes |
|---|---|
| Cloth, soft bodies | small steps in a tick, not below 8 (6 under 0.25); below 0.6 only half of the points look for contacts in each tick |
| Hair | number of strands; fewer are drawn thicker |
| Soft skin | small steps, at least 2; distance between its points |
| Fire, water | cells of the grid and steps of the rays that draw it |

Whole frames in ms at 960×720, median, on the AMD Radeon integrated GPU of a Ryzen 5 5600H, each thing alone in its scene:

| | 0.1 | 0.25 | 0.5 | 1 | 2 |
|---|---|---|---|---|---|
| Two sheets on a ball, 4,608 points | 4.6 | 4.6 | 4.5 | 4.8 | 6.9 |
| The same with 16,928 points | 12.1 | 12.2 | 13.4 | 13.5 | 17.3 |
| Long hair, 15,400 hairs at 1 | 1.7 | 2.1 | 2.8 | 4.5 | 8.2 |
| Soft skin | 1.4 | 1.4 | 1.4 | 1.3 | 1.6 |
| Fire | 1.6 | 1.8 | 1.9 | 2.2 | 2.7 |
| Water | 2.3 | 2.9 | 3.8 | 5.2 | 8.0 |

**Cloth gains little**, because looking for contacts costs more than the steps. What helps there is a mesh with fewer points.

**What it looks like.** At 0.25 everything still looks right, with less detail in hair, flames and waves. At 0.1 skin shows between the hairs, and fire and
water have visible steps. At 0.25 clothes on a moving person go through each other a little more often, and a curtain or strip in the physics scenes is
somewhat longer than it should be.

**Without a GPU** the plugin runs on Mesa's lavapipe, which computes Vulkan on the processor. All its self-tests pass there. Whole frames on the six cores
of the same Ryzen, first 40 ticks:

| | 0.1 | 0.25 | 1 |
|---|---|---|---|
| Two sheets on a ball, 4,608 points | 31 | 32 | 39 |
| Long hair | 66 | 127 | 455 |
| Soft skin | 25 | 25 | 26 |
| Fire | 16 | 17 | 21 |
| Water | 21 | 23 | 32 |

Most of that is Godot drawing the picture, about 17 ms for the sheets.

**Automatic** (`quality_automatic` in the project settings) goes down when solving and drawing take the GPU more than 90 % of a frame for a second,
and up again, at most to what is set, when they stay below 45 % for four seconds. It never moves while a film is written or `FastReplay3D` records. It
only sees what the plugin and the view cost, and it cannot help when something else is slow.

## Record once, play anywhere

`FastReplay3D` records what the plugin computes, and plays it without computing it again: cloth and soft bodies, soft skin, hair, fire, water, and
rigid bodies with the pieces that break off. For a film or a comic, compute it once at the highest quality; for a game, show an
expensive effect cheaply. It looks the same every time, and `time` jumps to any moment.

1. Put a `FastReplay3D` next to what is to be recorded, or name that in `source`. Set `mode` to Record, and `seconds` and `rate`.
2. Run the scene with `godot --path PROJECT --fixed-fps 60 SCENE.tscn`. A slow computer then takes longer, but drops nothing.
3. Set `mode` to Play. The nodes stay in the scene; they are hidden and compute nothing.

**Soft skin** is recorded as dents in the character's own mesh. The skeleton, the animation and the materials stay the scene's own, so play the same
animation, started at the same moment, or the dents come at the wrong time. Five seconds of a painted character of 142,000 vertices took 4.8 MB at 30 pictures a second.
Played, the slab of the self-test is within 0.1 mm of the computed one. Computing the skin added 1.1 to 2.7 ms to a frame on the integrated GPU,
playing it no more than the 0.5 ms by which the rounds differ. It needs Forward+ or Mobile; in the Compatibility renderer the skin stays hard, and the output says so.

| Scene `replay.gd`, 1280×720, AMD Radeon integrated GPU | Median | 19 of 20 frames under | Start |
|---|---|---|---|
| computed | 5.4 ms | 8.8 | 22 ms |
| played | 2.9 | 3.6 | 143 |
| played with the Compatibility renderer, which has no compute shaders | 2.4 | 2.9 | 129 |

Played and computed pictures differ by next to nothing (59 dB). Five seconds at 30 pictures a second take 97 MB: 10,000 strands of fur 80,
the fire 9, the cloth 5, the water 2. How wet cloth and hair are is recorded too. The whole recording is held in memory, so keep hair short or few for long ones. What a skeleton moves
is not recorded, it goes on by itself: start its animation together with the recording. A `SoftBody3D` that Godot computes itself is
not recorded either. With Compatibility the light differs, as it does for everything else in Godot. It was not yet tried on a computer
without a GPU.

## On and off

| What to switch | Where | When it takes effect |
|---|---|---|
| Everything | Project Settings > `tinynedo/soft_bodies_on_gpu` | next start of the game |
| Everything, and no shaders in the export | Project Settings > Addons > Plugins | next start of the game |
| One node, in the editor | Inspector > Add Metadata > `godot_physics` (any value) | next start of the game |
| One `FastSoftBody3D`, in the editor | Inspector > `solver` = Godot | next start of the game |
| One node, while the game runs | `node.set("solver", 1)` for Godot, `node.set("solver", 0)` for the GPU | after a few ticks |

A node that is handed over while the game runs goes on from where it is. `FastHair3D` and `FluidArea3D` belong to the plugin and are
not governed by these switches: hide or delete the node.

To see who does the work, ask a `FastSoftBody3D`: `node.on_gpu()`. When nothing is taken over, the output says why at the start,
for example `SoftBody3D: Godot's own physics, because the renderer has no compute shaders`.

## What changes when it is on

| | Off: Godot's own physics | On |
|---|---|---|
| Who computes it | the CPU | the GPU |
| Cloth on cloth | goes through | rests on it, with friction |
| Cloth through itself | goes through | stopped with `self_collision` |
| Longest edge of a sheet that lies on a ball | 1.26 times its length (Jolt), 1.31 (GodotPhysics3D) | 1.09 times |
| Clothes on an animated skeleton | pins only | lie on the skinned mesh |
| Liquids | none | `FluidArea3D`: lift, drag, flow, wetness |
| Wind of `Area3D` | yes | yes, in the same direction; the shape of the folds differs |
| Pins, attachments, layers and masks, areas with gravity, `apply_impulse()` | yes | yes |
| Rays, shape queries, `Area3D` signals | yes; with GodotPhysics3D no signals | yes, with the shape of a few ticks ago |
| Same result on every computer | not promised | no |

Your scene files stay as they are. A scene tuned to Godot's cloth looks a little stiffer with the plugin.

## Performance

**One whole frame, off against on.** 1.2 m sheets fall on a ball; one physics tick in every frame, drawing included. AMD Radeon
integrated GPU, Windows, Vulkan, Forward+. Median in milliseconds, less is better.

| Scene | Jolt, off | Jolt, on | GodotPhysics3D, off | GodotPhysics3D, on |
|---|---|---|---|---|
| 1 sheet, 576 points | **0.7** | 1.5 | 1.2 | **1.1** |
| 1 sheet, 2,304 points | **1.0** | 1.5 | 4.7 | **1.4** |
| 1 sheet, 9,216 points | **2.0** | 3.1 | 22.4 | **3.3** |
| 4 sheets, 2,304 points each | **1.4** | 8.6 | 9.9 | **8.1** |

The sheets in the last row touch each other. Without the plugin they pass through each other, which costs nothing, so that row does not
compare the same work. Layers are what costs most here; version 1.2 took 16.9 ms for them with Jolt. Single frames take longer: 1 in 20
took 4 ms or more with one sheet of 2,304 points, and 15 ms with 9,216.

**Against what Godot offers itself**, each set up as well as we know. The same computer at 1280×720, whole frames, median of three rounds in
milliseconds:

| Task | Empty scene | Godot's own | Plugin | What the pictures and checks show |
|---|---|---|---|---|
| Two sheets on a ball, 2,304 points each | 0.72 | **1.05** | 4.57 | Godot's sheets pass through each other at 90 of 240 points looked at, the plugin's at 0 of 330 |
| Hair on a moving head | 0.76 | **1.85** (200 cards on spring bones) | 5.9 (8,000 strands) | none of Godot's points in the head, the plugin's at most 1 mm. More styles and what they look like: the next table |
| A soft belly that hops, stops and gets a ball pressed in | 1.32 | **1.42** (one bone on a spring) | 2.15 | both swing alike, 25 and 23 mm. Under the ball Godot's belly turns aside in one piece: skin 7 cm away moves 83 mm, a fold appears, and the ball is still 29 mm in it. The plugin's flattens where the ball is: 2 mm in it, skin 7 cm away moves 1 mm. **For swinging alone take Godot's** |
| Fire with a ball moving through it | 0.81 | **1.35** (350 particles) | 2.02 | the plugin's flame parts at the ball and closes above it; Godot's reads as puffs, but looks good from afar |
| Water that breaks loose, with a cork | 0.82 | 2.80 (8,000 particles) | **2.52** | Godot's drops end in one layer 0.07 m high and the cork lies on the ground; the plugin's level is 0.33 m (0.32 expected) and the cork floats |
| A ball through a window pane | 0.81 | 0.86 (cut beforehand) | 0.87 (30 pieces) | Godot's whole pane falls into squares at once and does not slow the ball; the plugin's breaks where it is hit and slows it |

The first use costs more: the plugin needs 155 ms to start for the sheets, 111 for the hair and 52 for the pane; Godot 18, 11 and 3. Scene:
`versus.gd`, times: `compare_builtin.py`.

**Hair of eight kinds.** A head turns to and fro and stops, with several layers of hair and many hairs on every root, on both sides. Godot's are
cards on `SpringBoneSimulator3D`, made by the test, not by an artist, who would make better ones. Whole frames, 1280×720, median of
two rounds in milliseconds; the scene without hair takes 1.5 to 1.8.

| Style | Godot | Plugin | | Style | Godot | Plugin |
|---|---|---|---|---|---|---|
| long, parted | **5.6** | 9.5 | | short | **2.5** | 6.4 |
| wavy | **5.6** | 10.6 | | tail | **2.6** | 8.7 |
| curly | **4.7** | 12.4 | | pigtails | **2.4** | 10.4 |
| afro | **5.5** | 13.1 | | beard | **2.3** | 4.6 |

Godot is 1.7 to 4.3 times as fast. The plugin's hair covers the head, and keeps its parting and curls. In the head are less than 0.05 % of its
points, at most 4 mm deep; of Godot's long, wavy and curly hair about 0.5 %, up to 8 mm, and in wind 4 to 5 %, up to 14 mm. Spring bones know no liquid: under water, in honey and after a bath their gravity and drag
were set by hand. The plugin takes them from `FluidArea3D`: hair spreads and floats under water, hardly moves in honey, and comes out dark, limp and in
locks. For hair far from the camera, or many people, use Godot's. Scene: `hair.gd`.

**Everything at once** on the same computer, at 1280×720: a sheet of 2,304 points on a ball, 10,000 strands of fur, a fire of 64 cells,
moving water of 32 cells with a floating ball, and a pane of glass that a ball breaks. A whole frame took 5.3 ms, 19 of 20 frames less
than 8.7, the worst just under 10. The empty scene took 0.7. Scene: `all.gd`.

**Things that break** cost the CPU, not the GPU. A pane, a wall and a beam of 60 pieces each took 35 to 57 ms each to cut at the start. The frames in
which they broke took up to 4 ms with Jolt and 10 ms with GodotPhysics3D.

**GPU time alone**, in milliseconds for one physics tick at 60 ticks a second:

| | AMD Radeon integrated | Tesla T4 |
|---|---|---|
| 1 cloth, 2,304 points | 1.0 | 0.6 |
| 1 cloth, 9,216 points | 2.6 | 0.7 |
| 2 cloths that touch, 2,304 points each | 3.4 | 2.5 |
| 10,000 strands of fur | 0.5 | 0.35 |
| 50,000 strands of fur | 1.9 | 0.9 |
| A dancer: three skirts, two sleeves, a cape, long hair; 5,788 points | 13 | 7 |
| A painted man in an open coat, 1,687 points | 3.2 | |
| Fire, 32×64×32 cells | 0.3 | |
| Fire, 48×96×48 cells | 1.3 | |
| Explosion, 64×64×64 cells | 1.5 | |
| Water, 32×16×32 cells, 39,000 drops | 1.0 | |
| Water, 48×24×48 cells, 133,000 drops | 2.8 | |
| Water, 64×32×64 cells, 315,000 drops | 6.8 | |

The figures for the T4 are from version 1.2; nothing newer was measured there. To draw fire or water adds to this what they cover of the
picture; the scenes with one of them took less than 1 ms for the whole view.

At 60 frames a second a frame has 16.7 ms for everything. The dancer leaves little of that on the integrated GPU.

**To make it faster:** lower the [quality](#quality); use fewer points; put cloth that never touches other cloth on layers that do not meet; leave
`self_collision` off; switch `tinynedo/found_by_rays` off when nothing looks for the cloth; hand distant cloth to Godot with
`solver`.

## Nodes and options

**`SoftBody3D`**: all its own properties work as before.

**`FastSoftBody3D`** is a `SoftBody3D` with more options. They work on the GPU only.

| Option | Default | Meaning |
|---|---|---|
| `solver` | Auto | Auto, or Godot's own physics for this node |
| `self_collision` | off | the cloth cannot go through itself; costs more |
| `thickness` | 0 | half the distance two layers keep, in metres; 0 chooses by the mesh |
| `friction` | 0.5 | against bodies and other cloth |
| `gravity_scale` | 1 | as on a `RigidBody3D` |
| `density` | 1500 | of the material in kg/m³: cotton 1500, wool 1300, cork 200. Lighter than the liquid floats. `total_mass` sets the weight |
| `heaviest` | 1 | where the green of the vertex colour is 1, the cloth is this many times as heavy as where it is 0 |
| `soak` | 1.5 | how much water it takes up, in parts of its own weight |
| `dry_seconds` | 20 | how long it takes to dry. The water also sinks to the lower edge, which dries last |
| `wet_darker` | 0.45 | how much darker it is where it is wet; the dark part shrinks as it dries. 0: it does not show. A `material_overlay` of your own takes its place |
| `wet_cling` | 1 | how much more it rubs when soaked; 1 is twice as much |
| `bend_give` | 0.02 | how easily it folds: 0 cardboard, 0.02 cotton, 1 silk |
| `max_distance` | 0 | clothes: how far a point may go from its place on the skin, times the red of its vertex colour; 0 is anywhere |
| `settle` | 0.4 | clothes: seconds the body takes, unseen, to get into its first pose |
| `pull_limit` | 0 | clothes: the hardest their pinned points may pull, in m/s². What the body speeds up beyond that, the whole garment gets too, so a cape does not fly over the head when an animation drops the body faster than cloth falls. 4 is good for such clips; 0 is no limit |
| `body_meshes` | empty | meshes it lies on; empty takes all other meshes of its skeleton |
| `wind` | 0 | speed of the air in m/s, besides the wind of areas |
| `gusts` | 0 | how uneven `wind` is: 0 always the same, 1 hard gusts, the same ones in every run |
| `air_drag` | 0 | more resistance of the air |

**`FastFlesh3D`**: soft skin of a character. `body` (empty: the parent), `softness`, `max_depth`, `parts`, `painted`, `firmness`, `reach` (how far
a dent goes around what presses), `bulge`, `friction`, `swing`, `damping`, `collision_layer`, `collision_mask`, `cell`, `precision`. `on_gpu()` and
`error` say whether it works and why not.

**`FastOutfit3D`**: the clothes of a painted character as cloth, see [above](#clothes-of-a-painted-character). `max_distance`, `weight`, `bend_give`,
`wind`, `gusts`, `pull_limit`; `garments()`, `cloth(name)`, `is_on(name)`, `take_off(name)`, `put_on(name)`; the signal `dressed`, and `error`.
A `clothes_NAME` without a sheet, such as a belt, stays solid and goes on and off like the others.

**`FastHair3D`**: hair or fur on a mesh. `grow_on` (empty: the parent), `strands`, `points_each`, `length`, `uneven`, `comb`, `lie`,
`half_width`, `root_tint` and `tip_tint` shape it; `only_bones`, `bald_bones` and `only_boxes` say where; `stiffness`, `damping`,
`inertia`, `gravity_scale`, `density`, `wind`, `air_drag`, `friction`, `radius`, `touch_body` and the collision layers move it;
`soak`, `dry_seconds`, `wet_clump` and `wet_locks` are for water. Without compute shaders it follows the skeleton and does not swing.

Few strands are computed, many hairs are drawn around each: `hairs_each` (1 for fur, 8 to 20 for a head), `lock_width`, `curl`, `curl_turns`, `frizz` and
`hairs_uneven`. `parting` combs both sides away from the middle. `tied` leads all of it over the skin to `tie_at`: a tail, or pigtails with
two nodes. `shadows` lets it cast some. The material can be changed in `material_override`: `shine`, `sharpness`, `dark_roots`,
`uneven_colour`, `wet_darker`.

| Hair | Settings to start from |
|---|---|
| long and straight, 0.42 m | `strands` 1100, `hairs_each` 14, `points_each` 16, `lie` 0.96, `stiffness` (7, 0), `half_width` 0.00035, `parting` (0.8, 0, 0), `comb` (0, -0.5, -0.9), `shadows` |
| wavy, 0.36 m | the same with `curl` 0.007, `curl_turns` 2.5, `frizz` 0.003 |
| curly, 0.26 m | `curl` 0.011, `curl_turns` 5, `frizz` 0.004, `lie` 0.85, `stiffness` (11, 3) |
| afro, 0.085 m | `strands` 2600, `hairs_each` 8, `points_each` 6, `curl` 0.006, `lie` 0.05, `stiffness` (60, 45) |
| short, 0.045 m | `strands` 3000, `hairs_each` 6, `points_each` 6, `lie` 0.75, `stiffness` (70, 40) |
| beard, 0.05 m | `strands` 1600, `hairs_each` 6, `points_each` 6, `curl` 0.003, `lie` 0.7, `stiffness` (60, 25), `only_boxes` around the jaw |
| tail | `strands` 900, `hairs_each` 14, `points_each` 18, `tied`, `tie_at` behind the head and outside of it, `stiffness` (9, 0) |

**`FluidArea3D`**: water, oil, honey or thin air. `density` in kg/m³, `flow` in m/s, `drag` (honey: 20). It has no waves, and rigid
bodies do not notice it.

**`GarmentMesh`**: a mesh for cloth that goes around something, such as a cape (an arc of 180 degrees) or a skirt (360).
`top_radius`, `bottom_radius`, `height`, `arc`, `around` and `down`. Its points 0 to `around` are the upper edge: pin those.

**`FastFire3D`**: fire, smoke and explosions in a box that stands on the node. A grid of the air is computed on the GPU: hot gas
rises, whirls, swells where fuel burns, and goes around balls, boxes, capsules and cylinders.

| Property | What it does |
|---|---|
| `size`, `cells` | the box in metres; cells along its height, 64 for a small GPU |
| `rate` | steps in a second, 60 at most; fewer cost less |
| `emitting`, `radius`, `fuel`, `heat`, `smoke` | the source at the node. `fuel` 0 with some `heat` is smoke alone |
| `wind` | in m/s |
| `light_energy` | a lamp that flickers with the fire; 0: none |
| `burst(at, how_large, strength)` | an explosion at a place in the world |
| `steps` | samples along each line of sight; fewer is faster |
| `compiled_variants` | on: the flame is drawn by a shader compiled for the parts in use (one of the two marches, campfire or plain, body, blur, haze), so the GPU carries no code that does not run; off: one shader with every part, as before |

**`FastWater3D`**: water that moves, in a box that holds it. Rigid bodies float in it or sink, by their weight. `fill_from` and `fill_to`
say which part of the box is full at the start, `tap` lets more in, `lively` below 1 makes it thick like oil or honey, `cells` is
the fineness. `compiled_variants` (on) draws it with a shader compiled for the parts of its light in use, as for the fire. Bodies can leave the box through its sides: put walls there. It does not wet cloth or fur; put a `FluidArea3D` in the same
place for that.

**`FastBreakable3D`** is a `RigidBody3D` that breaks where something hits it too hard. Give it a convex `mesh`, a `material`, one for the
`inside`, a `kind` (stone, glass, wood), a number of `pieces` and a `strength`. Set its `mass`. With `freeze` on it is a wall that stands on
the ground and loses pieces. `hit(at, push)` is a blow from your code, the signal `broke` tells when it happens. It is cut
when the scene starts; the pieces are bodies of the physics engine you use, and `clean_up` removes them after some seconds.
`piece_shadows` off: the pieces cast no shadows, which saves a lamp near them from drawing its shadow again every frame.

**Project Settings**, under `tinynedo/`: `soft_bodies_on_gpu`, `found_by_rays`, `air_density` (1.2 kg/m³), `quality` and `quality_automatic`,
see [Quality](#quality), and `hidden_solvers_wait`: cloth and hair whose node is hidden or stopped are not computed (on).

## In code

- Call `apply_impulse()` and the like through an untyped variable or one typed `FastSoftBody3D`. Through one typed `SoftBody3D`,
  Godot calls its own method, which the GPU does not see. The same goes for `PhysicsServer3D.soft_body_...`.
- A plain `SoftBody3D` without a script gets one while the game runs, so that these calls arrive. With a script of your own,
  extend `FastSoftBody3D` to have them.
- The `rid` in the answer of a ray is that of a stand-in; the `collider` is your node.

## Limits

- At most 128 soft bodies, skinned bodies they lie on and hairs together, 256 collision shapes and 16 fluid shapes in one world.
- **Coarse meshes.** A sheet of 2×2 points tips off a small ball, capsule or convex shape unless it lands on it in the middle, and one of 4×4
  points slides off the tip of a small convex shape. A heavy ball on a light sheet can still roll over the rim. Keep the
  edges shorter than what the cloth lies on.
- **Fast dances.** Single points of a skirt go 2 or 3 cm into the body for a moment, single edges stretch to several times their
  length, and up to 3 % of the edges of one layer show through the next. Cut sleeves to the arm: a narrower one tears. Skirts
  that leave water mix in places. The figures are under [Tests](#tests).
- **Fast hits.** Something that hits cloth at 10 m/s stretches single edges to 1.5 times their length for a moment.
- Cloth pressed between two bodies trembles.
- Hairs are drawn at least about one pixel wide, so from afar thin fur looks coarser than it is.
- Wet locks are drawn together, not computed so: they do not push each other. Hair does not collide with hair.
- Tightly gathered cloth gets too thin: a sheet of 1 m is stopped by a hole of 5 cm, but can be pulled
  through one of 10 cm, and through a thin ring of 5 cm.
- A soft body that starts inside something solid is pushed out: it hops up to about 0.6 m, or drops out below. Do not start it there.
- While cloth and a rigid body that it can push are near each other, every tick waits for the GPU, and heavy bodies on fine cloth
  get up to six times as many small steps.
- **Fire** ends at the sides of its box and fades out before them. At most 16 solids and 8 sources are in one. A `FastFire3D` does not set
  anything on fire, does not push bodies, and its light on the smoke comes from the first `DirectionalLight3D` only.
- **Water** pushes only bodies made of balls, boxes, capsules and cylinders, at most 16. Drops finer than a cell are not drawn, there is no
  foam, and a transparent object behind the water is not seen through it. A still basin keeps its
  level within 2 %; 5 seconds after a dam broke it stood 5 % too high, and 3.5 cm too high in 15 cm of water with a tap running.
- **Things that break** are cut from the convex hull of their mesh, along flat faces. Pieces fit exactly, so in a thick wall loose ones can stay
  wedged between the others. The body that hits a frozen one stands still for one tick before it goes on. Cutting takes about 1 ms a piece, once.
- Some 5 km from the origin the cloth trembles a little, as 32-bit numbers get coarse there.

## Problems

| What you see | Why, and what to do |
|---|---|
| Nothing changes with the plugin on | Read the start of the output: it says why Godot's physics is used. After an update, switch the plugin off and on once |
| It works in the editor, not in the exported game | The plugin was switched off when you exported |
| `apply_impulse()` does nothing | The variable is typed `SoftBody3D`; see [In code](#in-code) |
| Cloth falls past a small object | The mesh is too coarse; add subdivisions |
| One sheet passes through another | Each needs the other's layer in its collision mask |
| The cloth looks too stiff | Raise `bend_give`, or lower `linear_stiffness` |
| It is slow | See the end of [Performance](#performance) |
| Cloth is seen from one side only | Set Cull Mode of the material to Disabled |

## The tinyNeDO nodes

`TinyNedoCloth` and `TinyNedoHair` are solved by [tinyNeDO](https://github.com/wrong-nebula/tinyNeDO), a small neural network in place
of a solver. They are apart from everything above, and the switches above do not concern them. They are for rendering films:
**on an integrated GPU they are too slow for a game.** This is an unofficial plugin. tinyNeDO is by wrong-nebula, and NeDO, which
it is made from, by Jingyu Zhou and others.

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

### Speed of the tinyNeDO nodes

Measured on an AMD Radeon integrated GPU, for one frame at 24 frames a second: a sheet of 2,300 points 0.1 s, a soft ball
0.25 s, 500 strands of hair 0.3 s. That is fine for rendering and too slow for a game on such a computer. When the computer
cannot keep up, the motion gets slower. Every frame is read back from the GPU to draw it,
which costs time that a faster GPU does not win back.

### Limits of the tinyNeDO nodes

- Contact goes one way. What is in `touch` or `colliders` pushes the node and is not pushed back, also when it is another cloth or
  a soft body.
- `touch` works out skeletons and blend shapes in GDScript, every frame. A character of 10,000 points or more is slow: use
  capsules for it, or a simpler mesh.
- Blend shapes of the node's own mesh are not used; those of a mesh in `touch` or `grow_on` are.
- No tearing and no rigid bodies, although tinyNeDO has them.

### Where it differs from tinyNeDO

- The network's activations are kept in 32 bits instead of 16. The shader text is changed when it is loaded; the files stay as
  they are. With 16 bits, two of the six conformance scenes missed a limit on the GPU above, and 32 bits took no longer.
- Hair: the network's memory is cleared every frame, and no piece of a strand gets longer than 1.05 times its length. Without
  the first, 500 strands stood on end after about a second.
- Cloth takes more steps in a frame in which something is fast, because tinyNeDO limits how far a point goes in one step.

## Tests

### A dancer in many clothes

Three skirts over each other, two sleeves, a cape and long hair on an animated person: 5,788 points of cloth. The scene is the
same on both sides; only the plugin is off or on.

![Left: skirts and sleeves drop through the body. Right: they stay on it, one over the other](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/dance.gif)

Four seconds of each dance, all points of all clothes looked at in every frame. No two runs are the same; these are the lowest and highest of three, for the kick of ten:

| Dance | Points inside the body | Deepest | Middle skirt through the inner one | Outer through the middle one | Longest single edge |
|---|---|---|---|---|---|
| Kick and spin | 0.5 to 0.8 % | 21 to 46 mm | 1.3 to 2.0 % of its edges | 0.7 to 1.2 % | 3.6 to 6.1 times its length |
| Charleston | 0.1 to 0.2 % | 8 to 14 mm | 0.7 to 1.1 % | up to 0.1 % | 2.6 to 3.7 times |
| Standing, moving a little | under 0.1 % | up to 17 mm | 0.6 to 1.0 % | 0.2 to 0.6 % | 2.5 to 3.0 times |

On average an edge is 1.5 to 3.2 % longer or shorter than it should be. Single edges of the sleeves get much longer in the kick.

### Flying, sinking, diving, drying

The same person, with fur on arms and legs and skirts of different weights, flies, glides down with less and less wind, falls into
water, swims and comes out. The heavy skirt hangs, the light one flutters; under water they rise; wet they hang and dry.

![A person in a cape and skirts flies, lands in water and comes out](https://raw.githubusercontent.com/Sairampv98/godot-tinynedo/main/media/dive.gif)

This one is judged by eye and not measured point by point. You can see the skirts mix in places as they leave the water.

### Physics

Each case has an answer known beforehand: falling, friction on a slope, floating and sinking, flows, thin air and honey, pulling
with a known force. At 30, 60, 120 and 240 ticks a second:

| Test | Result |
|---|---|
| Physics, 60, 120 and 240 ticks | all within their limits |
| Physics, 30 ticks | one outside: a strip in still water drifts 33 mm, 30 allowed |
| 2 N on a sheet of 0.2 kg for 0.5 s | moved 1.29 m; 1.25 m expected |
| 45 bodies on nets held all round: 5 shapes, 0.1 to 5 kg, 16 to 1,024 points | none went through the net or rolled over its rim, in three settings |
| Ball at 10 m/s into a curtain, longest edge | 1.28 times with Jolt, 1.38 with GodotPhysics3D |
| Cloth pressed between two boxes | trembles at up to 2 m/s |
| Coarse sheets and nets on small shapes | sheets of 2×2 points fall past a ball, a capsule and a convex shape, of 4×4 past the convex shape; a ball on a net of 16 points held at its corners stays on it |
| 1 m of cloth pulled through a hole in a plate, 3 N and 10 N | goes through 40, 20 and 10 cm; stopped at 5 cm |
| The same cloth, dipped into water | wetness 1.00; 0.17 after 3.5 s in air with `dry_seconds` 2 |
| Wind on cloth, wet and dry | pushed 165 mm wet, 256 mm dry; the same again once it has dried |
| Wind on hair, wet and dry | 5.0 mm wet, 8.6 mm dry; the same again once it has dried |

### Where it was tested

Windows with an AMD Radeon integrated GPU, with Jolt and GodotPhysics3D, and from an exported game. The self-tests `dropin` and
`contact` also pass with the Mobile renderer and with Direct3D 12. An earlier state passed on Linux with an NVIDIA Tesla T4. Not tested: Intel GPUs,
macOS, phones.

Check your own computer with

    godot --path PROJECT --fixed-fps 60 --script res://addons/godot_tinynedo/fast/selftest.gd -- dropin

or `contact`, `seen`, `net`, `weight`, `wet`, `wear`, `outfit`, `fur`, `longhair`, `flesh`, `shapes`, `skin`, `quality`, `fire`, `water`, `break`, `replay`, `fallback`. These need no model. The person and the fox in the pictures
are not part of the plugin; the dances are CC0 animations of [Mesh2Motion](https://mesh2motion.org).

### The tinyNeDO nodes

- tinyNeDO's own conformance suite: 92 of 92 checks in 6 scenes, with Godot 4.8 and Vulkan, on Windows with
  the GPU above, on Linux with an NVIDIA Tesla T4, and on Linux without a GPU (Mesa lavapipe, slow). On the first two also with
  the shaders for a GPU without subgroups (add `plain` at the end of the command).
- Two runs of the same scene give the same places, bit for bit, on the same computer.

- The demo runs from an exported pack.

Fire, water and breaking were tested on Windows with the GPU above only, breaking with both physics engines; an exported pack ran them.
Nothing was tested on Intel GPUs, macOS or phones, nor with Godot's release export templates.

`selftest.gd` checks physical facts on your computer:
`godot --path PROJECT --script res://addons/godot_tinynedo/selftest.gd -- sheet` (or `ball`, `drop`,
`hair`, `comb`, `bone`, `touch`, `skin`, `flag`, `pull`, `crowd`).

To run tinyNeDO's suite, in a checkout of tinyNeDO at the commit below:

    node conformance/pack_scenes.mjs
    godot --path PROJECT --script res://addons/godot_tinynedo/conformance.gd -- CHECKOUT/conformance/out/packs CHECKOUT/conformance/out/results
    node conformance/compare.mjs --require vulkan-scalar_f16-godot

## Licence

Apache-2.0, see `LICENSE` and `NOTICE`. The shaders and the network's weights in `upstream/` are tinyNeDO's own, unmodified, from
commit `4add69b0a58375a8cace0a77036ca5d99e071dfa` (2026-12-15); `SHA256SUMS.txt` lists them. Fire, water and breaking are written for this plugin from
published methods (Stam 1999, Harlow and Welch 1965, Jiang and others 2015, Voronoi cells); no code of another project is in them. `solver.gd` follows tinyNeDO's
Vulkan solver, `mesh_builder.gd` its `mesh.js` and `demo.js`.

The weights file has no licence of its own in tinyNeDO's repository. It is taken here as covered by the repository's Apache-2.0.
