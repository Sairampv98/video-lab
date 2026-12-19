"""Blender 5.3 EEVEE hero thumbnail for Episode 5 (Linked Lists — No Numbered Slots)."""
import argparse, json, math, os, struct, sys, tempfile, time
import bpy
import bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--glb', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--font', required=True)
ap.add_argument('--samples', type=int, default=32)
ap.add_argument('--res', default='1920x1080')
a = ap.parse_args(argv)
t0 = time.time()


def clean_glb_for_blender(src_glb, dst_glb):
    raw = open(src_glb, 'rb').read()
    magic, ver, length = struct.unpack('<3I', raw[:12])
    c_len, c_type = struct.unpack('<2I', raw[12:20])
    doc = json.loads(raw[20:20 + c_len].decode('utf-8'))
    for k in ('extensionsUsed', 'extensionsRequired'):
        if k in doc and 'KHR_node_visibility' in doc[k]:
            doc[k] = [e for e in doc[k] if e != 'KHR_node_visibility']
            if not doc[k]:
                del doc[k]
    for node in doc.get('nodes', []):
        ext = node.get('extensions')
        if ext and 'KHR_node_visibility' in ext:
            del ext['KHR_node_visibility']
            if not ext:
                del node['extensions']
    j_bytes = json.dumps(doc, separators=(',', ':')).encode('utf-8')
    j_bytes += b' ' * ((-len(j_bytes)) % 4)
    rest = raw[20 + c_len:]
    total_len = 12 + 8 + len(j_bytes) + len(rest)
    with open(dst_glb, 'wb') as f:
        f.write(struct.pack('<3I2I', magic, ver, total_len, len(j_bytes), c_type))
        f.write(j_bytes)
        f.write(rest)


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
W, H = map(int, a.res.split('x'))
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100

for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try:
        sc.render.engine = eng
        break
    except TypeError:
        continue
if sc.render.engine.startswith('BLENDER_EEVEE'):
    sc.eevee.taa_render_samples = a.samples
    for attr, val in (('use_shadows', True), ('use_raytracing', True)):
        if hasattr(sc.eevee, attr):
            setattr(sc.eevee, attr, val)

sc.view_settings.view_transform = 'AgX'
try:
    sc.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass

world = bpy.data.worlds.new('World')
sc.world = world
if not world.use_nodes:
    world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.94, 0.91, 0.85, 1)
bg.inputs[1].default_value = 0.65


def mat(name, rgb, rough=0.6, metal=0.0, spec=0.25, emission=None, em_str=0.0):
    m = bpy.data.materials.new(name)
    if not m.use_nodes:
        m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = spec
    if emission is not None and 'Emission Color' in b.inputs:
        b.inputs['Emission Color'].default_value = (*emission, 1)
        b.inputs['Emission Strength'].default_value = em_str
    return m


# Curved seamless cyclorama pushed nicely behind the hero yard (+9.5 Y -> curve -> sky wall)
bpy.ops.mesh.primitive_plane_add(size=1)
cyc = bpy.context.object
cyc.name = 'Cyclorama'
me = cyc.data
bm = bmesh.new()
prof = [(y, -0.02) for y in (-20, -2, 6.5)] + [
    (6.5 + 3.0 * math.sin(k / 10 * math.pi / 2), -0.02 + 3.0 * (1 - math.cos(k / 10 * math.pi / 2)))
    for k in range(1, 11)
] + [(9.5, 12)]
rows = [[bm.verts.new((x, y, z)) for y, z in prof] for x in (-24, 24)]
for i in range(len(prof) - 1):
    bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
bm.to_mesh(me)
bm.free()
for p in me.polygons:
    p.use_smooth = True
me.materials.append(mat('Backdrop', (0.94, 0.90, 0.84), rough=0.95, spec=0.05))

tmp_glb = os.path.join(tempfile.gettempdir(), 'ep05_clean_thumb.glb')
clean_glb_for_blender(os.path.abspath(a.glb), tmp_glb)
bpy.ops.import_scene.gltf(filepath=tmp_glb)


def hide_tree(obj):
    obj.hide_render = True
    obj.hide_viewport = True
    for ch in obj.children:
        hide_tree(ch)


HIDE_KEYS = ('SwitchSpur', 'Coach_Extra', 'Coach_Post', 'Coach_Express', 'Link_', 'HighlightPad', 'Platform1', 'NullMarker', 'HeadMarker', 'Engine', 'MainLine')
for obj in list(bpy.data.objects):
    if any(k in obj.name for k in HIDE_KEYS):
        hide_tree(obj)


def add_3d_text(name, body, loc, size, rgb, rot_x=90, align='CENTER', extrude=0.03, spec=0.05, em_str=0.0):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.font = font_loaded
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = 'CENTER'
    o = bpy.data.objects.new(name, cu)
    sc.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (math.radians(rot_x), 0, 0)
    o.data.materials.append(mat(name + '_m', rgb, rough=0.92, spec=spec, emission=rgb if em_str > 0 else None, em_str=em_str))
    return o


font_loaded = bpy.data.fonts.load(os.path.abspath(a.font))

# Crisp 3D name & pointer labels onto hero coaches (glTF coords: Track 0=(-6.15,3), 5=(-2.05,-0.75), 7=(6.15,-0.75), 2=(2.05,3))
coach_labels = [
    ('Mail', (-6.15, 3.0), 'next -> Trk 5', (0.42, 0.78, 1.0)),
    ('Dining', (-2.05, -0.75), 'next -> Trk 7', (0.18, 0.90, 0.80)),
    ('Sleeper', (6.15, -0.75), 'next -> Trk 2', (0.42, 0.78, 1.0)),
    ('Guard', (2.05, 3.0), 'NULL', (0.98, 0.30, 0.30)),
]
for idx, (nm, (cx, cy), nxt, nxt_rgb) in enumerate(coach_labels):
    # Side-wall nameplate text (in front of NamePlate at y - 0.55)
    add_3d_text(f'Lbl_{nm}', nm, (cx, cy - 0.56, 0.94), 0.25, (1.0, 0.99, 0.96), rot_x=86, extrude=0.015, em_str=0.35)
    add_3d_text(f'Nxt_{nm}', nxt, (cx, cy - 0.56, 1.48), 0.20, nxt_rgb, rot_x=86, extrude=0.012, em_str=0.5)

add_3d_text('Lbl_HEAD', 'HEAD', (-6.15, 3.0, 2.92), 0.44, (0.04, 0.46, 0.16), rot_x=86, extrude=0.03, spec=0.02, em_str=0.15)


def add_arrow(name, p0, p1, rgb, cone_r=0.22):
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    shaft_end = v1 - d.normalized() * 0.45
    sd = shaft_end - v0
    bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=sd.length, location=(v0 + shaft_end) * 0.5)
    cyl = bpy.context.object
    cyl.rotation_euler = sd.to_track_quat('Z', 'Y').to_euler()
    m = mat(name + '_m', rgb, rough=0.35, spec=0.1, emission=rgb, em_str=0.7)
    cyl.data.materials.append(m)
    bpy.ops.mesh.primitive_cone_add(radius1=cone_r, depth=0.45, location=v1 - d.normalized() * 0.225)
    cone = bpy.context.object
    cone.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    cone.data.materials.append(m)


# HEAD pointer above Mail (Track 0) + Links: Mail(Trk0) -> Dining(Trk5) -> Sleeper(Trk7) -> Guard(Trk2)
add_arrow('Arr_HEAD', (-6.15, 3.0, 2.55), (-6.15, 3.0, 1.70), (0.06, 0.58, 0.22), 0.24)
add_arrow('Arr_M_D', (-4.9, 2.3, 1.42), (-2.6, -0.30, 1.42), (0.08, 0.65, 0.60))
add_arrow('Arr_D_S', (-0.8, -0.75, 1.42), (4.8, -0.75, 1.42), (0.12, 0.42, 0.92))
add_arrow('Arr_S_G', (5.4, 0.0, 1.42), (2.7, 2.3, 1.42), (0.12, 0.42, 0.92))

# Soft studio 3-point lights (angled away from camera glare!)
def area(name, loc, tgt, energy, size, rgb):
    l = bpy.data.lights.new(name, 'AREA')
    l.energy = energy; l.size = size; l.color = rgb
    o = bpy.data.objects.new(name, l); o.location = loc
    sc.collection.objects.link(o)
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

area('Key', (-10.0, -7.0, 11.0), (0.0, 0.5, 0.8), 3200, 6.0, (1.0, 0.95, 0.88))
area('Fill', (10.0, -8.0, 6.0), (0.0, 0.5, 0.8), 1100, 7.0, (0.85, 0.92, 1.0))
area('Rim', (0.0, 10.0, 7.5), (0.0, 0.5, 0.8), 2000, 5.0, (1.0, 1.0, 1.0))

# Razor-sharp matte 3D title + dark charcoal accent pill bar in clear top sky zone
bpy.ops.mesh.primitive_cube_add(size=1, location=(0.0, 1.2, 4.08))
bar = bpy.context.object
bar.scale = (7.2, 0.16, 0.88)
bar.data.materials.append(mat('PillBg', (0.015, 0.018, 0.028), rough=0.95, spec=0.01))

add_3d_text('ThumbTitle', 'NO NUMBERED SLOTS', (0.0, 1.0, 5.55), 1.48, (0.015, 0.020, 0.032), rot_x=80, extrude=0.06, spec=0.01)
add_3d_text('ThumbSub', 'LINKED LISTS  ·  EPISODE 05', (0.0, 1.08, 4.08), 0.54, (0.20, 0.88, 0.80), rot_x=80, extrude=0.02, spec=0.01, em_str=0.85)

cd = bpy.data.cameras.new('Cam')
cd.lens = 35
cam = bpy.data.objects.new('Cam', cd)
sc.collection.objects.link(cam)
sc.camera = cam
cam.location = (-1.1, -13.8, 6.2)
cam.rotation_euler = (Vector((0.0, 0.8, 2.3)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = os.path.abspath(a.out)
t1 = time.time()
bpy.ops.render.render(write_still=True)
print(f'RESULT {{"out": "{a.out}", "engine": "{sc.render.engine}", "samples": {a.samples}, "setup_s": {t1 - t0:.1f}, "render_s": {time.time() - t1:.1f}}}')
