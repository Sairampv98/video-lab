extends RefCounted
## Makes the material that darkens wet cloth, for what the cloth is made of below it.

const LOOK := preload("wet.gdshader")


## The anime look for wet cloth (cloud batch 44): instead of a soft dark patch over the flat tones, each tone gets one darker
## step with a clear edge, and no shine. For cloth the plugin computes (a SoftBody3D it took over) and for replayed cloth;
## it stays on when the cloth gets wet again later. A look that gives the cloth its flat tones calls
##   load("res://addons/godot_tinynedo/fast/wet.gd").cel(mesh_instance)        # cel(node, false) undoes it
static func cel(node: GeometryInstance3D, on := true) -> void:
	node.set_meta(CEL, on)
	for m: Variant in [node.material_overlay, node.get_meta(SHOWN) if node.has_meta(SHOWN) else null]:   # get_meta(x, null) is an error when x is missing
		if m is ShaderMaterial and (m as ShaderMaterial).shader == LOOK:
			(m as ShaderMaterial).set_shader_parameter("cel", on)

const CEL := &"tinynedo_wet_cel"                  # meta: the cloth is drawn in the anime look
const SHOWN := &"tinynedo_wet"                    # meta: the dark the plugin lays over computed cloth now


static func over(below: Material, darker: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = LOOK
	m.set_shader_parameter("darker", darker)
	if below is BaseMaterial3D:
		m.set_shader_parameter("one_sided", below.cull_mode == BaseMaterial3D.CULL_BACK)
		if below.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED and below.albedo_texture != null:
			m.set_shader_parameter("cut", below.albedo_texture)
			m.set_shader_parameter("cut_place", Vector4(below.uv1_scale.x, below.uv1_scale.y, below.uv1_offset.x, below.uv1_offset.y))
			if below.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR:
				m.set_shader_parameter("cut_at", below.alpha_scissor_threshold)
	elif below is ShaderMaterial and below.shader != null:
		m.set_shader_parameter("one_sided", not "cull_disabled" in below.shader.code)
	return m
