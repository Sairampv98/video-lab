"""Screens for the guide "Hand rigging and animation by hand" (round 3, part H): opens the handoff file in the Blender
window, sets up each view, adds a few DEMO keys (never saved: Blender quits without saving) and captures the window.

    set BLENDER_USER_CONFIG=D:/video-studio-out/round3/blender-edit/config     (private settings, splash off)
    blender --window-fullscreen round3/anim/e01-01_anim.blend --python round3/anim/guide_shots.py -- OUT_DIR
"""
import sys, os, math
import bpy
from mathutils import Vector, Matrix

OUT = sys.argv[sys.argv.index('--') + 1]
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
rig = bpy.data.objects['Reader_Rig']
ikr = bpy.data.objects['IK_Hand_R']
FPS = sc.render.fps
MK = {m.name: m.frame for m in sc.timeline_markers}


def W():
    return bpy.context.window_manager.windows[0]


def area(t):
    return next((a for a in W().screen.areas if a.type == t), None)


def biggest(t):
    return max((a for a in W().screen.areas if a.type == t), key=lambda a: a.width * a.height, default=None)


def region(a, t='WINDOW'):
    return next(r for r in a.regions if r.type == t)


def fcurves(act):
    """all F-curves of an action (Blender 5 keeps them in layers / strips / channel bags)"""
    if hasattr(act, 'layers'):
        return [fc for ly in act.layers for st in ly.strips for cb in st.channelbags for fc in cb.fcurves]
    return list(act.fcurves)


def shot(name):
    a = biggest('VIEW_3D')
    with bpy.context.temp_override(window=W(), area=a):
        bpy.ops.screen.screenshot(filepath=os.path.join(OUT, name + '.png'))
    print('GUIDESHOT', name, flush=True)


def mode(m, ob):
    a = biggest('VIEW_3D')
    for o in sc.objects:
        o.select_set(False)
    ob.hide_select = False
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    with bpy.context.temp_override(window=W(), area=a, region=region(a), active_object=ob, object=ob):
        bpy.ops.object.mode_set(mode=m)


def select_bones(names):
    for b in rig.data.bones:
        sel = b.name in names
        for target in (b, rig.pose.bones[b.name]):
            if hasattr(target, 'select'):
                try:
                    target.select = sel
                except Exception:
                    pass
    if names:
        rig.data.bones.active = rig.data.bones[names[0]]


def view_camera(on=True):
    a = biggest('VIEW_3D')
    sp = a.spaces.active
    sp.shading.type, sp.shading.color_type = 'SOLID', 'MATERIAL'
    sc.camera.hide_set(on is False)
    sp.region_3d.view_perspective = 'CAMERA' if on else 'PERSP'
    if on:
        with bpy.context.temp_override(window=W(), area=a, region=region(a)):
            bpy.ops.view3d.view_center_camera()


def props(ctx):
    a = area('PROPERTIES')
    if a:
        try:
            a.spaces.active.context = ctx
        except TypeError:
            pass


def anim_area(ui):
    a = next((x for x in W().screen.areas if x.ui_type in ('DOPESHEET', 'FCURVES', 'TIMELINE')), None)
    if a:
        a.ui_type = ui
        with bpy.context.temp_override(window=W(), area=a, region=region(a)):
            try:
                (bpy.ops.graph.view_all if ui == 'FCURVES' else bpy.ops.action.view_all)()
            except Exception as e:
                print('view_all', e)


def hand_frame_rotation(grip):
    """the IK empty's world rotation that puts the hand's fingers along the grip's +Y and its palm along the grip's -Z"""
    hb = rig.data.bones['hand_r']
    rb = (rig.matrix_world @ hb.matrix_local).to_3x3().normalized()
    y = rb.col[1].normalized()
    z = Vector((0, 0, 1))
    x = y.cross(z).normalized()
    z = x.cross(y)
    h_rest = Matrix((x, y, z)).transposed()
    return grip.matrix_world.to_3x3().normalized() @ h_rest.inverted() @ rb


def key_ik(frame, loc, rot):
    sc.frame_set(frame)
    ikr.location = loc
    ikr.rotation_mode = 'QUATERNION'
    ikr.rotation_quaternion = rot.to_quaternion()
    ikr.keyframe_insert('location', frame=frame)
    ikr.keyframe_insert('rotation_quaternion', frame=frame)


def setup():
    W().workspace = bpy.data.workspaces['Animation']
    # the Solid view shows each material's viewport colour: copy the base colour into it (this session only, not saved)
    for m in bpy.data.materials:
        nt = m.node_tree
        bsdf = nt and next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf:
            m.diffuse_color = bsdf.inputs['Base Color'].default_value
            lk = bsdf.inputs['Base Color'].links
            if lk and lk[0].from_node.type == 'TEX_IMAGE' and lk[0].from_node.image:     # textured: its mean colour
                img = lk[0].from_node.image
                px = img.pixels[:]
                n = len(px) // 4
                m.diffuse_color = (sum(px[0::4]) / n, sum(px[1::4]) / n, sum(px[2::4]) / n, 1)
    for a in W().screen.areas:
        if a.type == 'VIEW_3D':
            a.spaces.active.shading.type = 'SOLID'
            a.spaces.active.shading.color_type = 'MATERIAL'
        if a.type == 'DOPESHEET_EDITOR':
            for sp in a.spaces:
                if hasattr(sp, 'show_region_ui'):
                    sp.show_region_ui = False


def s01_layout():
    sc.frame_set(MK.get('grab_cover', 80))
    mode('POSE', rig)
    select_bones(['hand_r'])
    view_camera(True)
    anim_area('DOPESHEET')


def s02_ik():
    select_bones(['lowerarm_r'])
    props('BONE_CONSTRAINT')
    view_camera(False)
    a = biggest('VIEW_3D')
    with bpy.context.temp_override(window=W(), area=a, region=region(a)):
        bpy.ops.view3d.view_selected()
        a.spaces.active.region_3d.view_distance = 1.4


def s03_poses():
    names = [b.name for b in rig.data.bones if b.name.endswith('_r') and b.name.split('_')[0] in ('thumb', 'index', 'middle', 'ring', 'pinky')]
    select_bones(names)
    act = bpy.data.actions['Hand_pinch']                        # show the pinch shape on the right hand (demo, not saved)
    for fc in fcurves(act):
        bn = fc.data_path.split('"')[1]
        if bn.endswith('_r'):
            rig.pose.bones[bn].rotation_quaternion[fc.array_index] = fc.evaluate(0)
    a = biggest('VIEW_3D')
    sp = a.spaces.active
    try:
        sp.show_region_asset_shelf = True
    except Exception as e:
        print('asset shelf', e)
    hb = rig.matrix_world @ rig.data.bones['hand_r'].head_local
    sp.region_3d.view_location = hb
    sp.region_3d.view_distance = 0.45
    props('BONE')


def s04_blocking():
    mode('OBJECT', rig)
    g = bpy.data.objects['Grip_Cover']
    sc.frame_set(0)
    rest_loc = ikr.location.copy()
    rest_rot = ikr.matrix_world.to_3x3()
    t = lambda s: int(round(s * FPS))
    key_ik(0, rest_loc, rest_rot)
    key_ik(t(1.9), rest_loc, rest_rot)
    sc.frame_set(MK.get('grab_cover', t(3.35)))
    lift = Vector((0, 0, 0.06))
    key_ik(t(2.8), g.matrix_world.translation + lift, hand_frame_rotation(g))
    key_ik(MK.get('grab_cover', t(3.35)), g.matrix_world.translation, hand_frame_rotation(g))
    for fc in fcurves(ikr.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'
    mode('OBJECT', ikr)
    sc.frame_set(MK.get('grab_cover', t(3.35)))
    view_camera(True)
    anim_area('DOPESHEET')
    props('OBJECT')


def s05_graph():
    for fc in fcurves(ikr.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = 'BEZIER'
            k.easing = 'AUTO'
    sc.frame_set(int(round(2.9 * FPS)))
    anim_area('FCURVES')


def s06_childof():
    p = bpy.data.objects['Grip_Page_01']
    c = ikr.constraints.new('CHILD_OF')
    c.name = 'Hold page 01'
    c.target = p
    g0, g1 = MK.get('grab_page_01', 250), MK.get('release_page_01', 270)
    sc.frame_set(g0)
    c.influence = 1.0
    c.set_inverse_pending = True
    for f, v in ((g0 - 1, 0.0), (g0, 1.0), (g1, 1.0), (g1 + 1, 0.0)):
        c.influence = v
        c.keyframe_insert('influence', frame=f)
    sc.frame_set(int((g0 + g1) / 2))
    props('CONSTRAINT')
    anim_area('DOPESHEET')
    view_camera(True)


def s07_markers():
    sc.frame_set(MK.get('grab_page_01', 250))
    a = next((x for x in W().screen.areas if x.ui_type in ('DOPESHEET', 'FCURVES')), None)
    if a:
        a.ui_type = 'DOPESHEET'
        with bpy.context.temp_override(window=W(), area=a, region=region(a)):
            try:
                bpy.ops.action.view_frame()
            except Exception as e:
                print('view_frame', e)


STEPS = [setup, s01_layout, lambda: shot('01_layout'), s02_ik, lambda: shot('02_ik'), s03_poses, lambda: shot('03_poses'),
         s04_blocking, lambda: shot('04_blocking'), s05_graph, lambda: shot('05_graph'), s06_childof, lambda: shot('06_childof'),
         s07_markers, lambda: shot('07_markers')]
it = iter(STEPS)


def tick():
    try:
        f = next(it)
    except StopIteration:
        bpy.ops.wm.quit_blender()
        return None
    try:
        f()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print('GUIDESHOT step failed', getattr(f, '__name__', f), e, flush=True)
    return 1.5


bpy.app.timers.register(tick, first_interval=4.0)
