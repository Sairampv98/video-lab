"""Sample s16 (M16 Blender EEVEE stills): the Episode 1 thumbnail and the end card, rendered headless.

  blender -b --factory-startup --python-exit-code 1 -P stills.py -- --mode thumb|end --out x.png [--samples 32]

thumb: the Episode 1 array (ep01_binary_search.glb), low angle, the found cell 12 glowing teal, a 3D "BINARY SEARCH".
end:   "NEXT" and "The coat check problem" over a coat-check counter built from primitives (hooks, coats, tags).
Both: a cyclorama (floor bending up into a wall), key/fill/rim area lights, EEVEE, AgX. Fonts are OFL (Inter).
"""
import argparse, math, os, sys, time
import bpy, bmesh
from mathutils import Vector
def ancestors(o):
    while o.parent:
        o = o.parent
        yield o

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument('--mode', required=True); ap.add_argument('--out', required=True); ap.add_argument('--samples', type=int, default=32)
a = ap.parse_args(argv); t0 = time.time()
STUDIO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try: sc.render.engine = e; break
    except TypeError: continue
sc.eevee.taa_render_samples = a.samples
for attr in ('use_shadows', 'use_raytracing'):
    if hasattr(sc.eevee, attr): setattr(sc.eevee, attr, True)
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except TypeError: pass
world = bpy.data.worlds.new('World'); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.80, 0.78, 0.74, 1); bg.inputs[1].default_value = 0.3
def mat(name, rgb, rough=0.5, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = emit
    return m
def srgb(h): h = h.lstrip('#'); return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))
def cyclorama(x0, x1, y0, wall_y, rgb):
    bpy.ops.mesh.primitive_plane_add(size=1); cyc = bpy.context.object; me = cyc.data; bm = bmesh.new()
    prof = [(y, 0.0) for y in (y0, wall_y - 4, wall_y)] + [(wall_y + 1.5 * math.sin(k / 8 * math.pi / 2), 1.5 * (1 - math.cos(k / 8 * math.pi / 2))) for k in range(1, 9)] + [(wall_y + 1.5, 9)]
    rows = [[bm.verts.new((x, y, z)) for y, z in prof] for x in (x0, x1)]
    for i in range(len(prof) - 1): bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat('Backdrop', rgb, rough=0.9))
def area(name, loc, energy, size, rgb, target):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size; l.color = rgb
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
def text(body, loc, size, rgb, font='Inter-ExtraBold.otf', rot_z=0.0, extrude=0.05, emit=0.0, align='LEFT'):
    cu = bpy.data.curves.new('T', 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude; cu.bevel_depth = 0.008; cu.align_x = align
    cu.font = bpy.data.fonts.load(os.path.join(STUDIO, 'fonts', font))
    t = bpy.data.objects.new('T', cu); sc.collection.objects.link(t); t.location = loc; t.rotation_euler = (math.radians(90), 0, math.radians(rot_z))
    cu.materials.append(mat('Ink', rgb, rough=0.35, emit=emit)); return t
def camera(loc, look, lens):
    cd = bpy.data.cameras.new('Cam'); cd.lens = lens; cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = loc; cam.rotation_euler = (Vector(look) - cam.location).to_track_quat('-Z', 'Y').to_euler(); return cam
def box(name, loc, dims, rgb, rough=0.5, emit=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name; o.scale = dims
    bpy.ops.object.modifier_add(type='BEVEL'); o.modifiers[-1].width = min(dims) * 0.08; o.modifiers[-1].segments = 3
    o.data.materials.append(mat(name, rgb, rough, emit)); return o
INK, CREAM, TEAL, AMBER, BLUE, RED, ORANGE = (srgb(c) for c in ('#1B1F2A', '#FFFBF2', '#2EC4B6', '#F5B731', '#3B82F6', '#EF4444', '#F97316'))
if a.mode == 'thumb':
    cyclorama(-24, 24, -16, 5, srgb('#EDE6D8'))
    bpy.ops.import_scene.gltf(filepath=os.path.join(STUDIO, 'assets', 'glb', 'ep01_binary_search.glb'))
    keep = ('ArrayRow', 'Cell_', 'Val_', 'Idx_', 'Ptr_', 'Pointers', 'RangeBar')
    for o in list(bpy.context.selected_objects):
        chain = [o.name] + [p.name for p in ancestors(o)]
        if not any(n.startswith(keep) for n in chain) or any(n.startswith(('Cell_Ghost', 'Val_Ghost', 'Dictionary', 'Tablet', 'NumberLine', 'Book_', 'Wedge_')) for n in chain):
            bpy.data.objects.remove(o, do_unlink=True)
    cream, teal, ink, out = mat('Cell', CREAM, 0.45), mat('Found', TEAL, 0.35, emit=2.5), mat('InkM', INK, 0.4), mat('Out', srgb('#8C8577'), 0.6)
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        chain = [o.name] + [p.name for p in ancestors(o)]
        cell = next((n for n in chain if n.startswith('Cell_')), None)
        if any(n.startswith(('Val_', 'Idx_')) for n in chain) or 'Label' in o.name: m = ink
        elif cell == 'Cell_12': m = teal
        elif cell and int(cell[5:7]) < 12: m = out
        elif cell: m = cream
        elif any(n.startswith('Ptr_Low') for n in chain): m = mat('Low', BLUE, 0.4)
        elif any(n.startswith('Ptr_High') for n in chain): m = mat('High', RED, 0.4)
        elif any(n.startswith('Ptr_Mid') for n in chain): m = mat('Mid', AMBER, 0.4)
        else: m = cream
        o.data.materials.clear(); o.data.materials.append(m)
        if cell == 'Cell_12' and o.parent and o.parent.name == 'Cell_12': pass
    c12 = bpy.data.objects.get('Cell_12')
    if c12: c12.location.z += 0.35
    for n in ('Ptr_Low', 'Ptr_Mid', 'Ptr_High'):          # all three pointers on the found cell, as at the end of the search
        o = bpy.data.objects.get(n)
        if o: o.location.x += {'Ptr_Low': 12, 'Ptr_Mid': 5, 'Ptr_High': -3}[n]
    # one arrow on the found cell reads better in a thumbnail: hide low/high and every pointer label
    for o in bpy.data.objects:
        chain = [o.name] + [q.name for q in ancestors(o)]
        if any(c.startswith(('Ptr_Low', 'Ptr_High')) for c in chain) or (any(c.startswith('Ptr_') for c in chain) and 'Label' in o.name):
            o.hide_render = True
    text('BINARY', (-9.2, 3.2, 3.9), 2.2, INK); text('SEARCH', (-9.2, 3.2, 1.8), 2.2, INK)   # above the cell row
    text('EPISODE 1', (-9.0, 3.1, 6.0), 0.75, srgb('#B07A00'), font='Inter-Bold.otf')
    pt = bpy.data.lights.new('Glow', 'POINT'); pt.energy = 300; pt.color = TEAL; g = bpy.data.objects.new('Glow', pt); sc.collection.objects.link(g); g.location = (4.5, -1.0, 1.6)
    area('Key', (-2, -8, 7), 2200, 5, (1.0, 0.93, 0.84), (2, 0, 0)); area('Fill', (10, -6, 3), 500, 5, (0.8, 0.88, 1.0), (3, 0, 0)); area('Rim', (4, 6, 6), 1500, 3, (1, 1, 1), (4, 0, 0))
    camera((7.6, -9.4, 2.4), (-0.6, 0, 1.9), 32)
else:
    cyclorama(-16, 16, -12, 3.2, srgb('#1F2737'))
    # counter in the right half, title in the left half: they must not overlap
    box('Counter', (3.75, 0, 0.55), (4.9, 1.1, 1.1), srgb('#6B4A2E'), 0.5); box('Top', (3.75, 0, 1.13), (5.2, 1.3, 0.08), srgb('#3A2A1C'), 0.3)
    box('Rail', (3.95, 2.2, 2.9), (5.3, 0.08, 0.08), srgb('#C9C1B1'), 0.25)
    import random; random.seed(4)
    coats = ['#3B82F6', '#EF4444', '#2EC4B6', '#8B5CF6', '#F5B731', '#4A5262', '#F97316', '#3A4558']
    for k in range(6):
        x = 1.9 + k * 0.82
        box(f'Coat{k}', (x, 2.2, 2.05), (0.62, 0.32, 1.55), srgb(coats[k]), 0.8, rot=(0, 0, math.radians(random.uniform(-6, 6))))
        box(f'Tag{k}', (x + 0.18, 1.95, 2.55), (0.2, 0.04, 0.28), srgb('#FFFBF2'), 0.6)
        text(str(k + 1), (x + 0.12, 1.92, 2.5), 0.16, INK, font='Inter-Bold.otf', extrude=0.01)
    box('Ticket', (2.6, -0.2, 1.2), (0.38, 0.55, 0.02), srgb('#F97316'), 0.5, rot=(0, 0, math.radians(14)))
    text('NEXT', (-6.6, 1.0, 3.5), 0.7, AMBER, font='Inter-Bold.otf', emit=0.6)
    text('The coat', (-6.6, 1.0, 2.45), 0.85, srgb('#F7F3EA'), emit=0.2); text('check problem', (-6.6, 1.0, 1.45), 0.85, srgb('#F7F3EA'), emit=0.2)
    area('Key', (-3, -7, 7), 1800, 5, (1.0, 0.9, 0.78), (0, 1, 1.5)); area('Fill', (8, -5, 3), 400, 5, (0.7, 0.82, 1.0), (1, 1, 1.5))
    sp = bpy.data.lights.new('Spot', 'SPOT'); sp.energy = 2500; sp.spot_size = math.radians(40); sp.color = (1, 0.85, 0.6)
    so = bpy.data.objects.new('Spot', sp); sc.collection.objects.link(so); so.location = (2, -2, 7); so.rotation_euler = (Vector((2, 1.5, 1)) - so.location).to_track_quat('-Z', 'Y').to_euler()
    camera((0.2, -13.0, 2.7), (-0.2, 0.5, 2.1), 35)
sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = a.out
t1 = time.time(); bpy.ops.render.render(write_still=True)
print(f'RESULT {{"out": "{a.out}", "mode": "{a.mode}", "engine": "{sc.render.engine}", "setup_s": {t1 - t0:.1f}, "render_s": {time.time() - t1:.1f}}}')
