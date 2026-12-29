"""The head that face-3d-skill built, as one GLB for Godot: skin with its own maps, eyes, teeth, and every movement as a shape with ARKit's name.

    python -I face_glb.py PROJECT_DIR OUT.glb [--ict ~/.cache/face-3d/ict.npz]

Reads only the skill's results in PROJECT_DIR/work (head.npz, moods.npz, tex/) and ICT's topology and UVs. Metres, Y up, face towards +Z.
Shapes: the 53 single movements that the skill fitted to this face (ICT names turned into ARKit's: mouthSmile_L -> mouthSmileLeft), then the
moods ("mood_smile" ...). Hair strands are left out (they are curves; cards would be a next step). Our own code, nothing of the skill is copied.
"""
import argparse, json, os, struct
import numpy as np
from PIL import Image

PARTS = {'skin': (0, 1), 'eyes': (4, 5, 6, 7), 'mouth': (2, 3)}   # ICT material numbers: face, back of head | sclera, iris | gums, teeth


def arkit(n):
    if n.endswith('_L'):
        return n[:-2] + 'Left'
    if n.endswith('_R'):
        return n[:-2] + 'Right'
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('out')
    ap.add_argument('--ict', default=os.path.join(os.environ.get('FACE3D_CACHE') or os.path.expanduser('~/.cache/face-3d'), 'ict.npz'))
    o = ap.parse_args()
    ict = dict(np.load(o.ict))
    w = os.path.join(o.project, 'work')
    head, moods = np.load(os.path.join(w, 'head.npz')), np.load(os.path.join(w, 'moods.npz'))
    V = head['V'] / 100
    shapes = [(arkit(str(n)), moods['ex'][k] / 100) for k, n in enumerate(moods['ex_names'])]
    shapes += [('mood_' + str(n), moods['D'][k] / 100) for k, n in enumerate(moods['names'])]
    f, ft, mat = ict['f'], ict['ft'], ict['mat']
    binary, views, accs, meshes, images, textures, materials = bytearray(), [], [], [], [], [], []

    def add(a, kind, target=None, minmax=False):
        a = np.ascontiguousarray(a)
        while len(binary) % 4:
            binary.append(0)
        v = dict(buffer=0, byteOffset=len(binary), byteLength=a.nbytes)
        if target:
            v['target'] = target
        binary.extend(a.tobytes())
        views.append(v)
        acc = dict(bufferView=len(views) - 1, componentType={np.dtype(np.float32): 5126, np.dtype(np.uint32): 5125}[a.dtype], count=len(a), type=kind)
        if minmax:
            acc['min'], acc['max'] = a.min(0).tolist(), a.max(0).tolist()
        accs.append(acc)
        return len(accs) - 1

    def picture(path):
        if not os.path.exists(path):
            return None
        im = Image.open(path).convert('RGB')
        im.thumbnail((2048, 2048))
        import io
        b = io.BytesIO()
        im.save(b, 'PNG')
        data = np.frombuffer(b.getvalue(), np.uint8)
        while len(binary) % 4:
            binary.append(0)
        views.append(dict(buffer=0, byteOffset=len(binary), byteLength=len(data)))
        binary.extend(data.tobytes())
        images.append(dict(bufferView=len(views) - 1, mimeType='image/png'))
        textures.append(dict(source=len(images) - 1))
        return len(textures) - 1

    for part, mats in PARTS.items():
        for m in mats:
            sel = mat == m
            if not sel.any():
                continue
            q, qt = f[sel], ft[sel]
            tri = np.concatenate([q[:, [0, 1, 2]], q[q[:, 3] >= 0][:, [0, 2, 3]]])
            trt = np.concatenate([qt[:, [0, 1, 2]], qt[q[:, 3] >= 0][:, [0, 2, 3]]])
            pairs, inv = np.unique(np.stack([tri.ravel(), trt.ravel()], 1), axis=0, return_inverse=True)
            vi, ti = pairs[:, 0], pairs[:, 1]
            P = V[vi].astype(np.float32)
            T = tri.copy()
            Fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
            N = np.zeros_like(V)
            for c in range(3):
                np.add.at(N, T[:, c], Fn)
            N = (N[vi] / np.maximum(np.linalg.norm(N[vi], axis=1, keepdims=True), 1e-12)).astype(np.float32)
            uv = ict['vt'][ti].astype(np.float32).copy()
            uv[:, 1] = 1 - uv[:, 1]
            attrs = dict(POSITION=add(P, 'VEC3', 34962, True), NORMAL=add(N, 'VEC3', 34962), TEXCOORD_0=add(uv, 'VEC2', 34962))
            targets, names = [], []
            for n, D in shapes:
                d = D[vi].astype(np.float32)
                if np.abs(d).max() < 1e-6:
                    continue
                targets.append(dict(POSITION=add(d, 'VEC3', 34962, True)))
                names.append(n)
            idx = add(inv.reshape(-1).astype(np.uint32), 'SCALAR', 34963)
            name = str(ict['mats'][m])
            tex = {0: 'face_albedo', 1: 'head_albedo', 5: 'iris_L', 7: 'iris_R', 4: 'sclera_L', 6: 'sclera_R'}.get(m)
            t = picture(os.path.join(w, 'tex', tex + '.png')) if tex else None
            pbr = dict(metallicFactor=0, roughnessFactor=.55)
            if t is not None:
                pbr['baseColorTexture'] = dict(index=t)
            else:
                pbr['baseColorFactor'] = [.9, .85, .78, 1] if m == 3 else [.6, .25, .25, 1]
            materials.append(dict(name=name, pbrMetallicRoughness=pbr))
            prim = dict(attributes=attrs, indices=idx, material=len(materials) - 1)
            if targets:
                prim['targets'] = targets
            meshes.append(dict(name=name, primitives=[prim], weights=[0.0] * len(targets), extras=dict(targetNames=names)))
    nodes = [dict(name=m['name'], mesh=k) for k, m in enumerate(meshes)]
    doc = dict(asset=dict(version='2.0', generator='video-lab research face_glb.py'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))],
               nodes=nodes, meshes=meshes, materials=materials, textures=textures, images=images, accessors=accs, bufferViews=views,
               buffers=[dict(byteLength=len(binary))])
    js = json.dumps(doc, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    while len(binary) % 4:
        binary.append(0)
    with open(o.out, 'wb') as fh:
        fh.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(binary)))
        fh.write(struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(binary), 0x004E4942) + bytes(binary))
    print(f'{o.out}: {len(meshes)} meshes, {len(shapes)} shapes, {os.path.getsize(o.out) / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
