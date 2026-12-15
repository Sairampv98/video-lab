"""Blender Grease Pencil: a hand-drawn binary search that draws itself, rendered headless in pieces.

  blender -b --factory-startup -P catalogue/blender/gp_sketch.py -- --out $STUDIO_OUT/blender/gp_frames/ \
      [--start 1 --end 96] [--fps 24]

Grease Pencil objects are 2D strokes living in 3D: each stroke is a list of points with a position, a radius and an
opacity, drawn with a material (here flat ink). There is no hand drawing: every stroke is computed. To make a stroke
"draw on", frame k holds a copy of the stroke cut to the first part of its points, so the line grows over time. Each
frame's strokes are stored in a Grease Pencil keyframe, so the render is exact and any frame range can be rendered
again (resumable pieces: existing PNGs are skipped).

Scene: 16 boxes; lo and hi brackets close in on the target (box 12) in three halvings; a circle marks it.
"""
import argparse, math, os, random, sys, time
import bpy

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--out', required=True); ap.add_argument('--start', type=int, default=1); ap.add_argument('--end', type=int, default=96)
ap.add_argument('--fps', type=int, default=24); ap.add_argument('--res', default='1920x1080'); ap.add_argument('--samples', type=int, default=8)
a = ap.parse_args(argv)
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
W, H = map(int, a.res.split('x'))
sc.render.resolution_x, sc.render.resolution_y, sc.render.fps = W, H, a.fps
for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try:
        sc.render.engine = e; break
    except TypeError:
        pass
sc.eevee.taa_render_samples = a.samples
sc.view_settings.view_transform = 'Standard'          # flat ink colours must stay exact
world = bpy.data.worlds.new('Paper'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.93, 0.90, 0.84, 1)   # paper #F7F3EA in linear light
sc.render.film_transparent = False

# Grease Pencil data: Blender 4.3+ uses the new type in bpy.data.grease_pencils (older 4.3 builds: grease_pencils_v3)
gp_coll = getattr(bpy.data, 'grease_pencils_v3', None) or bpy.data.grease_pencils
gp = gp_coll.new('Sketch')
obj = bpy.data.objects.new('Sketch', gp); sc.collection.objects.link(obj)
obj.rotation_euler = (math.radians(90), 0, 0)        # draw in the XZ plane, facing the camera on -Y


def ink(name, rgb):
    m = bpy.data.materials.new(name); bpy.data.materials.create_gpencil_data(m)
    m.grease_pencil.color = (*rgb, 1.0); gp.materials.append(m); return len(gp.materials) - 1


INK, BLUE, RED, TEAL, AMBER = (ink('Ink', (0.012, 0.015, 0.025)), ink('Blue', (0.045, 0.23, 0.91)), ink('Red', (0.86, 0.06, 0.06)),
                               ink('Teal', (0.02, 0.56, 0.46)), ink('Amber', (0.91, 0.45, 0.02)))   # linear-light RGB
rnd = random.Random(7)                                # seeded wobble: the same on every render


def wobbly(points, amp=0.012):
    """Resample a polyline every 0.03 units and bend it gently sideways, like a hand: the offset is a sum of two slow
    sine waves along the line (seeded phases), not per-point noise, so the line wavers instead of jittering."""
    p1, p2 = rnd.uniform(0, 6.3), rnd.uniform(0, 6.3)
    out, s_len = [], 0.0
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        L = math.hypot(x1 - x0, y1 - y0); n = max(2, int(L / 0.03)); nx, ny = -(y1 - y0) / L, (x1 - x0) / L
        for i in range(n):
            u = i / n; sl = s_len + L * u
            off = amp * (0.7 * math.sin(sl / 0.9 * 6.283 + p1) + 0.3 * math.sin(sl / 0.31 * 6.283 + p2))
            out.append((x0 + (x1 - x0) * u + nx * off, y0 + (y1 - y0) * u + ny * off))
        s_len += L
    out.append(points[-1])
    return out


BW, X0 = 0.42, -3.36                                  # 16 boxes, 0.42 wide, centred
strokes = []                                          # (points, material, radius, t_start, t_end) in seconds
for i in range(16):
    x = X0 + i * BW
    strokes.append((wobbly([(x, -0.25), (x + BW - 0.05, -0.25), (x + BW - 0.05, 0.25), (x, 0.25), (x, -0.25)]), INK, 0.014, 0.1 + i * 0.06, 0.4 + i * 0.06))
steps = [(0, 15), (8, 15), (12, 15), (12, 12)]
for k, (lo, hi) in enumerate(steps[1:], 1):
    t = 1.4 + (k - 1) * 0.55
    xl, xh = X0 + lo * BW - 0.06, X0 + (hi + 1) * BW + 0.01
    y = -0.45 - k * 0.14
    strokes.append((wobbly([(xl, y + 0.08), (xl, y), (xh, y), (xh, y + 0.08)]), BLUE, 0.016, t, t + 0.4))
    if k < 3:                                         # cross out the half that was thrown away
        prev_lo = steps[k - 1][0]
        xa, xb = X0 + prev_lo * BW, X0 + lo * BW - 0.05
        strokes.append((wobbly([(xa, 0.3), (xb, -0.3)]), RED, 0.016, t + 0.2, t + 0.45))
cx = X0 + 12 * BW + (BW - 0.05) / 2
strokes.append((wobbly([(cx + 0.33 * math.cos(u / 40 * 2 * math.pi), 0.36 * math.sin(u / 40 * 2 * math.pi)) for u in range(42)], 0.006), TEAL, 0.022, 3.2, 3.7))
strokes.append((wobbly([(cx + 0.2, 0.55), (cx + 0.75, 1.0)]), AMBER, 0.018, 3.6, 3.8))

layer = gp.layers.new('Ink')
if hasattr(layer, 'use_lights'):
    layer.use_lights = False                          # flat ink: scene lights must not darken the strokes
done_png = lambda f: os.path.exists(os.path.join(a.out, f'frame{f:05d}.png'))
for f in range(a.start, a.end + 1):
    t = (f - 1) / a.fps
    fr = layer.frames.new(f)
    d = fr.drawing
    live = []
    for pts, m, r, ts, te in strokes:
        u = min(1.0, max(0.0, (t - ts) / (te - ts)))
        n = int(len(pts) * u)
        if n >= 2:
            live.append((pts[:n], m, r))
    if not live:
        continue
    d.add_strokes(sizes=[len(p) for p, _, _ in live])
    for s, (pts, m, r) in zip(d.strokes, live):
        s.material_index = m
        for p, (x, z) in zip(s.points, pts):
            p.position = (x, z, 0.0); p.radius = r; p.opacity = 1.0

cd = bpy.data.cameras.new('Cam'); cd.type = 'ORTHO'; cd.ortho_scale = 8.0
cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -10, 0.25); cam.rotation_euler = (math.radians(90), 0, 0)

os.makedirs(a.out, exist_ok=True)
sc.render.image_settings.file_format = 'PNG'
t1 = time.time(); n = 0
for f in range(a.start, a.end + 1):
    if done_png(f):
        continue
    sc.frame_set(f)
    sc.render.filepath = os.path.join(a.out, f'frame{f:05d}.png')
    bpy.ops.render.render(write_still=True); n += 1
dt = time.time() - t1
print(f'RESULT {{"frames": {n}, "range": "{a.start}-{a.end}", "setup_s": {t1 - t0:.1f}, "render_s": {dt:.1f}, "per_frame": {dt / max(n, 1):.3f}}}')
