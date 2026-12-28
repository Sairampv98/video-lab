"""Pictures of a model's hands in four poses, from the palm and the back, to compare hands (hand_mesh.py, batch 73).

    python -I tools/hand_views.py sheet --old model.glb --new hands.glb --out sheet.png [--size 256]
        rows: old left, new left, old right, new right; columns: rest, fist, point, grip, each from the palm and from the back
    python -I tools/hand_views.py row --models a.glb b.glb .. --labels 2000 4000 .. --out row.png [--pose fist] [--size 384]
        one hand (the right) of several models side by side: the back filling the picture, the palm filling it, and at arm's length

The poses are those of rig_clips.py (RELAXED is not used: rest is the bind pose), turned about each joint's own curl axis, so they
show what the clips do with the bones as they are. Godot 4 draws the pictures (hand_views.gd), with xvfb-run when there is no display.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rig_clips as rc  # noqa: E402

POSES = {'rest': None, 'fist': rc.FIST, 'point': {**rc.FIST, 'index': (0, 0, 0)}, 'grip': rc.GRIP, 'rock': ('fingers_rps', 0)}
# rock: frame 0 of astra's rock-paper-scissors clip, a fist with the thumb across (models made by hand_mesh.py only)


def posed(src, dst, pose):
    """a copy of the model with both hands in a pose; returns {side: (hand centre, palm normal, finger direction)}"""
    doc, binc = rc.read_glb(src)
    rig = rc.Rig(doc)
    hands = rc.find_hands(rig)
    table = POSES[pose]
    look = {}
    for s, hd in hands.items():
        h = rig.pos(rig.idx(f'hand_{s}'))
        knuckles = np.mean([rig.pos(rig.idx(f'{f}_1_{s}')) for f in ('index', 'middle', 'ring', 'pinky')], 0)
        fdir = knuckles - h
        look[s] = (h + fdir * 1.05, hd['palm'], fdir / np.linalg.norm(fdir), float(np.linalg.norm(fdir)))
        if not table:
            continue
        if isinstance(table, tuple):
            for an in doc.get('animations', []):
                if an.get('name') == table[0]:
                    for ch in an['channels']:
                        if ch['target']['path'] == 'rotation':
                            n = doc['nodes'][ch['target']['node']]
                            n.pop('matrix', None)
                            n['rotation'] = [float(x) for x in rc.accessor(doc, binc, an['samplers'][ch['sampler']]['output'])[table[1]]]
            continue
        for f, chain in hd['chains'].items():
            for k, (j, ax) in enumerate(chain):
                q = rc.q_mul(rig.rest_rot(j), rc.q_axis(ax, table[f][min(k, 2)]))
                n = doc['nodes'][j]
                if 'matrix' in n:
                    m = rc.local_matrix(n)
                    n.pop('matrix')
                    n['translation'] = m[:3, 3].tolist()
                n['rotation'] = [float(x) for x in q]
    forearms_only(doc, binc)
    rc.write_glb(dst, doc, binc)
    return look


def forearms_only(doc, binc):
    """keep of the other meshes only the triangles that follow a forearm or a hand, so that no camera is inside the body"""
    joints = doc['skins'][0]['joints'] if doc.get('skins') else []
    keepj = [k for k, j in enumerate(joints) if doc['nodes'][j].get('name', '')[:6] in ('arm_2_', 'hand_l', 'hand_r', 'grip_l', 'grip_r')]
    for node in doc['nodes']:
        if 'mesh' not in node or doc['meshes'][node['mesh']].get('name', '').startswith('hand_'):
            continue
        prims = []
        for pr in doc['meshes'][node['mesh']]['primitives']:
            at = pr['attributes']
            if 'JOINTS_0' not in at or 'indices' not in pr:
                continue
            J = rc.accessor(doc, binc, at['JOINTS_0']).astype(int)
            W = rc.accessor(doc, binc, at['WEIGHTS_0']).astype(float)
            dom = np.isin(J[np.arange(len(J)), np.argmax(W, 1)], keepj)
            T = rc.accessor(doc, binc, pr['indices']).reshape(-1, 3).astype(np.uint32)
            T = T[dom[T].all(1)]
            if not len(T):
                continue
            prims.append(pr)
            raw = T.ravel().astype(np.uint32)
            while len(binc) % 4:
                binc.append(0)
            doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(binc), 'byteLength': raw.nbytes})
            binc.extend(raw.tobytes())
            doc['accessors'].append({'bufferView': len(doc['bufferViews']) - 1, 'componentType': 5125, 'count': int(raw.size), 'type': 'SCALAR'})
            pr['indices'] = len(doc['accessors']) - 1
        if prims:
            doc['meshes'][node['mesh']] = dict(doc['meshes'][node['mesh']], primitives=prims)
        else:
            node.pop('mesh')
            node.pop('skin', None)


def shot(look, view, out, dist=None, fov=28.0):
    c, palm, fdir, span = look
    d = dist or span * 2.25 / np.tan(np.radians(fov / 2))
    eye = c + (palm if view == 'palm' else -palm) * d
    return dict(eye=eye.tolist(), target=c.tolist(), up=fdir.tolist(), out=str(out), fov=fov)


def godot(jobs, tmp):
    js = Path(tmp) / 'jobs.json'
    js.write_text(json.dumps(jobs))
    proj = Path(tmp) / 'proj'
    proj.mkdir(exist_ok=True)
    (proj / 'project.godot').write_text('config_version=5\n')
    exe = os.environ.get('GODOT_BIN') or shutil.which('godot') or 'godot'
    cmd = [exe, '--path', str(proj), '-s', str(HERE / 'hand_views.gd'), '--', str(js)]
    if os.name != 'nt' and not os.environ.get('DISPLAY') and shutil.which('xvfb-run'):
        cmd = ['xvfb-run', '-a', '-s', '-screen 0 1280x1024x24'] + cmd
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    missing = [s['out'] for j in jobs for s in j['shots'] if not Path(s['out']).exists()]
    if missing:
        sys.exit(f'Godot made no picture ({len(missing)} missing):\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}')


def label(im, text):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 8 + 7 * len(text), 16], fill=(0, 0, 0))
    d.text((4, 2), text, fill=(255, 255, 255))
    return im


def sheet(old, new, out, size):
    with tempfile.TemporaryDirectory() as tmp:
        jobs, cells = [], {}
        for tag, src in (('old', old), ('new', new)):
            for pose in [p_ for p_ in POSES if tag == 'new' or not isinstance(POSES[p_], tuple)]:
                g = Path(tmp) / f'{tag}_{pose}.glb'
                look = posed(src, g, pose)
                shots = []
                for s in look:
                    for view in ('palm', 'back'):
                        p = Path(tmp) / f'{tag}_{pose}_{s}_{view}.png'
                        shots.append(shot(look[s], view, p))
                        cells[(tag, s, pose, view)] = p
                jobs.append(dict(glb=str(g), size=size, shots=shots))
        godot(jobs, tmp)
        rows = [(t, s) for s in 'lr' for t in ('old', 'new')]
        cols = [(p, v) for p in POSES for v in ('palm', 'back')]
        im = Image.new('RGB', (size * len(cols), size * len(rows)), (40, 40, 40))
        for i, (t, s) in enumerate(rows):
            for j, (p, v) in enumerate(cols):
                if (t, s, p, v) in cells:
                    im.paste(label(Image.open(cells[(t, s, p, v)]).convert('RGB'), f'{t} {s} {p} {v}'), (j * size, i * size))
        im.save(out)


def row(models, labels, out, size, pose):
    with tempfile.TemporaryDirectory() as tmp:
        jobs, cells = [], []
        for k, src in enumerate(models):
            g = Path(tmp) / f'm{k}.glb'
            look = posed(src, g, pose)['r']
            ps = [Path(tmp) / f'm{k}_{v}.png' for v in ('back', 'palm', 'far')]
            c, palm, fdir, span = look
            shots = [shot(look, 'back', ps[0], dist=span * 1.35 / np.tan(np.radians(14))), shot(look, 'palm', ps[1], dist=span * 1.35 / np.tan(np.radians(14))),
                     shot(look, 'back', ps[2], dist=0.65, fov=60.0)]
            jobs.append(dict(glb=str(g), size=size, shots=shots))
            cells.append(ps)
        godot(jobs, tmp)
        im = Image.new('RGB', (size * len(models), size * 3), (40, 40, 40))
        for k, ps in enumerate(cells):
            for i, p in enumerate(ps):
                im.paste(label(Image.open(p).convert('RGB'), f'{labels[k]} {("back", "palm", "arm length")[i]}'), (k * size, i * size))
        im.save(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('sheet')
    a.add_argument('--old', required=True)
    a.add_argument('--new', required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--size', type=int, default=256)
    b = sub.add_parser('row')
    b.add_argument('--models', nargs='+', required=True)
    b.add_argument('--labels', nargs='+', required=True)
    b.add_argument('--out', required=True)
    b.add_argument('--pose', default='rest', choices=sorted(POSES))
    b.add_argument('--size', type=int, default=384)
    o = ap.parse_args()
    if o.cmd == 'sheet':
        sheet(o.old, o.new, o.out, o.size)
    else:
        row(o.models, o.labels, o.out, o.size, o.pose)


if __name__ == '__main__':
    main()
