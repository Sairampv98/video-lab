extends RefCounted
## Makes the material that darkens wet cloth, for what the cloth is made of below it.

const LOOK := preload("wet.gdshader")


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
