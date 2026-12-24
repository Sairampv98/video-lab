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
