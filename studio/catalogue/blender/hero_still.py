"""Blender EEVEE hero still (thumbnail or end card) for Episode 3, rendered headless.

  blender -b --factory-startup -P catalogue/blender/hero_still.py -- --glb catalogue/sculta/plate_dispenser.glb \
      --font fonts/Inter-Bold.otf --out $STUDIO_OUT/blender/hero_ep03.png [--samples 32] [--engine eevee|workbench|cycles]

How it works: Blender starts with no window (-b) and no user settings (--factory-startup), runs this script, which
builds the whole scene in code: imports the GLB (glTF is Y-up; Blender converts it to Z-up), adds a floor that curves
up into a backdrop (a "cyclorama", so there is no horizon line), three area lights (key, fill, rim), a camera, and a
3D title made from an OFL font. EEVEE is Blender's real-time rasterising engine: it shades with the GPU in a fixed
number of samples (each sample jitters the camera and light positions a little, and the samples are averaged), so
the time is predictable. AgX tone mapping turns scene light into display colours without harsh clipping.
"""
import argparse, math, os, sys, time
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--glb', required=True); ap.add_argument('--out', required=True); ap.add_argument('--font', default='')
ap.add_argument('--samples', type=int, default=32); ap.add_argument('--engine', default='eevee')
ap.add_argument('--res', default='1920x1080'); ap.add_argument('--title', default='LAST IN, FIRST OUT')
a = ap.parse_args(argv)
t0 = time.time()

# 1. empty scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
W, H = map(int, a.res.split('x'))
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100

# 2. engine: Blender 4.2 to 4.4 call EEVEE 'BLENDER_EEVEE_NEXT', 5.x calls it 'BLENDER_EEVEE'
eng = {'eevee': ['BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'], 'workbench': ['BLENDER_WORKBENCH'], 'cycles': ['CYCLES']}[a.engine]
for e in eng:
    try:
        sc.render.engine = e
        break
    except TypeError:
        continue
print('ENGINE', sc.render.engine)
if sc.render.engine.startswith('BLENDER_EEVEE'):
    sc.eevee.taa_render_samples = a.samples
    for attr, val in (('use_shadows', True), ('use_raytracing', True)):
        if hasattr(sc.eevee, attr):
            setattr(sc.eevee, attr, val)
elif sc.render.engine == 'CYCLES':
    sc.cycles.samples = a.samples
    sc.cycles.device = 'CPU'
sc.view_settings.view_transform = 'AgX'
try:
    sc.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass

# 3. world: soft warm-grey light from every direction
world = bpy.data.worlds.new('World'); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.80, 0.78, 0.74, 1); bg.inputs[1].default_value = 0.35


def mat(name, rgb, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m


# 4. cyclorama: a floor that bends up into a wall, so the background has no edge
bpy.ops.mesh.primitive_plane_add(size=1)
cyc = bpy.context.object; cyc.name = 'Cyclorama'
me = cyc.data
import bmesh
bm = bmesh.new()
prof = [(y, 0.0) for y in (-8, -2, 2)] + [(2 + 1.5 * math.sin(k / 8 * math.pi / 2), 1.5 * (1 - math.cos(k / 8 * math.pi / 2))) for k in range(1, 9)] + [(3.5, 6)]
rows = []
for x in (-10, 10):
    rows.append([bm.verts.new((x, y, z)) for y, z in prof])
for i in range(len(prof) - 1):
    bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
bm.to_mesh(me); bm.free()
for p in me.polygons:
    p.use_smooth = True
me.materials.append(mat('Backdrop', (0.93, 0.89, 0.82), rough=0.9))

# 5. the hero model
bpy.ops.import_scene.gltf(filepath=a.glb)
objs = [o for o in bpy.context.selected_objects if o.type == 'MESH']
lo = Vector((min(v[i] for o in objs for v in (o.matrix_world @ Vector(c) for c in o.bound_box)) for i in range(3)))
hi = Vector((max(v[i] for o in objs for v in (o.matrix_world @ Vector(c) for c in o.bound_box)) for i in range(3)))
size = max(hi - lo)
root = bpy.data.objects.new('Hero', None); sc.collection.objects.link(root)
for o in bpy.context.selected_objects:
    if o.parent is None:
        o.parent = root
s = 2.4 / size                                     # scale the prop to 2.4 m tall-ish
root.scale = (s, s, s)
root.location = (-1.2 - (lo.x + hi.x) / 2 * s, -(lo.y + hi.y) / 2 * s, -lo.z * s)
print('MODEL', len(objs), 'meshes, size', round(size, 3))

# 6. lights: key (warm, big, soft), fill (cool, weak), rim (behind, picks out the edges)
def area(name, loc, energy, size, rgb):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size; l.color = rgb
    o = bpy.data.objects.new(name, l); o.location = loc; sc.collection.objects.link(o)
    d = Vector((-1.2, 0, 1.2)) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
area('Key', (-4.5, -4.0, 5.0), 900, 3.0, (1.0, 0.93, 0.84))
area('Fill', (4.0, -5.0, 2.5), 250, 4.0, (0.80, 0.88, 1.0))
area('Rim', (-0.5, 4.5, 4.5), 700, 2.0, (1.0, 1.0, 1.0))

# 7. title as real 3D text, in an OFL font
if a.font:
    cu = bpy.data.curves.new('Title', 'FONT'); cu.body = a.title.replace(', ', ',\n'); cu.size = 0.62; cu.space_line = 0.95
    cu.font = bpy.data.fonts.load(os.path.abspath(a.font)); cu.extrude = 0.04; cu.bevel_depth = 0.006
    t = bpy.data.objects.new('Title', cu); sc.collection.objects.link(t)
    t.location = (0.6, 0.2, 1.55); t.rotation_euler = (math.radians(90), 0, math.radians(-8))
    t.data.materials.append(mat('TitleInk', (0.06, 0.07, 0.10), rough=0.35))

# 8. camera: 50 mm, a little above, looking slightly down
cd = bpy.data.cameras.new('Cam'); cd.lens = 50
cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0.4, -9.0, 2.6)
cam.rotation_euler = (Vector((0.4, 0, 1.25)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = a.out
t1 = time.time()
bpy.ops.render.render(write_still=True)
print(f'RESULT {{"out": "{a.out}", "engine": "{sc.render.engine}", "samples": {a.samples}, "setup_s": {t1 - t0:.1f}, "render_s": {time.time() - t1:.1f}}}')
