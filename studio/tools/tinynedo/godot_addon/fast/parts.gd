extends RefCounted
## What world.gd needs to know about a mesh or a shape and can work out before anything moves.

@warning_ignore_start("integer_division")      # meant: counts and indices

const MOST_COLOURS := 24
const FEW := 32                                # constraints of one colour that are not worth a dispatch of their own

static var _known := {}                        # mesh -> what topology() gave; worked out once for many of a kind


## Points that share a place are one. Indices and colours of the constraints, and which triangles each point is in:
## the same for every size of the mesh. {of, points, tris, faces_from, faces, colours: [[links, kinds]], serial: [links, kinds]}
static func of_mesh(mesh: Mesh, cloth := true) -> Dictionary:     # not cloth: without what only a mesh that is cloth itself needs, most of the time it takes
	if _known.has(mesh) and _known[mesh].same == _mark(mesh):
		if cloth and not _known[mesh].has("edges"):
			_faces(_known[mesh])
			_links(_known[mesh])
		return _known[mesh]
	var points := PackedVector3Array()
	var of := PackedInt32Array()
	var tris := PackedInt32Array()
	var seen := {}
	for s in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(s)
		var base := of.size()
		for p: Vector3 in arrays[Mesh.ARRAY_VERTEX]:
			var i: int = seen.get(p, -1)
			if i < 0:
				i = points.size()
				seen[p] = i
				points.append(p)
			of.append(i)
		if mesh is ArrayMesh and mesh.surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES:
			continue
		var index = arrays[Mesh.ARRAY_INDEX]
		if index == null or index.is_empty():
			index = PackedInt32Array(range(arrays[Mesh.ARRAY_VERTEX].size()))
		for t in index.size() / 3:
			var a := of[base + index[t * 3]]
			var b := of[base + index[t * 3 + 1]]
			var c := of[base + index[t * 3 + 2]]
			if a != b and b != c and a != c:
				tris.append(a)
				tris.append(b)
				tris.append(c)
	var out := {"same": _mark(mesh), "of": of, "points": points, "tris": tris}
	if cloth:
		_faces(out)
		_links(out)
	if _known.size() > 64:
		_known.clear()
	_known[mesh] = out
	return out


static func _mark(mesh: Mesh) -> Array:
	return [mesh.get_surface_count(), mesh.get_aabb(), mesh.surface_get_array_len(0) if mesh is ArrayMesh and mesh.get_surface_count() > 0 else 0]


static func _faces(out: Dictionary) -> void:
	var n: int = out.points.size()
	var tris: PackedInt32Array = out.tris
	var from := PackedInt32Array()
	from.resize(n + 1)
	for i in tris:
		from[i + 1] += 1
	for i in n:
		from[i + 1] += from[i]
	var at := from.duplicate()
	var faces := PackedInt32Array()
	faces.resize(tris.size())
	for k in tris.size():
		var i := tris[k]
		faces[at[i]] = k / 3
		at[i] += 1
	out["faces_from"] = from
	out["faces"] = faces


## Every edge, and across every edge the two points opposite to it: the other diagonal of a square, or what resists bending.
## No two constraints of a colour share a point, so all of a colour can be solved at once.
static func _links(out: Dictionary) -> void:
	var points: PackedVector3Array = out.points
	var tris: PackedInt32Array = out.tris
	var opposite := {}
	var pairs := PackedInt32Array()
	var across := PackedInt32Array()
	var kinds := PackedFloat32Array()
	for t in tris.size() / 3:
		for k in 3:
			var i := tris[t * 3 + k]
			var j := tris[t * 3 + (k + 1) % 3]
			var o := tris[t * 3 + (k + 2) % 3]
			var key := (i << 32) | j if i < j else (j << 32) | i
			var p: int = opposite.get(key, -1)
			if p == -1:
				opposite[key] = o
				pairs.append(i)
				pairs.append(j)
			elif p >= 0:
				if p != o:
					across.append(p)
					across.append(o)
					kinds.append(1.0 if points[p].distance_to(points[o]) <= 1.3 * points[i].distance_to(points[j]) else 2.0)
				opposite[key] = -2
	var edges := pairs.size() / 2
	var all := PackedFloat32Array()
	all.resize(edges)
	all.append_array(kinds)
	pairs.append_array(across)
	out["edges"] = edges
	var used := PackedInt64Array()
	used.resize(points.size())
	var links: Array[PackedInt32Array] = []
	var kind: Array[PackedFloat32Array] = []
	var rest := PackedInt32Array()
	var rest_kind := PackedFloat32Array()
	for e in all.size():
		var i := pairs[e * 2]
		var j := pairs[e * 2 + 1]
		var taken := used[i] | used[j]
		var c := 0
		while c < MOST_COLOURS and taken & (1 << c):
			c += 1
		if c == MOST_COLOURS:
			rest.append(i)
			rest.append(j)
			rest_kind.append(all[e])
			continue
		used[i] |= 1 << c
		used[j] |= 1 << c
		if c == links.size():
			links.append(PackedInt32Array())
			kind.append(PackedFloat32Array())
		links[c].append(i)
		links[c].append(j)
		kind[c].append(all[e])
	var colours := []
	for c in links.size():
		if kind[c].size() < FEW:
			rest.append_array(links[c])
			rest_kind.append_array(kind[c])
		else:
			colours.append([links[c], kind[c]])
	out["colours"] = colours
	out["serial"] = [rest, rest_kind]


## Lengths of those constraints for a body whose points lie at `at`, with the kinds between them, as the solver takes them.
static func lengths(links: PackedInt32Array, kinds: PackedFloat32Array, at: PackedVector3Array) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	out.resize(kinds.size() * 2)
	for e in kinds.size():
		out[e * 2] = at[links[e * 2]].distance_to(at[links[e * 2 + 1]])
		out[e * 2 + 1] = kinds[e]
	return out


## What each point weighs in a body of `mass` kg: by the area around it, so an even cloth falls evenly. No point is lighter than
## a seventh of the mean, or the solver would need far more steps.
## `heavy` says for each point how much heavier its cloth is than elsewhere; `mass` stays the weight of all of it.
static func inverse_masses(topo: Dictionary, at: PackedVector3Array, mass: float, heavy := PackedFloat32Array()) -> PackedFloat32Array:
	var share := PackedFloat32Array()
	share.resize(at.size())
	for t in topo.tris.size() / 3:
		var a: Vector3 = at[topo.tris[t * 3]]
		var area := (at[topo.tris[t * 3 + 1]] - a).cross(at[topo.tris[t * 3 + 2]] - a).length()
		for k in 3:
			share[topo.tris[t * 3 + k]] += area
	for i in heavy.size():
		share[i] *= heavy[i]
	var sum := 0.0
	for s in share:
		sum += s
	var least := 0.15 * sum / maxi(share.size(), 1)
	sum = 0.0
	for i in share.size():
		share[i] = maxf(share[i], maxf(least, 1e-12))
		sum += share[i]
	for i in share.size():
		share[i] = sum / (share[i] * maxf(mass, 1.0e-4))
	return share


static func mean_edge(tris: PackedInt32Array, at: PackedVector3Array) -> float:
	var sum := 0.0
	var step := maxi(1, tris.size() / 3 / 500)
	var many := 0
	for t in range(0, tris.size() / 3, step):
		sum += at[tris[t * 3]].distance_to(at[tris[t * 3 + 1]]) + at[tris[t * 3 + 1]].distance_to(at[tris[t * 3 + 2]])
		many += 2
	return sum / maxi(many, 1)


## The `r` for entries() at which nine of ten triangles stay in one piece.
static func reaches(tris: PackedInt32Array, at: PackedVector3Array) -> float:
	var all := PackedFloat32Array()
	for t in range(0, tris.size() / 3, maxi(1, tris.size() / 3 / 500)):
		all.append(0.6001 * _longest(at[tris[t * 3]], at[tris[t * 3 + 1]], at[tris[t * 3 + 2]]))
	all.sort()
	return all[all.size() * 9 / 10] if all.size() > 0 else 0.0


static func _longest(a: Vector3, b: Vector3, c: Vector3) -> float:
	return sqrt(maxf(a.distance_squared_to(b), maxf(b.distance_squared_to(c), c.distance_squared_to(a))))


## Places on the triangles, so that no point of one is further than `r` from one of its places: what the grid looks for.
static func entries(tris: PackedInt32Array, at: PackedVector3Array, r: float, first: int) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for t in tris.size() / 3:
		var a := at[tris[t * 3]]
		var b := at[tris[t * 3 + 1]]
		var c := at[tris[t * 3 + 2]]
		var long := _longest(a, b, c)
		var m := clampi(ceili(long * 0.6 / r), 1, 40)
		if m == 1:
			out.append(first + t)
			out.append(0.33333334)
			out.append(0.33333334)
			out.append(0.0)
			continue
		for i in m:
			for j in m - i:
				for up in (2 if j < m - i - 1 else 1):
					var d := 0.33333334 if up == 0 else 0.6666667
					out.append_array([first + t, (i + d) / m, (j + d) / m, 0.0])
	return out


## The planes around a convex shape, by adding one point after the other.
static func hull(all: PackedVector3Array) -> Array[Plane]:
	var p := PackedVector3Array()
	for x in all:
		if not p.has(x):
			p.append(x)
	var out: Array[Plane] = []
	if p.size() < 4:
		return out
	var middle := Vector3.ZERO
	var size := 0.0
	for x in p:
		middle += x / p.size()
	for x in p:
		size = maxf(size, x.distance_to(middle))
	var eps := size * 1.0e-5
	var i1 := 0
	for i in p.size():
		if p[i].distance_to(p[0]) > p[i1].distance_to(p[0]):
			i1 = i
	var i2 := 0
	var line := (p[i1] - p[0]).normalized()
	for i in p.size():
		if (p[i] - p[0]).cross(line).length() > (p[i2] - p[0]).cross(line).length():
			i2 = i
	var flat := Plane((p[i1] - p[0]).cross(p[i2] - p[0]).normalized(), p[0])
	var i3 := 0
	for i in p.size():
		if absf(flat.distance_to(p[i])) > absf(flat.distance_to(p[i3])):
			i3 = i
	if absf(flat.distance_to(p[i3])) < eps:
		return out
	var inside := (p[0] + p[i1] + p[i2] + p[i3]) / 4.0
	var faces := []
	for three in [[0, i1, i2], [0, i1, i3], [0, i2, i3], [i1, i2, i3]]:
		faces.append(_face(p, three[0], three[1], three[2], inside))
	for i in p.size():
		var rim := {}
		var keep := []
		for f in faces:
			if f[3].distance_to(p[i]) > eps:
				for k in 3:
					var back := Vector2i(f[(k + 1) % 3], f[k])
					if rim.has(back):
						rim.erase(back)
					else:
						rim[Vector2i(f[k], f[(k + 1) % 3])] = true
			else:
				keep.append(f)
		if keep.size() < faces.size():
			faces = keep
			for e: Vector2i in rim:
				faces.append(_face(p, e.x, e.y, i, inside))
	for f in faces:
		var same := false
		for q in out:
			same = same or (q.normal.dot(f[3].normal) > 0.99999 and absf(q.d - f[3].d) < 10.0 * eps)
		if not same:
			out.append(f[3])
	return out


## Those of the points that are corners of the convex shape with these planes.
static func corners(all: PackedVector3Array, planes: Array[Plane]) -> PackedVector3Array:
	var out := PackedVector3Array()
	var size := AABB(all[0], Vector3.ZERO) if all.size() > 0 else AABB()
	for p in all:
		size = size.expand(p)
	for p in all:
		var on := 0
		for q in planes:
			on += int(absf(q.distance_to(p)) < 1.0e-4 * size.size.length())
		if on >= 3 and not out.has(p):
			out.append(p)
	return out


static func _face(p: PackedVector3Array, a: int, b: int, c: int, inside: Vector3) -> Array:
	var n := (p[b] - p[a]).cross(p[c] - p[a]).normalized()
	var plane := Plane(n, n.dot(p[a]))
	if plane.distance_to(inside) > 0.0:
		return [a, c, b, Plane(-n, -n.dot(p[a]))]
	return [a, b, c, plane]


## The triangles of a level, found by place. {tris, cells: cell -> which, size}
static func level(faces: PackedVector3Array) -> Dictionary:
	var size := 0.0
	for t in faces.size() / 3:
		size += (faces[t * 3] - faces[t * 3 + 1]).length()
	size = clampf(2.0 * size / maxi(1, faces.size() / 3), 0.25, 8.0)
	var cells := {}
	var large := PackedInt32Array()
	for t in faces.size() / 3:
		var low := (faces[t * 3].min(faces[t * 3 + 1]).min(faces[t * 3 + 2]) / size).floor()
		var high := (faces[t * 3].max(faces[t * 3 + 1]).max(faces[t * 3 + 2]) / size).floor()
		var many := (high - low) + Vector3.ONE
		if many.x * many.y * many.z > 64.0:
			large.append(t)
			continue
		for x in range(int(low.x), int(high.x) + 1):
			for y in range(int(low.y), int(high.y) + 1):
				for z in range(int(low.z), int(high.z) + 1):
					var key := Vector3i(x, y, z)
					if not cells.has(key):
						cells[key] = PackedInt32Array()
					cells[key].append(t)
	return {"tris": faces, "cells": cells, "size": size, "large": large}


static func level_near(l: Dictionary, box: AABB, most: int) -> PackedInt32Array:
	var got := {}
	var low: Vector3 = (box.position / l.size).floor()
	var high: Vector3 = (box.end / l.size).floor()
	var some: Array = [l.large]
	if ((high - low) + Vector3.ONE).x * ((high - low) + Vector3.ONE).y * ((high - low) + Vector3.ONE).z > l.cells.size():
		some.append_array(l.cells.values())
	else:
		for x in range(int(low.x), int(high.x) + 1):
			for y in range(int(low.y), int(high.y) + 1):
				for z in range(int(low.z), int(high.z) + 1):
					some.append(l.cells.get(Vector3i(x, y, z), PackedInt32Array()))
	for list: PackedInt32Array in some:
		for t in list:
			if not got.has(t):
				var a: Vector3 = l.tris[t * 3]
				var b: Vector3 = l.tris[t * 3 + 1]
				var c: Vector3 = l.tris[t * 3 + 2]
				got[t] = AABB(a, Vector3.ZERO).expand(b).expand(c).grow(0.001).intersects(box)
	var out := PackedInt32Array()
	for t: int in got:
		if got[t] and out.size() < most:
			out.append(t)
	return out


## The wind at a moment. Its gusts never repeat within a shot, and are the same every time.
static func gusty(wind: Vector3, gusts: float, t: float) -> Vector3:
	if gusts <= 0.0 or wind == Vector3.ZERO:
		return wind
	var side := wind.cross(Vector3.UP).normalized() if absf(wind.normalized().y) < 0.9 else Vector3.RIGHT
	var strong := sin(t * 4.1) + 0.5 * sin(t * 9.7 + 1.0)
	var aside := sin(t * 7.9 + 2.0) + 0.5 * sin(t * 13.3)
	return wind * (1.0 + 0.6 * gusts * strong) + (side * aside + Vector3.UP * 0.25 * sin(t * 6.7)) * (gusts * wind.length())


## A coarser copy of a body, good enough to lie on: of all points in a cube of this size one is left. [points, triangles]
static func coarse(topo: Dictionary, size: float, scale: float) -> Array:
	var step := size / maxf(scale, 1e-6)
	var cells := {}
	var to := PackedInt32Array()
	to.resize(topo.points.size())
	var only := PackedInt32Array()
	for i in topo.points.size():
		var key := Vector3i((topo.points[i] / step).round())
		if not cells.has(key):
			cells[key] = only.size()
			only.append(i)
		elif topo.points[i].distance_squared_to(Vector3(key) * step) < topo.points[only[cells[key]]].distance_squared_to(Vector3(key) * step):
			only[cells[key]] = i
		to[i] = cells[key]
	var tris := PackedInt32Array()
	var seen := {}
	for t in topo.tris.size() / 3:
		var a := to[topo.tris[t * 3]]
		var b := to[topo.tris[t * 3 + 1]]
		var c := to[topo.tris[t * 3 + 2]]
		if a == b or b == c or a == c:
			continue
		var low := mini(a, mini(b, c))
		var key := Vector3i(low, b if low == a else (c if low == b else a), c if low == a else (a if low == b else b))
		if not seen.has(key):
			seen[key] = true
			tris.append(a)
			tris.append(b)
			tris.append(c)
	return [only, tris, to]
