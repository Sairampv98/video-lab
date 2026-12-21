"""A floor plan picture to the walls of a room (decision 15): dark lines on a light background, seen from straight
above, become walls of a set height with a floor under them. Gaps left in the lines are the doors; a line drawn
lighter grey (a window) becomes a low wall with a lintel over a gap. Draw the plan in Excalidraw or any paint program.

    python -I tools/floorplan.py plan.png --width 8 --height 2.8 --out room.glb [--thickness 0.15] [--no-floor]

--width is the plan picture's width in metres; the picture's own proportions give its depth. The walls are boxes merged
from the plan's pixels, so straight walls stay straight and corners square. The GLB is in metres, Y up, the plan's top
edge toward -Z (away from a camera at the front), centred on the origin.

In a video script a place's set piece can be a floor plan: {"id": "hut", "floor_plan": {"picture": "hut_plan.png",
"width_m": 8, "wall_height_m": 2.8}}; the picture goes in the project's pictures folder.
"""
import argparse, json, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def read_plan(path, cell_px):
    """(wall cells, window cells) as boolean grids, one cell per cell_px pixels: a cell is wall when most of it is
    dark, window when most of it is mid grey"""
    from PIL import Image
    im = np.asarray(Image.open(path).convert('L'), np.float32) / 255.0
    h, w = im.shape
    ny, nx = max(1, h // cell_px), max(1, w // cell_px)
    im = im[:ny * cell_px, :nx * cell_px].reshape(ny, cell_px, nx, cell_px)
    dark = (im < 0.35).mean(axis=(1, 3))
    grey = ((im >= 0.35) & (im < 0.8)).mean(axis=(1, 3))
    return dark >= 0.5, (grey >= 0.5) & (dark < 0.5)


def boxes(cells):
    """rectangles (row, col, rows, cols) covering the True cells, merged greedily: runs along rows, then equal runs
    stacked down, so a straight wall becomes one box"""
    cells = cells.copy()
    out = []
    ny, nx = cells.shape
    for r in range(ny):
        c = 0
        while c < nx:
            if not cells[r, c]:
                c += 1
                continue
            c1 = c
            while c1 < nx and cells[r, c1]:
                c1 += 1
            r1 = r + 1
            while r1 < ny and cells[r1, c:c1].all() and (c == 0 or not cells[r1, c - 1]) and (c1 == nx or not cells[r1, c1]):
                r1 += 1
            cells[r:r1, c:c1] = False
            out.append((r, c, r1 - r, c1 - c))
            c = c1
    return out


def box_mesh(x0, x1, y0, y1, z0, z1):
    """a closed box (positions, normals, triangles), flat shaded: 24 corners, 12 triangles"""
    p, n, t = [], [], []
    faces = [((1, 0, 0), [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]),
             ((-1, 0, 0), [(x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (x0, y0, z0)]),
             ((0, 1, 0), [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)]),
             ((0, -1, 0), [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]),
             ((0, 0, 1), [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]),
             ((0, 0, -1), [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)])]
    for normal, quad in faces:
        b = len(p)
        p += quad
        n += [normal] * 4
        t += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    return p, n, t


def build(plan, out, width_m, height_m=2.8, thickness=None, floor=True, window=(0.9, 2.1)):
    """write the room GLB; returns a report"""
    from PIL import Image
    w_px, h_px = Image.open(plan).size
    m_per_px = width_m / w_px
    # a cell about a fifth of a wall's thickness (default 15 cm), at least one pixel
    thick = thickness or 0.15
    cell_px = max(1, int(round(thick / 5 / m_per_px)))
    walls, windows = read_plan(plan, cell_px)
    if not walls.any() and not windows.any():
        raise SystemExit(f'no dark lines in {plan}: draw the walls in black or dark grey on white')
    cell = cell_px * m_per_px
    ny, nx = walls.shape
    ox, oz = nx * cell / 2, ny * cell / 2
    parts = {'walls': [], 'floor': []}

    def add(name, r, c, rows, cols, y0, y1):
        # plan column -> +X, plan row -> +Z (the plan's top edge at -Z), height -> +Y
        x0, x1 = c * cell - ox, (c + cols) * cell - ox
        z0, z1 = r * cell - oz, (r + rows) * cell - oz
        parts[name].append(box_mesh(x0, x1, y0, y1, z0, z1))

    wall_boxes = boxes(walls)
    for b in wall_boxes:
        add('walls', *b, 0.0, height_m)
    win_boxes = boxes(windows)
    for b in win_boxes:                                  # sill below, lintel above, the window open between
        add('walls', *b, 0.0, window[0])
        add('walls', *b, min(window[1], height_m), height_m)
    if floor:                                            # under the walls' outline, not the picture's margins
        rows, cols = np.nonzero(walls | windows)
        add('floor', rows.min(), cols.min(), rows.max() + 1 - rows.min(), cols.max() + 1 - cols.min(), -0.05, 0.0)
    write_glb(out, parts)
    return {'plan': str(plan), 'size_m': [round(nx * cell, 3), round(ny * cell, 3)], 'wall_height_m': height_m,
            'cell_m': round(cell, 4), 'wall_boxes': len(wall_boxes), 'window_boxes': len(win_boxes), 'glb': str(out)}


def write_glb(out, parts):
    from layers import acc_add
    from rig_clips import write_glb as wg
    colours = {'walls': [0.82, 0.78, 0.70, 1.0], 'floor': [0.45, 0.36, 0.27, 1.0]}
    doc = {'asset': {'version': '2.0', 'generator': 'video-lab floorplan.py'}, 'scene': 0, 'scenes': [{'nodes': []}],
           'nodes': [], 'meshes': [], 'materials': [], 'accessors': [], 'bufferViews': []}
    binc = bytearray()
    for name, meshes in parts.items():
        if not meshes:
            continue
        p, n, t = [], [], []
        for mp, mn, mt in meshes:
            base = len(p)
            p += mp
            n += mn
            t += [(a + base, b + base, c + base) for a, b, c in mt]
        doc['materials'].append({'name': name, 'pbrMetallicRoughness': {'baseColorFactor': colours[name], 'metallicFactor': 0,
                                                                        'roughnessFactor': 0.9}})
        prim = {'attributes': {'POSITION': acc_add(doc, binc, np.array(p, np.float32), 'VEC3', target=34962),
                               'NORMAL': acc_add(doc, binc, np.array(n, np.float32), 'VEC3', target=34962)},
                'indices': acc_add(doc, binc, np.array(t, np.uint32).reshape(-1, 1), 'SCALAR', 5125, target=34963),
                'material': len(doc['materials']) - 1}
        doc['meshes'].append({'name': name, 'primitives': [prim]})
        doc['nodes'].append({'name': name, 'mesh': len(doc['meshes']) - 1})
        doc['scenes'][0]['nodes'].append(len(doc['nodes']) - 1)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    wg(out, doc, binc)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('plan')
    ap.add_argument('--width', type=float, required=True, help="the plan picture's width in metres")
    ap.add_argument('--height', type=float, default=2.8, help='wall height in metres (2.8)')
    ap.add_argument('--thickness', type=float, default=None, help='about how thick the drawn walls are, in metres (0.15)')
    ap.add_argument('--no-floor', action='store_true')
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    print(json.dumps(build(a.plan, a.out, a.width, a.height, a.thickness, not a.no_floor), indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
