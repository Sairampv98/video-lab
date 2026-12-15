@tool
class_name HandRig3D
extends SkeletonModifier3D
## Hand contact for one arm of a Mesh2Motion-style human skeleton (bones hand_<s>, <finger>_01.._04_leaf_<s>).
## Used twice per arm, around a TwoBoneIK3D, all children of the Skeleton3D in this order:
##   HandRig3D stage PREP   - curls the fingers (on top of the animated pose) from the target's metadata
##                            curl_thumb, curl_index, curl_middle, curl_ring, curl_pinky (1 = fully curled, < 0 straighter),
##                            finds the hand's contact point (index fingertip pad, moved toward the thumb tip by
##                            pinch / 2) and puts the IK's wrist node where the wrist has to be for that point to
##                            touch the target with the hand turned to the target's frame;
##   TwoBoneIK3D            - upper arm + forearm reach the wrist node (elbow toward the pole node);
##   HandRig3D stage ORIENT - turns the hand bone to the target's frame and gives part of the twist to the forearm.
## Target frame: +Y = the way the fingers point, -Z = the side the palm faces (a hand flat on a desk: +Z up).
## The 'contact' node (child of a BoneAttachment3D on the hand bone) is moved to the contact point, so anything that
## must follow the fingertips (a page's grab handle) can read it.

enum Stage { PREP, ORIENT }
@export var stage: Stage = Stage.PREP
@export var side := "r"
@export var target: NodePath
@export var wrist: NodePath
@export var contact: NodePath
@export var finger_radius := 0.008
@export_range(0.0, 1.0) var forearm_twist_share := 0.5

const FINGERS := ["thumb", "index", "middle", "ring", "pinky"]
const MAX_DEG := {"thumb": [20.0, 35.0, 45.0], "index": [60.0, 80.0, 55.0], "middle": [60.0, 80.0, 55.0],
	"ring": [60.0, 80.0, 55.0], "pinky": [60.0, 80.0, 55.0]}


func _bone(n: String) -> int:
	return get_skeleton().find_bone("%s_%s" % [n, side])


func _process_modification_with_delta(_delta: float) -> void:
	var sk := get_skeleton()
	var tn := get_node_or_null(target) as Node3D
	if sk == null or tn == null:
		return
	if tn.has_method("update_now"):
		tn.update_now()
	var h := _bone("hand")
	if h < 0:
		return
	if stage == Stage.PREP:
		_curl(sk, tn, h)
	var hg := sk.get_bone_global_pose(h)
	var hinv := hg.affine_inverse()
	# hand frame from the knuckles (fixed relative to the hand bone)
	var i1 := hinv * sk.get_bone_global_pose(_bone("index_01")).origin
	var m1 := hinv * sk.get_bone_global_pose(_bone("middle_01")).origin
	var p1 := hinv * sk.get_bone_global_pose(_bone("pinky_01")).origin
	var f_h := m1.normalized()
	var n_h := f_h.cross(p1 - i1).normalized()
	if side == "l":
		n_h = -n_h
	# target frame in skeleton space
	var ts := sk.global_transform.affine_inverse() * tn.global_transform
	var f_w := ts.basis.y.normalized()
	var n_w := -ts.basis.z.normalized()
	n_w = (n_w - f_w * f_w.dot(n_w)).normalized()
	var b_a := Basis(f_w, n_w, f_w.cross(n_w))
	var b_h := Basis(f_h, n_h, f_h.cross(n_h))
	var g := (b_a * b_h.inverse()).orthonormalized()
	if stage == Stage.PREP:
		var ti := hinv * sk.get_bone_global_pose(_bone("index_04_leaf")).origin
		var tt := hinv * sk.get_bone_global_pose(_bone("thumb_04_leaf")).origin
		var c := ti + (tt - ti) * 0.5 * clampf(float(tn.get_meta("pinch", 0.0)), 0.0, 1.0) + n_h * finger_radius
		var wn := get_node_or_null(wrist) as Node3D
		if wn:
			wn.global_position = sk.global_transform * (ts.origin - g * c)
		var cn := get_node_or_null(contact) as Node3D
		if cn:
			cn.position = c
	else:
		# twist share: turn the forearm about its own axis by part of the hand's twist relative to it
		var lo := _bone("lowerarm")
		if lo >= 0 and forearm_twist_share > 0.0:
			var lg := sk.get_bone_global_pose(lo)
			var axis := (hg.origin - lg.origin).normalized()
			var rel := Quaternion(g * hg.basis.orthonormalized().inverse())      # hand rotation still to do
			var pr := axis * Vector3(rel.x, rel.y, rel.z).dot(axis)                    # swing-twist: the twist part
			var tw := Quaternion(pr.x, pr.y, pr.z, rel.w)
			if tw.length() > 1e-6:
				tw = tw.normalized()
				var part := Quaternion.IDENTITY.slerp(tw, forearm_twist_share)
				var new_lg := Transform3D(Basis(part) * lg.basis, lg.origin)
				sk.set_bone_global_pose(lo, new_lg)
				hg = sk.get_bone_global_pose(h)
		sk.set_bone_global_pose(h, Transform3D(g, hg.origin))


func _curl(sk: Skeleton3D, tn: Node3D, h: int) -> void:
	var hg := sk.get_bone_global_pose(h)
	var hinv := hg.affine_inverse()
	var i1 := hinv * sk.get_bone_global_pose(_bone("index_01")).origin
	var m1 := hinv * sk.get_bone_global_pose(_bone("middle_01")).origin
	var p1 := hinv * sk.get_bone_global_pose(_bone("pinky_01")).origin
	var n_h := m1.normalized().cross(p1 - i1).normalized()
	if side == "l":
		n_h = -n_h
	var n_g := (hg.basis * n_h).normalized()            # palm side, skeleton space
	for fi in FINGERS:
		var amt := float(tn.get_meta("curl_" + fi, 0.0))
		if is_zero_approx(amt):
			continue
		for j in 3:
			var b := _bone("%s_%02d" % [fi, j + 1])
			var nb := _bone("%s_%02d" % [fi, j + 2]) if j < 2 else _bone("%s_04_leaf" % fi)
			if b < 0 or nb < 0:
				continue
			var bg := sk.get_bone_global_pose(b)
			var d := sk.get_bone_global_pose(nb).origin - bg.origin
			var k := d.cross(n_g)
			if k.length() < 1e-8:
				continue
			var k_b := (bg.basis.inverse() * k).normalized()
			var ang := deg_to_rad(MAX_DEG[fi][j]) * amt
			sk.set_bone_pose_rotation(b, sk.get_bone_pose_rotation(b) * Quaternion(k_b, ang))
