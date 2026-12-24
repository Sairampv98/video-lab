"""A meadow in a place of a video script: thick grass and flowers that move in the wind and let the light through.

    an environment   "meadow": {"size_m": 24, "blades_per_m2": 300, "height_m": 0.35, "flowers_per_m2": 3,
                                "grass": "#4f7f2a", "tip": "#c9d87a", "bloom": ["#f4f1e6", "#f2c94c"]}

Every key may be left out (these are the defaults, and size_m is the clearing's size). The shots step puts one object
"Meadow" into each shot of the place (`shot_object`); Godot plants it when the scene opens (previz2godot/godot_addon/meadow.gd):
blades in one MultiMesh, flower heads on stalks in another, all bent by the place's `wind` as a function of the shot's time.
The blades stand on the land (a grid of its heights goes with the object), set pieces keep a bare circle, and the density
falls off past `near_m` (6 m) from where the camera mostly is, down to (near / distance)^2 of it, so a wide field costs about
what a near patch does. 300 blades a square metre near the camera, 250,000 at most.
"""
import math

KEYS = {'size_m', 'blades_per_m2', 'height_m', 'flowers_per_m2', 'grass', 'tip', 'back', 'bloom', 'near_m', 'most', 'seed'}
GRID = 33                 # heights across the field, the same along both sides


def problems(d):
    e = []
    for env in d.get('environments', []):
        m = env.get('meadow')
        if m is None:
            continue
        w = f'environment {env.get("id")}: meadow'
        if not isinstance(m, dict):
            e.append(f'{w}: write it as an object, such as {{"blades_per_m2": 300}}'); continue
        for k in sorted(set(m) - KEYS):
            e.append(f'{w}: "{k}" is not a meadow key ({", ".join(sorted(KEYS))})')
        for k, lo, hi in (('size_m', 1, 400), ('blades_per_m2', 1, 5000), ('height_m', 0.02, 3), ('flowers_per_m2', 0, 500), ('near_m', 0.5, 100)):
            if k in m and not (isinstance(m[k], (int, float)) and lo <= m[k] <= hi):
                e.append(f'{w}: {k} must be a number from {lo} to {hi}')
        if 'most' in m and not (isinstance(m['most'], int) and 1000 <= m['most'] <= 2000000):
            e.append(f'{w}: most must be a whole number from 1000 to 2000000')
        for k in ('grass', 'tip', 'back'):
            if k in m and not _colour(m[k]):
                e.append(f'{w}: {k} must be a colour like "#4f7f2a"')
        if 'bloom' in m and not (isinstance(m['bloom'], list) and all(_colour(c) for c in m['bloom'])):
            e.append(f'{w}: bloom must be a list of colours like "#f2c94c"')
    return e


def _colour(c):
    return isinstance(c, str) and len(c) == 7 and c[0] == '#' and all(ch in '0123456789abcdefABCDEF' for ch in c[1:])


def shot_object(env, objects, ground, cam_keys, wind, gusts):
    """the shot spec's object for the meadow of a place: env is the place in the script, objects its env.json objects,
    ground(x, y) the land's height, cam_keys the shot's camera keys, wind and gusts as bends.wind_of gives them"""
    m = dict(env.get('meadow') or {})
    size = float(m.get('size_m', env.get('clearing_m', 14) * 1.6))
    cx, cy = 0.0, 0.0
    cell = size / (GRID - 1)
    grid = [round(float(ground(cx - size / 2 + i * cell, cy - size / 2 + j * cell)), 4) for j in range(GRID) for i in range(GRID)]
    eye = [sum(k['position'][i] for k in cam_keys) / max(len(cam_keys), 1) for i in range(3)] if cam_keys else [0.0, -8.0, 1.6]
    clear = [[round(o['pos'][0], 3), round(o['pos'][1], 3), round(float(o.get('radius', 1.0)), 3)]
             for o in objects if o.get('kind') == 'set_piece']
    out = {'seed': int(m.get('seed', env.get('seed', 7))), 'centre': [cx, cy], 'size_m': size, 'blades_per_m2': float(m.get('blades_per_m2', 300)),
           'height_m': float(m.get('height_m', 0.35)), 'flowers_per_m2': float(m.get('flowers_per_m2', 3)), 'near_m': float(m.get('near_m', 6.0)),
           'most': int(m.get('most', 250000)), 'eye': [round(v, 3) for v in eye], 'grid': grid, 'grid_n': GRID, 'clear': clear,
           'grass': m.get('grass', '#4f7f2a'), 'tip': m.get('tip', '#c9d87a'), 'back': m.get('back', '#9fc85a'),
           'bloom': m.get('bloom', ['#f4f1e6', '#f2c94c', '#c86fc9']), 'wind': list(wind), 'gusts': float(gusts)}
    return {'name': 'Meadow', 'parent': None, 'pos': [0, 0, 0], 'rot': [0, 0, 0], 'group': 'set', 'shapes': [], 'meadow': out,
            'meta': {'surface': 'meadow'}}


def planted(m):
    """about how many blades Godot plants for this meadow (the same falloff as meadow.gd, without the bare circles)"""
    near, size, dens = m['near_m'], m['size_m'], m['blades_per_m2']
    ex, ey = m['eye'][0] - m['centre'][0], m['eye'][1] - m['centre'][1]
    n, steps = 0.0, 60
    for j in range(steps):
        for i in range(steps):
            x = -size / 2 + (i + 0.5) * size / steps
            y = -size / 2 + (j + 0.5) * size / steps
            d = math.hypot(x - ex, y - ey)
            n += dens * (size / steps) ** 2 * (1.0 if d <= near else (near / d) ** 2)
    return int(min(n, m['most']))
