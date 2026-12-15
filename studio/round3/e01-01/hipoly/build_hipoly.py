"""Round 3, part I: the high-poly dictionary, desk and props for e01-01, built in Blender (used as a tool) by script.

    blender -b --factory-startup --python round3/e01-01/hipoly/build_hipoly.py -- OUT_DIR [--fonts DIR] [--only dictionary,desk,props]

Every object keeps the name, the pivot (origin) and the place of its low-poly sculta part (round3/e01-01/models/*.sculta),
so the shot spec swaps the models by name and nothing else moves. Coordinates are the sculta's: metres, Z up, the desk's
origin on the floor under the desk (desk top z = 0.92); the glTF export turns them to Y up like sculta does.

Materials are procedural: plain colours, plus small textures this script draws with numpy (leather grain, paper, page
lines on the page edges, oak grain). Nothing is downloaded. Textures are saved next to the GLBs in OUT_DIR/tex/.
Fonts for the embossed titles: Inter (OFL), the same files the Godot labels use.

What is new against the low-poly parts:
  dictionary  bevelled boards; a gilt frame, two rules and the embossed title on the front board; a rounded spine with
              four raised bands and the embossed spine title; page blocks with a concave fore-edge, a gutter curl and page
              lines on three edges; a ribbon with a notched end
  desk        rounded top and shelf with oak grain, tapered bevelled legs, rails with a bead moulding, a drawer front and
              a brass knob
  props       lathe-turned lamp base, collar, bell shade with a rolled rim and socket, a curved arm with knuckles; a mug
              with a rolled rim, foot, curved handle and coffee; a bevelled hex pencil cup; pencils with sharpened wood and
              graphite tips; sticky notes with a lifted corner; three hardback books with boards, rounded spines and page
              blocks
"""
import sys, os, math, random, time
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]
opt = dict(zip(argv[1::2], argv[2::2]))
FONTS = opt.get('--fonts', 'C:/Users/user/work/video-lab/studio/round3/pilot/fonts')
ONLY = set(opt.get('--only', 'dictionary,desk,props').split(','))
TEX = os.path.join(OUT, 'tex')
os.makedirs(TEX, exist_ok=True)
t_start = time.time()
random.seed(7)
rng = np.random.default_rng(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene


def log(*a):
    print('HIPOLY %6.1fs' % (time.time() - t_start), *a, flush=True)


# ------------------------------------------------------------------ procedural textures (numpy, tileable through the FFT)
def lowpass(a, su, sv=None):
    """Gaussian blur of a periodic image (sigma in pixels along u = columns and v = rows)"""
    sv = su if sv is None else sv
    h, w = a.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    g = np.exp(-2 * (math.pi ** 2) * ((fx * su) ** 2 + (fy * sv) ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(a) * g))


def norm01(a):
    return (a - a.min()) / max(1e-9, a.max() - a.min())


def normal_map(hgt, strength):
    dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 0.5 * strength
    dy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 0.5 * strength
    n = np.stack([-dx, -dy, np.ones_like(hgt)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def save_img(name, rgb, non_color=False):
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h, alpha=False)
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(rgb, 0, 1)
    img.pixels.foreach_set(px.ravel())
    path = os.path.join(TEX, name + '.png')
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    return img


def lin2srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


IMG = {}


def textures():
    # leather: pebbled grain (two noise scales, sharpened), as a normal map and a slightly mottled colour
    n = 512
    w = rng.random((n, n))
    pebble = norm01(lowpass(w, 2.2)) ** 1.6 * 0.7 + norm01(lowpass(w, 7)) * 0.3
    IMG['leather_nrm'] = save_img('leather_nrm', normal_map(pebble, 6.0), True)
    base = np.array([0.214, 0.0153, 0.0153])                     # the low-poly 'leather' colour (linear)
    mott = 0.85 + 0.3 * norm01(lowpass(rng.random((n, n)), 18))[..., None]
    IMG['leather_col'] = save_img('leather_col', lin2srgb(base * mott * (0.9 + 0.2 * pebble[..., None])))
    # paper: faint fibres on the page colour
    fib = norm01(lowpass(rng.random((n, n)), 1.2, 6)) * 0.5 + norm01(lowpass(rng.random((n, n)), 10)) * 0.5
    IMG['paper_col'] = save_img('paper_col', lin2srgb(np.array([0.955, 0.911, 0.787]) * (0.965 + 0.06 * fib[..., None])))
    # page edges: one row per sheet, each sheet its own brightness, rows a little wavy along the edge
    rows = 256
    sheet = 0.86 + 0.14 * rng.random(rows)
    sheet[rng.random(rows) < 0.08] *= 0.9                        # a few darker sheets (plates, thinner paper)
    img = np.repeat(sheet[:, None], 256, 1)
    img = img * (0.97 + 0.06 * norm01(lowpass(rng.random((rows, 256)), 24, 0.6)))
    gap = 0.93 + 0.07 * np.cos(np.linspace(0, 2 * math.pi * rows, rows * 4, endpoint=False)) ** 2
    img = np.repeat(img, 4, 0) * gap[:, None]                    # 4 texel rows per sheet, the joins slightly darker
    IMG['page_edge_col'] = save_img('page_edge_col', lin2srgb(np.array([0.89, 0.828, 0.656]) * img[..., None]))
    # oak: rings along the grain (u), warped, with fine pores; light and dark versions and one normal map
    h, w_ = 256, 1024
    warp = lowpass(rng.random((h, w_)), 60, 10)
    v = np.linspace(0, 1, h, endpoint=False)[:, None]
    ring = np.sin(2 * math.pi * (v * 14 + norm01(warp) * 2.2)) * 0.5 + 0.5
    pores = norm01(lowpass(rng.random((h, w_)), 14, 0.7))
    grain = 0.78 + 0.16 * ring ** 3 + 0.12 * pores
    for nm, col in (('oak', [0.367, 0.187, 0.078]), ('oak_dark', [0.147, 0.068, 0.027])):
        IMG[nm + '_col'] = save_img(nm + '_col', lin2srgb(np.array(col) * grain[..., None]))
    IMG['oak_nrm'] = save_img('oak_nrm', normal_map(ring * 0.4 + pores * 0.8, 2.5), True)


# ------------------------------------------------------------------ materials
MATS = {}


def mat(name, col, rough, metal=0.0, img=None, nrm=None, nrm_strength=1.0, emit=None):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if img:
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = IMG[img]
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if nrm:
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = IMG[nrm]
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nm.inputs['Strength'].default_value = nrm_strength
        nt.links.new(t.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = 1.0
    m.diffuse_color = (*col, 1)
    MATS[name] = m
    return m


def materials():
    mat('leather', [0.214, 0.0153, 0.0153], 0.62, img='leather_col', nrm='leather_nrm', nrm_strength=0.6)
    mat('paper', [0.955, 0.911, 0.787], 0.85, img='paper_col')
    mat('paper_edge', [0.89, 0.828, 0.656], 0.92, img='page_edge_col')
    mat('ribbon', [0.911, 0.477, 0.030], 0.5)
    mat('gilt', [0.80, 0.56, 0.20], 0.38, metal=0.55)
    mat('oak', [0.367, 0.187, 0.078], 0.55, img='oak_col', nrm='oak_nrm', nrm_strength=0.35)
    mat('oak_dark', [0.147, 0.068, 0.027], 0.6, img='oak_dark_col', nrm='oak_nrm', nrm_strength=0.35)
    mat('brass', [0.56, 0.37, 0.12], 0.32, metal=0.9)
    for nm, col in (('book_blue', [0.033, 0.073, 0.233]), ('book_green', [0.022, 0.147, 0.089]), ('book_ochre', [0.604, 0.263, 0.040])):
        mat(nm, col, 0.6, nrm='leather_nrm', nrm_strength=0.35)
    mat('lamp_steel', [0.477, 0.507, 0.570], 0.3, metal=0.9)
    mat('lamp_blue', [0.043, 0.223, 0.911], 0.35, metal=0.1)
    mat('bulb', [1.0, 0.848, 0.523], 0.5, emit=[1.0, 0.692, 0.263])
    mat('mug_teal', [0.027, 0.554, 0.462], 0.4)
    mat('coffee', [0.045, 0.018, 0.008], 0.12)
    mat('note_yellow', [1.0, 0.711, 0.107], 0.8)
    mat('ink', [0.0116, 0.0134, 0.022], 0.5)
    mat('pencil_yellow', [0.911, 0.477, 0.030], 0.45)
    mat('pencil_wood', [0.62, 0.38, 0.19], 0.8)
    mat('graphite', [0.03, 0.03, 0.035], 0.35, metal=0.4)


# ------------------------------------------------------------------ geometry helpers (bmesh, absolute sculta coordinates)
UVRULE = {   # material -> (mode, tile_u, tile_v, grain axis): planar box UVs in metres per texture tile
    'leather': ('box', 0.09, 0.09, None), 'paper': ('box', 0.20, 0.20, None), 'paper_edge': ('box', 0.30, 0.064, None),
    'book_blue': ('box', 0.09, 0.09, None), 'book_green': ('box', 0.09, 0.09, None), 'book_ochre': ('box', 0.09, 0.09, None),
}


class Part:
    """one object: geometry added piece by piece, each piece with its material"""

    def __init__(self, name, pivot=(0, 0, 0), grain=0, smooth=32):
        self.name, self.pivot, self.grain, self.smooth = name, Vector(pivot), grain, smooth
        self.bm = bmesh.new()
        self.mats = []

    def add(self, material, fn, *a, **k):
        """build one piece in its own bmesh, give all its faces the material, then merge it into the part
        (bmesh ops reuse freed element slots and bm.from_mesh clears tags, so new faces cannot be told apart in place)"""
        if material not in self.mats:
            self.mats.append(material)
        pbm = bmesh.new()
        fn(pbm, *a, **k)
        for f in pbm.faces:
            f.material_index = self.mats.index(material)
        tmp = bpy.data.meshes.new('tmp_piece')
        pbm.to_mesh(tmp)
        pbm.free()
        self.bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)

    def finish(self, coll, face_mat=None):
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if face_mat:                       # e.g. page blocks: faces looking up or down are the page, the rest is the edge
            for f in bm.faces:
                m = face_mat(f)
                if m:
                    if m not in self.mats:
                        self.mats.append(m)
                    f.material_index = self.mats.index(m)
        uv = bm.loops.layers.uv.new('UVMap')
        for f in bm.faces:
            mname = self.mats[f.material_index]
            mode, tu, tv, g = UVRULE.get(mname, ('grain', 1.0, 0.25, self.grain))
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            inp = [i for i in range(3) if i != ax]
            if mode == 'grain' and g in inp:
                ua, va = g, [i for i in inp if i != g][0]
            else:
                ua, va = inp
            for l in f.loops:
                l[uv].uv = (l.vert.co[ua] / tu, l.vert.co[va] / tv)
        for v in bm.verts:
            v.co -= self.pivot
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for m in self.mats:
            me.materials.append(MATS[m])
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(self.smooth))
        ob = bpy.data.objects.new(self.name, me)
        coll.objects.link(ob)
        ob.location = self.pivot
        return ob


def cube(bm, size, center, bev=0.0, segs=2, M=None, edges=None):
    T = (M or Matrix.Identity(4)) @ Matrix.Translation(center) @ Matrix.Diagonal((*size, 1))
    vs = bmesh.ops.create_cube(bm, size=1.0, matrix=T)['verts']
    if bev > 0:
        es = list({e for v in vs for e in v.link_edges})
        if edges:
            es = [e for e in es if edges(e)]
        bmesh.ops.bevel(bm, geom=es, offset=bev, segments=segs, affect='EDGES', profile=0.5, clamp_overlap=True)
    return vs


def prism_y(bm, prof, y0, y1, cap_bev=0.0, segs=2, M=None):
    """closed profile (x, z) swept along y from y0 to y1 (then placed by M)"""
    M = M or Matrix.Identity(4)
    a = [bm.verts.new(M @ Vector((x, y0, z))) for x, z in prof]
    b = [bm.verts.new(M @ Vector((x, y1, z))) for x, z in prof]
    fa = bm.faces.new(a)
    fb = bm.faces.new(b)
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap_bev > 0:
        es = list(set(fa.edges) | set(fb.edges))
        bmesh.ops.bevel(bm, geom=es, offset=cap_bev, segments=segs, affect='EDGES', profile=0.5, clamp_overlap=True)


def prism_z(bm, outline, z0, z1, M=None):
    """closed outline (x, y) swept along z"""
    M = M or Matrix.Identity(4)
    a = [bm.verts.new(M @ Vector((x, y, z0))) for x, y in outline]
    b = [bm.verts.new(M @ Vector((x, y, z1))) for x, y in outline]
    bm.faces.new(a)
    bm.faces.new(b)
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        bm.faces.new((a[i], a[j], b[j], b[i]))
    return a + b


def lathe(bm, prof, segs, M=None, closed=False):
    """profile (r, z) turned about local Z; points with r = 0 close on the axis; closed=True joins the last point to the first"""
    M = M or Matrix.Identity(4)
    rings = []
    for k in range(segs):
        an = 2 * math.pi * k / segs
        rings.append([bm.verts.new(M @ Vector((r * math.cos(an), r * math.sin(an), z))) for r, z in prof])
    n = len(prof)
    idx = list(range(n)) + ([0] if closed else [])
    for k in range(segs):
        r0, r1 = rings[k], rings[(k + 1) % segs]
        for i, j in zip(idx[:-1], idx[1:]):
            q = [r0[i], r1[i], r1[j], r0[j]]
            uniq = []
            for v in q:
                if all((v.co - u.co).length > 1e-9 for u in uniq):
                    uniq.append(v)
            if len(uniq) >= 3:
                try:
                    bm.faces.new(uniq)
                except ValueError:
                    pass
    allv = [v for r in rings for v in r]
    bmesh.ops.remove_doubles(bm, verts=allv, dist=1e-7)


def bez_tube(bm, pts, r, M=None, res=16, bev_res=6):
    M = M or Matrix.Identity(4)
    cu = bpy.data.curves.new('tmp_tube', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth, cu.bevel_resolution, cu.resolution_u, cu.use_fill_caps = r, bev_res, res, True
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new('tmp_tube', cu)
    SC.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    me.transform(M)
    bm.from_mesh(me)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    bpy.data.curves.remove(cu)


FONT = {}
CAP = {}


def font(fname):
    if fname not in FONT:
        FONT[fname] = bpy.data.fonts.load(os.path.join(FONTS, fname))
    return FONT[fname]


def text_raw(body, fname, size, extrude):
    cu = bpy.data.curves.new('tmp_text', 'FONT')
    cu.body, cu.font, cu.size, cu.extrude, cu.resolution_u = body, font(fname), size, extrude, 3
    ob = bpy.data.objects.new('tmp_text', cu)
    SC.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    return me


def emboss(bm, body, fname, cap_h, width, M, height=0.0005):
    """raised letters: cap height cap_h (m), at most width wide, centred on the local origin, from z = 0 up to height"""
    if fname not in CAP:
        me = text_raw('H', fname, 1.0, 0.0)
        zs = [v.co.y for v in me.vertices]
        CAP[fname] = max(zs) - min(zs)
        bpy.data.meshes.remove(me)
    me = text_raw(body, fname, cap_h / CAP[fname], height / 2)
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    # centre on the cap band: caps from the baseline (y = 0) to cap_h
    cx = (min(xs) + max(xs)) / 2
    k = min(1.0, width / max(1e-6, max(xs) - min(xs)))
    me.transform(Matrix.Translation((0, 0, height / 2)))
    me.transform(Matrix.Diagonal((k, k, 1, 1)) @ Matrix.Translation((-cx, -cap_h / 2, 0)))
    me.transform(M)
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)


def R(rx, ry, rz):
    return Euler((math.radians(rx), math.radians(ry), math.radians(rz)), 'XYZ').to_matrix().to_4x4()


def Tr(x, y, z):
    return Matrix.Translation((x, y, z))


def coll(name):
    c = bpy.data.collections.new(name)
    SC.collection.children.link(c)
    return c


# ------------------------------------------------------------------ the dictionary
W, D, T, c, o, g, s = 0.20, 0.27, 0.072, 0.004, 0.004, 0.0005, 0.0006
BX0, BX1, BY = c, W - o, D / 2 - o            # page blocks: x 0.004 .. 0.196, y +-0.131


def fore(z):
    """the fore-edge is concave (a rounded-back book): x of the fore-edge at height z"""
    return BX1 - 0.0025 * math.sin(math.pi * min(1, max(0, (z - c) / (T - 2 * c))))


def gutter(x):
    """0 .. 1: how much a page surface drops toward the gutter"""
    return max(0.0, 1 - (x - BX0) / 0.032) ** 2


def block_profile(z0, z1, dip, top_dips):
    """page block cross-section (x, z): gutter side at x = BX0, concave fore-edge, the surface on the open side curls
    toward the gutter by dip (top_dips: the top surface drops; else the bottom surface rises)"""
    xs = [BX0, 0.0045, 0.0055, 0.007, 0.009, 0.0115, 0.0145, 0.018, 0.022, 0.027, 0.032, 0.036]
    ends = [0.0, 0.0001, 0.0003, 0.0007]
    zs_edge = [z0 + e for e in ends] + [z0 + (z1 - z0) * i / 12 for i in range(1, 12)] + [z1 - e for e in ends[::-1]]
    r = 0.0007
    lo, hi = [], []
    for x in xs:
        d = dip * gutter(x)
        lo.append((x, z0 + (0 if top_dips else d)))
        hi.append((x, z1 - (d if top_dips else 0)))
    edge = [(fore(z) - (r - math.sqrt(max(0, r * r - (r - min(z - z0, z1 - z)) ** 2)) if min(z - z0, z1 - z) < r else 0), z) for z in zs_edge]
    return lo + edge + hi[::-1]


def dictionary(C):
    parts = []
    # boards
    p = Part('Book_Cover_Back')
    p.add('leather', cube, (W, D, c), (W / 2, 0, c / 2), bev=0.0012, segs=3)
    parts.append(p.finish(C))
    p = Part('Book_Cover_Front', pivot=(0, 0, T / 2))
    p.add('leather', cube, (W, D, c), (W / 2, 0, T - c / 2), bev=0.0012, segs=3)
    top = T
    # gilt frame (inset 12 mm), an inner blind line (16 mm), two rules, the title
    for inset, wd, ht, m in ((0.012, 0.0013, 0.0003, 'gilt'), (0.0165, 0.0007, 0.00022, 'leather')):
        x0, x1, y0, y1 = inset, W - inset, -D / 2 + inset, D / 2 - inset
        for size, cen in (((x1 - x0 + wd, wd, ht), ((x0 + x1) / 2, y0, top + ht / 2 - 0.0001)),
                          ((x1 - x0 + wd, wd, ht), ((x0 + x1) / 2, y1, top + ht / 2 - 0.0001)),
                          ((wd, y1 - y0 - wd, ht), (x0, 0, top + ht / 2 - 0.0001)),
                          ((wd, y1 - y0 - wd, ht), (x1, 0, top + ht / 2 - 0.0001))):
            p.add(m, cube, size, cen, bev=wd * 0.3, segs=1)
    for yy in (0.060, -0.013):
        p.add('gilt', cube, (0.11, 0.0009, 0.0003), (W / 2, yy, top + 0.00005), bev=0.0002, segs=1)
    p.add('gilt', emboss, 'DICTIONARY', 'Inter-Bold.otf', 0.016, 0.14, Tr(0.1, 0.035, top - 0.0001))
    p.add('gilt', emboss, 'of the English language', 'Inter-Regular.otf', 0.0065, 0.11, Tr(0.1, 0.005, top - 0.0001), 0.0004)
    parts.append(p.finish(C))
    # rounded spine (half an ellipse, 12.6 mm deep) with four raised bands and the title
    p = Part('Book_Spine')
    ell = lambda rx, rz, n=48, z0=0.0: [(-rx * math.sin(math.pi * i / n), T / 2 - rz * math.cos(math.pi * i / n)) for i in range(n + 1)]
    p.add('leather', prism_y, ell(0.0126, T / 2)[::-1], -D / 2, D / 2, cap_bev=0.0010, segs=2)
    for yb in (-0.105, -0.060, 0.060, 0.105):
        band = ell(0.0126 + 0.0010, T / 2 - 0.0012, 40)
        p.add('leather', prism_y, band[::-1], yb - 0.0018, yb + 0.0018, cap_bev=0.0007, segs=2)
    p.add('gilt', emboss, 'DICTIONARY', 'Inter-Bold.otf', 0.0075, 0.08, Tr(-0.0125, 0, T / 2) @ R(90, 0, -90))
    for yb in (-0.030, 0.030):     # two gilt rules across the spine either side of the title
        p.add('gilt', prism_y, ell(0.0126 + 0.00035, T / 2 - 0.0008, 40)[::-1], yb - 0.0005, yb + 0.0005)
    parts.append(p.finish(C))
    # page blocks: the open faces are 'paper', the three edges 'paper_edge' with page lines
    pe = lambda f: 'paper' if abs(f.normal.z) > 0.6 else 'paper_edge'
    p = Part('Book_Pages_Right')
    p.add('paper_edge', prism_y, block_profile(c, c + (T / 2 - c - g - 6 * s), 0.0025, True), -BY, BY)
    parts.append(p.finish(C, pe))
    p = Part('Book_Pages_Left', pivot=(0, 0, T / 2))
    p.add('paper_edge', prism_y, block_profile(T / 2 + g, T - c, 0.0025, False), -BY, BY)
    parts.append(p.finish(C, pe))
    # the six loose sheets (the page simulation replaces their mesh; only the size and the material are used)
    for k in range(1, 7):
        p = Part(f'Book_Page_{k:02d}', pivot=(0, 0, T / 2 - g))
        p.add('paper', cube, (BX1 - BX0, 2 * BY, s), ((BX0 + BX1) / 2, 0, T / 2 - g - (k - 0.5) * s))
        parts.append(p.finish(C))
    # ribbon: a strip with a notched end, rippling a little on the desk
    p = Part('Book_Ribbon')
    x0, x1, ya, yb = 0.1065, 0.1135, -D / 2 + 0.0055, -D / 2 - 0.0495
    n = 18
    left = [(x0, ya + (yb - ya) * i / n) for i in range(n + 1)]
    right = [(x1, ya + (yb - ya) * i / n) for i in range(n + 1)]
    outline = left + [((x0 + x1) / 2, yb + 0.0045)] + right[::-1]
    p.add('ribbon', prism_z, outline, 0.0, 0.00035)
    for v in p.bm.verts:
        v.co.z += 0.00012 * (1 + math.sin((v.co.y - ya) * 160))
    parts.append(p.finish(C))
    return parts


# ------------------------------------------------------------------ the desk
def desk(C):
    parts = []
    p = Part('Desk_Top', grain=0)
    p.add('oak', cube, (1.10, 0.62, 0.035), (0, 0, 0.9025), bev=0.006, segs=4)
    parts.append(p.finish(C))
    p = Part('Desk_Legs', grain=2)

    def leg(bm, x, y):
        vs = cube(bm, (0.034, 0.034, 0.80), (x, y, 0.40))
        for v in vs:
            if v.co.z > 0.5:
                v.co.x = x + (v.co.x - x) * 0.048 / 0.034
                v.co.y = y + (v.co.y - y) * 0.048 / 0.034
        es = list({e for v in vs for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=es, offset=0.003, segments=3, affect='EDGES', profile=0.5, clamp_overlap=True)
    for x in (-0.50, 0.50):
        for y in (-0.26, 0.26):
            p.add('oak_dark', leg, x, y)
            p.add('oak_dark', cube, (0.040, 0.040, 0.008), (x, y, 0.004), bev=0.003, segs=2)      # a small foot pad
    parts.append(p.finish(C))
    p = Part('Desk_Apron', grain=0)
    for y in (-0.265, 0.265):
        p.add('oak_dark', cube, (1.02, 0.02, 0.08), (0, y, 0.845), bev=0.002, segs=2)
        p.add('oak_dark', cube, (1.02, 0.007, 0.007), (0, y + math.copysign(0.0105, y), 0.8085), bev=0.0033, segs=4)  # bead
    for x in (-0.505, 0.505):
        p.add('oak_dark', cube, (0.02, 0.51, 0.08), (x, 0, 0.845), bev=0.002, segs=2)
        p.add('oak_dark', cube, (0.007, 0.51, 0.007), (x + math.copysign(0.0105, x), 0, 0.8085), bev=0.0033, segs=4)
    # drawer front with a brass knob, on the front rail (the side facing -y)
    p.add('oak', cube, (0.36, 0.005, 0.056), (0, -0.2775, 0.847), bev=0.0016, segs=2)
    p.add('brass', lathe, [(0, 0), (0.005, 0), (0.0055, 0.004), (0.004, 0.008), (0.0085, 0.013), (0.0105, 0.017), (0.0095, 0.0205), (0.006, 0.0222), (0, 0.0225)],
          32, Tr(0, -0.280, 0.847) @ R(90, 0, 0))
    parts.append(p.finish(C))
    p = Part('Desk_Shelf', grain=0)
    p.add('oak', cube, (0.98, 0.50, 0.02), (0, 0, 0.17), bev=0.004, segs=3)
    parts.append(p.finish(C))
    return parts


# ------------------------------------------------------------------ the props
TOP = 0.92


def hardback(part, w, d, h, cover, M):
    """a closed hardback lying flat: two boards, a rounded spine at -x, a page block with page lines"""
    bc, ov = 0.0025, 0.003
    part.add(cover, cube, (w, d, bc), (0, 0, bc / 2), bev=0.0008, segs=2, M=M)
    part.add(cover, cube, (w, d, bc), (0, 0, h - bc / 2), bev=0.0008, segs=2, M=M)
    ell = [(-w / 2 - 0.006 * math.sin(math.pi * i / 24), h / 2 - h / 2 * math.cos(math.pi * i / 24)) for i in range(25)]
    part.add(cover, prism_y, ell, -d / 2, d / 2, 0.0006, 1, M)
    part.add('paper_edge', cube, (w - ov - 0.001, d - 2 * ov, h - 2 * bc), (-ov / 2 + 0.0005, 0, h / 2), M=M)


def sheet_grid(bm, nx, ny, sx, sy, thick, lift, M):
    """a thin sheet sx x sy (centred), nx x ny cells, lifted by lift(u, v) (u, v in 0..1), placed by M"""
    top, bot = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            z = lift(u, v)
            top.append(bm.verts.new(M @ Vector(((u - 0.5) * sx, (v - 0.5) * sy, z + thick))))
            bot.append(bm.verts.new(M @ Vector(((u - 0.5) * sx, (v - 0.5) * sy, z))))
    at = lambda i, j: j * (nx + 1) + i
    for j in range(ny):
        for i in range(nx):
            q = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]
            bm.faces.new([top[k] for k in q])
            bm.faces.new([bot[k] for k in q[::-1]])
    ring = [at(i, 0) for i in range(nx)] + [at(nx, j) for j in range(ny)] + [at(i, ny) for i in range(nx, 0, -1)] + [at(0, j) for j in range(ny, 0, -1)]
    for k in range(len(ring)):
        a_, b_ = ring[k], ring[(k + 1) % len(ring)]
        bm.faces.new([bot[a_], bot[b_], top[b_], top[a_]])


def props(C):
    parts = []
    # lamp
    p = Part('Lamp_Base')
    p.add('lamp_blue', lathe, [(0, 0), (0.073, 0), (0.075, 0.002), (0.075, 0.012), (0.072, 0.0185), (0.066, 0.022), (0, 0.022)], 72, Tr(-0.40, 0.17, TOP))
    p.add('lamp_steel', lathe, [(0, 0.021), (0.017, 0.021), (0.017, 0.032), (0.015, 0.035), (0.011, 0.036), (0, 0.036)], 40, Tr(-0.40, 0.17, TOP))
    p.add('ink', lathe, [(0, 0.021), (0.008, 0.021), (0.008, 0.0255), (0.0065, 0.027), (0, 0.027)], 24, Tr(-0.35, 0.16, TOP))     # switch
    parts.append(p.finish(C))
    p = Part('Lamp_Arm')
    pts = [(-0.40, 0.17, TOP + 0.02), (-0.38, 0.19, TOP + 0.24), (-0.33, 0.17, TOP + 0.38), (-0.24, 0.12, TOP + 0.40)]
    p.add('lamp_steel', bez_tube, pts, 0.0085, None, 24, 6)
    for q in pts[1:3]:
        p.add('lamp_steel', lathe, [(0, -0.013), (0.009, -0.0105), (0.013, -0.004), (0.013, 0.004), (0.009, 0.0105), (0, 0.013)], 32,
              Tr(*q) @ R(90, 0, 20))
        p.add('ink', lathe, [(0, -0.0145), (0.0055, -0.0145), (0.0055, 0.0145), (0, 0.0145)], 20, Tr(*q) @ R(90, 0, 20))     # pivot screw
    parts.append(p.finish(C))
    p = Part('Lamp_Shade')
    M = Tr(-0.22, 0.11, TOP + 0.37) @ R(-25, 0, 35) @ R(180, 0, 0)
    n = 16
    outer = [(0.028 + (0.075 - 0.028) * (i / n) ** 0.85, -0.05 + 0.10 * i / n) for i in range(n + 1)]
    rim = [(0.0765, 0.0503), (0.0772, 0.0518), (0.0765, 0.0532), (0.0745, 0.0525)]
    inner = [(r - 0.0028, z) for r, z in outer[::-1]][:-1] + [(0.0255, -0.047)]
    capin = [(0.0125, -0.047), (0.0125, -0.0505)]
    p.add('lamp_blue', lathe, outer + rim + inner + capin, 72, M, closed=True)
    p.add('lamp_steel', lathe, [(0, -0.062), (0.0115, -0.062), (0.0125, -0.058), (0.0125, -0.026), (0.0105, -0.024), (0, -0.024)], 32, M)   # socket
    parts.append(p.finish(C))
    p = Part('Lamp_Bulb')
    p.add('bulb', lathe, [(0.0, -0.022)] + [(0.022 * math.sin(math.pi * i / 24), -0.022 * math.cos(math.pi * i / 24)) for i in range(1, 24)] + [(0.0, 0.022)],
          48, Tr(-0.215, 0.105, TOP + 0.355))
    parts.append(p.finish(C))
    # mug
    p = Part('Mug')
    Mm = Tr(0.40, 0.18, TOP)
    p.add('mug_teal', lathe, [(0, 0.0015), (0.034, 0.0015), (0.036, 0.0), (0.0395, 0.0), (0.041, 0.002), (0.042, 0.010), (0.042, 0.096), (0.0415, 0.0988),
                              (0.0398, 0.1), (0.0377, 0.0992), (0.0365, 0.097), (0.036, 0.090), (0.036, 0.011), (0.034, 0.008), (0, 0.008)], 72, Mm)
    p.add('coffee', lathe, [(0, 0.072), (0.0362, 0.072), (0.0362, 0.0735), (0, 0.0735)], 48, Mm)
    hp = [(0.040, 0, 0.083), (0.064, 0, 0.083), (0.074, 0, 0.066), (0.071, 0, 0.040), (0.058, 0, 0.026), (0.040, 0, 0.024)]
    p.add('mug_teal', bez_tube, hp, 0.0065, Mm, 24, 5)
    parts.append(p.finish(C))
    # pencil cup (hexagonal) and pencils
    p = Part('Pencil_Cup', smooth=40)
    p.add('ink', lathe, [(0, 0.0), (0.0345, 0.0), (0.036, 0.0015), (0.036, 0.0985), (0.0352, 0.1), (0.0318, 0.1), (0.031, 0.0985), (0.031, 0.006), (0, 0.006)],
          6, Tr(0.47, 0.02, TOP) @ R(0, 0, 30))
    parts.append(p.finish(C))
    p = Part('Pencils', smooth=40)
    for rx, ry, dx, dy in [(8, 6, 0.008, 0.0), (-6, 10, -0.008, 0.006), (4, -9, 0.0, -0.01)]:
        Mp = Tr(0.47 + dx, 0.02 + dy, TOP + 0.008) @ R(rx, ry, 0)
        p.add('pencil_yellow', lathe, [(0, 0), (0.0045, 0), (0.0045, 0.16), (0, 0.16)], 6, Mp)
        p.add('pencil_wood', lathe, [(0.0039, 0.16), (0.0013, 0.1735), (0, 0.1735)], 24, Mp)
        p.add('graphite', lathe, [(0.0013, 0.1735), (0.0003, 0.1775), (0, 0.178)], 16, Mp)
    parts.append(p.finish(C))
    # sticky notes: a pad, a second pad on it with its top sheet's corner lifted
    p = Part('Notes')
    p.add('note_yellow', cube, (0.075, 0.075, 0.002), (0, 0, 0.001), bev=0.0003, segs=1, M=Tr(0.33, -0.17, TOP) @ R(0, 0, -12))
    p.add('note_yellow', cube, (0.075, 0.075, 0.0017), (0, 0, 0.00085), bev=0.0003, segs=1, M=Tr(0.345, -0.16, TOP + 0.002) @ R(0, 0, 7))

    lift = lambda u, v: 0.012 * max(0.0, (u + (1 - v)) - 1.35) ** 2      # the corner at +x, -y curls up
    p.add('note_yellow', sheet_grid, 12, 12, 0.075, 0.075, 0.0002, lift, Tr(0.345, -0.16, TOP + 0.0037) @ R(0, 0, 7))
    parts.append(p.finish(C))
    # three hardbacks
    p = Part('Book_Stack', smooth=40)
    hardback(p, 0.17, 0.24, 0.035, 'book_blue', Tr(0.10, 0.22, TOP) @ R(0, 0, 8))
    hardback(p, 0.17, 0.24, 0.035, 'book_green', Tr(0.105, 0.215, TOP + 0.035) @ R(0, 0, -4))
    hardback(p, 0.153, 0.216, 0.028, 'book_ochre', Tr(0.10, 0.22, TOP + 0.07) @ R(0, 0, 14))
    parts.append(p.finish(C))
    return parts


# ------------------------------------------------------------------ build and export
textures()
materials()
log('textures and materials')
BUILD = {'dictionary': dictionary, 'desk': desk, 'props': props}
for name in ('dictionary', 'desk', 'props'):
    if name not in ONLY:
        continue
    C = coll(name)
    obs = BUILD[name](C)
    for o in bpy.data.objects:
        o.select_set(o in obs)
    path = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                              export_texcoords=True, export_normals=True, export_materials='EXPORT', export_image_format='AUTO')
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs)
    log(name, 'objects', len(obs), 'tris', tris, 'bytes', os.path.getsize(path), '->', path)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'hipoly_build.blend'), compress=True)
log('done')
