extends Node3D
## A shotspec 'follow' object: each frame this node is placed at a weighted blend of its anchor nodes.
##   position = sum(w_i * anchor_i.position) / sum(w_i) + offset
##   rotation = normalised sum of w_i * anchor_i.quaternion, each flipped to the hemisphere of the first anchor with w > 0
## Weights come from node metadata "w_<anchor name>" and the offset from metadata "offset" (both animated by the shot's
## value tracks). With every weight 0 the node keeps its own animated transform. shotspec.py's blend_follow() does the
## same maths for the previz, so the two stages agree. Anchors are usually empty nodes parented to moving parts
## (a cover's corner, a page's corner, a spot on a desk), so whatever follows them is driven by those parts.

@export var anchors: Array[NodePath] = []
@export var anchor_names: PackedStringArray = []


func _ready() -> void:
	add_to_group("shot_follow", true)


func update_now() -> void:
	var sw := 0.0
	var p := Vector3.ZERO
	var q := Vector4.ZERO
	var q0 := Quaternion.IDENTITY
	var first := true
	for i in anchors.size():
		var w := float(get_meta("w_" + anchor_names[i], 0.0))
		if w <= 0.0:
			continue
		var a := get_node_or_null(anchors[i]) as Node3D
		if a == null:
			continue
		var g := _place(a)
		var qa := g.basis.orthonormalized().get_rotation_quaternion()
		if first:
			q0 = qa
			first = false
		elif q0.dot(qa) < 0.0:
			qa = -qa
		p += g.origin * w
		q += Vector4(qa.x, qa.y, qa.z, qa.w) * w
		sw += w
	if sw <= 0.0:
		return
	var qq := Quaternion(q.x, q.y, q.z, q.w).normalized()
	var off: Vector3 = get_meta("offset", Vector3.ZERO)
	global_transform = Transform3D(Basis(qq), p / sw + off)


## An anchor on a bone (a prop in a hand) is read from the pose the clips gave the skeleton for this very frame: the
## BoneAttachment3D above it only gets there when the skeleton is advanced, after the followers, so it is one frame late.
## A skeleton whose arms are solved to targets (hand_rig.gd) has no such pose yet, and there the late place is used.
## Godot puts a PhysicalBoneSimulator3D of its own on every skeleton; that and a look-at leave the hands alone.
func _place(a: Node3D) -> Transform3D:
	var att := a.get_parent() as BoneAttachment3D
	var sk := att.get_parent() as Skeleton3D if att != null else null
	if sk == null:
		return a.global_transform
	for m in sk.find_children("*", "SkeletonModifier3D", false, false):
		if not (m is PhysicalBoneSimulator3D or m is LookAtModifier3D):
			return a.global_transform
	return sk.global_transform * sk.get_bone_global_pose(sk.find_bone(att.bone_name)) * a.transform
