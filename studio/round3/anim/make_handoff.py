"""Build the Blender hand-animation handoff file for a shot (round 3, part H).

    blender -b --factory-startup --python round3/anim/make_handoff.py -- --spec round3/e01-01/shotspec.json
        --paths round3/pilot/shots/e01-01.paths.json --reader D:/video-studio-out/round3/models-hi/reader_base_m2m.glb
        --set-dir round3/pilot/models --voice D:/.../e01-01.wav --timing D:/.../e01-01.timing.json
        --export-glb round3/pilot/models-anim/e01-01_reader.glb --out round3/anim/e01-01_anim.blend

What the file holds (Blender is Z up in metres, like the shot spec, so spec values are used as they are):
  * the scene "e01-01_reader": 24 fps, frames 0 .. frames-1 (frame f = shot time f / 24), the shot camera keyed on
    every frame from paths.json (lens on a 36 mm sensor, aimed with a Track To at 'ShotTarget');
  * the set and the book as stand-ins built from the spec's shapes, with the spec's names, parents and pivots (the
    cover and every page turn about their real hinge), the page text as Blender text objects, desk and props GLBs;
  * contact empties from the spec's anchors (Grip_Cover, Grip_Page_01..06, Entry_Quokka, Rest_R ...), parented to what
    they are on, so they move with the cover and the pages; their arrows show the intended hand frame (+Y fingers,
    -Z palm side);
  * the book's motion from the spec keyed on every frame (the cover opens and the pages turn at the spec's times);
  * contact markers 'grab_cover' / 'release_cover', 'grab_page_01' / 'release_page_01' ... at the spec's times (move them
    to match the animation: Godot's page grab handles follow the right hand's pinch point between each pair);
  * the reader: the Mesh2Motion human (66 bones, fingers 3 bones each) as 'Reader_Rig' + 'Reader_Body', rest pose,
    with arm IK (chain 2) to 'IK_Hand_R/L' empties and elbow poles 'Pole_Elbow_R/L', the hand copying its IK
    empty's rotation, bone collections per finger, and a pose library (Hand_relaxed, Hand_pinch, Hand_point,
    Hand_flat) as pose assets;
  * the action 'e01-01_reader' holding only the rest pose at frame 0 (the owner animates from here);
  * the voice-over in the sequencer at frame 0 and one timeline marker per spoken word ('vo:<word>');
  * everything except the rig and its controls is unselectable.
"""
import sys, os, json, math
import bpy
from mathutils import Vector, Matrix, Quaternion

argv = sys.argv[sys.argv.index('--') + 1:]
O = dict(zip(argv[0::2], argv[1::2]))
STUDIO = O.get('--studio', 'C:/Users/user/work/video-lab/studio')
sys.path.insert(0, STUDIO + '/tools/previz2godot')
import shotspec as ss  # noqa: E402

spec = ss.Spec(O['--spec'])
FPS, NF = spec.fps, spec.frames
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = 'e01-01_reader'
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 0, NF - 1
sc.frame_set(0)
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.sync_mode = 'AUDIO_SYNC'
sc['export_glb'] = O['--export-glb']
sc['markers_json'] = O.get('--markers', '')


def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or sc.collection).children.link(c)
    return c


C_SET, C_BOOK, C_TEXT, C_READER, C_CTRL, C_CONTACT, C_CAM = (coll(n) for n in (
    'Set (locked)', 'Book stand-ins (locked)', 'Page text (locked)', 'Reader', 'Reader controls', 'Contacts', 'Camera (locked)'))
MATS = {}


def mat(color):
    if color not in MATS:
        m = bpy.data.materials.new('col_' + color.strip('#'))
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get('Principled BSDF')
        rgb = ss.color_rgb(color)
        lin = [(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in rgb]     # sRGB 0..1 -> linear
        bsdf.inputs['Base Color'].default_value = (*lin, 1)
        bsdf.inputs['Roughness'].default_value = 0.7
        m.diffuse_color = (*lin, 1)            # solid-mode viewport colour
        MATS[color] = m
    return MATS[color]


def shape_mesh(name, shapes):
    import bmesh
    bm = bmesh.new()
    for sh in shapes:
        size, at, rot = sh['size'], sh.get('at', [0, 0, 0]), sh.get('rot', [0, 0, 0])
        if sh['prim'] == 'box':
            r = bmesh.ops.create_cube(bm, size=1.0)
        elif sh['prim'] == 'cyl':
            r = bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.5, radius2=0.5, depth=1.0)
        else:
            r = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=0.5)
        vs = r['verts']
        m = Matrix.Translation(Vector(at)) @ Matrix(ss.euler_xyz(rot)).to_4x4() @ Matrix.Diagonal((*size, 1))
        bmesh.ops.transform(bm, matrix=m, verts=vs)
        mi = len(MATS)
        for f in {f for v in vs for f in v.link_faces}:
            f.material_index = list(MATS).index(sh.get('color', '#9aa3ad')) if sh.get('color', '#9aa3ad') in MATS else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


# ------------------------------------------------------------------ set and book stand-ins, contact empties (from the spec)
IS_CONTACT = lambda n: n.startswith(('Grip_', 'Entry_', 'Rest_', 'Block_'))
SKIP = {'Reader'}
skip_tree = set()
for o in spec.order:
    if o['name'] in SKIP or (o.get('parent') in skip_tree):
        skip_tree.add(o['name'])
objs = {}
for o in spec.order:
    n = o['name']
    if n in skip_tree or o.get('follow'):
        continue
    shapes = o.get('shapes', [])
    model = o.get('model') or {}
    if shapes and not (model.get('glb') and not model.get('node')):
        for sh in shapes:
            mat(sh.get('color', '#9aa3ad'))
        me = shape_mesh(n, shapes)
        for sh in shapes:
            me.materials.append(mat(sh.get('color', '#9aa3ad'))) if mat(sh.get('color', '#9aa3ad')).name not in [x.name for x in me.materials] else None
        # material index per face from colour
        names = [x.name for x in me.materials]
        k = 0
        for sh in shapes:
            nf = 6 if sh['prim'] == 'box' else (26 if sh['prim'] == 'cyl' else 24 * 12)
            for p in me.polygons[k:k + nf]:
                p.material_index = names.index(mat(sh.get('color', '#9aa3ad')).name)
            k += nf
        ob = bpy.data.objects.new(n, me)
    else:
        ob = bpy.data.objects.new(n, None)
        ob.empty_display_type = 'ARROWS' if IS_CONTACT(n) else 'PLAIN_AXES'
        ob.empty_display_size = 0.03 if IS_CONTACT(n) else 0.1
    target = C_CONTACT if IS_CONTACT(n) else (C_BOOK if o.get('group') in ('lead', 'second', 'fx') else C_SET)
    target.objects.link(ob)
    ob.location = o.get('pos', [0, 0, 0])
    ob.rotation_mode = 'XYZ'
    ob.rotation_euler = [math.radians(v) for v in o.get('rot', [0, 0, 0])]
    ob.scale = o.get('scale', [1, 1, 1])
    if o.get('parent') and o['parent'] in objs:
        ob.parent = objs[o['parent']]
    objs[n] = ob
    if model.get('glb') and not model.get('node'):
        # whole-GLB set pieces (desk, props): the real low-poly models, parented to their spec object
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=O['--set-dir'] + '/' + model['glb'].split('/')[-1])
        for x in set(bpy.data.objects) - before:
            for c in x.users_collection:
                c.objects.unlink(x)
            C_SET.objects.link(x)
            if x.parent is None:
                x.parent = ob
# the hinged parts may only turn about their hinge (local Y)
for n, ob in objs.items():
    if n.startswith('Book_Page_') or n in ('Book_Cover_Front', 'Book_Pages_Left'):
        ob.lock_location = (True, True, True)
        ob.lock_rotation = (True, False, True)
        ob.lock_scale = (True, True, True)

# page text (Label3D in Godot) as text objects
for lb in spec.d.get('labels', []):
    cu = bpy.data.curves.new(lb['name'], 'FONT')
    cu.body = lb['text']
    cu.size = lb['height'] / 0.70
    cu.align_x, cu.align_y = 'CENTER', 'CENTER'
    t = bpy.data.objects.new(lb['name'], cu)
    C_TEXT.objects.link(t)
    t.data.materials.append(mat(lb.get('color', '#1B1F2A')))
    t.location = lb['at']
    t.rotation_euler = [math.radians(v) for v in lb.get('rot', [0, 0, 0])]
    t.parent = objs.get(lb['object'])

# ------------------------------------------------------------------ the reader
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=O['--reader'], bone_heuristic='TEMPERANCE')
new = set(bpy.data.objects) - before
arm = next(x for x in new if x.type == 'ARMATURE')
body = next(x for x in new if x.type == 'MESH')
for x in new:
    for c in x.users_collection:
        c.objects.unlink(x)
    C_READER.objects.link(x)
arm.name, arm.data.name, body.name = 'Reader_Rig', 'Reader_Rig', 'Reader_Body'
for a in list(bpy.data.actions):                     # the clips that came with the GLB: not used
    bpy.data.actions.remove(a)
r = spec.by_name['Reader']
arm.location = r['pos']
arm.rotation_mode = 'XYZ'
arm.rotation_euler = [math.radians(v) for v in r['rot']]
clay = bpy.data.materials.new('reader_clay')
clay.use_nodes = True
clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.58, 0.46, 0.34, 1)
clay.diffuse_color = (0.58, 0.46, 0.34, 1)
body.data.materials.clear()
body.data.materials.append(clay)
for pb in arm.pose.bones:
    pb.rotation_mode = 'QUATERNION'
    pb.location = (0, 0, 0)
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.scale = (1, 1, 1)
bpy.context.view_layer.update()

# bone collections: body, arms, head, and one per finger
bones = arm.data.bones
groups = {'Body': ['root', 'pelvis', 'spine_01', 'spine_02', 'spine_03', 'thigh_l', 'calf_l', 'foot_l', 'ball_l', 'thigh_r', 'calf_r', 'foot_r', 'ball_r'],
          'Head': ['neck_01', 'head'], 'Arm.R': ['clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r'], 'Arm.L': ['clavicle_l', 'upperarm_l', 'lowerarm_l', 'hand_l']}
for side in ('R', 'L'):
    for f in ('thumb', 'index', 'middle', 'ring', 'pinky'):
        groups[f'Finger.{side}.{f.capitalize()}'] = [b.name for b in bones if b.name.startswith(f + '_') and b.name.endswith('_' + side.lower())]
for gname, names in groups.items():
    bc = arm.data.collections.new(gname)
    for n in names:
        if n in bones:
            bc.assign(bones[n])

# ------------------------------------------------------------------ finger shapes (used by the pose library and the grip point)
PALM = Vector((0, 0, -1))      # the bind pose is a T-pose with the palms down (armature space)
POSES = {   # degrees per joint (01, 02, 03): how far each finger bends toward the palm
    'relaxed': {'thumb': (5, 10, 10), 'index': (15, 20, 10), 'middle': (20, 25, 12), 'ring': (25, 28, 14), 'pinky': (30, 30, 15)},
    'pinch':   {'thumb': (25, 30, 30), 'index': (35, 45, 25), 'middle': (45, 55, 30), 'ring': (50, 60, 30), 'pinky': (55, 60, 30)},
    'point':   {'thumb': (30, 40, 40), 'index': (0, 0, 0), 'middle': (80, 95, 60), 'ring': (85, 95, 60), 'pinky': (85, 95, 60)},
    'flat':    {'thumb': (0, 0, 0), 'index': (0, 0, 0), 'middle': (0, 0, 0), 'ring': (0, 0, 0), 'pinky': (0, 0, 0)},
}

def finger_q(b, deg):
    """rotation of finger bone b (rest frame) that bends it deg degrees toward the palm"""
    d = (b.tail_local - b.head_local).normalized()
    k = d.cross(PALM)
    if k.length < 1e-6 or deg == 0:
        return Quaternion((1, 0, 0, 0))
    return Quaternion((b.matrix_local.to_3x3().inverted() @ k).normalized(), math.radians(deg))


def pinch_point(s):
    """the point between the thumb tip and the index tip in the Hand_pinch shape (armature space, rest arm)"""
    names = [b.name for b in bones if b.name.endswith('_' + s) and b.name.split('_')[0] in POSES['pinch'] and '_leaf' not in b.name]
    for n in names:
        f, j = n.split('_')[0], int(n.split('_')[1]) - 1
        arm.pose.bones[n].rotation_quaternion = finger_q(bones[n], POSES['pinch'][f][j])
    bpy.context.view_layer.update()
    g = (arm.pose.bones['index_04_leaf_' + s].head + arm.pose.bones['thumb_04_leaf_' + s].head) / 2
    for n in names:
        arm.pose.bones[n].rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    return g


# arm IK. The control 'IK_Hand_<S>' sits at the hand's PINCH POINT (between the thumb and index tips in the Hand_pinch
# shape), turned like the hand; its child 'IK_Wrist_<S>' (hidden, locked) sits at the wrist and is the IK target. Moving
# the control onto a contact empty puts the pinch there; turning it pivots the hand about the pinch. Poles behind the
# elbows; the hand copies the control's rotation. Godot follows the same point: grip_points.json -> the shot spec's
# attach 'Pinch_<S>' on hand_<s>.
FACE = (arm.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()     # the body faces -Y in its own space
ctrls = []
GRIP = {}
for s in ('r', 'l'):
    S = s.upper()
    hand, low, up = bones['hand_' + s], bones['lowerarm_' + s], bones['upperarm_' + s]
    mw = arm.matrix_world @ hand.matrix_local
    g = pinch_point(s)
    GRIP[s] = {'armature': list(g), 'hand_local': list(hand.matrix_local.inverted() @ g),
               'godot_skeleton': [g.x, g.z, -g.y]}
    e = bpy.data.objects.new('IK_Hand_' + S, None)
    e.empty_display_type, e.empty_display_size = 'CUBE', 0.025
    C_CTRL.objects.link(e)
    e.matrix_world = Matrix.Translation(arm.matrix_world @ g) @ mw.to_quaternion().to_matrix().to_4x4()
    w = bpy.data.objects.new('IK_Wrist_' + S, None)
    w.empty_display_type, w.empty_display_size = 'PLAIN_AXES', 0.02
    C_CTRL.objects.link(w)
    w.parent = e
    w.matrix_world = Matrix.Translation(mw.translation) @ mw.to_quaternion().to_matrix().to_4x4()
    p = bpy.data.objects.new('Pole_Elbow_' + S, None)
    p.empty_display_type, p.empty_display_size = 'SPHERE', 0.03
    C_CTRL.objects.link(p)
    p.location = (arm.matrix_world @ low.head_local) - FACE * 0.40 + Vector((0, 0, -0.05))
    ik = arm.pose.bones['lowerarm_' + s].constraints.new('IK')
    ik.name = 'Arm IK'
    ik.target, ik.pole_target, ik.chain_count = w, p, 2
    cr = arm.pose.bones['hand_' + s].constraints.new('COPY_ROTATION')
    cr.name = 'Hand follows IK empty'
    cr.target = e
    ctrls += [e, p]
    # pole angle: the one that leaves the rest pose untouched (smallest upper-arm twist)
    best = None
    q0 = (up.matrix_local).to_quaternion()
    for cands in (range(-180, 180, 10), None):          # coarse, then 1 degree around the best
        if cands is None:
            cands = [best[1] + k for k in range(-10, 11)]
        for ang in cands:
            ik.pole_angle = math.radians(ang)
            bpy.context.view_layer.update()
            q = arm.pose.bones['upperarm_' + s].matrix.to_quaternion()
            d = q0.rotation_difference(q).angle
            if best is None or d < best[0]:
                best = (d, ang)
    ik.pole_angle = math.radians(best[1])
    print('HANDOFF IK', S, 'pole angle', best[1], 'rest twist', round(math.degrees(best[0]), 2))
gp = O.get('--grip-out', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'grip_points.json'))
with open(gp, 'w', encoding='utf-8') as f:
    json.dump({'_help': 'The pinch point of each hand (between the thumb and index tips in the Hand_pinch shape) at the rest '
               'pose: in the armature space of the reader (Blender, Z up), in hand_<s> bone space, and in the Godot '
               'skeleton space (Y up). make_spec_contact.py --handoff attaches Pinch_R / Pinch_L there.', **GRIP}, f, indent=1)
print('HANDOFF grip points', gp, {s: [round(v, 4) for v in GRIP[s]['armature']] for s in GRIP})

# ------------------------------------------------------------------ pose library: four hand shapes for both hands
arm.animation_data_create()
finger_bones = [b for b in bones if any(b.name.startswith(f + '_0') for f in POSES['flat']) and '_leaf' not in b.name]
for pname, pose in POSES.items():
    act = bpy.data.actions.new('Hand_' + pname)
    arm.animation_data.action = act
    for b in finger_bones:
        f, j = b.name.split('_')[0], int(b.name.split('_')[1]) - 1
        pb = arm.pose.bones[b.name]
        pb.rotation_quaternion = finger_q(b, pose[f][j])
        pb.keyframe_insert('rotation_quaternion', frame=0, group=b.name)
    act.asset_mark()
    act.asset_data.description = f'Hand shape "{pname}" for both hands (select the finger bones of one hand to apply it to that hand only)'
    act.use_fake_user = True
for b in finger_bones:
    arm.pose.bones[b.name].rotation_quaternion = (1, 0, 0, 0)

# the shot's action: the rest pose at frame 0, nothing else
act = bpy.data.actions.new('e01-01_reader')
arm.animation_data.action = act
for pb in arm.pose.bones:
    pb.keyframe_insert('rotation_quaternion', frame=0, group=pb.name)
for e in ctrls:
    e.animation_data_create()
    e.animation_data.action = bpy.data.actions.new(e.name + '_action')
    e.keyframe_insert('location', frame=0)
    if e.name.startswith('IK_Hand'):
        e.rotation_mode = 'QUATERNION'
        e.rotation_quaternion = e.matrix_world.to_quaternion()
        e.keyframe_insert('rotation_quaternion', frame=0)

# ------------------------------------------------------------------ the book's motion: the spec's tracks, keyed per frame
anim_names = sorted({tr['object'] for tr in spec.d['tracks'] if tr['prop'] in ('pos', 'rot', 'scale')} & set(objs))
for n in anim_names:
    ob = objs[n]
    for f in range(NF):
        tt = f / FPS
        ob.location = spec.prop(n, 'pos', tt)
        ob.rotation_euler = [math.radians(v) for v in spec.prop(n, 'rot', tt)]
        ob.scale = spec.prop(n, 'scale', tt)
        for dp in ('location', 'rotation_euler', 'scale'):
            ob.keyframe_insert(dp, frame=f)
print('HANDOFF keyed', anim_names)

# ------------------------------------------------------------------ contact markers (Godot reads them: export_anim.py)
for o in spec.order:
    mtd = o.get('meta') or {}
    if mtd.get('grab_marker'):
        g0, g1 = mtd['grab_t']
        sc.timeline_markers.new('grab_' + mtd['grab_marker'], frame=int(round(g0 * FPS)))
        sc.timeline_markers.new('release_' + mtd['grab_marker'], frame=int(round(g1 * FPS)))

# ------------------------------------------------------------------ shot camera from paths.json (Godot Y up -> Z up)
P = json.loads(open(O['--paths'], encoding='utf-8').read())[spec.d['id']]
zup = lambda v: [v[0], -v[2], v[1]]
ks = [[k[0], zup(k[1]) + zup(k[2]) + [k[3]], k[4]] for k in P['keys']]
cd = bpy.data.cameras.new('ShotCamera')
cd.sensor_fit, cd.sensor_width, cd.clip_start, cd.clip_end = 'HORIZONTAL', P.get('sensor_mm', 36), 0.03, 200
cam = bpy.data.objects.new('ShotCamera', cd)
tgt = bpy.data.objects.new('ShotTarget', None)
tgt.empty_display_size = 0.05
for x in (cam, tgt):
    C_CAM.objects.link(x)
tt = cam.constraints.new('TRACK_TO')
tt.target, tt.track_axis, tt.up_axis = tgt, 'TRACK_NEGATIVE_Z', 'UP_Y'
for f in range(NF):
    v = ss.sample(ks, f / FPS)
    cam.location, tgt.location, cd.lens = v[0:3], v[3:6], v[6]
    cam.keyframe_insert('location', frame=f)
    tgt.keyframe_insert('location', frame=f)
    cd.keyframe_insert('lens', frame=f)
sc.camera = cam

# ------------------------------------------------------------------ light, voice-over and word markers
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(30))
C_SET.objects.link(sun)
se = sc.sequence_editor_create()
strips = se.strips if hasattr(se, 'strips') else se.sequences
strips.new_sound('VO am_michael', O['--voice'], channel=1, frame_start=0)
tim = json.loads(open(O['--timing'], encoding='utf-8').read())
for s_ in tim['sentences']:
    for w in s_['words']:
        sc.timeline_markers.new('vo:' + w['w'].strip('.,;:!?').lower(), frame=int(round(w['start'] * FPS)))

# ------------------------------------------------------------------ lock everything but the rig and its controls
keep = {arm.name} | {e.name for e in ctrls} | {n for n in objs if IS_CONTACT(n)}
for ob in bpy.data.objects:
    ob.hide_select = ob.name not in keep
txt = bpy.data.texts.new('README_anim')
txt.write("""e01-01 reader: hand animation by hand (round 3, part H). Full guide: studio/guides/ "Hand rigging and animation by hand".

What is here
  Reader_Rig   the Mesh2Motion human (66 bones, five fingers of three bones per hand). Animate it in Pose mode.
  IK_Hand_R/L  hand controls (small cubes) at the PINCH POINT between the thumb and index tips: move and turn them in Object
               mode; the arm follows (IK, chain 2, to the hidden child IK_Wrist_R/L), the hand turns with them.
  Pole_Elbow_R/L  elbow direction (spheres).
  Hand_relaxed / Hand_pinch / Hand_point / Hand_flat   pose assets: select a hand's finger bones, apply from the asset shelf.
  Grip_Cover, Grip_Page_01..06, Entry_Quokka, Rest_R ...  contact empties on the book; they move with the cover and pages.
  Markers      vo:<word> = the voice-over words; grab_<x> / release_<x> = when the hand takes and lets go of the cover or a page.
  Everything else is locked (not selectable). The action e01-01_reader holds only the rest pose at frame 0.

Rules
  Keep the names. Move a grab_/release_ marker if your timing differs: Godot's pages follow the right hand's pinch point
  (where IK_Hand_R sits) between them. At each grab marker the pinch point must be within 30 mm of the page's edge
  (Grip_Page_xx is its corner) or the cover's edge (Grip_Cover). Snap IK_Hand_R to the Grip_ empty and it is.
  Save, then run round3/anim/preview.cmd (or: python -I tools/anim_preview.py). It prints where the preview MP4 is.
  Export path (fixed): round3/pilot/models-anim/e01-01_reader.glb
""")
bpy.ops.wm.save_as_mainfile(filepath=O['--out'], compress=True)
print('HANDOFF saved', O['--out'], 'frames', NF, 'markers', len(sc.timeline_markers), 'objects', len(bpy.data.objects))
