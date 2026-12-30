extends RefCounted
## Every effect of the plugin in one scene (cloud batch 59), for scenes/bench_effects.gd (`all`, `few`) and selftest.gd (`alleffects`):
## a character with hair and a cape of cloth, a campfire, a pond with all its light, reflections (the pond mirrors the scene, a metal
## ball and a pane of glass with a room probe) and a pane of breaking glass. The pond's mirror leaves the hair out: drawing 14,400 hairs a
## second time cost 203 of 617 ms at 640x360 on lavapipe, for a head that is a few pixels in the water. Each effect can be switched:
##   var fx := AllEffects.build(stage, sun, ["character", "fire", "water", "reflections", "glass"])
##   AllEffects.switch(fx, "fire", false)
##   AllEffects.shoot(fx)        # a new pane of glass, hit by a ball's blow; its pieces fall
##   fx.glass_shadows = false     # the next pane's pieces cast no shadows (FastBreakable3D.piece_shadows)
## Put the camera at AllEffects.EYE, looking at AllEffects.AT, with a field of view of 50 degrees.
const Water := preload("../water.gd")
const Fire := preload("../fire.gd")
const Hair := preload("../strands.gd")
const SoftNode := preload("../soft_body.gd")
const Breakable := preload("../breakable.gd")
const Shine := preload("../shine.gd")
const ALL := ["character", "fire", "water", "reflections", "glass"]
const FEW := ["character", "fire", "water"]
const EYE := Vector3(0, 1.25, 2.9)
const AT := Vector3(0, 0.6, -0.8)
const HAIR_LAYER := 1 << 17                      # layer 18: the hair, which the pond's mirror leaves out (cloud batch 59: 203 ms of 617 at 640x360)


static func _mat(c: Color, rough := 0.8) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	return m


static func _put(parent: Node, mesh: Mesh, at: Vector3, m: Material, turn := Vector3.ZERO) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.material_override = m
	n.position = at
	n.rotation = turn
	parent.add_child(n)
	return n


## Builds the scene under `stage`, every effect in `on` switched on and the rest off. Returns what switch() and shoot() need.
static func build(stage: Node3D, sun: DirectionalLight3D, on := ALL) -> Dictionary:
	var fx := {"stage": stage, "on": {}, "nodes": {}}
	sun.look_at_from_position(Vector3(0.6, 0.6, -2.0), Vector3.ZERO)       # a low sun behind the pond: the glittering path
	var ground := StaticBody3D.new()                                       # the shore and its floor, for the pieces of glass
	var shape := CollisionShape3D.new()
	shape.shape = WorldBoundaryShape3D.new()
	ground.add_child(shape)
	stage.add_child(ground)
	var floor_mesh := PlaneMesh.new()
	floor_mesh.size = Vector2(14, 14)
	_put(stage, floor_mesh, Vector3(0, -0.002, 0), _mat(Color(0.5, 0.45, 0.36)))
	var wall := BoxMesh.new()
	wall.size = Vector3(8, 2.6, 0.1)
	_put(stage, wall, Vector3(0, 1.3, -2.4), _mat(Color(0.36, 0.25, 0.17)))
	# the character: a body, a head with hair, a cape of cloth pinned at the shoulders
	var who := Node3D.new()
	who.position = Vector3(0.7, 0, -1.1)
	stage.add_child(who)
	var body := CapsuleMesh.new()
	body.radius = 0.17
	body.height = 1.3
	_put(who, body, Vector3(0, 0.65, 0), _mat(Color(0.25, 0.3, 0.45)))
	var skull := SphereMesh.new()
	skull.radius = 0.1
	skull.height = 0.2
	var head := _put(who, skull, Vector3(0, 1.42, 0), _mat(Color(0.85, 0.65, 0.5)))
	var hair := Hair.new()
	hair.strands = 1200
	hair.hairs_each = 12
	hair.length = 0.3
	hair.points_each = 12
	hair.touch_body = true
	hair.lie = 0.8
	hair.root_tint = Color(0.35, 0.2, 0.1)
	hair.tip_tint = hair.root_tint
	head.add_child(hair)
	hair.layers = HAIR_LAYER
	var cape := SoftNode.new()
	var cloth := PlaneMesh.new()
	cloth.size = Vector2(0.5, 0.8)
	cloth.subdivide_width = 14
	cloth.subdivide_depth = 22
	cape.mesh = cloth
	cape.position = Vector3(0, 0.88, -0.2)
	cape.rotation = Vector3(PI / 2, 0, 0)                                  # upright, the first row of points at the top
	cape.wind = Vector3(0.6, 0, 0.4)
	cape.material_override = _mat(Color(0.6, 0.12, 0.1))
	who.add_child(cape)
	for i in 16:
		cape.set_point_pinned(i, true)
	fx.nodes.character = [who]
	fx.hair = hair
	fx.cape = cape
	# the campfire on the shore
	var fire := Fire.new()
	fire.campfire = true
	fire.cells = 64
	fire.position = Vector3(-0.8, 0.08, -1.2)
	var logs := CylinderMesh.new()
	logs.top_radius = 0.06
	logs.bottom_radius = 0.07
	logs.height = 0.8
	var log_look := fire.logs_look()
	var pile := Node3D.new()
	pile.position = Vector3(-0.8, 0, -1.2)
	stage.add_child(pile)
	for i in 3:
		_put(pile, logs, Vector3(0, 0.07, 0), log_look, Vector3(PI / 2, i * PI / 3, 0))
	stage.add_child(fire)
	fx.nodes.fire = [fire, pile]
	fx.fire = fire
	# the pond with all its light
	var pond := Water.new()
	pond.size = Vector3(3.2, 0.4, 1.8)
	pond.cells = 48
	pond.fill_to = Vector3(1, 0.55, 1)
	pond.position = Vector3(-0.4, 0, 0.45)                                   # in front of the shore
	pond.sun = sun
	pond.caustics = 1.0
	pond.shafts = 1.0
	pond.glitter = 1.0
	pond.stars = 1.0
	pond.mirror_leave_out = HAIR_LAYER
	stage.add_child(pond)
	fx.nodes.water = [pond]
	fx.pond = pond
	# reflections: the pond mirrors the scene; a metal ball and a pane of glass, and a probe for the room drawn once
	var ball_mesh := SphereMesh.new()
	ball_mesh.radius = 0.25
	ball_mesh.height = 0.5
	var ball := _put(stage, ball_mesh, Vector3(1.35, 0.25, -0.7), Shine.metal(Color(0.8, 0.8, 0.8), 0.15))
	var pane_mesh := BoxMesh.new()
	pane_mesh.size = Vector3(1.0, 1.0, 0.02)
	var pane := _put(stage, pane_mesh, Vector3(-1.9, 0.5, -1.1), Shine.glass(), Vector3(0, 0.9, 0))
	var room := Shine.room(stage, Vector3(0, 1.2, -0.6), Vector3(8, 2.8, 4), [fire], [ball, pane])
	fx.nodes.reflections = [ball, pane, room]
	fx.room = room
	fx.panes = []
	fx.glass_shadows = true
	for k in ALL:
		switch(fx, k, k in on)
	return fx


## Switches one effect on or off: hidden and not running, or shown and running.
static func switch(fx: Dictionary, what: String, on: bool) -> void:
	fx.on[what] = on
	if what == "reflections":
		fx.pond.reflect_scene = on
	if what == "glass":
		if not on:
			for p in fx.panes:
				if is_instance_valid(p):
					p.queue_free()
			fx.panes = []
		return
	for n: Node3D in fx.nodes[what]:
		n.visible = on
		n.process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED


## A new pane of breaking glass beside the character, hit at once by a ball's blow; the old pane's pieces are taken away. Nothing if
## the glass is switched off. Returns the pane.
static func shoot(fx: Dictionary) -> Breakable:
	if not fx.on.get("glass", false):
		return null
	for p in fx.panes:
		if is_instance_valid(p):
			p.queue_free()
	var holder := Node3D.new()                                             # the pane and all its pieces, to take away at once
	fx.stage.add_child(holder)
	var b := Breakable.new()
	b.mesh = BoxMesh.new()
	b.mesh.size = Vector3(0.9, 1.1, 0.02)
	b.kind = Breakable.Kind.GLASS
	b.piece_shadows = fx.get("glass_shadows", true)
	b.strength = 150.0
	b.mass = 25.0
	b.freeze = true
	b.position = Vector3(2.0, 0.56, -0.5)
	b.rotation.y = -0.5
	holder.add_child(b)
	b.hit(b.global_position + Vector3(0, 0.1, 0.02), Vector3(0, 0, -900))
	fx.panes = [holder]
	return b
