"""Render one hero picture per episode with EEVEE (CPU through Mesa) for the thumbnail.
Run: blender -b -P tools/thumb_render.py -- ep01   (or ep02, ep03)"""
import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
KIT = _os.environ.get('DSA_KIT', _os.path.dirname(_HERE))          # the youtube-dsa folder
WORK = _os.environ.get('DSA_WORK', _os.path.join(KIT, 'work'))     # in-between files
MODELS = _os.environ.get('DSA_MODELS', _os.path.join(KIT, 'models'))  # Kokoro model files
import bpy, sys, math
from mathutils import Vector
ep = sys.argv[sys.argv.index('--') + 1]
CFG = {
 'ep01': ('ep01_binary_search', [-3, -11.5, 5.5], [-1, 0, 0.8], 35, ['NumberLine', 'Tablet', 'Cell_Ghost', 'Dictionary']),
 'ep02': ('ep02_hash_table', [-1.5, -8.5, 3.6], [-0.5, -1.0, 2.3], 32, ['Bag_ISA', 'NameCard', 'ProbeArrow']),
 'ep03': ('ep03_stack', [-3.0, -7.5, 3.4], [-4.2, -0.4, 1.6], 32, ['Cellar', 'Tiles', 'BracketTokens']),
}
glb, loc, tgt, lens, hide = CFG[ep]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=f'{KIT}/assets/{glb}.glb')
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.eevee.taa_render_samples = 32
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.9, 0.9, 0.88, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
for n in hide:
    o = bpy.data.objects.get(n)
    if o:
        o.hide_render = True
        for c in o.children_recursive: c.hide_render = True
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.5; sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35)); sun.data.angle = math.radians(8)
fill = bpy.data.objects.new('Fill', bpy.data.lights.new('Fill', 'AREA')); sc.collection.objects.link(fill)
fill.data.energy = 600; fill.data.size = 8; fill.location = Vector(loc) + Vector((4, 2, 4)); fill.rotation_euler = (math.radians(45), 0, math.radians(30))
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.location = loc; cam.data.lens = lens
cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
if ep == 'ep01':  # show mid pointer over 63, low and high around it
    pass
_os.makedirs(f'{WORK}/thumbs', exist_ok=True)
sc.render.filepath = f'{WORK}/thumbs/{ep}_hero.png'
bpy.ops.render.render(write_still=True)
print('THUMB DONE', ep)
