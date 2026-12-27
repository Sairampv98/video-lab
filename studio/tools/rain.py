"""Rain in a place of a video script, or in one scene: streaks, splash crowns, rings on water, and drops lying on things.

    an environment (or one scene)   "rain": {"rate": 60, "speed_mps": 7, "drop_mm": 2, "area_m": 12, "lying_on": ["leaf"]}

rate is drops a square metre a second (light rain 20, heavy 150); they fall at speed_mps from high_m (6 m) above the land, in a
box area_m across round what the camera looks at; each makes a crown where it lands on the ground and rings where it lands on a
pond (a set piece with "water"); lying_on names set pieces whose upward faces have clear drops lying on them (lying_per_m2, 400
by default, lying_mm 3). A scene's own "rain" wins over its place's, and "rain": false clears it. Godot works every drop out from
the shot's time alone (previz2godot/godot_addon/rain.gd), so a frame looks the same however it is reached.

"bead_mm": a drop that hangs still (see freeze) is drawn as a bead that size across and high (default: as wide as its streak,
a few pixels at 540p); "colour": [r, g, b] or [r, g, b, a] of the streaks (default a pale blue grey, alpha 0.45).

Rain that stops: "freeze": {"at_s": 3.0, "at": [x, y], "wave_mps": 12, "thaw_s": 6.0} (seconds of the shot, its handles
included): from at_s a wave runs out from [x, y] (default: what the camera looks at) and stops each drop it reaches, with a small
overshoot; at thaw_s (optional) they all fall on.
"""
import math
import random

import numpy as np

KEYS = {'rate', 'speed_mps', 'drop_mm', 'area_m', 'high_m', 'lying_on', 'lying_per_m2', 'lying_mm', 'colour', 'seed', 'freeze', 'bead_mm'}
FREEZE_KEYS = {'at_s', 'at', 'wave_mps', 'thaw_s'}
GRID = 25


def problems(d):
    e = []
    pieces = {p.get('id') for env in d.get('environments', []) for p in env.get('set_pieces', [])}
    places = [(f'environment {x.get("id")}', x.get('rain')) for x in d.get('environments', [])]
    scenes = [(f'scene {x.get("id")}', x.get('rain')) for x in d.get('scenes', [])]
    for w, r in places + scenes:
        if r is None or r is False:
            continue
        if not isinstance(r, dict):
            e.append(f'{w}: rain is an object like {{"rate": 60}}, or false'); continue
        for k in sorted(set(r) - KEYS):
            e.append(f'{w}: rain: "{k}" is not a rain key ({", ".join(sorted(KEYS))})')
        for k, lo, hi in (('rate', 1, 2000), ('speed_mps', 1, 15), ('drop_mm', 0.3, 8), ('area_m', 2, 60), ('high_m', 1, 30),
                          ('lying_per_m2', 0, 5000), ('lying_mm', 0.5, 10), ('bead_mm', 0.3, 30)):
            if k in r and not (isinstance(r[k], (int, float)) and lo <= r[k] <= hi):
                e.append(f'{w}: rain: {k} must be a number from {lo} to {hi}')
        c = r.get('colour')
        if c is not None and not (isinstance(c, list) and len(c) in (3, 4) and all(isinstance(x, (int, float)) and 0 <= x <= 1 for x in c)):
            e.append(f'{w}: rain: colour is [r, g, b] or [r, g, b, a], each from 0 to 1')
        fz = r.get('freeze')
        if fz is not None:
            if not isinstance(fz, dict) or not isinstance(fz.get('at_s'), (int, float)) or fz['at_s'] < 0:
                e.append(f'{w}: rain: freeze needs "at_s", the second of the shot it starts')
            else:
                for k in sorted(set(fz) - FREEZE_KEYS):
                    e.append(f'{w}: rain: freeze: "{k}" is not a freeze key ({", ".join(sorted(FREEZE_KEYS))})')
                if 'thaw_s' in fz and not (isinstance(fz['thaw_s'], (int, float)) and fz['thaw_s'] > fz['at_s']):
                    e.append(f'{w}: rain: freeze: thaw_s must come after at_s')
                if 'wave_mps' in fz and not (isinstance(fz['wave_mps'], (int, float)) and fz['wave_mps'] > 0):
                    e.append(f'{w}: rain: freeze: wave_mps must be more than 0')
        for p in r.get('lying_on', []) if isinstance(r.get('lying_on', []), list) else ['?']:
            if p not in pieces:
                e.append(f'{w}: rain: lying_on names "{p}", which is no set piece')
    return e


def wanted(d):
    return any(isinstance(x.get('rain'), dict) for x in d.get('environments', []) + d.get('scenes', []))


def of(env, sc):
    r = sc.get('rain', env.get('rain'))
    return r if isinstance(r, dict) else None


def tops(glb, pos, rot_deg, scale, per_m2, rng, most=4000):
    """points on the faces of a set piece's GLB that look up, in the script's axes: [(x, y, z)]"""
    import rig_clips as rc
    doc, b = rc.read_glb(glb)
    tri = []
    for n in doc.get('nodes', []):
        if 'mesh' not in n:
            continue
        M = rc.local_matrix(n) if hasattr(rc, 'local_matrix') else np.eye(4)
        for pr in doc['meshes'][n['mesh']]['primitives']:
            P = rc.accessor(doc, b, pr['attributes']['POSITION']).astype(float)
            P = (np.c_[P, np.ones(len(P))] @ np.asarray(M).T)[:, :3]
            F = rc.accessor(doc, b, pr['indices']).astype(int).reshape(-1, 3) if 'indices' in pr else np.arange(len(P)).reshape(-1, 3)
            tri.append(P[F])
    if not tri:
        return []
    T = np.concatenate(tri)
    T = np.stack([T[..., 0], -T[..., 2], T[..., 1]], -1) * float(scale)          # glTF Y up -> the script's Z up
    a = math.radians(rot_deg)
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    T = T @ R.T + np.asarray(pos, float)
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    area = np.linalg.norm(nrm, axis=1) / 2
    up = nrm[:, 2] / np.maximum(2 * area, 1e-12)
    keep = up > 0.6
    if not keep.any():
        return []
    T, area = T[keep], area[keep]
    n = min(most, int(round(area.sum() * per_m2)))
    pick = rng.choices(range(len(T)), weights=area.tolist(), k=n)
    out = []
    for i in pick:
        u, v = rng.random(), rng.random()
        if u + v > 1:
            u, v = 1 - u, 1 - v
        p = T[i, 0] + u * (T[i, 1] - T[i, 0]) + v * (T[i, 2] - T[i, 0])
        out.append(tuple(float(x) for x in p))
    return out


def shot_object(env, sc, objects, ground, cam_keys, wind, out_dir):
    """the shot spec's object for the rain of one scene: env and sc from the script, objects the place's env.json objects"""
    r = of(env, sc)
    size = float(r.get('area_m', 12))
    tgt = [sum(k['target'][i] for k in cam_keys) / len(cam_keys) for i in range(2)] if cam_keys else [0.0, 0.0]
    cell = size / (GRID - 1)
    grid = [round(float(ground(tgt[0] - size / 2 + i * cell, tgt[1] - size / 2 + j * cell)), 4) for j in range(GRID) for i in range(GRID)]
    pieces = {p['id']: p for p in env.get('set_pieces', [])}
    water = []
    for o in objects:
        p = pieces.get(o.get('id'))
        if o.get('kind') == 'set_piece' and p and isinstance(p.get('water'), dict):
            a, b_ = p['water']['size_m']
            level = float(p['water'].get('level_m', min(0.35, 0.07 * min(a, b_))))
            water.append([round(o['pos'][0], 3), round(o['pos'][1], 3), round(min(a, b_) / 2 * 0.9, 3), round(float(ground(*o['pos'][:2])) + level, 3)])
    rng = random.Random(int(r.get('seed', env.get('seed', 7))))
    lying = []
    for o in objects:
        if o.get('kind') == 'set_piece' and o.get('id') in r.get('lying_on', []) and o.get('glb'):
            rad = float(r.get('lying_mm', 3)) / 1000.0
            for x, y, z in tops(out_dir / o['glb'], o['pos'], (o.get('rot') or [0, 0, 0])[2], float(np.mean(o.get('scale', [1, 1, 1]))),
                                float(r.get('lying_per_m2', 400)), rng):
                lying.append([round(x, 4), round(y, 4), round(z, 4), round(rad * (0.5 + rng.random()), 5)])
    o = {'seed': int(r.get('seed', 11)), 'centre': [round(v, 3) for v in tgt], 'size_m': size, 'rate': float(r.get('rate', 60)),
         'speed_mps': float(r.get('speed_mps', 7)), 'high_m': float(r.get('high_m', 6)), 'drop_mm': float(r.get('drop_mm', 2)),
         'grid': grid, 'grid_n': GRID, 'water': water[:8], 'lying': lying, 'wind': list(wind)}
    # cloud batch 38: a hanging drop's bead and the rain's colour (alpha 0.45, as rain.gd's own, when only r, g, b are given)
    if 'bead_mm' in r:
        o['bead_mm'] = float(r['bead_mm'])
    if 'colour' in r:
        o['colour'] = [float(x) for x in r['colour']] + ([0.45] if len(r['colour']) == 3 else [])
    if r.get('freeze'):
        fz = r['freeze']
        o['freeze'] = {'at_s': float(fz['at_s']), 'at': [round(float(v), 3) for v in fz.get('at', tgt)], 'wave_mps': float(fz.get('wave_mps', 12)),
                       **({'thaw_s': float(fz['thaw_s'])} if 'thaw_s' in fz else {})}
    return {'name': 'Rain', 'parent': None, 'pos': [0, 0, 0], 'rot': [0, 0, 0], 'group': 'set', 'shapes': [], 'rain': o,
            'meta': {'surface': 'rain'}}
