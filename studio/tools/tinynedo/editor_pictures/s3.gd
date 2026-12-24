@tool
extends "res://.shoot/base.gd"
func _ready() -> void:
	if Engine.is_editor_hint():
		_go.call_deferred()
func again() -> void:
	EditorInterface.save_scene()
	await ticks(30)
	EditorInterface.reload_scene_from_path("res://main.tscn")
	await ticks(90)
func offsets(w: String) -> void:
	var cape: Node = main().get_node("Cape")
	var hook: Node3D = main().get_node("Animal/armature/Skeleton3D/BoneAttachment3D")
	print("SAY ", w, " offset 2 ", cape.get("attachments/2/offset"), " hook ", hook.global_position)
func _go() -> void:
	OS.low_processor_usage_mode = false
	await wait(4.0)
	EditorInterface.open_scene_from_path("res://main.tscn")
	await ticks(90)
	offsets("opened")
	await tall_tree(170)
	# pool
	var pool: Node = await create(main(), "FluidArea3D", "Pool")
	pool.position = Vector3(2.5, 0.5, 0)
	var shape: Node = await create(pool, "CollisionShape3D", "CollisionShape3D")
	shape.shape = BoxShape3D.new()
	shape.shape.size = Vector3(2, 1, 3)
	var water: Node = await create(pool, "MeshInstance3D", "Water")
	water.mesh = BoxMesh.new()
	water.mesh.size = Vector3(2, 1, 3)
	var blue := StandardMaterial3D.new()
	blue.albedo_color = Color(0.2, 0.5, 0.8, 0.35)
	blue.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	water.mesh.material = blue
	await look_at_node(pool, -6)
	await sections()
	await rows()
	mark(await node_item(pool), 1)
	mark(await node_item(shape), 2)
	mark(await node_item(water), 3)
	await shot("11")
	# light and camera
	var sun: Node = await create(main(), "DirectionalLight3D", "Sun")
	sun.rotation_degrees = Vector3(-50, 30, 0)
	var we: Node = await create(main(), "WorldEnvironment", "WorldEnvironment")
	we.environment = Environment.new()
	we.environment.background_mode = Environment.BG_COLOR
	we.environment.background_color = Color(0.85, 0.89, 0.93)
	we.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	we.environment.ambient_light_color = Color.WHITE
	we.environment.ambient_light_energy = 0.5
	var cam: Node = await create(main().get_node("Animal"), "Camera3D", "Camera3D")
	cam.position = Vector3(0.6, 1.5, 2.6)
	cam.rotation_degrees = Vector3(-20, 13, 0)
	cam.fov = 40.0
	await select(cam)
	await ticks(30)
	await open_section("Transform")
	await top("fov")
	await rows()
	mark(await node_item(cam), 1)
	mark_rows(["fov", "position", "rotation"], 2)
	await shot("12")
	# movement
	var mover: Node = await create(main(), "AnimationPlayer", "Mover")
	var go := Animation.new()
	go.length = 7.0
	go.step = 0.1
	var t := go.add_track(Animation.TYPE_VALUE)
	go.track_set_path(t, "Animal:position")
	go.track_insert_key(t, 0.0, Vector3.ZERO)
	go.track_insert_key(t, 7.0, Vector3(7, 0, 0))
	var lib := AnimationLibrary.new()
	lib.add_animation("go", go)
	mover.add_animation_library("", lib)
	await select(main())
	await select(mover)
	await panel("Animation", true)
	await ticks(40)
	print("SAY toggles ", all("Button").filter(func(b: Button) -> bool: return b.is_visible_in_tree() and "utoplay" in b.tooltip_text).size())
	var auto: Button = all("Button").filter(func(b: Button) -> bool: return b.is_visible_in_tree() and "utoplay" in b.tooltip_text)[0]
	await press(auto)
	print("SAY mover plays ", mover.autoplay)
	for z in all("HSlider"):
		if z.is_visible_in_tree():
			print("SAY slider ", z.min_value, " ", z.max_value, " ", z.value, " ", rect(z), " ", z.get_parent().get_class())
			z.value = z.min_value + (z.max_value - z.min_value) * 0.36
	await ticks(20)
	mark(await node_item(mover), 1)
	mark(rect(auto), 2)
	await shot("13")
	# the run, last
	var ap: AnimationPlayer = main().get_node("Animal/AnimationPlayer")
	await select(ap)
	await ticks(40)
	for o in all("OptionButton").filter(func(o: OptionButton) -> bool: return o.is_visible_in_tree() and o.text.begins_with("idle")):
		for k in o.item_count:
			if o.get_item_text(k) == "run":
				o.select(k)
				o.item_selected.emit(k)
				mark(rect(o), 2)
	await ticks(10)
	auto = all("Button").filter(func(b: Button) -> bool: return b.is_visible_in_tree() and "utoplay" in b.tooltip_text)[0]
	await press(auto)
	print("SAY animal plays ", ap.autoplay)
	mark(await node_item(ap), 1)
	mark(rect(auto), 3)
	await shot("14")
	offsets("run chosen")
	await panel("Animation", false)
	await again()
	offsets("saved and reopened")
	await again()
	offsets("and once more")
	print("SAY stage 3 done ", main().get_node("Animal").position)
	get_tree().quit()
