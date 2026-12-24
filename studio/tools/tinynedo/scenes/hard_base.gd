extends SceneTree
# shared by the hard scenes: load a GLB, light, camera, pictures, timing
var stage := Node3D.new()
var cam := Camera3D.new()
func load_glb(f: String) -> Node3D:
	var d := GLTFDocument.new(); var st := GLTFState.new()
	if d.append_from_file(f, st) != OK: print("cannot read ", f); return null
	return d.generate_scene(st)
func set_stage() -> void:
	root.add_child(stage); stage.add_child(cam)
	var sun := DirectionalLight3D.new(); sun.rotation = Vector3(-0.8, 0.7, 0); sun.shadow_enabled = true; stage.add_child(sun)
	var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(0.55, 0.6, 0.66)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color.WHITE; e.ambient_light_energy = 0.45; we.environment = e; stage.add_child(we)
	var fl := MeshInstance3D.new(); fl.mesh = PlaneMesh.new(); fl.mesh.size = Vector2(8, 8); var m := StandardMaterial3D.new(); m.albedo_color = Color(0.45, 0.43, 0.4); fl.material_override = m; stage.add_child(fl)
	var b := StaticBody3D.new(); var c := CollisionShape3D.new(); c.shape = WorldBoundaryShape3D.new(); b.add_child(c); stage.add_child(b)
func shot() -> Image:
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()
func sheet(all: Array, cols: int, to: String) -> void:
	var w: int = all[0].get_width(); var h: int = all[0].get_height()
	var o := Image.create(w * cols, h * ceili(all.size() / float(cols)), false, all[0].get_format())
	for k in all.size(): o.blit_rect(all[k], Rect2i(0, 0, w, h), Vector2i(k % cols * w, k / cols * h))
	o.save_png(to)
