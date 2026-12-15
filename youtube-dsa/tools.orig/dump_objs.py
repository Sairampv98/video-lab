"""List every object in a .glb with its position (Blender coordinates), for planning shots.
Run: blender -b -P tools/dump_objs.py -- assets/ep01_binary_search.glb work/objs_ep01_binary_search.json"""
import bpy, sys, json
from mathutils import Vector
glb, out = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
d = {}
for o in bpy.data.objects:
    if o.parent is None or o.parent.parent is None or o.name.startswith(('Ptr','Cell_','Bag_','Hook_','Plate','Tile_','Tok_','Tray','Book','Tablet','Range','Guess','Hash','Name','Probe','Dispenser','Cellar','Counter')):
        mw = o.matrix_world
        if o.type == 'MESH':
            cs = [mw @ Vector(c) for c in o.bound_box]
        else:
            cs = [mw @ Vector(c) for ch in o.children_recursive if ch.type=='MESH' for c in ch.bound_box] or [mw.translation]
        mn = [round(min(c[i] for c in cs),2) for i in range(3)]; mx = [round(max(c[i] for c in cs),2) for i in range(3)]
        d[o.name] = {'loc': [round(v,2) for v in mw.translation], 'min': mn, 'max': mx, 'parent': o.parent.name if o.parent else None}
json.dump(d, open(out,'w'), indent=0)
