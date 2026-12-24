"""Mist in a place of a video script, with shafts of sunlight through it (Godot's volumetric fog, so Forward+ only).

    an environment (or one scene)   "mist": {"density": 0.04, "height_m": 3, "color": "#dfe6ee", "shafts": 1.5}

density is how thick it is at the ground (Godot's fog density, 0.005 to 0.3); height_m is how high it reaches: it thins out
upwards by e every height_m (a FogVolume with a height falloff); color is its own colour (default: the sky's horizon);
shafts is how strongly the sun lights it (the sun's volumetric fog energy: 0 none, 1 Godot's default, 2 to 4 for strong
shafts where trees or set pieces shade it). A scene's own "mist" wins over its place's, and "mist": false clears it.
The fog is worked out again every frame without looking at the frames before (temporal reprojection off), so a frame looks
the same however it is reached.
"""
KEYS = {'density', 'height_m', 'color', 'shafts', 'length_m'}


def problems(d):
    e = []
    places = [(f'environment {x.get("id")}', x.get('mist')) for x in d.get('environments', [])]
    scenes = [(f'scene {x.get("id")}', x.get('mist')) for x in d.get('scenes', [])]
    for w, m in places + scenes:
        if m is None or m is False:
            continue
        if not isinstance(m, dict):
            e.append(f'{w}: mist is an object like {{"density": 0.04, "height_m": 3}}, or false'); continue
        for k in sorted(set(m) - KEYS):
            e.append(f'{w}: mist: "{k}" is not a mist key ({", ".join(sorted(KEYS))})')
        for k, lo, hi in (('density', 0.0005, 0.5), ('height_m', 0.1, 200), ('shafts', 0, 16), ('length_m', 10, 500)):
            if k in m and not (isinstance(m[k], (int, float)) and lo <= m[k] <= hi):
                e.append(f'{w}: mist: {k} must be a number from {lo} to {hi}')
        c = m.get('color')
        if c is not None and not (isinstance(c, str) and len(c) == 7 and c[0] == '#'):
            e.append(f'{w}: mist: color must be like "#dfe6ee"')
    return e


def wanted(d):
    return any(isinstance(x.get('mist'), dict) for x in d.get('environments', []) + d.get('scenes', []))


def of(env, sc):
    """the mist of one scene, as the outdoor look reads it (palette "mist"), or None"""
    m = sc.get('mist', env.get('mist'))
    if not isinstance(m, dict):
        return None
    out = {'density': float(m.get('density', 0.04)), 'height_m': float(m.get('height_m', 3.0)), 'shafts': float(m.get('shafts', 1.5)),
           'length_m': float(m.get('length_m', 80.0))}
    if m.get('color'):
        out['color'] = m['color']
    return out
