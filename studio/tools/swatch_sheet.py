"""One swatch picture of a character's materials, laid on the right parts of its sheet3d model (step S2).

    python -I tools/swatch_sheet.py split SHEET.png --out DIR
    python -I tools/swatch_sheet.py apply model_regions.glb SHEET.png --out OUT.glb [--maps DIR]
        [--map top=shirt --map bottom=trousers --map body.band=none] [--size-cm shirt=12] [--flat-colour]

SHEET.png is a grid of 2 by 2 squares, each a flat material: top left the shirt, top right the trousers, bottom left the
shoes, bottom right the hair (the picture prompt is in studio/prompts/swatch_sheet.md).

split: cuts the four squares, takes slow light out of them, makes each repeat without an edge, and writes for each a folder
with basecolor, normal and roughness. The normals are only read from the light and dark of the picture, and the roughness is
one plain value for the kind of material: neither is measured.

apply: sheet3d's model_regions.glb has one material per region, named by its height on the body (top, bottom, feet, hair).
The name proposes a square and the colour has to agree: a region whose colour is far from its square is left as it is, with
one plain line. Skin, the head, hands and bands are never covered unless --map says so. material3d.py does the layout and
lays the swatches. The colours drawn on the sheet stay, and the square adds its weave around them. Regions are named NODE.REGION where a name alone could mean two parts.
"""
import argparse, sys, tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import material3d as M  # noqa: E402
from layers import read_glb, write_glb  # noqa: E402
from materials import find_maps  # noqa: E402

SQUARES = {'shirt': (0, 0), 'trousers': (0, 1), 'shoes': (1, 0), 'hair': (1, 1)}      # row, column
SIZE_CM = {'shirt': 12.0, 'trousers': 12.0, 'shoes': 8.0, 'hair': 10.0}
ROUGH = {'shirt': 0.9, 'trousers': 0.85, 'shoes': 0.5, 'hair': 0.55}
NAMED = {'top': 'shirt', 'bottom': 'trousers', 'feet': 'shoes', 'hair': 'hair'}
FAR = 28.0          # CIE76 distance in Lab above which a region is not the material of its square


def lab(rgb):
    """sRGB 0..1 to CIE Lab (D65)"""
    c = M.to_lin(np.asarray(rgb, np.float64))
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / [0.9505, 1.0, 1.089]
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def smooth(img, sigma):
    """a wide Gaussian that takes the picture as repeating, so it never pulls the two edges apart"""
    fy, fx = np.fft.fftfreq(img.shape[0])[:, None], np.fft.rfftfreq(img.shape[1])[None]
    g = np.exp(-2 * (np.pi * sigma) ** 2 * (fx ** 2 + fy ** 2))
    return np.stack([np.fft.irfft2(np.fft.rfft2(img[..., k]) * g, s=img.shape[:2]) for k in range(img.shape[2])], -1)


def repeating(img, band=0.2):
    """blends a strip of one edge into the other, on both axes; the picture gets smaller by that strip"""
    for ax in (0, 1):
        img = np.swapaxes(img, 0, ax)
        b = max(2, int(img.shape[0] * band))
        w = np.linspace(0, 1, b)[:, None, None]
        w = w * w * (3 - 2 * w)
        strip, body = img[-b:], img[:-b].copy()
        body[:b] = np.sqrt(strip ** 2 * (1 - w) + body[:b] ** 2 * w)
        img = np.swapaxes(body, 0, ax)
    return img


def edge_jump(img):
    """the step across the repeat, against the usual step between neighbours: about 1 when no edge shows"""
    a = max(np.abs(img[0] - img[-1]).mean(), np.abs(img[:, 0] - img[:, -1]).mean())
    b = 0.5 * (np.abs(np.diff(img, axis=0)).mean() + np.abs(np.diff(img, axis=1)).mean())
    return float(a / max(b, 1e-3))


def split(sheet, out, log=print):
    from PIL import Image
    pic = np.asarray(Image.open(sheet).convert('RGB'), np.float64) / 255.0
    h, w = pic.shape[:2]
    if min(h, w) < 256 or abs(h - w) > 0.02 * max(h, w):
        raise SystemExit(f'the swatch picture is {w}x{h}: it has to be square and at least 256 pixels wide')
    made = {}
    for name, (r, c) in SQUARES.items():
        cut = pic[r * h // 2:(r + 1) * h // 2, c * w // 2:(c + 1) * w // 2]
        m = max(2, int(0.03 * min(cut.shape[:2])))                # a thin line or a soft seam between the squares
        cut = cut[m:-m, m:-m]
        n = min(cut.shape[:2])
        cut = cut[:n, :n]
        mean = cut.reshape(-1, 3).mean(0)
        if mean.min() > 0.97 and cut.std() < 0.02:
            log(f'SQUARE {name}: empty (white), left out')
            continue
        img = repeating(np.clip(cut * (mean / np.maximum(smooth(cut, 0.18 * n), 0.02)), 0, 1))
        light = img @ [0.299, 0.587, 0.114]
        fine = light - smooth(light[..., None], 0.05 * len(light))[..., 0]
        dx = (np.roll(fine, -1, 1) - np.roll(fine, 1, 1)) * 2.0
        up = (np.roll(fine, 1, 0) - np.roll(fine, -1, 0)) * 2.0        # green points up (OpenGL)
        nrm = np.stack([-dx, -up, np.ones_like(dx)], -1)
        nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
        d = Path(out) / name
        d.mkdir(parents=True, exist_ok=True)
        for kind, a in (('basecolor', img), ('normal', nrm * 0.5 + 0.5), ('roughness', np.full(img.shape, ROUGH[name]))):
            Image.fromarray(np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)).save(d / f'{name}_{kind}.png')
        made[name] = {'folder': d, 'colour': img.reshape(-1, 3).mean(0), 'edge': round(edge_jump(img), 2)}
        log(f"SQUARE {name}: {img.shape[1]} px, colour #{''.join(f'{int(round(v * 255)):02x}' for v in made[name]['colour'])}, "
            f"step across the repeat {made[name]['edge']} of a usual one")
    return made


def regions(doc):
    """[(unique name, region, node, mesh, primitive)]: the region is sheet3d's material name, without _2, _3"""
    out = []
    for node, mi, i, pr in M.parts(doc):
        m = doc['materials'][pr['material']].get('name', '') if 'material' in pr else ''
        out.append((f'{node}.{m or i}', m.rsplit('_', 1)[0] if m.rsplit('_', 1)[-1].isdigit() else m, node, mi, i))
    return out


def shown_colour(doc, binc, name):
    """the mean colour (sRGB) of a part's own picture after material3d's layout, only where a chart covers it"""
    import io
    from PIL import Image
    _, mi, i, pr = M.find_part(doc, name)
    lay = doc['meshes'][mi]['extras']['material3d_layout'][str(i)]
    t = doc['materials'][pr['material']]['pbrMetallicRoughness']['baseColorTexture']['index']
    img = np.asarray(Image.open(io.BytesIO(M._image_bytes(doc, binc, t))).convert('RGB'), np.float64) / 255.0
    idx = M.chart_coords(lay, lay['side'])[0]
    return np.median(img.reshape(-1, 3)[idx], 0)


def apply(model, sheet, out, maps_dir=None, chosen=None, sizes=None, density=1024.0, flat=False, log=print):
    chosen, sizes = dict(chosen or {}), {**SIZE_CM, **(sizes or {})}
    for k, v in chosen.items():
        if v not in SQUARES and v != 'none':
            raise SystemExit(f'--map {k}={v}: the squares are {", ".join(SQUARES)}, or none')
    with tempfile.TemporaryDirectory() as tmp:
        squares = split(sheet, maps_dir or Path(tmp) / 'maps', log)
        doc, binc = read_glb(model)
        regs = regions(doc)
        unknown = [k for k in chosen if not any(k in (u, r, u.split('.', 1)[1]) for u, r, *_ in regs)]
        if unknown:
            raise SystemExit(f'--map: no region {", ".join(unknown)} (the model has {", ".join(u for u, *_ in regs)})')
        used, names = set(), {}
        for u, r, node, mi, i in regs:                 # names that cannot be mistaken for each other, also for material3d
            pr = doc['meshes'][mi]['primitives'][i]
            m = dict(doc['materials'][pr['material']]) if 'material' in pr else {}
            m['name'] = u if u not in used else f'{u}.{i}'
            used.add(m['name'])
            doc['materials'].append(m)
            pr['material'] = len(doc['materials']) - 1
            names[u] = node if i == 0 else m['name']   # material3d calls a node's first part by the node's name
        cur = Path(tmp) / 'cur.glb'
        write_glb(cur, doc, binc)
        M.layout(cur, cur, density=density, force=True, log=log)
        doc, binc = read_glb(cur)
        plan, left = {}, {}
        for u, r, node, mi, i in regs:
            by_hand = next((chosen[k] for k in (u, u.split('.', 1)[1], r) if k in chosen), None)
            sq = by_hand or ('hair' if node == 'hair' else NAMED.get(r))
            if sq in (None, 'none') or sq not in squares:
                left[u] = 'not a cloth, shoe or hair region' if sq in (None, 'none') else f'the {sq} square is empty'
                continue
            far = float(np.linalg.norm(lab(shown_colour(doc, binc, names[u])) - lab(squares[sq]['colour'])))
            if by_hand is None and far > FAR:
                left[u] = f'its colour is not the {sq} square\'s (distance {far:.0f}, allowed {FAR:.0f}); --map {u}={sq} lays it anyway'
                continue
            plan[u] = {'square': sq, 'distance': round(far, 1)}
        for u, p in plan.items():
            M.swatch(cur, names[u], find_maps(squares[p['square']]['folder']), sizes[p['square']], cur, keep_colour=not flat, log=lambda *_: None)
            log(f"LAID {u}: {p['square']}, colour distance {p['distance']}, one square every {sizes[p['square']]:g} cm")
        for u, why in left.items():
            log(f'LEFT {u}: {why}')
        doc, binc = read_glb(cur)
        for u, r, node, mi, i in regs:                 # sheet3d's names again
            pr = doc['meshes'][mi]['primitives'][i]
            if 'material' in pr:
                doc['materials'][pr['material']]['name'] = u.split('.', 1)[1]
        doc.setdefault('extras', {})['swatch_sheet'] = {'laid': plan, 'left': left}
        write_glb(out, doc, binc)
    return {'laid': plan, 'left': left, 'squares': {k: v['edge'] for k, v in squares.items()}}


def pairs(items, number=False):
    out = {}
    for s in items or []:
        k, eq, v = s.partition('=')
        if not eq:
            raise SystemExit(f'{s!r}: write it as NAME=VALUE')
        out[k] = float(v) if number else v
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('split')
    a.add_argument('sheet')
    a.add_argument('--out', required=True)
    a = sub.add_parser('apply')
    a.add_argument('model')
    a.add_argument('sheet')
    a.add_argument('--out', required=True)
    a.add_argument('--maps', help='keep the four materials in this folder')
    a.add_argument('--map', action='append', metavar='REGION=SQUARE')
    a.add_argument('--size-cm', action='append', metavar='SQUARE=CM')
    a.add_argument('--density', type=float, default=1024.0, help='pixels per metre of the new pictures')
    a.add_argument('--flat-colour', action='store_true', help="use the square's own colours; belts, folds and shine drawn on the sheet go")
    o = ap.parse_args()
    if o.cmd == 'split':
        split(o.sheet, o.out)
    else:
        r = apply(o.model, o.sheet, o.out, o.maps, pairs(o.map), pairs(o.size_cm, True), o.density, o.flat_colour)
        print(f"SWATCHES: {len(r['laid'])} regions laid, {len(r['left'])} left as they were")


if __name__ == '__main__':
    main()
