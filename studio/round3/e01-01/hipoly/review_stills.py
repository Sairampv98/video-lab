"""Review stills of the high-poly build (Blender Workbench, textures on):
    blender -b OUT/hipoly_build.blend --python review_stills.py -- OUT/review"""
import sys, math, bpy
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light, sh.color_type = 'STUDIO', 'TEXTURE'
sh.show_cavity, sh.cavity_type = True, 'WORLD'
sh.show_shadows = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sc.render.film_transparent = False
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
sc.collection.objects.link(cam)
sc.camera = cam
BOOK = Vector((-0.13, -0.04, 0.92))
for name, loc, tgt, lens, hide in [
    ('dictionary_closed', BOOK + Vector((0.42, -0.38, 0.30)), BOOK + Vector((0.10, 0, 0.03)), 70, ['desk', 'props']),
    ('dictionary_spine', BOOK + Vector((-0.26, -0.22, 0.10)), BOOK + Vector((0.0, 0, 0.036)), 85, ['desk', 'props']),
    ('dictionary_edges', BOOK + Vector((0.30, -0.30, 0.06)), BOOK + Vector((0.18, -0.12, 0.03)), 120, ['desk', 'props']),
    ('desk_props', Vector((0.9, -1.4, 1.45)), Vector((0.0, 0.0, 0.95)), 40, []),
    ('props_close', Vector((0.55, -0.75, 1.25)), Vector((0.1, 0.12, 1.02)), 50, ['desk'])]:
    for c in bpy.data.collections:
        c.hide_render = c.name in hide
    for o in bpy.data.collections['dictionary'].objects:          # dictionary parts sit at the origin in their files
        if not o.get("_moved"):
            o.location = o.location + BOOK
            o["_moved"] = 1
    cam.location = loc
    cam.data.lens = lens
    d = tgt - loc
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{out}/{name}.png'
    bpy.ops.render.render(write_still=True)
    print('STILL', sc.render.filepath)
