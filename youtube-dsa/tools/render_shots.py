"""Render 3D shots from a JSON shot list with Blender's Workbench engine (no graphics card needed).
Run: blender -b -P tools/render_shots.py -- work/shots_ep01.json [shot_id ...]"""
import bpy, sys, json, os, math, subprocess, shutil
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]
spec = json.load(open(args[0])); only = set(args[1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=spec['glb'])
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = True
sh.show_cavity = True; sh.cavity_type = 'WORLD'; sh.show_object_outline = True; sh.object_outline_color = (0.12, 0.12, 0.12)
sc.display.shadow_focus = 0.7; sc.display.shadow_shift = 0.15
sc.display.render_aa = 'FXAA'
w = bpy.data.worlds.new('W'); sc.world = w; w.color = (0.93, 0.93, 0.91)
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = spec.get('res', [1920, 1080])
sc.render.image_settings.file_format = 'PNG'
cam = bpy.data.objects.new('ShotCam', bpy.data.cameras.new('ShotCam')); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('ShotTarget', None); sc.collection.objects.link(tgt)
con = cam.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
for o in bpy.data.objects:
    if o.rotation_mode == 'QUATERNION':
        e = o.rotation_quaternion.to_euler(); o.rotation_mode = 'XYZ'; o.rotation_euler = e
bpy.context.view_layer.update()
base_world = {o.name: o.matrix_world.copy() for o in bpy.data.objects}
base = {o.name: (o.location.copy(), o.rotation_euler.copy(), o.scale.copy()) for o in bpy.data.objects}
mat_base = {m.name: tuple(m.diffuse_color) for m in bpy.data.materials}
def set_hidden(o, v):
    o.hide_render = v
    for c in o.children_recursive: c.hide_render = v
for shot in spec['shots']:
    if only and shot['id'] not in only: continue
    out = os.path.join(spec['out_dir'], shot['id']); os.makedirs(out, exist_ok=True)
    for o in bpy.data.objects:
        o.animation_data_clear()
        if o.data is not None and getattr(o.data, 'animation_data', None): o.data.animation_data_clear()
        if o.name in base: o.location, o.rotation_euler, o.scale = base[o.name]
        o.hide_render = False
    for m in bpy.data.materials:
        if m.animation_data: m.animation_data_clear()
        if m.name in mat_base: m.diffuse_color = mat_base[m.name]
    for name in shot.get('hide', []):
        if name in bpy.data.objects: set_hidden(bpy.data.objects[name], True)
    for name, vec in shot.get('set', []):  # static placement: [obj, [prop, value]]
        o = bpy.data.objects[name]; setattr(o, vec[0], vec[1])
    for name, prop, val, f in shot.get('keys', []):
        o = bpy.data.objects[name]
        if prop == 'rotation_euler': val = [math.radians(v) for v in val]
        if prop == 'dloc':  # move by a world-space offset from where the object starts
            prop = 'location'; target = base_world[name].translation + Vector(val)
            if o.parent: target = (o.parent.matrix_world @ o.matrix_parent_inverse).inverted() @ target
            val = target
        if prop == 'scale': val = [b * v for b, v in zip(base[name][2], val)]
        if prop == 'drot': prop = 'rotation_euler'; val = [b + math.radians(v) for b, v in zip(base[name][1], val)]
        setattr(o, prop, val); o.keyframe_insert(prop, frame=f)
    for name, rgba, f in shot.get('mat', []):
        m = bpy.data.materials[name]; m.diffuse_color = mat_base[name] if rgba == 'base' else rgba
        m.keyframe_insert('diffuse_color', frame=f)
    for f, loc, target, lens in shot['cam']:
        cam.location = loc; cam.keyframe_insert('location', frame=f)
        tgt.location = target; tgt.keyframe_insert('location', frame=f)
        cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
    if shot.get('ease') == 'linear':
        for o in (cam, tgt):
            for fc in o.animation_data.action.fcurves if o.animation_data and hasattr(o.animation_data.action, 'fcurves') else []:
                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    sc.render.fps = shot.get('fps', 24)
    sc.frame_start = 1; sc.frame_end = shot['frames']
    if shot.get('still'):
        sc.frame_set(shot['frames']); sc.render.filepath = os.path.join(out, 'last.png')
        bpy.ops.render.render(write_still=True)
    else:
        sc.render.filepath = os.path.join(out, 'f_')
        bpy.ops.render.render(animation=True)
        last = os.path.join(out, 'f_%04d.png' % shot['frames'])
        shutil.copyfile(last, os.path.join(out, 'last.png'))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(shot.get('fps', 24)), '-i', os.path.join(out, 'f_%04d.png'),
                        '-r', '24', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', os.path.join(out, 'clip.mp4')])
        for fn in os.listdir(out):
            if fn.startswith('f_') and fn.endswith('.png'): os.remove(os.path.join(out, fn))
    print('SHOT DONE', shot['id'], flush=True)
