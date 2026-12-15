class_name XpbdSheet
extends RefCounted
## A rectangular sheet (paper, card, cloth, rubber, rigid plate) simulated with XPBD on the CPU.
## Small steps: several substeps per frame, one constraint pass per substep (Macklin et al. 2019,
## "Small Steps in Physics Simulation"). Own code for the studio; tinyNeDO was read only as an idea reference.
##
## Determinism: no threads, no random numbers (gusts are sines of time and position), a fixed constraint order and a
## fixed step. The same inputs give bit-identical results on the same Godot build, so a bake replays exactly under
## Movie Maker's --fixed-fps.
##
## Coordinates: the sheet lives in its parent node's space (Godot, Y up). The rest sheet lies in the X-Z plane at
## height `y`, from `origin` across `size` (x along X, z along Z).

var nx := 0
var nz := 0
var n := 0
var x := PackedVector3Array()        # positions
var p := PackedVector3Array()        # positions at the start of the substep
var v := PackedVector3Array()        # velocities
var w := PackedFloat32Array()        # inverse masses (0 = pinned)
var m0 := PackedFloat32Array()       # particle masses before pinning (shape matching weights)
var rest := PackedVector3Array()
var nrm := PackedVector3Array()
var uv := PackedVector2Array()
var tri := PackedInt32Array()
var ci := PackedInt32Array()         # constraint particle pairs, rest lengths, compliance
var cj := PackedInt32Array()
var cl := PackedFloat32Array()
var ca := PackedFloat32Array()
var ba := PackedInt32Array()         # bending triplets along grid lines (a, b, c): b is pulled toward the
var bb := PackedInt32Array()         # middle of a and c (Kelager et al. 2010). Unlike skip-one distance springs,
var bc := PackedInt32Array()         # this resists small bends too, so stiff presets (card) really stay flat.
var br := PackedFloat32Array()       # rest offset |b - (a + c) / 2|
var bal := PackedFloat32Array()      # compliance
var preset := {}
var gravity := Vector3(0, -9.81, 0)
var wind := Vector3.ZERO
var gust := 0.0                       # 0..1: wind strength varies by this fraction
var gust_hz := 0.6
var floors: Array = []                # [{y, x0, x1, z0, z1}] horizontal contact rectangles (parent space)
var handles: Array = []               # [{idx: PackedInt32Array, offs: PackedVector3Array, target: Callable, t0, t1, compliance}]
var impulses: Array = []              # [{t, at: Vector3, radius, dv: Vector3}]
var time := 0.0
var substeps := 8
var half_thickness := 0.0003
var _sm_q := PackedVector3Array()     # shape matching: rest offsets from the rest centre of mass
var _sm_rot := Quaternion.IDENTITY
var _mass_total := 0.0
var _done_impulses := {}


func build(size: Vector2, origin: Vector3, cells_x: int, cells_z: int, preset_d: Dictionary) -> void:
	preset = preset_d
	substeps = int(preset.get("substeps", 8))
	nx = cells_x + 1
	nz = cells_z + 1
	n = nx * nz
	x.resize(n); p.resize(n); v.resize(n); w.resize(n); m0.resize(n); rest.resize(n); nrm.resize(n); uv.resize(n)
	var cell_area := (size.x / cells_x) * (size.y / cells_z)
	var m_full := float(preset["density"]) * cell_area
	_mass_total = 0.0
	for k in nz:
		for i in nx:
			var id := k * nx + i
			var pos := origin + Vector3(size.x * i / cells_x, 0.0, size.y * k / cells_z)
			x[id] = pos; p[id] = pos; rest[id] = pos; v[id] = Vector3.ZERO
			nrm[id] = Vector3.UP
			uv[id] = Vector2(float(i) / cells_x, float(k) / cells_z)
			var share := (0.5 if i == 0 or i == nx - 1 else 1.0) * (0.5 if k == 0 or k == nz - 1 else 1.0)
			w[id] = 1.0 / (m_full * share)
			m0[id] = m_full * share
			_mass_total += m_full * share
	tri.clear()
	for k in nz - 1:
		for i in nx - 1:
			var a := k * nx + i
			tri.append_array([a, a + 1, a + nx, a + 1, a + nx + 1, a + nx])   # clockwise seen from +Y: Godot front faces
	ci.clear(); cj.clear(); cl.clear(); ca.clear()
	ba.clear(); bb.clear(); bc.clear(); br.clear(); bal.clear()
	var st := float(preset["stretch"])
	var sh := float(preset["shear"])
	var be := float(preset["bend"])
	for k in nz:
		for i in nx:
			var a := k * nx + i
			if i + 1 < nx: _add(a, a + 1, st)
			if k + 1 < nz: _add(a, a + nx, st)
			if i + 1 < nx and k + 1 < nz:
				_add(a, a + nx + 1, sh)
				_add(a + 1, a + nx, sh)
			if i + 2 < nx: _add_bend(a, a + 1, a + 2, be)
			if k + 2 < nz: _add_bend(a, a + nx, a + 2 * nx, be)
	_reset_shape_match()


func _add(a: int, b: int, compliance: float) -> void:
	ci.append(a); cj.append(b); cl.append(rest[a].distance_to(rest[b])); ca.append(compliance)


func _add_bend(a: int, b: int, c: int, compliance: float) -> void:
	ba.append(a); bb.append(b); bc.append(c); bal.append(compliance)
	br.append((rest[b] - (rest[a] + rest[c]) * 0.5).length())


func pin(ids: PackedInt32Array) -> void:
	for id in ids:
		w[id] = 0.0


func column(i: int) -> PackedInt32Array:
	var r := PackedInt32Array()
	for k in nz:
		r.append(k * nx + i)
	return r


func _reset_shape_match() -> void:
	_sm_q.resize(n)
	var c := _centre(rest)
	for id in n:
		_sm_q[id] = rest[id] - c
	_sm_rot = Quaternion.IDENTITY


func _centre(arr: PackedVector3Array) -> Vector3:
	var c := Vector3.ZERO
	var msum := 0.0
	for id in n:
		var m := m0[id] * (1e4 if w[id] == 0.0 else 1.0)   # pinned points weigh as if immovable
		c += arr[id] * m
		msum += m
	return c / msum


## Advance one frame of length dt (split into substeps).
func step(dt: float) -> void:
	var h := dt / substeps
	for s in substeps:
		_substep(h)
		time += h


func _wind_at(pos: Vector3) -> Vector3:
	if wind == Vector3.ZERO:
		return wind
	var g := 1.0 + gust * sin(TAU * gust_hz * time + pos.x * 3.1 + pos.z * 1.7)
	return wind * g


func _normals() -> void:
	for k in nz:
		for i in nx:
			var id := k * nx + i
			var l := id - 1 if i > 0 else id
			var r := id + 1 if i < nx - 1 else id
			var u := id - nx if k > 0 else id
			var d := id + nx if k < nz - 1 else id
			var nn := (x[d] - x[u]).cross(x[r] - x[l])
			nrm[id] = nn.normalized() if nn.length_squared() > 1e-20 else Vector3.UP


func _substep(h: float) -> void:
	var aero := float(preset["aero"])
	var aero_t := float(preset["aero_tangent"])
	var inv_density := 1.0 / float(preset["density"])
	var damp := clampf(1.0 - float(preset["damping"]) * h, 0.0, 1.0)
	_normals()
	# impulses (once each, at the first substep at or after their time)
	for k in impulses.size():
		var im: Dictionary = impulses[k]
		if not _done_impulses.has(k) and time >= float(im["t"]):
			_done_impulses[k] = true
			var r := float(im["radius"])
			for id in n:
				if w[id] > 0.0:
					var dist := x[id].distance_to(im["at"])
					if dist < r:
						v[id] += (im["dv"] as Vector3) * (1.0 - dist / r)
	# external forces and prediction
	for id in n:
		p[id] = x[id]
		if w[id] == 0.0:
			continue
		var vel := v[id] + gravity * h
		if aero > 0.0:
			var vr := vel - _wind_at(x[id])
			var nn := nrm[id]
			var vn := vr.dot(nn)
			var vt := vr - nn * vn
			# quadratic drag across the sheet, linear along it; capped so one substep never reverses the motion
			var an := -aero * absf(vn) * vn * inv_density * h
			if absf(an) > absf(vn): an = -vn
			vel += nn * an - vt * minf(1.0, aero_t * inv_density * h)
		v[id] = vel * damp
		x[id] = x[id] + v[id] * h
	var h2 := h * h
	# distance constraints (stretch, shear, bend), fixed order
	for c in ci.size():
		var a := ci[c]
		var b := cj[c]
		var wa := w[a]
		var wb := w[b]
		var ws := wa + wb
		if ws == 0.0:
			continue
		var d := x[a] - x[b]
		var len := d.length()
		if len < 1e-12:
			continue
		var cval := len - cl[c]
		var dl := -cval / (ws + ca[c] / h2)
		var corr := d * (dl / len)
		x[a] = x[a] + corr * wa
		x[b] = x[b] - corr * wb
	# bending triplets
	for c in ba.size():
		var ia := ba[c]
		var ib := bb[c]
		var ic := bc[c]
		var wa := w[ia]
		var wb := w[ib]
		var wc := w[ic]
		var dv := x[ib] - (x[ia] + x[ic]) * 0.5
		var dl := dv.length()
		if dl < 1e-12:
			continue
		var cval := dl - br[c]
		var den := wb + 0.25 * (wa + wc) + bal[c] / h2
		if den == 0.0:
			continue
		var nn := dv / dl
		var lam := -cval / den
		x[ib] = x[ib] + nn * (wb * lam)
		x[ia] = x[ia] - nn * (0.5 * wa * lam)
		x[ic] = x[ic] - nn * (0.5 * wc * lam)
	# handles: soft attachments to animated targets
	for hd in handles:
		if time < float(hd["t0"]) or time > float(hd["t1"]):
			continue
		var tgt: Callable = hd["target"]
		var ids: PackedInt32Array = hd["idx"]
		var offs: PackedVector3Array = hd["offs"]
		var alpha := float(hd["compliance"]) / h2
		for k in ids.size():
			var id := ids[k]
			if w[id] == 0.0:
				continue
			var goal: Vector3 = tgt.call(time, offs[k])
			var dd := x[id] - goal
			x[id] = x[id] - dd * (w[id] / (w[id] + alpha))
	# rigid plates: pull toward the best-fit rigid pose
	var smk := float(preset["shape_match"])
	if smk > 0.0:
		_shape_match(smk)
	# floors
	var fr := float(preset["friction"])
	for fl in floors:
		var fy := float(fl["y"]) + half_thickness
		for id in n:
			if w[id] == 0.0:
				continue
			var q := x[id]
			if q.y < fy and q.x >= float(fl["x0"]) and q.x <= float(fl["x1"]) and q.z >= float(fl["z0"]) and q.z <= float(fl["z1"]):
				var pen := fy - q.y
				q.y = fy
				# friction: cancel tangential travel in this substep, up to friction x penetration
				var tx := q.x - p[id].x
				var tz := q.z - p[id].z
				var tl := sqrt(tx * tx + tz * tz)
				if tl > 1e-12:
					var cut := minf(1.0, fr * pen / tl)
					q.x -= tx * cut
					q.z -= tz * cut
				x[id] = q
	# velocities
	var rest_c := float(preset["restitution"])
	for id in n:
		if w[id] == 0.0:
			v[id] = Vector3.ZERO
			continue
		var nv := (x[id] - p[id]) / h
		if rest_c > 0.0 and v[id].y < -0.2 and nv.y >= 0.0 and absf(nv.y) < 1e-6 + absf(v[id].y):
			# it touched a floor this substep: bounce
			for fl in floors:
				if absf(x[id].y - (float(fl["y"]) + half_thickness)) < 1e-6:
					nv.y = -v[id].y * rest_c
					break
		v[id] = nv


func _shape_match(k: float) -> void:
	var c := _centre(x)
	var ax := Vector3.ZERO
	var ay := Vector3.ZERO
	var az := Vector3.ZERO
	for id in n:
		var d := (x[id] - c) * (m0[id] * (1e4 if w[id] == 0.0 else 1.0))
		var q := _sm_q[id]
		ax += d * q.x; ay += d * q.y; az += d * q.z
	# rotation extraction (Mueller et al. 2016): iterate toward the rotation closest to A
	var q := _sm_rot
	for it in 12:
		var b := Basis(q)
		var den := absf(b.x.dot(ax) + b.y.dot(ay) + b.z.dot(az)) + 1e-9
		var om := (b.x.cross(ax) + b.y.cross(ay) + b.z.cross(az)) / den
		var ang := om.length()
		if ang < 1e-9:
			break
		q = (Quaternion(om / ang, ang) * q).normalized()
	_sm_rot = q
	for id in n:
		if w[id] == 0.0:
			continue
		var goal := c + q * _sm_q[id]
		x[id] = x[id] + (goal - x[id]) * k


## Current state as mesh arrays (positions, normals, UVs, indices), for an ArrayMesh.
func mesh_arrays() -> Array:
	_normals()
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = x.duplicate()
	arr[Mesh.ARRAY_NORMAL] = nrm.duplicate()
	arr[Mesh.ARRAY_TEX_UV] = uv.duplicate()
	arr[Mesh.ARRAY_INDEX] = tri.duplicate()
	return arr


func state_hash() -> String:
	return _hash_bytes(x.to_byte_array())


static func _hash_bytes(b: PackedByteArray) -> String:
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(b)
	return ctx.finish().hex_encode().substr(0, 16)
