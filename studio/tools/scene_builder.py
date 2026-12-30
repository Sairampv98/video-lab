"""Scene builder, step 1 (batch 65): a place in words becomes a checked layout file, then a grey scene in Godot.

    python -I tools/scene_builder.py format                          the layout format, with an example, for whoever fills it in
    python -I tools/scene_builder.py check LAYOUT.json               plain messages; exit code 1 when something is wrong
    python -I tools/scene_builder.py grey LAYOUT.json --project GODOT_PROJECT [--picture OUT.png] [--res 960x540]
                                                                     a grey shot spec, its Godot scene, and one picture

The words are turned into the file by whoever drives: an LLM or a person's form. This tool holds the format and the
checks. A layout is one JSON file (format "layout/1"), in metres, Z up, like a script's rooms (tools/room.py):

  {"format": "layout/1", "place": "kitchen", "words": "a small kitchen, a cook at the counter, the back door behind her",
   "ground": {"size_m": [5, 4]},                      across (x) and deep (y), centred on the origin; y runs away from the camera
   "things": [
     {"name": "counter", "kind": "furniture", "size_m": [2.0, 0.6, 0.9], "at": [0, 1.2], "turn_deg": 0, "on": "ground"},
     {"name": "kettle", "size_m": [0.2, 0.2, 0.25], "at": [0.5, 1.2], "on": "counter"},
     {"name": "back_wall", "kind": "wall", "size_m": [5, 0.15, 2.6], "at": [0, 1.9]},
     {"name": "back_door", "kind": "door", "size_m": [0.9, 0.15, 2.0], "at": [1.8, 1.9], "in": "back_wall", "turn_deg": 180},
     {"name": "cook", "kind": "person", "size_m": [0.45, 0.3, 1.65], "at": [0, 0.6], "turn_deg": 0}],
   "subject": "cook",
   "camera": {"at": [0.3, -1.8, 1.5], "look_at": "cook", "lens": 30}}

A thing's "at" is the middle of its footprint, "size_m" is [across, deep, high] before it is turned, "turn_deg" turns
it about the up axis (0: its front faces the camera, toward -y; 90: toward +x). "on" is what it stands on: "ground"
(the default) or another thing, whose top it then stands on; "lift_m" raises it above that top (a shelf on brackets,
a lamp hung from a beam: the thing must then hang from what "on" names, touching its side or underside). A door
stands "in" a wall: it may cut through that wall, and the way through it is open. Kinds: person, animal, furniture,
wall, door, plant, rock, prop, vehicle, block (the default). People, animals and doors need a way to walk.

The checks, each a sentence that says what is wrong and where:
  - every name once, sizes above zero, "on" and "in" name things that exist, nothing stands on itself;
  - every footprint lies on the ground;
  - nothing goes into anything else (touching is fine; a thing and what it stands on, a door and its wall are fine);
  - nothing floats: a thing's bottom is on the top of what it stands on, and its middle is over that top;
  - every door can be reached on foot from the subject, with 0.6 m of room for a person, through open floor;
  - the camera sees the subject: in the picture, at least a tenth of the picture high, and at most half of it hidden.
"""
import argparse, json, math, subprocess as sp, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))

FORMAT = 'layout/1'
KINDS = ('person', 'animal', 'furniture', 'wall', 'door', 'plant', 'rock', 'prop', 'vehicle', 'block')
WALKERS = ('person', 'animal')
TOUCH = 0.01             # closer than this is touching, not going in
WIDTH = 0.6              # room a person needs to walk through
STEP = 0.25              # what a person steps over
CELL = 0.05              # the walking grid
ASPECT = 16 / 9
GREYS = {'person': '#B8A58C', 'animal': '#A89A86', 'wall': '#9A9A9A', 'door': '#6E6E6E', 'furniture': '#B4B4B4',
         'plant': '#8F9C8A', 'rock': '#8C8C8C', 'vehicle': '#A0A4A8', 'prop': '#C4C4C4', 'block': '#AAAAAA'}


class Layout:
    """a layout file read and placed: for every thing its box in the world (middle, half sizes, turn) and its base"""

    def __init__(self, data, path=None):
        self.d = data
        self.path = path
        self.errors, self.notes = [], []
        self.things = {}
        self.boxes = {}
        self._read()

    @classmethod
    def load(cls, path):
        return cls(json.loads(Path(path).read_text(encoding='utf-8')), path)

    def err(self, msg):
        self.errors.append(msg)

    def _read(self):
        d = self.d
        if d.get('format') != FORMAT:
            self.err(f'the file says format {d.get("format")!r}; a layout says "format": "{FORMAT}"')
        g = (d.get('ground') or {}).get('size_m')
        if not (isinstance(g, list) and len(g) == 2 and all(isinstance(v, (int, float)) and v > 0 for v in g)):
            self.err('the ground needs "size_m": [across, deep] in metres, both above zero')
            g = [0, 0]
        self.ground = [float(g[0]), float(g[1])]
        for i, t in enumerate(d.get('things') or []):
            n = t.get('name')
            if not n:
                self.err(f'thing number {i + 1} has no name')
                continue
            if n in self.things or n == 'ground':
                self.err(f'the name {n!r} is used twice' if n != 'ground' else 'no thing may be called "ground"')
                continue
            s = t.get('size_m')
            if not (isinstance(s, list) and len(s) == 3 and all(isinstance(v, (int, float)) and v > 0 for v in s)):
                self.err(f'{n}: "size_m" must be [across, deep, high] in metres, all above zero')
                continue
            a = t.get('at')
            if not (isinstance(a, list) and len(a) == 2 and all(isinstance(v, (int, float)) for v in a)):
                self.err(f'{n}: "at" must be [x, y], the middle of its footprint in metres')
                continue
            k = t.get('kind', 'block')
            if k not in KINDS:
                self.err(f'{n}: the kind {k!r} is not one of {", ".join(KINDS)}')
            self.things[n] = t
        for n, t in self.things.items():
            for key in ('on', 'in'):
                o = t.get(key)
                if o not in (None, 'ground') and o not in self.things:
                    self.err(f'{n} is {key} {o!r}, and there is no thing of that name')
            if t.get('in') and self.things.get(t['in'], {}).get('kind') != 'wall':
                self.err(f'{n} is in {t["in"]}, which is not a wall')
        # bases: a thing stands on what it is on, so place the supports first
        done, busy = {}, set()

        def base(n):
            if n in done:
                return done[n]
            if n in busy:
                self.err(f'{n} stands on itself, by way of {" and ".join(sorted(busy))}')
                return 0.0
            busy.add(n)
            t = self.things[n]
            on = t.get('on', 'ground')
            if on in (None, 'ground') or on not in self.things:
                z = 0.0
            else:
                z = base(on) + float(self.things[on]['size_m'][2])
            z += float(t.get('lift_m', 0.0))
            busy.discard(n)
            done[n] = z
            return z
        for n, t in self.things.items():
            z = base(n)
            s = t['size_m']
            self.boxes[n] = {'mid': np.array([t['at'][0], t['at'][1], z + s[2] / 2], float), 'half': np.array(s, float) / 2,
                             'turn': math.radians(float(t.get('turn_deg', 0.0)))}

    # -------------------------------------------------------------- geometry

    def axes(self, n):
        a = self.boxes[n]['turn']
        return np.array([[math.cos(a), math.sin(a), 0.0], [-math.sin(a), math.cos(a), 0.0], [0.0, 0.0, 1.0]])

    def corners2(self, n, grow=0.0):
        b = self.boxes[n]
        ax = self.axes(n)
        hx, hy = b['half'][0] + grow, b['half'][1] + grow
        return np.array([b['mid'][:2] + sx * hx * ax[0, :2] + sy * hy * ax[1, :2] for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])

    def depth_into(self, a, b):
        """how far two boxes go into each other (metres; 0 or less: apart or touching), by the separating axes"""
        za = (self.boxes[a]['mid'][2] - self.boxes[a]['half'][2], self.boxes[a]['mid'][2] + self.boxes[a]['half'][2])
        zb = (self.boxes[b]['mid'][2] - self.boxes[b]['half'][2], self.boxes[b]['mid'][2] + self.boxes[b]['half'][2])
        best = min(za[1], zb[1]) - max(za[0], zb[0])
        ca, cb = self.corners2(a), self.corners2(b)
        for ax in (self.axes(a)[0, :2], self.axes(a)[1, :2], self.axes(b)[0, :2], self.axes(b)[1, :2]):
            pa, pb = ca @ ax, cb @ ax
            best = min(best, min(pa.max(), pb.max()) - max(pa.min(), pb.min()))
        return best

    def inside2(self, n, p, margin=0.0):
        b = self.boxes[n]
        ax = self.axes(n)
        q = np.asarray(p, float) - b['mid'][:2]
        return abs(q @ ax[0, :2]) <= b['half'][0] + margin and abs(q @ ax[1, :2]) <= b['half'][1] + margin

    # -------------------------------------------------------------- checks

    def check(self):
        """the list of problems, each a sentence; empty when the layout is right"""
        if self.errors:
            return list(self.errors)
        out = []
        gx, gy = self.ground[0] / 2, self.ground[1] / 2
        for n in self.things:
            c = self.corners2(n)
            if (np.abs(c[:, 0]) > gx + TOUCH).any() or (np.abs(c[:, 1]) > gy + TOUCH).any():
                out.append(f'{n} reaches past the edge of the ground ({self.ground[0]:g} by {self.ground[1]:g} m)')
        names = list(self.things)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                ta, tb = self.things[a], self.things[b]
                if ta.get('on') == b or tb.get('on') == a or ta.get('in') == b or tb.get('in') == a:
                    continue
                d = self.depth_into(a, b)
                if d > TOUCH:
                    out.append(f'{a} and {b} go {d * 100:.0f} cm into each other')
        out += self.floating()
        out += self.doors()
        out += self.camera_check()
        return out

    def floating(self):
        out = []
        for n, t in self.things.items():
            on = t.get('on', 'ground')
            if on in (None, 'ground'):
                if t.get('lift_m'):
                    out.append(f'{n} floats {float(t["lift_m"]) * 100:.0f} cm above the ground with nothing under it')
                continue
            if t.get('lift_m'):               # hung: must touch the side or the underside of what it hangs from
                if self.depth_into(n, on) < -TOUCH:
                    out.append(f'{n} hangs from {on} but does not touch it ({-self.depth_into(n, on) * 100:.0f} cm away)')
                continue
            if not self.inside2(on, self.boxes[n]['mid'][:2]):
                out.append(f'{n} stands on {on}, but its middle is not over {on}: it would fall off')
        return out

    def walk_grid(self):
        """the floor a person can walk on, in CELL squares: (free cells, x0, y0)"""
        nx, ny = int(math.ceil(self.ground[0] / CELL)), int(math.ceil(self.ground[1] / CELL))
        xs = -self.ground[0] / 2 + (np.arange(nx) + 0.5) * CELL
        ys = -self.ground[1] / 2 + (np.arange(ny) + 0.5) * CELL
        X, Y = np.meshgrid(xs, ys, indexing='ij')
        P = np.stack([X.ravel(), Y.ravel()], 1)
        free = np.ones(len(P), bool)
        doors = [n for n, t in self.things.items() if t.get('kind') == 'door']
        for n, t in self.things.items():
            if t.get('kind') in WALKERS + ('door',):
                continue
            b = self.boxes[n]
            if b['mid'][2] - b['half'][2] > 1.9 or b['half'][2] * 2 < STEP and b['mid'][2] - b['half'][2] < 0.01:
                continue                   # high over the head, or low enough to step over
            ax = self.axes(n)
            q = P - b['mid'][:2]
            r = WIDTH / 2
            blocked = (np.abs(q @ ax[0, :2]) <= b['half'][0] + r) & (np.abs(q @ ax[1, :2]) <= b['half'][1] + r)
            if t.get('kind') == 'wall':      # a door in this wall opens it, as wide as the door
                for d in doors:
                    if self.things[d].get('in') == n:
                        bd, ad = self.boxes[d], self.axes(d)
                        qd = P - bd['mid'][:2]
                        through = (np.abs(qd @ ad[0, :2]) <= bd['half'][0] - r + CELL) & \
                                  (np.abs(qd @ ad[1, :2]) <= bd['half'][1] + b['half'][1] + r + CELL)
                        blocked &= ~through
            free &= ~blocked
        return free.reshape(nx, ny), xs, ys

    def doors(self):
        doors = [n for n, t in self.things.items() if t.get('kind') == 'door']
        subj = self.d.get('subject')
        if not doors or subj not in self.boxes:
            return []
        free, xs, ys = self.walk_grid()

        def cell(p):
            return (int(np.clip(np.searchsorted(xs, p[0]), 0, len(xs) - 1)), int(np.clip(np.searchsorted(ys, p[1]), 0, len(ys) - 1)))
        from scipy.ndimage import label
        lab, _ = label(free)
        s = cell(self.boxes[subj]['mid'])
        if not free[s]:                     # the subject stands at a counter: start from the nearest free cell
            fx, fy = np.nonzero(free)
            if not len(fx):
                return [f'there is no floor free to walk on with {WIDTH:g} m of room']
            k = np.argmin((xs[fx] - self.boxes[subj]['mid'][0]) ** 2 + (ys[fy] - self.boxes[subj]['mid'][1]) ** 2)
            s = (fx[k], fy[k])
        out = []
        for d in doors:
            b, ax = self.boxes[d], self.axes(d)
            front = b['mid'][:2] - ax[1, :2] * (b['half'][1] + WIDTH)      # the door's own front, toward -y when not turned
            back = b['mid'][:2] + ax[1, :2] * (b['half'][1] + WIDTH)
            ends = [p for p in (front, back) if abs(p[0]) < self.ground[0] / 2 and abs(p[1]) < self.ground[1] / 2]
            if not ends:
                out.append(f'{d} opens onto nothing: there is no ground in front of it')
                continue
            if not any(free[cell(p)] and lab[cell(p)] == lab[s] for p in ends):
                near = sorted({n for n, t in self.things.items() if t.get('kind') not in WALKERS + ('door', 'wall')
                               and np.linalg.norm(self.boxes[n]['mid'][:2] - np.mean(ends, 0)) < 2.0})
                why = f'; {", ".join(near)} close the way' if near else ''
                out.append(f'{d} cannot be reached on foot from {subj}, with {WIDTH:g} m of room for a person{why}')
        return out

    def camera(self):
        c = self.d.get('camera') or {}
        at = np.array(c.get('at', [0, -self.ground[1] / 2, 1.6]), float)
        la = c.get('look_at', self.d.get('subject'))
        tgt = self.boxes[la]['mid'] if isinstance(la, str) and la in self.boxes else np.array(la if isinstance(la, list) else [0, 0, 1], float)
        return at, tgt, float(c.get('lens', 35))

    def camera_check(self):
        subj = self.d.get('subject')
        if not subj:
            return ['the layout names no subject: say which thing the camera is for']
        if subj not in self.boxes:
            return [f'the subject {subj!r} is not one of the things']
        at, tgt, lens = self.camera()
        f = tgt - at
        if np.linalg.norm(f) < 1e-6:
            return ['the camera stands on the point it looks at']
        f /= np.linalg.norm(f)
        r = np.cross(f, [0, 0, 1.0])
        r = r / np.linalg.norm(r) if np.linalg.norm(r) > 1e-6 else np.array([1.0, 0, 0])
        u = np.cross(r, f)
        th = 18.0 / lens                          # tan of half the horizontal angle (36 mm wide)
        tv = th / ASPECT
        b = self.boxes[subj]
        g = np.linspace(-1, 1, 5)
        pts = np.array([[x, y, z] for x in g for y in g for z in g])
        ax = self.axes(subj)
        pts = b['mid'] + (pts * b['half']) @ ax
        rel = pts - at
        zc = rel @ f
        if (zc <= 0.05).all():
            return [f'the camera looks away from {subj}: {subj} is behind it']
        xs, ys = (rel @ r) / np.maximum(zc, 1e-6), (rel @ u) / np.maximum(zc, 1e-6)
        inview = (zc > 0.05) & (np.abs(xs) <= th) & (np.abs(ys) <= tv)
        out = []
        if inview.mean() < 0.8:
            out.append(f'{subj} is cut off by the edge of the picture ({100 * (1 - inview.mean()):.0f}% of it is outside)')
        high = (ys[zc > 0.05].max() - ys[zc > 0.05].min()) / (2 * tv) if (zc > 0.05).any() else 0
        if high < 0.1:
            out.append(f'{subj} is too small in the picture: {100 * high:.0f}% of its height, it should be at least 10%')
        hidden, by = 0, {}
        for p in pts[inview]:
            d = p - at
            L = np.linalg.norm(d)
            for n in self.boxes:
                if n == subj:
                    continue
                t = self.ray_box(at, d / L, n)
                if t is not None and t < L - 0.02:
                    hidden += 1
                    by[n] = by.get(n, 0) + 1
                    break
        if inview.sum() and hidden / inview.sum() > 0.5:
            worst = sorted(by, key=lambda n: -by[n])[:2]
            out.append(f'{subj} is hidden from the camera: {" and ".join(worst)} cover {100 * hidden / inview.sum():.0f}% of {subj}')
        return out

    def ray_box(self, o, d, n):
        """the distance along a ray to where it enters a box, or None"""
        b = self.boxes[n]
        ax = self.axes(n)
        lo_, hi_ = 0.0, np.inf
        oo, dd = (o - b['mid']) @ ax.T, d @ ax.T
        for k in range(3):
            if abs(dd[k]) < 1e-12:
                if abs(oo[k]) > b['half'][k]:
                    return None
                continue
            t1, t2 = (-b['half'][k] - oo[k]) / dd[k], (b['half'][k] - oo[k]) / dd[k]
            lo_, hi_ = max(lo_, min(t1, t2)), min(hi_, max(t1, t2))
            if lo_ > hi_:
                return None
        return lo_

    # -------------------------------------------------------------- the grey scene

    def group(self, n):
        """the shot spec's matte group: the subject is the lead, other people and animals second, small things props"""
        k = self.things[n].get('kind', 'block')
        if n == self.d.get('subject'):
            return 'lead'
        return 'second' if k in WALKERS else 'prop' if k == 'prop' else 'set'

    def shotspec(self, seconds=1.0):
        """the layout as a still shot spec (tools/previz2godot/FORMAT.md): one grey box per thing, the camera fixed"""
        at, tgt, lens = self.camera()
        objs = []
        for n, t in self.things.items():
            b = self.boxes[n]
            s = [float(v) for v in t['size_m']]
            objs.append({'name': n, 'parent': None, 'pos': [round(float(b['mid'][0]), 4), round(float(b['mid'][1]), 4),
                                                             round(float(b['mid'][2] - b['half'][2]), 4)],
                         'rot': [0, 0, float(t.get('turn_deg', 0.0))], 'group': self.group(n),
                         'meta': {'layout_kind': t.get('kind', 'block'), 'on': t.get('on', 'ground')},
                         'shapes': [{'prim': 'box', 'size': s, 'at': [0, 0, s[2] / 2], 'rot': [0, 0, 0],
                                     'color': t.get('colour', GREYS.get(t.get('kind', 'block'), '#AAAAAA'))}]})
        cam = {'position': [round(float(v), 4) for v in at], 'target': [round(float(v), 4) for v in tgt], 'lens': lens, 'easing': 'linear'}
        return {'format': 'shotspec/1', 'id': f"layout_{self.d.get('place', 'place')}", 'title': self.d.get('words', ''),
                'fps': 24, 'duration_s': seconds, 'up': 'z', 'units': 'm', 'source': {'layout': str(self.path or '')},
                'floor': True, 'floor_color': '#D8D8D8',
                'camera': {'sensor_mm': 36, 'keys': [dict(cam, t=0.0), dict(cam, t=seconds)]},
                'objects': objs, 'tracks': [], 'labels': [], 'events': []}


PROJECT = '''config_version=5
[application]
config/name="grey layouts"
config/features=PackedStringArray("4.8", "Forward Plus")
[autoload]
ShotLook="*res://addons/previz2godot/shot_look.gd"
[display]
window/size/viewport_width=960
window/size/viewport_height=540
'''


def grey(layout_path, project, picture=None, res='960x540', log=print):
    """the grey scene of a layout in a Godot project (made when it is not there), and one picture of it"""
    lay = Layout.load(layout_path)
    probs = lay.check()
    if probs:
        raise SystemExit('the layout is not right yet:\n  ' + '\n  '.join(probs))
    project = Path(project).resolve()
    project.mkdir(parents=True, exist_ok=True)
    if not (project / 'project.godot').exists():
        (project / 'project.godot').write_text(PROJECT, encoding='utf-8')
    spec = lay.shotspec()
    sp_path = project / 'layouts' / f"{spec['id']}.shotspec.json"
    sp_path.parent.mkdir(parents=True, exist_ok=True)
    sp_path.write_text(json.dumps(spec, indent=1), encoding='utf-8')
    r = sp.run([sys.executable, '-I', str(HERE / 'previz2godot' / 'previz2godot.py'), str(sp_path), '--project', str(project)],
               capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'previz2godot stopped: {(r.stdout + r.stderr)[-600:]}')
    scene = project / 'shots' / f"{spec['id']}.tscn"
    log(f'GREY {lay.d.get("place")}: {len(spec["objects"])} grey things -> {scene}')
    if picture:
        out = Path(picture).resolve()
        tmp = out.parent / f'.{out.stem}_frames'
        r = sp.run([sys.executable, '-I', str(HERE / 'previz2godot' / 'render.py'), '--project', str(project), '--shot', spec['id'],
                    '--look', 'plain', '--to', '0', '--res', res, '--out', str(tmp), '--name', 'f'], capture_output=True, text=True)
        frames = sorted((tmp / 'f').glob('frame*.png'))
        if r.returncode or not frames:
            raise SystemExit(f'the picture was not made: {(r.stdout + r.stderr)[-600:]}')
        frames[0].replace(out)
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
        log(f'PICTURE {out}')
    return scene


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('format')
    c = sub.add_parser('check'); c.add_argument('layout')
    g = sub.add_parser('grey'); g.add_argument('layout'); g.add_argument('--project', required=True)
    g.add_argument('--picture'); g.add_argument('--res', default='960x540')
    x = ap.parse_args(argv)
    if x.cmd == 'format':
        print(__doc__.split('The words are turned')[1].split('The checks,')[0].strip())
        print('\nThe checks,' + __doc__.split('The checks,')[1].rstrip())
        return 0
    if x.cmd == 'check':
        lay = Layout.load(x.layout)
        probs = lay.check()
        for p in probs:
            print(f'LAYOUT {lay.d.get("place", Path(x.layout).stem)}: {p}')
        if not probs:
            print(f'LAYOUT {lay.d.get("place", Path(x.layout).stem)}: right ({len(lay.things)} things)')
        return 1 if probs else 0
    grey(x.layout, x.project, x.picture, x.res)
    return 0


if __name__ == '__main__':
    sys.exit(main())
