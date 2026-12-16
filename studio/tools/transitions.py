"""The closed list of scene-to-scene transitions, and the numpy blends for the ones ffmpeg's xfade cannot do.

Ported from the owner's earlier pipeline (D:/Generate_Videos/scripts/studio/render.py:79-153 and fx.py), then made
general: no theme colours, every colour comes in as a parameter, directions are parameters, nothing assumes a subject.

Two tiers (join.py picks by TYPES[kind]['tier']):
  hard    cut, match           the clips are joined as they are, no blend
  ffmpeg  fade ... hblur       ffmpeg `xfade` does the maths (name in TYPES[kind]['xfade'])
  numpy   whip zoomblur glitch luma flash dip     frame(kind, a, b, u, params) below; only the overlap frames pay

Frames are float32 RGB arrays shaped (h, w, 3) in 0..1. u runs 0 (all A, the outgoing clip) to 1 (all B).

    python -I transitions.py --dump ../transitions.json     # rewrite the machine-readable list (keeps measured costs)
    python -I transitions.py --bench 1920x1080              # measure ms per frame of each numpy blend, then --dump
"""
import argparse, json, math, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)

# id -> metadata. 'xfade' is ffmpeg's name; default_length_s is used when a script gives none.
TYPES = {
    'cut':        dict(tier='hard',   xfade=None,         default_length_s=0.0, look='hard cut on the sentence boundary'),
    'match':      dict(tier='hard',   xfade=None,         default_length_s=0.0, look='match cut: the camera or object carries over, no blend'),
    'fade':       dict(tier='ffmpeg', xfade='fade',       default_length_s=0.5, look='plain linear cross-fade'),
    'dissolve':   dict(tier='ffmpeg', xfade='dissolve',   default_length_s=0.6, look='grainy pixel dissolve (film-style), time jumps'),
    'slide-left': dict(tier='ffmpeg', xfade='slideleft',  default_length_s=0.5, look='B pushes A out to the left'),
    'slide-right': dict(tier='ffmpeg', xfade='slideright', default_length_s=0.5, look='B pushes A out to the right'),
    'slide-up':   dict(tier='ffmpeg', xfade='slideup',    default_length_s=0.5, look='B pushes A out upwards'),
    'slide-down': dict(tier='ffmpeg', xfade='slidedown',  default_length_s=0.5, look='B pushes A out downwards'),
    'wipe-left':  dict(tier='ffmpeg', xfade='wipeleft',   default_length_s=0.5, look='hard-edged wipe, edge travels leftwards'),
    'wipe-right': dict(tier='ffmpeg', xfade='wiperight',  default_length_s=0.5, look='hard-edged wipe, edge travels rightwards'),
    'wipe-up':    dict(tier='ffmpeg', xfade='wipeup',     default_length_s=0.5, look='hard-edged wipe, edge travels upwards'),
    'wipe-down':  dict(tier='ffmpeg', xfade='wipedown',   default_length_s=0.5, look='hard-edged wipe, edge travels downwards'),
    'fadeblack':  dict(tier='ffmpeg', xfade='fadeblack',  default_length_s=0.8, look='A dips to black, B rises from black'),
    'fadewhite':  dict(tier='ffmpeg', xfade='fadewhite',  default_length_s=0.8, look='A dips to white, B rises from white'),
    'hblur':      dict(tier='ffmpeg', xfade='hblur',      default_length_s=0.5, look='horizontal motion blur cross-fade'),
    'whip':       dict(tier='numpy',  xfade=None,         default_length_s=0.4, look='both clips slide sideways with a directional smear (whip pan)'),
    'zoomblur':   dict(tier='numpy',  xfade=None,         default_length_s=0.5, look='radial zoom smear on both clips while they cross-fade'),
    'glitch':     dict(tier='numpy',  xfade=None,         default_length_s=0.4, look='slice shifts, RGB split and noise on a cross-fade'),
    'luma':       dict(tier='numpy',  xfade=None,         default_length_s=0.6, look='B is revealed by its own brightness, darks first'),
    'flash':      dict(tier='numpy',  xfade=None,         default_length_s=0.5, look='push-in smear and a colour flash (white by default)'),
    'dip':        dict(tier='numpy',  xfade=None,         default_length_s=0.5, look='A dips into a solid colour, B rises out of it'),
}
HARD = [k for k, v in TYPES.items() if v['tier'] == 'hard']
DIRECTIONS = ('left', 'right', 'up', 'down')


# --------------------------------------------------------------------------------------------- helpers
def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / max(1e-6, e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def hex_rgb(color, default=(1.0, 1.0, 1.0)):
    """'#RRGGBB' or 'RRGGBB' or [r,g,b] (0..255 or 0..1) -> float32 array (3,) in 0..1."""
    if color is None:
        return np.array(default, dtype=np.float32)
    if isinstance(color, str):
        s = color.lstrip('#')
        if len(s) == 3:
            s = ''.join(c * 2 for c in s)
        return np.array([int(s[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)
    a = np.asarray(color, dtype=np.float32).reshape(3)
    return a / 255.0 if a.max() > 1.5 else a


def luma(arr):
    return (arr[..., 0] * LUMA[0] + arr[..., 1] * LUMA[1] + arr[..., 2] * LUMA[2])[..., None]


def to_u8(arr):
    return np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8)


def box_blur(arr, radius, axis=1):
    """Box blur along one axis (1 = horizontal, 0 = vertical) with cumulative sums (fx.py:305)."""
    radius = int(radius)
    if radius < 2:
        return arr
    pad = [(0, 0)] * arr.ndim
    pad[axis] = (radius, radius)
    p = np.pad(arr, pad, mode='edge')
    cs = np.cumsum(p, axis=axis, dtype=np.float32)
    z = np.zeros_like(np.take(cs, [0], axis=axis))
    cs = np.concatenate([z, cs], axis=axis)
    n = 2 * radius + 1
    hi = np.take(cs, range(n, cs.shape[axis]), axis=axis)
    lo = np.take(cs, range(0, cs.shape[axis] - n), axis=axis)
    return ((hi - lo) / n).astype(np.float32)


def zoom_blur(arr, amount, taps=4):
    """Radial smear: mean of progressively scaled copies (fx.py:326). Scales through Pillow in float-free uint8."""
    if amount <= 0.01:
        return arr
    h, w = arr.shape[:2]
    img = Image.fromarray(to_u8(arr))
    acc = arr.astype(np.float32).copy()
    for i in range(1, taps + 1):
        s = 1.0 + amount * (i / float(taps))
        sw, sh = max(1, int(w / s)), max(1, int(h / s))
        # crop the centre 1/s of the frame and blow it back up: a push-in copy
        x0, y0 = (w - sw) // 2, (h - sh) // 2
        layer = img.crop((x0, y0, x0 + sw, y0 + sh)).resize((w, h), Image.BILINEAR)
        acc += np.asarray(layer, dtype=np.float32) / 255.0
    return np.clip(acc / (taps + 1), 0.0, 1.0)


def glitch(arr, strength, seed, bands=12, split=10):
    """Slice displacement + RGB split + noise (fx.py:346). Deterministic for a given seed."""
    if strength <= 0.001:
        return arr
    rng = np.random.default_rng(seed)
    h = arr.shape[0]
    out = arr.copy()
    for _ in range(max(1, int(bands * (0.35 + strength)))):
        y0 = int(rng.integers(0, max(1, h - 4)))
        bh = int(rng.integers(max(2, h // 90), max(4, h // 12)))
        shift = int(rng.normal(0, 26 * strength * arr.shape[1] / 1920.0))
        out[y0:y0 + bh] = np.roll(out[y0:y0 + bh], shift, axis=1)
    px = int(round(split * strength * arr.shape[1] / 1920.0))
    if px:
        out[..., 0] = np.roll(out[..., 0], px, axis=1)
        out[..., 2] = np.roll(out[..., 2], -px, axis=1)
    if strength > 0.35:
        noise = rng.standard_normal((h, arr.shape[1]), dtype=np.float32)[..., None]
        out = np.clip(out + noise * 0.05 * strength, 0.0, 1.0)
    return out


def roll_dir(arr, shift, direction):
    """Shift content so that it moves towards `direction`'s opposite edge (a pan to the right moves content left)."""
    if direction in ('left', 'right'):
        return np.roll(arr, -shift if direction == 'right' else shift, axis=1)
    return np.roll(arr, -shift if direction == 'down' else shift, axis=0)


# --------------------------------------------------------------------------------------------- the blends
def frame(kind, a, b, u, params=None):
    """Blend frame a (outgoing) and b (incoming) at progress u in 0..1. Only the numpy-tier types are implemented here."""
    p = params or {}
    u = float(min(1.0, max(0.0, u)))
    if kind in HARD or u >= 1.0:
        return b
    if u <= 0.0:
        return a
    h, w = a.shape[:2]
    if kind == 'whip':
        d = p.get('direction', 'right')
        span = w if d in ('left', 'right') else h
        s = math.sin(math.pi * u)
        shift = int(span * 0.35 * s)
        blur = int(span * 0.02 * s)
        # both frames are rolled the same way (the old engine did the same: roll(b, w - shift) == roll(b, -shift))
        out = roll_dir(a, shift, d) * (1 - u) + roll_dir(b, shift, d) * u
        return np.clip(box_blur(out, blur, axis=1 if d in ('left', 'right') else 0), 0.0, 1.0)
    if kind == 'zoomblur':
        amount = float(p.get('amount', 0.22)) * math.sin(math.pi * u)
        return np.clip(zoom_blur(a, amount) * (1 - u) + zoom_blur(b, amount) * u, 0.0, 1.0)
    if kind == 'glitch':
        out = a * (1 - u) + b * u
        return glitch(out, 0.85 * math.sin(math.pi * u), int(p.get('seed', 1000) + u * 90))
    if kind == 'luma':
        lum = luma(b)
        thresh = u * 1.15 - 0.05
        mask = np.clip((thresh - lum) / 0.10 + 0.5, 0.0, 1.0)
        return a * (1 - mask) + b * mask
    if kind == 'flash':
        col = hex_rgb(p.get('color'), (1, 1, 1)).reshape(1, 1, 3)
        push = float(p.get('push', 0.12)) * math.sin(math.pi * u)
        aa = zoom_blur(a, push) if push > 0.01 else a
        out = aa * (1 - smoothstep(0.0, 0.6, u)) + b * smoothstep(0.35, 1.0, u)
        burst = 0.85 * math.sin(math.pi * min(1.0, u * 1.15)) ** 2
        return np.clip(out * (1 - burst) + col * burst, 0.0, 1.0)
    if kind == 'dip':
        col = hex_rgb(p.get('color'), (0, 0, 0)).reshape(1, 1, 3)
        # first half A -> colour, second half colour -> B (smooth, so the colour holds for an instant)
        k = smoothstep(0.0, 0.5, u) if u < 0.5 else 1.0 - smoothstep(0.5, 1.0, u)
        base = a if u < 0.5 else b
        return np.clip(base * (1 - k) + col * k, 0.0, 1.0)
    raise ValueError('no numpy blend for transition %r' % kind)


# --------------------------------------------------------------------------------------------- bench and dump
def _bench(size):
    w, h = (int(x) for x in size.split('x'))
    rng = np.random.default_rng(1)
    a = rng.random((h, w, 3), dtype=np.float32)
    b = rng.random((h, w, 3), dtype=np.float32)
    out = {}
    for k, v in TYPES.items():
        if v['tier'] != 'numpy':
            continue
        t0 = time.perf_counter(); n = 5
        for i in range(n):
            frame(k, a, b, 0.2 + 0.15 * i, {'color': '#FFFFFF'})
        out[k] = round((time.perf_counter() - t0) / n * 1000, 1)
    return out


def meta():
    items = []
    for k, v in TYPES.items():
        tier = v['tier']
        items.append({
            'id': k, 'tier': tier, 'ffmpeg_xfade': v['xfade'], 'default_length_s': v['default_length_s'], 'look': v['look'],
            'params': {'whip': ['direction'], 'flash': ['color', 'push'], 'dip': ['color'], 'zoomblur': ['amount'],
                       'glitch': ['seed']}.get(k, []),
            'inputs': ['clip A (outgoing, last frames)', 'clip B (incoming, first frames)'] if tier != 'hard' else ['clip A', 'clip B'],
            'runs_on': 'laptop cpu (ffmpeg subprocess)' if tier == 'ffmpeg' else ('laptop cpu (numpy)' if tier == 'numpy' else 'none'),
            'cost': {'tier': tier, 'recompressed_frames': 'only the overlap frames' if tier != 'hard' else 0,
                     'ms_per_frame_1080p': None},
        })
    return items


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dump', help='write the machine-readable list (transitions.json) here')
    ap.add_argument('--bench', metavar='WxH', help='measure the numpy blends and put ms/frame into the dump')
    a = ap.parse_args()
    costs = _bench(a.bench) if a.bench else {}
    if costs:
        print(json.dumps(costs))
    if a.dump:
        path = Path(a.dump)
        old = {}
        if path.exists():
            old = {t['id']: t for t in json.loads(path.read_text(encoding='utf-8')).get('transitions', [])}
        items = meta()
        for it in items:
            if it['id'] in costs:
                it['cost']['ms_per_frame_1080p'] = costs[it['id']]
            elif it['id'] in old:
                it['cost']['ms_per_frame_1080p'] = old[it['id']]['cost'].get('ms_per_frame_1080p')
        path.write_text(json.dumps({'about': 'Closed list of scene transitions (scene format v1). Source: tools/transitions.py. '
                                    'tier hard = clips joined as they are; ffmpeg = xfade; numpy = decoded, blended, re-encoded overlap frames only. '
                                    'ms_per_frame_1080p is measured on the laptop (CPU, numpy 2.5.5) by --bench.',
                                    'version': 1, 'transitions': items}, indent=1), encoding='utf-8')
        print('wrote', path)
