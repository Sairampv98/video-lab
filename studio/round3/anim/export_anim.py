"""Export the reader's animation from the hand-animation handoff file, for Godot (round 3, part H).

    blender -b round3/anim/e01-01_anim.blend --python round3/anim/export_anim.py -- [--glb PATH] [--markers PATH]

Writes:
  * the GLB with Reader_Rig and Reader_Body only, and one animation sampled over the whole shot (frames 0 .. end, every
    frame, with the IK, Copy Rotation and Child Of constraints baked into bone keys, so Godot needs no IK). The
    armature is exported at the origin: the shot spec's 'Reader' node gives its place. The animation is named after the
    scene ('e01-01_reader'), which is the clip name the shot spec plays from shot time 0;
  * a markers JSON: every timeline marker except the voice-over words ('vo:...'), in seconds:
    {"fps": 24, "markers": {"grab_cover": 3.35, "release_cover": 9.17, "grab_page_01": ...}}.
Defaults for both paths are stored in the .blend (scene properties 'export_glb' and 'markers_json').
"""
import sys, os, json
import bpy
import mathutils

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
O = dict(zip(argv[0::2], argv[1::2]))
sc = bpy.context.scene
glb = O.get('--glb') or sc.get('export_glb')
mk = O.get('--markers') or sc.get('markers_json')
rig = bpy.data.objects['Reader_Rig']
body = bpy.data.objects['Reader_Body']
for o in bpy.context.view_layer.objects:
    o.select_set(False)
for o in (rig, body):
    o.hide_select = False
    o.select_set(True)
bpy.context.view_layer.objects.active = rig
# Bake what the constraints do (arm IK, hand rotation, Child Of holds) into plain bone keys, in the armature's own
# space; then put the armature at the origin: Godot places the model under the shot's 'Reader' node, which already
# stands where Reader_Rig stands in this file. Nothing is saved: the .blend keeps the IK setup.
mw = rig.matrix_world.copy()
bpy.ops.object.mode_set(mode='POSE')
bpy.ops.pose.select_all(action='SELECT')
bpy.ops.nla.bake(frame_start=sc.frame_start, frame_end=sc.frame_end, step=1, only_selected=False, visual_keying=True,
                 clear_constraints=True, clear_parents=False, use_current_action=True, clean_curves=False,
                 bake_types={'POSE'})
bpy.ops.object.mode_set(mode='OBJECT')
rig.animation_data.action.name = sc.name
rig.matrix_world = mathutils.Matrix.Identity(4)
bpy.context.view_layer.update()
print('EXPORT baked', len(rig.pose.bones), 'bones, frames', sc.frame_start, '..', sc.frame_end, '; rig was at', [round(v, 4) for v in mw.translation])
os.makedirs(os.path.dirname(glb), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
                          export_animations=True, export_animation_mode='SCENE', export_force_sampling=True,
                          export_frame_range=True, export_frame_step=1, export_skins=True, export_def_bones=False,
                          export_optimize_animation_size=False, export_materials='EXPORT')


def rename_animation(path, name):
    """the glTF exporter names a scene-sampled animation after the armature; the shot plays it by the scene's name"""
    import struct
    data = open(path, 'rb').read()
    n = struct.unpack('<I', data[12:16])[0]
    js = json.loads(data[20:20 + n])
    for a in js.get('animations', []):
        a['name'] = name
    chunk = json.dumps(js, separators=(',', ':')).encode('utf-8')
    chunk += b' ' * (-len(chunk) % 4)
    rest = data[20 + n:]
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(chunk) + len(rest)) + struct.pack('<II', len(chunk), 0x4E4F534A) + chunk + rest
    open(path, 'wb').write(out)


rename_animation(glb, sc.name)
print('EXPORT glb', glb, os.path.getsize(glb), 'bytes, frames', sc.frame_start, '..', sc.frame_end, 'at', sc.render.fps, 'fps')
if mk:
    fps = sc.render.fps / sc.render.fps_base
    m = {x.name: round(x.frame / fps, 4) for x in sc.timeline_markers if not x.name.startswith('vo:')}
    os.makedirs(os.path.dirname(mk), exist_ok=True)
    with open(mk, 'w', encoding='utf-8') as f:
        json.dump({'fps': fps, 'source': bpy.data.filepath, 'markers': dict(sorted(m.items(), key=lambda kv: kv[1]))}, f, indent=1)
    print('EXPORT markers', mk, len(m))
