# SPDX-License-Identifier: GPL-3.0-or-later
# This one file is GPL-3.0-or-later, because it imports MPFB, which is. The text: LICENSE.makehuman_blender.txt beside it.
"""Make and dress a person with MakeHuman's MPFB add-on, inside Blender. Called by tools/makehuman.py, never by hand:

    blender -b --python-exit-code 3 --python makehuman_blender.py -- WISH.json RAW.glb

WISH.json is what tools/makehuman.py read from the words. MPFB (GPL-3.0) runs here as a separate program; the people it
makes and the clothes, hair and skins it puts on them are CC0. RAW.glb still has MakeHuman's own 163 bones: tools/makehuman.py folds them into
video-lab's skeleton afterwards.
"""
import glob, importlib, json, os, random, sys

import bpy
from mathutils.bvhtree import BVHTree

M = 'bl_ext.blender_org.mpfb.services.'
DATA = os.path.join(os.environ['BLENDER_USER_RESOURCES'], 'mpfb', 'data')


def service(name, cls):
    return getattr(importlib.import_module(M + name), cls)


def surface(body):
    """the whole skin, also where clothes hide it, without the helper shapes MakeHuman fits clothes with (they come after point 13380)"""
    return BVHTree.FromPolygons([v.co for v in body.data.vertices], [p.vertices for p in body.data.polygons if max(p.vertices) < 13380])


def tuck(hair, edge, body, off):
    """what is higher than `edge` lies on the skin, `off` metres from it: hair under a hat, socks inside trousers"""
    skin = surface(body)
    n = 0
    for v in hair.data.vertices:
        p = hair.matrix_world @ v.co
        if p.z > edge:
            at, normal, _, far = skin.find_nearest(body.matrix_world.inverted() @ p)
            if at is not None and far > off:
                v.co = hair.matrix_world.inverted() @ (body.matrix_world @ (at + normal * off))
                n += 1
    return n


def low(o):
    return min((o.matrix_world @ v.co).z for v in o.data.vertices)


def main(wish, out):
    H, TS, FS = service('humanservice', 'HumanService'), service('targetservice', 'TargetService'), service('faceservice', 'FaceService')
    EX, CS = service('exportservice', 'ExportService'), service('clothesservice', 'ClothesService')
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    macro = TS.get_default_macro_info_dict()
    macro.update(wish['macro'])
    body = H.create_human(macro_detail_dict=macro)
    body.name = 'body'
    if wish['face']:                               # a face of its own: a few of MakeHuman's face targets, by the seed
        rng = random.Random(wish['face'])
        base = os.path.join(os.path.dirname(importlib.import_module(M + 'targetservice').__file__), '..', 'data', 'targets')
        for part in ('nose', 'mouth', 'chin', 'eyes', 'cheek', 'forehead', 'head', 'ears'):
            files = sorted(f for f in glob.glob(os.path.join(base, part, '*.target.gz')) if 'head-age' not in f and 'shape' not in os.path.basename(f))
            pairs = [f for f in files if '/l-' not in f.replace(os.sep, '/') and '/r-' not in f.replace(os.sep, '/')]      # one side only would look hurt
            for f in rng.sample(pairs, min(3, len(pairs))):
                TS.load_target(body, f, weight=rng.uniform(.1, .5))
    rig = H.add_builtin_rig(body, 'default')
    H.set_character_skin(glob.glob(f'{DATA}/skins/{wish["skin"]}/*.mhmat')[0], body, skin_type='GAMEENGINE')
    files, made = {}, {}
    for kind, name, node in wish['parts']:
        path = glob.glob(f'{DATA}/{kind}/{name}/*.mhclo')[0]
        o = H.add_mhclo_asset(path, body, asset_type=kind.capitalize(), subdiv_levels=0, material_type='GAMEENGINE')
        o.name = node
        files[o.name], made[node] = path, o
    if wish['eye_picture']:
        for m in made['eyes'].data.materials:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE':
                    n.image = bpy.data.images.load(f'{DATA}/eyes/materials/{wish["eye_picture"]}_eye.png')
    TS.bake_targets(body)
    bpy.context.view_layer.update()
    for hat in [o for k, o in made.items() if 'fedora' in k]:
        if 'hair' in made:
            print('MAKEHUMAN hair under the hat:', tuck(made['hair'], low(hat), body, .002), 'points')
    legs = [low(o) for k, o in made.items() if 'suit' in k]
    for shoe in [o for k, o in made.items() if 'shoes' in k]:
        if legs:
            print('MAKEHUMAN socks inside the trousers:', tuck(shoe, min(legs) + .02, body, .0003), 'points')
    if 'eyebrows' in made:                          # brows are a thin sheet: on a strong brow they sink into the skin
        skin = surface(body)
        for v in made['eyebrows'].data.vertices:
            at, normal, _, _ = skin.find_nearest(v.co)
            if at is not None and (v.co - at).dot(normal) < .0015:
                v.co = v.co + normal * (.0015 - (v.co - at).dot(normal))
    # the 52 face shapes ARKit names, on the body and on every part that moves with the face
    for f in sorted(glob.glob(f'{DATA}/targets/faceunits/*.target')):
        TS.load_target(body, f, weight=0.0, name=os.path.basename(f)[:-7])
    CS.find_clothes_absolute_path = staticmethod(lambda o: files.get(o.name))      # its own search does not look in this folder
    away = [o for k, o in made.items() if k.startswith('clothes') or k == 'hair']
    for o in away:                                  # these do not move with the face
        files.pop(o.name)
    FS.interpolate_targets(body)
    EX.bake_modifiers_remove_helpers(body, bake_masks=not wish['whole'])
    # MakeHuman's fine eyeball has a clear shell over it, which is drawn as white once eyes are solid: only the ball is kept
    ball = made['eyes']
    seen, shells = set(), []
    near = {v.index: [] for v in ball.data.vertices}
    for e in ball.data.edges:
        near[e.vertices[0]].append(e.vertices[1])
        near[e.vertices[1]].append(e.vertices[0])
    for v in near:
        if v not in seen:
            part, todo = set(), [v]
            while todo:
                k = todo.pop()
                if k not in part:
                    part.add(k)
                    todo += near[k]
            seen |= part
            shells.append(part)
    drop = set()
    for keep in (1, -1):
        mine = [p for p in shells if sum(ball.data.vertices[k].co.x for k in p) * keep > 0]
        front = [min(ball.data.vertices[k].co.y for k in p) for p in mine]
        if len(mine) > 1:
            drop |= mine[front.index(min(front))]
    # one mesh for each eye, so each can sit on its own bone
    both = made.pop('eyes')
    for side, keep in (('l', 1), ('r', -1)):       # Blender: the person looks to -Y, its left is +X
        o = both.copy()
        o.data = both.data.copy()
        o.name = 'eye_' + side
        bpy.context.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o
        if o.data.shape_keys:
            o.shape_key_clear()
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_mode(type='VERT')
        bpy.ops.object.mode_set(mode='OBJECT')
        for v in o.data.vertices:
            v.select = v.co.x * keep < 0 or v.index in drop
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.delete(type='VERT')
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.data.objects.remove(both)
    for img in bpy.data.images:
        big = 2048 if 'skin' in img.name or 'diffuse' in img.name else 1024
        if max(img.size) > big:
            img.scale(big, max(1, round(big * img.size[1] / img.size[0])))
    # video-lab's people face +X
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active = rig
    rig.rotation_euler[2] = 1.5707963267948966
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.export_scene.gltf(filepath=out, export_yup=True, export_animations=False, export_morph_normal=False)
    print('MAKEHUMAN', {o.name: (len(o.data.vertices), len(o.data.shape_keys.key_blocks) - 1 if o.data.shape_keys else 0)
                        for o in bpy.data.objects if o.type == 'MESH'})


a = sys.argv[sys.argv.index('--') + 1:]
main(json.load(open(a[0], encoding='utf-8')), a[1])
