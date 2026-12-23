extends RefCounted
## Turns meshes into what solver.gd needs: rest shapes, masses, hinges, neighbours and the two coarser graphs of the
## network. cloth() and solid() follow tinyNeDO's mesh.js, strands() the hair of its demo.js (Apache-2.0).

@warning_ignore_start("integer_division")      # meant: counts and indices

# ---------------------------------------------------------------------------------------------- the three kinds

## A sheet. `points` is its shape without any force, `density` in kg per square metre, `bend` its stiffness against folding.
static func cloth(points: PackedVector3Array, tris: PackedInt32Array, pinned: PackedFloat32Array, density := 0.28, bend := 1.2e-4) -> Dictionary:
	var n := points.size()
	var count := tris.size() / 3
	var mass := PackedFloat64Array(); mass.resize(n)
	var faces := PackedInt32Array()
	var dm := PackedFloat32Array()
	var areas := PackedFloat32Array()
	var near := _sets(n)
	var edge_of := {}                  # low * n + high -> [low, high, the corner across and the area, once per triangle]
	var length := 0.0
	for f in count:
		var i := [tris[f * 3], tris[f * 3 + 1], tris[f * 3 + 2]]
		faces.append_array([i[0], i[1], i[2], 0])
		var a := points[i[1]] - points[i[0]]
		var b := points[i[2]] - points[i[0]]
		var l := a.length()
		var along := b.dot(a / l) if l > 1e-9 else 0.0
		var h := (b - a / l * along).length() if l > 1e-9 else 0.0
		var area := 0.5 * l * h
		areas.append(area)
		dm.append_array([1.0 / l, 0.0, -along / (l * h), 1.0 / h] if l > 1e-8 and h > 1e-8 else [0.0, 0.0, 0.0, 0.0])
		for k in 3:
			mass[i[k]] += density * area / 3.0
			var u: int = i[k]
			var v: int = i[(k + 1) % 3]
			near[u][v] = true
			near[v][u] = true
			var key := mini(u, v) * n + maxi(u, v)
			if not edge_of.has(key):
				edge_of[key] = [mini(u, v), maxi(u, v)]
				length += points[u].distance_to(points[v])
			edge_of[key].append_array([i[(k + 2) % 3], area])
	var edges := PackedInt32Array()
	var hinges := PackedInt32Array()
	var weights := PackedFloat32Array()
	for e in edge_of.values():
		edges.append_array([e[0], e[1]])
		if e.size() == 6:
			hinges.append_array([e[2], e[4], e[0], e[1]])
			weights.append(bend * 3.0 * points[e[0]].distance_squared_to(points[e[1]]) / maxf(e[3] + e[5], 1e-8))
	var mean := 0.0
	for m in mass:
		mean += m / maxi(n, 1)
	var step := length / maxi(edge_of.size(), 1)
	var out := {"rest_excl_r2": (step * 2.35) ** 2, "edge": step, "faces": faces, "face_dm_inv": dm, "face_area": areas,
		"hinges": hinges, "hinge_weight": weights, "edges": edges}
	out.merge(_points(points, pinned, mass, maxf(mean, 1e-4) * 0.2, 0.0))
	out.merge(_graphs(near, PackedInt32Array()))
	return out


## Something soft all the way through. `density` in kg per cubic metre, `young` its stiffness in pascal.
static func solid(points: PackedVector3Array, tets_in: PackedInt32Array, pinned: PackedFloat32Array, density := 900.0, young := 5000.0, poisson := 0.36) -> Dictionary:
	var n := points.size()
	var mass := PackedFloat64Array(); mass.resize(n)
	var tets := PackedInt32Array()
	var dm := PackedFloat32Array()
	var mat := PackedFloat32Array()
	var near := _sets(n)
	var sides := {}
	var mu := young / (2.0 * (1.0 + poisson))
	var lam := young * poisson / ((1.0 + poisson) * (1.0 - 2.0 * poisson))
	for t in tets_in.size() / 4:
		var i := [tets_in[t * 4], tets_in[t * 4 + 1], tets_in[t * 4 + 2], tets_in[t * 4 + 3]]
		var a := points[i[1]] - points[i[0]]
		var b := points[i[2]] - points[i[0]]
		var c := points[i[3]] - points[i[0]]
		var det := a.dot(b.cross(c))
		if det < 0.0:
			i = [i[0], i[1], i[3], i[2]]
			var swap := b
			b = c
			c = swap
			det = -det
		tets.append_array(i)
		var volume := maxf(det / 6.0, 1e-10)
		var inv := 1.0 / maxf(det, 1e-12)
		for row in [b.cross(c) * inv, c.cross(a) * inv, a.cross(b) * inv]:
			dm.append_array([row.x, row.y, row.z, 0.0])
		mat.append_array([volume, mu, lam, 0.0])
		for x in 4:
			mass[i[x]] += density * volume * 0.25
			for y in 4:
				if x != y:
					near[i[x]][i[y]] = true
		for side in [[i[0], i[2], i[1]], [i[0], i[1], i[3]], [i[1], i[2], i[3]], [i[0], i[3], i[2]]]:
			var key: Array = side.duplicate()
			key.sort()
			sides[key] = null if sides.has(key) else side       # a side two tetrahedra share is inside
	var faces := PackedInt32Array()
	var edges := PackedInt32Array()
	var seen := {}
	for side in sides.values():
		if side == null:
			continue
		faces.append_array([side[0], side[1], side[2], 0])
		for k in 3:
			var lo := mini(side[k], side[(k + 1) % 3])
			var hi := maxi(side[k], side[(k + 1) % 3])
			if not seen.has(lo * n + hi):
				seen[lo * n + hi] = true
				edges.append_array([lo, hi])
	var zero := PackedFloat32Array(); zero.resize(faces.size())
	var out := {"rest_excl_r2": 0.01, "faces": faces, "face_dm_inv": zero, "face_area": zero.slice(0, faces.size() / 4), "edges": edges,
		"tets": tets, "tet_dm_inv": dm, "tet_mat": mat}
	out.merge(_points(points, pinned, mass, 1e-4, 10.0))
	out.merge(_graphs(near, PackedInt32Array()))
	return out


## Hair: `nodes` points per strand, one strand after the other in `points`; the first point of each is held.
static func strands(points: PackedVector3Array, nodes: int, mass_kg := 0.0018, stretch := 42.0, bend := 0.018) -> Dictionary:
	var n := points.size()
	var mass := PackedFloat64Array(); mass.resize(n)
	var pinned := PackedFloat32Array(); pinned.resize(n)
	var segs := PackedInt32Array()
	var seg_meta := PackedFloat32Array()
	var bends := PackedInt32Array()
	var bend_meta := PackedFloat32Array()
	var cluster := PackedInt32Array(); cluster.resize(n)
	var near := _sets(n)
	var per := ceili(nodes / 4.0)
	for i in n:
		var k := i % nodes
		var t := k / float(nodes - 1)
		mass[i] = mass_kg * (1.0 - 0.35 * t)
		pinned[i] = 1.0 if k == 0 else 0.0
		cluster[i] = i / nodes * per + k / 4
		if k > 0:
			segs.append_array([i - 1, i])
			seg_meta.append_array([points[i].distance_to(points[i - 1]), stretch, 0.0, 0.0])
			near[i][i - 1] = true
			near[i - 1][i] = true
		if k > 1:
			bends.append_array([i - 2, i - 1, i, 0])
			bend_meta.append_array([bend * (1.0 - 0.45 * t), points[i - 1].distance_to(points[i - 2]), points[i].distance_to(points[i - 1]), 0.0])
			near[i][i - 2] = true
			near[i - 2][i] = true
	var out := {"num_strands": n / nodes, "nodes_per_strand": nodes, "rod_segs": segs, "rod_seg_meta": seg_meta, "rod_bends": bends, "rod_bend_meta": bend_meta}
	out.merge(_points(points, pinned, mass, 1e-6, 0.0))
	out.merge(_graphs(near, cluster))
	return out


## Adds something that is touched but not moved by the solver: held points, with triangles that have no stiffness. All of them
## get the same rest place and a layer of their own, so the solver looks for no contacts of these triangles with each other.
static func touched(data: Dictionary, points: PackedVector3Array, tris: PackedInt32Array) -> Dictionary:
	var first: int = data.positions.size() / 4
	if not data.has("touched_from"):
		data["touched_from"] = first
		for k in ["faces", "edges"]:
			data[k] = data.get(k, PackedInt32Array())
		for k in ["face_dm_inv", "face_area"]:
			data[k] = data.get(k, PackedFloat32Array())
	for p in points:
		data.positions.append_array([p.x, p.y, p.z, 1.0])
		data.rest_pos.append_array([0.0, 0.0, 0.0, 1000.0])
		data.pinned.append(1.0)
	var seen := {}
	for t in tris.size() / 3:
		data.faces.append_array([first + tris[t * 3], first + tris[t * 3 + 1], first + tris[t * 3 + 2], 0])
		data.face_dm_inv.append_array([0.0, 0.0, 0.0, 0.0])
		data.face_area.append(0.0)
		for k in 3:
			var u := tris[t * 3 + k]
			var v := tris[t * 3 + (k + 1) % 3]
			var key := mini(u, v) * points.size() + maxi(u, v)
			if not seen.has(key):
				seen[key] = true
				data.edges.append_array([first + mini(u, v), first + maxi(u, v)])
	# in the network's graphs they are neighbours of nobody, 16 to a group
	var groups: int = data.cluster_inv_size.size()
	for i in points.size():
		data.csr_neighbors.append(first + i)
		data.csr_row_ptr.append(data.csr_neighbors.size())
		data.cluster_id.append(groups + i / 16)
	var above: int = data.super_inv_size.size()
	var count := ceili(points.size() / 16.0)
	for g in count:
		data.cluster_inv_size.append(1.0 / mini(16, points.size() - g * 16))
		data.coarse_neighbors.append(groups + g)
		data.coarse_row_ptr.append(data.coarse_neighbors.size())
		data.super_id.append(above + g / 16)
	for g in ceili(count / 16.0):
		data.super_inv_size.append(1.0 / mini(16, count - g * 16))
		data.super_neighbors.append(above + g)
		data.super_row_ptr.append(data.super_neighbors.size())
	return data


## Cuts triangles with a side longer than `longest` into smaller ones: the solver looks for contacts in cells as large as its
## largest triangle. Returns the new triangles, and for every new point the three it lies between and how much of each.
static func cut(points: PackedVector3Array, tris: PackedInt32Array, longest: float) -> Dictionary:
	var out := PackedInt32Array()
	var between := PackedInt32Array()
	var share := PackedVector3Array()
	for t in tris.size() / 3:
		var c := [tris[t * 3], tris[t * 3 + 1], tris[t * 3 + 2]]
		var side := maxf(maxf(points[c[0]].distance_to(points[c[1]]), points[c[1]].distance_to(points[c[2]])), points[c[2]].distance_to(points[c[0]]))
		var parts := ceili(side / longest)
		if parts <= 1:
			out.append_array(c)
			continue
		var id := {}
		for i in parts + 1:
			for j in parts + 1 - i:
				var w := Vector3(parts - i - j, i, j) / parts
				if w[w.max_axis_index()] == 1.0:
					id[Vector2i(i, j)] = c[w.max_axis_index()]
				else:
					id[Vector2i(i, j)] = points.size() + share.size()
					between.append_array(c)
					share.append(w)
		for i in parts:
			for j in parts - i:
				out.append_array([id[Vector2i(i, j)], id[Vector2i(i + 1, j)], id[Vector2i(i, j + 1)]])
				if i + j < parts - 1:
					out.append_array([id[Vector2i(i + 1, j)], id[Vector2i(i + 1, j + 1)], id[Vector2i(i, j + 1)]])
	return {"tris": out, "between": between, "share": share}


# ---------------------------------------------------------------------------------------------- from Godot's meshes

## A mesh's triangles with the vertices that share a place made one: a model has them split at its texture's seams.
## "of" says for every vertex of the mesh, surface after surface, which point it became.
static func weld(mesh: Mesh, to_world: Transform3D) -> Dictionary:
	var points := PackedVector3Array()
	var tris := PackedInt32Array()
	var of := PackedInt32Array()
	var seen := {}
	for s in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(s)
		var start := of.size()
		for v: Vector3 in arrays[Mesh.ARRAY_VERTEX]:
			var key := Vector3i((v * 1e5).round())
			if not seen.has(key):
				seen[key] = points.size()
				points.append(to_world * v)
			of.append(seen[key])
		var index = arrays[Mesh.ARRAY_INDEX]
		if index == null or index.is_empty():
			index = range(arrays[Mesh.ARRAY_VERTEX].size())
		for k in index.size() / 3:
			var a := of[start + index[k * 3]]
			var b := of[start + index[k * 3 + 1]]
			var c := of[start + index[k * 3 + 2]]
			if a != b and b != c and c != a:
				tris.append_array([a, b, c])
	return {"points": points, "tris": tris, "of": of}


## Fills a closed shape with tetrahedra: `cells` cubes along its longest side, six tetrahedra in each, the outer corners
## drawn onto the surface so that it touches things where it is seen to. "hold" and "share" place each of the shape's
## points in a tetrahedron: four corners and how much of each.
static func fill(points: PackedVector3Array, tris: PackedInt32Array, cells: int) -> Dictionary:
	var box := AABB(points[0], Vector3.ZERO)
	for p in points:
		box = box.expand(p)
	var side := box.get_longest_axis_size() / cells
	var dims := Vector3i((box.size / side).round()).max(Vector3i.ONE)
	var cell := box.size / Vector3(dims)
	var used := {}
	for t in tris.size() / 3:              # every cube the surface goes through
		var a := points[tris[t * 3]]
		var b := points[tris[t * 3 + 1]]
		var c := points[tris[t * 3 + 2]]
		var cuts := ceili(maxf(maxf(a.distance_to(b), b.distance_to(c)), c.distance_to(a)) / (0.5 * side))
		for i in cuts + 1:
			for j in cuts + 1 - i:
				var p := (a + (b - a) * i / cuts + (c - a) * j / cuts).lerp((a + b + c) / 3.0, 1e-3)
				used[Vector3i(((p - box.position) / cell).floor()).clamp(Vector3i.ZERO, dims - Vector3i.ONE)] = true
	for y in dims.y:                       # and every cube inside: a line along x meets the surface an odd number of times
		for z in dims.z:
			var from := box.position + Vector3(0, y + 0.5003, z + 0.5007) * cell
			var hits := PackedFloat32Array()
			for t in tris.size() / 3:
				var hit = _along_x(from.y, from.z, points[tris[t * 3]], points[tris[t * 3 + 1]], points[tris[t * 3 + 2]])
				if hit != null:
					hits.append(hit)
			for x in dims.x:
				var middle := from.x + (x + 0.5) * cell.x
				var before := 0
				for hit in hits:
					before += int(hit < middle)
				if before % 2 == 1:
					used[Vector3i(x, y, z)] = true
	var id := {}
	var at := PackedVector3Array()
	var tets := PackedInt32Array()
	var tets_in := {}                      # cube -> its first tetrahedron
	for cube: Vector3i in used:
		var c := []
		for o in [Vector3i(0, 0, 0), Vector3i(1, 0, 0), Vector3i(1, 1, 0), Vector3i(0, 1, 0), Vector3i(0, 0, 1), Vector3i(1, 0, 1), Vector3i(1, 1, 1), Vector3i(0, 1, 1)]:
			var corner: Vector3i = cube + o
			if not id.has(corner):
				id[corner] = at.size()
				at.append(box.position + Vector3(corner) * cell)
			c.append(id[corner])
		tets_in[cube] = tets.size() / 4
		for e in [[1, 2], [2, 3], [3, 7], [7, 4], [4, 5], [5, 1]]:
			tets.append_array([c[0], c[e[0]], c[e[1]], c[6]])
	_onto_surface(at, tets, points, tris, id, used)
	var hold := PackedInt32Array()
	var share := PackedFloat32Array()
	for p in points:
		var cube := Vector3i(((p - box.position) / cell).floor()).clamp(Vector3i.ZERO, dims - Vector3i.ONE)
		var best := -INF
		var pick := 0
		var part := []
		for dx in [0, -1, 1]:
			for dy in [0, -1, 1]:
				for dz in [0, -1, 1]:
					var near := cube + Vector3i(dx, dy, dz)
					if best > -1e-4 or not tets_in.has(near):
						continue
					for t in range(tets_in[near], tets_in[near] + 6):
						var w := _shares(p, at[tets[t * 4]], at[tets[t * 4 + 1]], at[tets[t * 4 + 2]], at[tets[t * 4 + 3]])
						if w.min() > best:
							best = w.min()
							pick = t
							part = w
		hold.append_array(tets.slice(pick * 4, pick * 4 + 4))
		share.append_array(part)
	return {"points": at, "tets": tets, "hold": hold, "share": share}


# ---------------------------------------------------------------------------------------------- helpers

static func _along_x(y: float, z: float, a: Vector3, b: Vector3, c: Vector3):
	var d := (b.y - a.y) * (c.z - a.z) - (c.y - a.y) * (b.z - a.z)
	if absf(d) < 1e-14:
		return null
	var u := ((y - a.y) * (c.z - a.z) - (c.y - a.y) * (z - a.z)) / d
	var v := ((b.y - a.y) * (z - a.z) - (y - a.y) * (b.z - a.z)) / d
	if u < 0.0 or v < 0.0 or u + v > 1.0:
		return null
	return a.x + u * (b.x - a.x) + v * (c.x - a.x)


static func _shares(p: Vector3, a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> Array:
	var v := (b - a).dot((c - a).cross(d - a))
	if absf(v) < 1e-18:
		return [-INF, 0.0, 0.0, 0.0]
	var x := (p - a).dot((c - a).cross(d - a)) / v
	var y := (p - a).dot((d - a).cross(b - a)) / v
	var z := (p - a).dot((b - a).cross(c - a)) / v
	return [1.0 - x - y - z, x, y, z]


## Moves the corners of the outer cubes to the nearest place on the surface, but only as far as every tetrahedron there
## keeps a fifth of its volume.
static func _onto_surface(at: PackedVector3Array, tets: PackedInt32Array, points: PackedVector3Array, tris: PackedInt32Array, id: Dictionary, used: Dictionary) -> void:
	var around := []
	for i in at.size():
		around.append([])
	var least := PackedFloat32Array()
	for t in tets.size() / 4:
		least.append(0.2 * _volume(at, tets, t))
		for k in 4:
			around[tets[t * 4 + k]].append(t)
	for corner: Vector3i in id:
		var outside := false
		for k in 8:
			outside = outside or not used.has(corner - Vector3i(k & 1, (k >> 1) & 1, k >> 2))
		if not outside:
			continue
		var i: int = id[corner]
		var from := at[i]
		var to := from
		var best := INF
		for t in tris.size() / 3:
			var q := _nearest(from, points[tris[t * 3]], points[tris[t * 3 + 1]], points[tris[t * 3 + 2]])
			if q.distance_squared_to(from) < best:
				best = q.distance_squared_to(from)
				to = q
		for part in [1.0, 0.75, 0.5, 0.25, 0.0]:
			at[i] = from.lerp(to, part)
			if around[i].all(func(t): return _volume(at, tets, t) >= least[t]):
				break


static func _volume(at: PackedVector3Array, tets: PackedInt32Array, t: int) -> float:
	var a := at[tets[t * 4]]
	return (at[tets[t * 4 + 1]] - a).dot((at[tets[t * 4 + 2]] - a).cross(at[tets[t * 4 + 3]] - a))


static func _nearest(p: Vector3, a: Vector3, b: Vector3, c: Vector3) -> Vector3:
	var normal := (b - a).cross(c - a)
	if normal.length_squared() > 1e-20:
		var q := p - normal * ((p - a).dot(normal) / normal.length_squared())
		if (b - a).cross(q - a).dot(normal) >= 0.0 and (c - b).cross(q - b).dot(normal) >= 0.0 and (a - c).cross(q - c).dot(normal) >= 0.0:
			return q
	var best := a
	for e in [[a, b], [b, c], [c, a]]:
		var q := Geometry3D.get_closest_point_to_segment(p, e[0], e[1])
		if q.distance_squared_to(p) < best.distance_squared_to(p):
			best = q
	return best


static func _sets(n: int) -> Array:
	var out := []
	for i in n:
		out.append({i: true})
	return out


static func _points(points: PackedVector3Array, pinned: PackedFloat32Array, mass: PackedFloat64Array, least: float, layer: float) -> Dictionary:
	var pos := PackedFloat32Array()
	var rest := PackedFloat32Array()
	for i in points.size():
		var p := points[i]
		pos.append_array([p.x, p.y, p.z, maxf(mass[i], least)])
		rest.append_array([p.x, p.y, p.z, layer])
	return {"positions": pos, "rest_pos": rest, "pinned": pinned}


static func _graphs(near: Array, cluster: PackedInt32Array) -> Dictionary:
	var fine := _rows(near)
	var one := _coarser(near.size(), fine[0], fine[1], cluster)
	var two := _coarser(one.inv.size(), one.row, one.nbr, PackedInt32Array())
	return {"csr_row_ptr": fine[0], "csr_neighbors": fine[1], "cluster_id": one.id, "cluster_inv_size": one.inv, "coarse_row_ptr": one.row,
		"coarse_neighbors": one.nbr, "super_id": two.id, "super_inv_size": two.inv, "super_row_ptr": two.row, "super_neighbors": two.nbr}


static func _rows(sets: Array) -> Array:
	var row := PackedInt32Array([0])
	var nbr := PackedInt32Array()
	for s: Dictionary in sets:
		var keys := PackedInt32Array(s.keys())
		keys.sort()
		nbr.append_array(keys)
		row.append(nbr.size())
	return [row, nbr]


## Groups of about 16 neighbours (or the groups given), and which groups touch.
static func _coarser(n: int, row: PackedInt32Array, nbr: PackedInt32Array, id: PackedInt32Array) -> Dictionary:
	var sizes := []
	if id.is_empty():
		id.resize(n)
		id.fill(-1)
		for first in n:
			if id[first] >= 0:
				continue
			var queue := [first]
			id[first] = sizes.size()
			var head := 0
			while head < queue.size() and queue.size() < 16:
				var u: int = queue[head]
				head += 1
				for k in range(row[u], row[u + 1]):
					if queue.size() < 16 and id[nbr[k]] < 0:
						id[nbr[k]] = sizes.size()
						queue.append(nbr[k])
			sizes.append(queue.size())
	else:
		for c in id:
			while sizes.size() <= c:
				sizes.append(0)
			sizes[c] += 1
	var inv := PackedFloat32Array()
	for s in sizes:
		inv.append(1.0 / maxi(s, 1))
	var sets := _sets(sizes.size())
	for u in n:
		for k in range(row[u], row[u + 1]):
			sets[id[u]][id[nbr[k]]] = true
			sets[id[nbr[k]]][id[u]] = true
	var rows := _rows(sets)
	return {"id": id, "inv": inv, "row": rows[0], "nbr": rows[1]}
