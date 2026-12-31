"""Batch 82 on a real face: GNM's average head (gnm_openxr_head.npz, Apache-2.0, not in video-lab) says a Kokoro line with a face
cue, as a shot: the curves of tools/face_cues.py in the shot spec, face_player.gd sets the shapes in Godot, ffmpeg adds the voice.
Reads GNM's published .npz with numpy only (no GNM package, no gnm_head.py setup).

    python -I talking_head.py GNM_OPENXR_HEAD.npz --line "..." --face "neutral; surprised, 0.6 @2; happy @4.5" --out DIR

DIR gets head.glb (the average head with ARKit's 52 shapes, made from its 68 by gen3d/adapters/gnm_fit.py's table), line.wav and
line.phonemes.json (voice.py, Kokoro am_michael), shot.shotspec.json, the Godot project, talking_head.mp4 with the voice, and
lips.json: the gap between the lips on the rendered frames' own times (24 a second), at the middle of every m, b, p and a, measured
on the mesh the curves make.
"""
import argparse, json, shutil, subprocess as sp, sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[2] / 'studio'
sys.path[:0] = [str(STUDIO / 'tools'), str(STUDIO / 'gen3d' / 'adapters')]
import rig_clips as rc  # noqa: E402
import face_cues as FC  # noqa: E402
import mouth as M  # noqa: E402
from gnm_fit import ARKIT as TABLE  # noqa: E402

COLOURS = [('skin', (.80, .60, .50)), ('upper_teeth_and_gums', (.90, .87, .80)), ('lower_teeth_and_gums', (.90, .87, .80)),
           ('tongue', (.72, .36, .38)), ('left_eye', (.93, .93, .90)), ('right_eye', (.93, .93, .90))]


def head(npz):
    z = np.load(npz, allow_pickle=False)
    T = z['template_vertex_positions'].astype(np.float64)
    E, exn = z['expression_basis'], list(z['expression_names'])
    unit = np.zeros((len(M.ARKIT), *T.shape))
    for k, name in enumerate(M.ARKIT):
        for x in TABLE.get(name, []):
            unit[k] += E[exn.index(x)]
    groups = {n: z['vertex_groups'][i] for i, n in enumerate(z['vertex_group_names'])}
    return T, z['triangles'], unit, groups


def normals(P, F):
    n = np.zeros_like(P)
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for k in range(3):
        np.add.at(n, F[:, k], fn)
    return (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)).astype(np.float32)


def write_head(npz, out):
    T, F, unit, groups = head(npz)
    doc = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name='root', children=[])], meshes=[],
               accessors=[], bufferViews=[], buffers=[dict(byteLength=0)], materials=[])
    binc = bytearray()
    owner = np.full(len(T), 0)
    for i, (g, _) in enumerate(COLOURS):
        if i:
            owner[groups[g] > .5] = i
    pos = rc.add_accessor(doc, binc, T.astype(np.float32), 'VEC3')
    nor = rc.add_accessor(doc, binc, normals(T, F), 'VEC3')
    tgts = [dict(POSITION=rc.add_accessor(doc, binc, u.astype(np.float32), 'VEC3')) for u in unit]
    prims = []
    for i, (g, col) in enumerate(COLOURS):
        tri = F[owner[F[:, 0]] == i]
        if not len(tri):
            continue
        doc['materials'].append(dict(name=g, pbrMetallicRoughness=dict(baseColorFactor=[*col, 1], metallicFactor=0, roughnessFactor=.6)))
        prims.append(dict(attributes=dict(POSITION=pos, NORMAL=nor), targets=tgts, material=len(doc['materials']) - 1,
                          indices=rc.add_accessor(doc, binc, tri.astype(np.uint32).ravel(), 'SCALAR')))
    doc['meshes'].append(dict(name='head', primitives=prims, weights=[0.] * len(M.ARKIT), extras=dict(targetNames=list(M.ARKIT))))
    doc['nodes'].append(dict(name='head', mesh=0))
    doc['nodes'][0]['children'].append(1)
    doc['buffers'][0]['byteLength'] = len(binc)
    rc.write_glb(out, doc, binc)
    return T, unit, groups


def lip_gap(T, unit, groups, w):
    V = T + np.tensordot(w, unit, 1)
    up, lo = groups['upper_lip'] > .5, groups['lower_lip'] > .5
    mid = np.abs(V[:, 0]) < .006
    return float(cKDTree(V[up & mid]).query(V[lo & mid])[0].min()) * 1000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('npz'); ap.add_argument('--line', required=True); ap.add_argument('--face', default='')
    ap.add_argument('--out', required=True); ap.add_argument('--res', default='960x540'); ap.add_argument('--voice', default='am_michael')
    o = ap.parse_args()
    out = Path(o.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    T, unit, groups = write_head(o.npz, out / 'head.glb')
    r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'voice.py'), 'text', o.line, str(out / 'line.wav'), '--voice', o.voice],
               capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout[-800:] + r.stderr[-800:])
    sounds = M.read(out / 'line.phonemes.json')
    seconds = round(sounds[-1][2] + 1.0, 2)
    cv = FC.curves(sounds, o.face or None, seconds)
    proj = out / 'godot'
    (proj / 'models').mkdir(parents=True, exist_ok=True)
    shutil.copyfile(out / 'head.glb', proj / 'models' / 'head.glb')
    blinks = [1.2, 3.6]
    spec = {'format': 'shotspec/1', 'id': 'talking_head', 'title': o.line, 'fps': 24, 'duration_s': seconds, 'up': 'z', 'units': 'm',
            'floor': False, 'camera': {'sensor_mm': 36, 'keys': [{'t': 0, 'position': [0.0, -0.62, 0.27], 'target': [0.0, 0.0, 0.25],
                                                                    'lens': 50, 'easing': 'linear'}]},
            'objects': [{'name': 'head', 'parent': None, 'pos': [0, 0, 0], 'rot': [0, 0, 0], 'group': 'lead',
                         'shapes': [{'prim': 'box', 'size': [0.26, 0.24, 0.34], 'at': [0, 0.03, 0.24], 'rot': [0, 0, 0], 'color': '#C9A66B'}],
                         'model': {'glb': 'models/head.glb'},
                         'face': {'curves': cv, 'blinks': blinks, 'shapes': {'blink': ['eyeBlinkLeft', 'eyeBlinkRight'], 'jaw': ''}}}],
            'tracks': [], 'labels': [], 'events': []}
    (proj / 'layouts').mkdir(exist_ok=True)
    sp_path = proj / 'layouts' / 'talking_head.shotspec.json'
    sp_path.write_text(json.dumps(spec), encoding='utf-8')
    shutil.copyfile(sp_path, out / 'shot.shotspec.json')
    if not (proj / 'project.godot').exists():
        import scene_builder as SB
        (proj / 'project.godot').write_text(SB.PROJECT, encoding='utf-8')
    from paths import P
    sp.run([P('GODOT'), '--headless', '--path', str(proj), '--import'], capture_output=True, text=True)
    r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'previz2godot' / 'previz2godot.py'), str(sp_path), '--project', str(proj), '--models'],
               capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout[-800:] + r.stderr[-800:])
    fr = out / 'frames'
    r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'previz2godot' / 'render.py'), '--project', str(proj), '--shot', 'talking_head',
                '--look', 'plain', '--res', o.res, '--out', str(fr), '--name', 'f'], capture_output=True, text=True)
    frames = sorted((fr / 'f').glob('frame*.png'))
    if not frames:
        sys.exit(r.stdout[-800:] + r.stderr[-800:])
    lst = out / 'frames.txt'
    lst.write_text(''.join(f"file '{p.as_posix()}'\nduration {1 / 24:.6f}\n" for p in frames), encoding='utf-8')
    ff = P('FFMPEG', shutil.which('ffmpeg') or 'ffmpeg')
    sp.run([ff, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-i', str(out / 'line.wav'), '-r', '24',
            '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-c:a', 'aac', '-shortest', str(out / 'talking_head.mp4')], check=True)
    # the lips on the frames' own times, measured on the mesh the curves make
    times, names, W = np.array(cv['times']), cv['names'], np.array(cv['frames'])

    def at(t):
        row = np.array([np.interp(t, times, W[:, k]) for k in range(len(names))])
        w = np.zeros(len(M.ARKIT))
        for k, n in enumerate(names):
            w[M.ARKIT.index(n)] = row[k]
        return w
    frame_t = np.arange(len(frames)) / 24
    near = lambda t: frame_t[np.argmin(np.abs(frame_t - t))]
    res = {'rest_mm': lip_gap(T, unit, groups, np.zeros(len(M.ARKIT))), 'mbp': [], 'a': []}
    for p, s, e in sounds:
        k = M.kind(p)
        if k == 'shut':
            res['mbp'].append([p, round(s, 3), round(lip_gap(T, unit, groups, at((s + e) / 2)), 2), round(lip_gap(T, unit, groups, at(near((s + e) / 2))), 2)])
        elif k == 'open':
            res['a'].append([p, round(s, 3), round(lip_gap(T, unit, groups, at((s + e) / 2)), 2), round(lip_gap(T, unit, groups, at(near((s + e) / 2))), 2)])
    (out / 'lips.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({k: (v if k == 'rest_mm' else [x[2:] for x in v]) for k, v in res.items()}, ensure_ascii=False))
    shutil.rmtree(fr, ignore_errors=True)
    lst.unlink()


if __name__ == '__main__':
    main()
