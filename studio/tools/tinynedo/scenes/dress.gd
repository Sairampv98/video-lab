extends RefCounted
# Makes clothes for a skinned person at rest, with bones and weights from the nearest skin. And measures how cloth lies.
const Parts := preload("res://addons/godot_tinynedo/fast/parts.gd")
const Pose := preload("res://addons/godot_tinynedo/fast/pose.gd")
var body: MeshInstance3D
var topo: Dictionary
var rows: PackedFloat32Array
var grid := {}
func _init(b: MeshInstance3D) -> void:
	body = b; topo = Parts.of_mesh(b.mesh)
	rows = Pose.new(b).skin_rows(topo, PackedInt32Array(range(topo.points.size())))
	for i in topo.points.size():
		var k := Vector3i((topo.points[i] / 0.03).floor())
		if not grid.has(k): grid[k] = PackedInt32Array()
		grid[k].append(i)
func near(p: Vector3) -> int:
	var c := Vector3i((p / 0.03).floor()); var best := -1; var far := INF
	for r in range(0, 14):
		for x in range(-r, r + 1):
			for y in range(-r, r + 1):
				for z in range(-r, r + 1):
					if maxi(absi(x), maxi(absi(y), absi(z))) != r: continue
					for i in grid.get(c + Vector3i(x, y, z), PackedInt32Array()):
						var d := p.distance_squared_to(topo.points[i])
						if d < far: far = d; best = i
		if best >= 0 and sqrt(far) < 0.03 * r: break
	return best
# how wide the body is around `axis_at` at one height, in some directions, only points that `keep` accepts
func girth(y: float, segs: int, keep: Callable, thick := 0.02) -> PackedFloat32Array:
	var r := PackedFloat32Array(); r.resize(segs)
	for p: Vector3 in topo.points:
		if absf(p.y - y) < thick and keep.call(p):
			var a := fposmod(atan2(p.z, p.x) / TAU, 1.0) * segs
			for k in [int(a) % segs, (int(a) + 1) % segs, (int(a) + segs - 1) % segs]: r[k] = maxf(r[k], Vector2(p.x, p.z).length())
	return r
func garment(points: PackedVector3Array, wide: int, closed: bool, colour: Color, owner: Node, pinned: Callable, centres := PackedVector3Array()) -> SoftBody3D:
	var high := points.size() / wide; var index := PackedInt32Array(); var uv := PackedVector2Array(); var bones := PackedInt32Array(); var weights := PackedFloat32Array(); var normals := PackedVector3Array()
	for r in high - 1:
		for c in (wide if closed else wide - 1):
			var a := r * wide + c; var b := r * wide + (c + 1) % wide
			index.append_array([a, b, a + wide, b, b + wide, a + wide])
	for i in points.size():
		uv.append(Vector2(i % wide / float(wide), i / wide / float(high))); normals.append(Vector3.UP)
		var n := near(points[i] if centres.is_empty() else centres[i]) * 20
		var best := range(8); best.sort_custom(func(a, b): return rows[n + 12 + a] > rows[n + 12 + b])
		var sum := 0.0
		for x in 4: sum += rows[n + 12 + best[x]]
		for x in 4: bones.append(int(rows[n + 4 + best[x]])); weights.append(rows[n + 12 + best[x]] / sum)
	var arr := []; arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = points; arr[Mesh.ARRAY_NORMAL] = normals; arr[Mesh.ARRAY_TEX_UV] = uv; arr[Mesh.ARRAY_INDEX] = index; arr[Mesh.ARRAY_BONES] = bones; arr[Mesh.ARRAY_WEIGHTS] = weights
	var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	var s = load("res://addons/godot_tinynedo/soft_body.gd").new()
	s.mesh = m; s.skin = body.skin
	var mat := StandardMaterial3D.new(); mat.albedo_color = colour; mat.cull_mode = BaseMaterial3D.CULL_DISABLED; mat.roughness = 0.8; s.material_override = mat
	owner.add_child(s); s.skeleton = s.get_path_to(body.get_node(body.skeleton))
	for i in points.size(): if pinned.call(i): s.set_point_pinned(i, true)
	return s
static func signed(points: PackedVector3Array, at: PackedVector3Array, tris: PackedInt32Array, reach: float, step := 1) -> PackedFloat32Array:
	# distance of every point to the nearest triangle, negative behind it; INF further than reach
	var cells := {}
	for t in tris.size() / 3:
		var c := Vector3i(((at[tris[t * 3]] + at[tris[t * 3 + 1]] + at[tris[t * 3 + 2]]) / 3.0 / reach).floor())
		if not cells.has(c): cells[c] = PackedInt32Array()
		cells[c].append(t)
	var out := PackedFloat32Array()
	for i in range(0, points.size(), step):
		var p := points[i]; var c := Vector3i((p / reach).floor()); var best := INF; var sg := 1.0
		for x in range(-1, 2):
			for y in range(-1, 2):
				for z in range(-1, 2):
					for t in cells.get(c + Vector3i(x, y, z), PackedInt32Array()):
						var a := at[tris[t * 3]]; var b := at[tris[t * 3 + 1]]; var d := at[tris[t * 3 + 2]]
						if minf(p.distance_squared_to(a), minf(p.distance_squared_to(b), p.distance_squared_to(d))) > (sqrt(best) + 0.05) ** 2 and best < INF: continue
						var q := closest(p, a, b, d); var l := p.distance_squared_to(q)
						if l < best: best = l; sg = signf((p - a).dot((d - a).cross(b - a)))
		out.append(INF if best == INF else sqrt(best) * (sg if sg != 0.0 else 1.0))
	return out
static func closest(p: Vector3, a: Vector3, b: Vector3, c: Vector3) -> Vector3:
	var ab := b - a; var ac := c - a; var ap := p - a; var d1 := ab.dot(ap); var d2 := ac.dot(ap)
	if d1 <= 0 and d2 <= 0: return a
	var bp := p - b; var d3 := ab.dot(bp); var d4 := ac.dot(bp)
	if d3 >= 0 and d4 <= d3: return b
	var vc := d1 * d4 - d3 * d2
	if vc <= 0 and d1 >= 0 and d3 <= 0: return a + ab * (d1 / maxf(d1 - d3, 1e-12))
	var cp := p - c; var d5 := ab.dot(cp); var d6 := ac.dot(cp)
	if d6 >= 0 and d5 <= d6: return c
	var vb := d5 * d2 - d1 * d6
	if vb <= 0 and d2 >= 0 and d6 <= 0: return a + ac * (d2 / maxf(d2 - d6, 1e-12))
	var va := d3 * d6 - d5 * d4
	if va <= 0 and d4 - d3 >= 0 and d5 - d6 >= 0: return b + (c - b) * ((d4 - d3) / maxf(d4 - d3 + d5 - d6, 1e-12))
	var s := 1.0 / (va + vb + vc)
	return a + ab * (vb * s) + ac * (vc * s)
