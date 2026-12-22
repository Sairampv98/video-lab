"""The effects layer of a video script: one EffectCraft project per scene, made from the script's `vfx` cues and the shot.

    python -I tools/vfx.py SCRIPT.json --out OUT [--only s07] [--no-render] [--frame 0.9] [--reset auto_splash_1|all]
    (also: python -I tools/script3d.py vfx SCRIPT.json --out OUT)

What it does, per scene that has `vfx` cues or `on_screen_text` (or already has a project file):
  1. reads OUT/shots/<scene>.shotspec.json (camera, cast, set pieces, after any Godot edits)
  2. puts each cue's 3D point on screen frame by frame (the same camera maths as the Godot render: lens -> horizontal
     field of view, 16:9) and works out how many pixels a metre is there, so a 1 m splash is 1 m wherever it lands
  3. writes or updates projects/<id>/vfx/<scene>.ecproj, an EffectCraft 0.26 project (JSON) next to the script:
     the rendered Godot clip as footage, and one layer per cue named auto_<type>_<n> (auto_text for on_screen_text)
  4. renders that comp over the clip to OUT/clips/<scene>_fx.mp4 and points OUT/clips.json at it

The project file is the VFX project file: open it in EffectCraft, move a layer, change a colour, add your own layers,
save. The next run keeps your work: a layer you added is never touched; an auto_ layer you changed is kept as you left it
(the run says so); an auto_ layer you deleted stays deleted; only auto_ layers you did not touch are made again from the
script. vfx/<scene>.auto.json remembers what the run made (a hash of each auto_ layer), which is how it tells.
To get the script's version of a layer back, delete your copy in EffectCraft and run with --reset auto_<type>_<n> (or all).

Cue fields (scene.vfx[]):
  type   splash | ripples | dust | sparkle | glow | flash | rain | snow
  at     a cast id, a set piece id, or [x, y] / [x, y, z] in stage metres (not needed for flash, rain, snow)
  up_m   metres above that point (e.g. the water in a well 0.6 m up)
  t      when, as a fraction of the scene's own time (0 = when it starts on screen, 1 = when it ends):
         one number for a one-off (splash, flash, default 0.5) or [start, end] for something that lasts (default [0, 1])
  size_m how big, in metres (defaults per type)
  color  "#RRGGBB" (defaults per type)
  amount 0.2..3, more or fewer particles (default 1)

Program: EFFECTCRAFT_CLI (studio.env or the environment).
"""
import argparse, hashlib, json, math, subprocess as sp, sys, tempfile
from pathlib import Path, PureWindowsPath

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / 'previz2godot'))
from paths import P  # noqa: E402
import shotspec as ss  # noqa: E402

W, H = 1920, 1080
PS = 'effects/ec.sim.ccparticlesystems2/'
# EffectCraft's Particle Emitter 2D units, measured on 0.26.0 at 1920x1080 (tests/test_vfx.py checks them again):
VEL_PX = 245.0     # pixels a second for Velocity 1
GRAV_PX = 470.0    # pixels a second squared for Gravity 1
SIZE_PX = 32.0     # pixels across for Birth/Death Size 1 (Faded Sphere)
TYPES = {   # defaults: size_m, color, one-off?
    'splash': (1.2, '#DDEEFF', True), 'ripples': (0.55, '#E8F4FF', False), 'dust': (0.8, '#B89A70', False),
    'sparkle': (0.6, '#FFD966', False), 'glow': (0.8, '#FFC870', False), 'flash': (0, '#FFFFFF', True),
    'rain': (0, '#C8D2DC', False), 'snow': (0, '#FFFFFF', False)}


def jload(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def jsave(p, d):
    Path(p).write_text(json.dumps(d, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')


def rgb(h):
    h = h.lstrip('#')
    return [round(int(h[i:i + 2], 16) / 255, 4) for i in (0, 2, 4)]


# ---------------------------------------------------------------- camera maths (z up, like the shot spec)
def project(cam, p):
    """cam: spec.camera(t). Returns (x_px, y_px, depth_m, px_per_m, view_z) or None behind the camera."""
    pos, tgt = cam['position'], cam['target']
    f = [b - a for a, b in zip(pos, tgt)]; n = math.sqrt(sum(v * v for v in f)); f = [v / n for v in f]
    r = [f[1], -f[0], 0.0]; rn = math.hypot(r[0], r[1]) or 1.0; r = [v / rn for v in r]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    if cam.get('roll'):
        c, s = math.cos(math.radians(cam['roll'])), math.sin(math.radians(cam['roll']))
        r, u = [c * a + s * b for a, b in zip(r, u)], [-s * a + c * b for a, b in zip(r, u)]
    d = [b - a for a, b in zip(pos, p)]
    z = sum(a * b for a, b in zip(d, f))
    if z < 0.05:
        return None
    th = 18.0 / cam['lens']                       # tan(hfov / 2), sensor 36 mm wide, Godot KEEP_WIDTH
    x = sum(a * b for a, b in zip(d, r)) / z / th
    y = sum(a * b for a, b in zip(d, u)) / z / th
    dn = math.sqrt(sum(v * v for v in d))
    return (W / 2 * (1 + x), H / 2 - y * W / 2, z, (W / 2) / (z * th), abs(d[2]) / dn)


class Clock:
    """the times of a scene without a 3D shot (a page or a layout): its clip length, head handle and used part"""
    def __init__(self, clip, fps):
        self.head, self.use, self.duration, self.fps = float(clip['in_s']), float(clip['dur_s']), float(clip['media_dur_s']), int(fps)

    def t_of(self, frac):
        return self.head + max(0.0, min(1.0, float(frac))) * self.use

    def track(self, *a, **k):
        raise SystemExit('this cue needs a 3D point ("at"), but the scene is a page or a layout; use flash, rain, snow or cards')


class Shot:
    def __init__(self, spec_path, env=None):
        self.spec = ss.Spec(spec_path)
        src = self.spec.d.get('source', {})
        self.head, self.use = float(src.get('head_s', 0)), float(src.get('use_s', self.spec.duration))
        self.duration, self.fps = self.spec.duration, self.spec.fps
        self.env = env

    def t_of(self, frac):
        return self.head + max(0.0, min(1.0, float(frac))) * self.use

    def point(self, at, up_m, t):
        if isinstance(at, list):
            x, y = at[0], at[1]
            z = at[2] if len(at) > 2 else (self.env.at(x, y) if self.env else 0.0)
            return [x, y, z + up_m]
        names = self.spec.by_name
        name = at if at in names else f'Set_{at}' if f'Set_{at}' in names else None
        if name is None:
            raise KeyError(at)
        o = self.spec.world_all(t)[name][0][1]          # world affine (B, o): o is the origin
        return [o[0], o[1], o[2] + up_m]

    def track(self, at, up_m, t0, t1, step=1):
        """[(t, x, y, ppm, view_z)] every `step` frames from t0 to t1 (clip seconds)."""
        fps = self.spec.fps
        out = []
        f0, f1 = int(math.floor(t0 * fps)), int(math.ceil(t1 * fps))
        for fr in list(range(f0, f1 + 1, step)) + ([f1] if (f1 - f0) % step else []):
            t = min(self.spec.duration, fr / fps)
            pr = project(self.spec.camera(t), self.point(at, up_m, t))
            if pr:
                out.append((round(t, 4), round(pr[0], 1), round(pr[1], 1), pr[3], pr[4]))
        return out


# ---------------------------------------------------------------- one cue -> EffectCraft commands
def cmd(c, **p):
    return {'command': c, 'params': p}


def key(layer, path, t, v):
    return cmd('prop.addKey', layer=layer, path=path, time=round(t, 4), value=v)


def setp(layer, path, v):
    return cmd('prop.set', layer=layer, path=path, value=v)


def cue_commands(shot, cue, name, seed):
    typ = cue['type']
    size_d, col_d, oneoff = TYPES[typ]
    size = float(cue.get('size_m', size_d))
    col = rgb(cue.get('color', col_d)) + [1.0]
    amt = max(0.2, min(3.0, float(cue.get('amount', 1.0))))
    tt = cue.get('t', 0.5 if oneoff else [0.0, 1.0])
    if oneoff:
        t0 = shot.t_of(tt if not isinstance(tt, list) else tt[0]); t1 = t0
    else:
        tt = tt if isinstance(tt, list) else [tt, 1.0]
        t0, t1 = shot.t_of(tt[0]), shot.t_of(tt[1])
    up = float(cue.get('up_m', 0.0))
    out, note = [], ''
    if typ in ('splash', 'dust', 'sparkle'):
        life = {'splash': 1.1, 'dust': 1.6, 'sparkle': 1.2}[typ]
        tr = shot.track(cue['at'], up, max(0.0, t0 - 0.1), min(shot.spec.duration, t1 + life))
        if not tr:
            return [], 'behind the camera'
        ppm = sorted(x[3] for x in tr)[len(tr) // 2]
        out += [cmd('layer.newSolid', name=name, color='#000000'), cmd('effect.apply', effect='ec.sim.ccparticlesystems2', layers=[name])]
        for t, x, y, _, _ in tr:
            out.append(key(name, PS + 'producer/position', t, [x, y]))
        if typ == 'splash':     # a column of drops thrown up and falling back: real gravity, about 4 m/s out of the water
            v, g, dot, rate, ptype, anim, extra = 4.0 * math.sqrt(size), 9.8, 0.05, 60.0 * amt, 2, 1, 0.35
            life = round(0.7 * 2 * v / g, 3)          # gone as they fall back to where they started (a 2D layer can't hide behind a wall)
            out += [key(name, PS + 'birthRate', t0 - 0.05, 0.0), key(name, PS + 'birthRate', t0, rate),
                    key(name, PS + 'birthRate', t0 + 0.18, rate), key(name, PS + 'birthRate', t0 + 0.23, 0.0)]
            out += [setp(name, PS + 'producer/radiusX', round(0.25 * size * ppm, 1)), setp(name, PS + 'producer/radiusY', round(0.06 * size * ppm, 1))]
        elif typ == 'dust':     # a soft cloud that rises a little and drifts out
            v, g, dot, rate, ptype, anim, extra = 0.35 * size, -0.6, 0.1 * size, 10.0 * amt, 2, 0, 1.0
            out += [key(name, PS + 'birthRate', t0, 0.0), key(name, PS + 'birthRate', t0 + 0.15, rate),
                    key(name, PS + 'birthRate', max(t0 + 0.2, t1 - 0.15), rate), key(name, PS + 'birthRate', t1, 0.0)]
            out += [setp(name, PS + 'producer/radiusX', round(0.35 * size * ppm, 1)), setp(name, PS + 'producer/radiusY', round(0.05 * size * ppm, 1))]
        else:                   # sparkle: small stars that float out slowly
            v, g, dot, rate, ptype, anim, extra = 0.5 * size, 0.4, 0.07 * size, 8.0 * amt, 4, 0, 1.0
            out += [key(name, PS + 'birthRate', t0, 0.0), key(name, PS + 'birthRate', t0 + 0.15, rate),
                    key(name, PS + 'birthRate', max(t0 + 0.2, t1 - 0.15), rate), key(name, PS + 'birthRate', t1, 0.0)]
            out += [setp(name, PS + 'producer/radiusX', round(0.4 * size * ppm, 1)), setp(name, PS + 'producer/radiusY', round(0.4 * size * ppm, 1))]
        s_birth = round(dot * ppm / SIZE_PX, 3)
        s_death = round(s_birth * (2.2 if typ == 'dust' else 0.6), 3)
        out += [setp(name, PS + 'longevity', life), setp(name, PS + 'physics/animation', anim),
                setp(name, PS + 'physics/velocity', round(v * ppm / VEL_PX, 3)), setp(name, PS + 'physics/gravity', round(g * ppm / GRAV_PX, 3)),
                setp(name, PS + 'physics/direction', 0.0), setp(name, PS + 'physics/extra', extra), setp(name, PS + 'physics/resistance', 0.0 if typ == 'splash' else 1.0),
                setp(name, PS + 'particle/particleType', ptype), setp(name, PS + 'particle/birthSize', s_birth), setp(name, PS + 'particle/deathSize', s_death),
                setp(name, PS + 'particle/sizeVariation', 60.0 if typ == 'dust' else 40.0), setp(name, PS + 'particle/maxOpacity', {'splash': 95.0, 'dust': 22.0, 'sparkle': 100.0}[typ]),
                setp(name, PS + 'particle/birthColor', col), setp(name, PS + 'particle/deathColor', col[:3] + [0.0] if typ != 'dust' else col),
                setp(name, PS + 'particle/transferMode', 1 if typ == 'sparkle' else 0), setp(name, PS + 'randomSeed', float(seed))]
        if typ == 'sparkle':
            out.append(cmd('effect.apply', effect='ec.stylize.glow', layers=[name]))
        if typ == 'splash':     # drops falling back hide below the near edge of the water, as the wall in front would hide them
            LW = 'effects/ec.transition.linearwipe/'
            out += [cmd('effect.apply', effect='ec.transition.linearwipe', layers=[name]), setp(name, LW + 'angle', 0.0), setp(name, LW + 'feather', 6.0)]
            for t, x, y, p, vz in tr[::2]:
                cut = y + 0.15 * size * p * max(0.05, vz)
                out.append(key(name, LW + 'completion', t, round(max(0.0, min(100.0, 100.0 * (H - cut) / H)), 2)))
        note = f'{len(tr)} frames, {ppm:.0f} px a metre'
        on = [x for x in tr if 0 <= x[1] <= W and 0 <= x[2] <= H]
        if not on:
            note += ', OFF SCREEN'
    elif typ in ('ripples', 'glow'):
        span = (t0, t1 if t1 > t0 + 0.3 else t0 + 2.0)
        tr = shot.track(cue['at'], up, span[0], span[1])
        if not tr:
            return [], 'behind the camera'
        ppm = sorted(x[3] for x in tr)[len(tr) // 2]
        rings = 3 if typ == 'ripples' else 1
        for i in range(rings):
            nm = name if rings == 1 else f'{name}_{i + 1}'
            if typ == 'ripples':
                out.append(cmd('layer.newShape', kind='ellipse', name=nm, size=[100, 100], fill=None, stroke=cue.get('color', TYPES['ripples'][1]),
                               strokeWidth=4, position=[tr[0][1], tr[0][2]]))
            else:
                out += [cmd('layer.newShape', kind='ellipse', name=nm, size=[100, 100], fill=cue.get('color', TYPES['glow'][1]), position=[tr[0][1], tr[0][2]]),
                        cmd('effect.apply', effect='ec.blur.gaussian', layers=[nm]),
                        setp(nm, 'effects/ec.blur.gaussian/blurriness', round(0.25 * size * ppm, 1)),
                        cmd('layer.setBlendMode', layers=[nm], mode='Add')]
            for t, x, y, p, vz in tr:
                out.append(key(nm, 'transform/position', t, [x, y, 0.0]))
            if typ == 'ripples':   # each ring grows from a point to size_m across over 1.4 s and fades; rings 0.45 s apart
                period, life = 1.35, 1.4
                for t in [span[0] + i * 0.45 + k * period for k in range(int((span[1] - span[0]) / period) + 1)]:
                    if t > span[1]:
                        break
                    sq = max(0.08, min(1.0, tr[min(len(tr) - 1, int((t - span[0]) * shot.spec.fps))][4]))
                    d = size * ppm   # pixels across at full size; the shape is 100 px
                    out += [key(nm, 'transform/scale', t, [2.0, 2.0 * sq, 100.0]), key(nm, 'transform/scale', t + life, [d, d * sq, 100.0]),
                            key(nm, 'transform/opacity', t, 0.0), key(nm, 'transform/opacity', t + 0.08, 75.0), key(nm, 'transform/opacity', t + life, 0.0)]
            else:
                d = size * ppm
                out += [key(nm, 'transform/scale', span[0], [d, d, 100.0]), key(nm, 'transform/opacity', span[0], 0.0),
                        key(nm, 'transform/opacity', span[0] + 0.3, 70.0), key(nm, 'transform/opacity', (span[0] + span[1]) / 2, 45.0),
                        key(nm, 'transform/opacity', max(span[0] + 0.4, span[1] - 0.3), 70.0), key(nm, 'transform/opacity', span[1], 0.0)]
        note = f'{len(tr)} frames, {ppm:.0f} px a metre' + ('' if any(0 <= x[1] <= W and 0 <= x[2] <= H for x in tr) else ', OFF SCREEN')
    elif typ == 'flash':
        out += [cmd('layer.newSolid', name=name, color=cue.get('color', '#FFFFFF')),
                key(name, 'transform/opacity', max(0.0, t0 - 0.06), 0.0), key(name, 'transform/opacity', t0, 85.0 * min(1.0, amt)),
                key(name, 'transform/opacity', t0 + 0.3, 0.0)]
        note = f'at {t0:.2f} s'
    elif typ in ('rain', 'snow'):
        eid = 'ec.sim.ccrainfall' if typ == 'rain' else 'ec.sim.ccsnowfall'
        out += [cmd('layer.newAdjustment', name=name), cmd('effect.apply', effect=eid, layers=[name])]
        base = 'effects/' + eid + '/'
        if typ == 'rain':
            out += [setp(name, base + 'drops', round(3000 * amt)), setp(name, base + 'opacity', 30.0)]
        else:
            out += [setp(name, base + 'flakes', round(4000 * amt)), setp(name, base + 'speed', 80.0)]
        out += [setp(name, base + 'color', col), setp(name, base + 'extras/randomSeed', float(seed)),
                key(name, 'transform/opacity', t0, 0.0), key(name, 'transform/opacity', t0 + 0.4, 100.0),
                key(name, 'transform/opacity', max(t0 + 0.5, t1 - 0.4), 100.0), key(name, 'transform/opacity', t1, 0.0)]
        note = f'{t0:.2f}-{t1:.2f} s'
    else:
        raise ValueError(f'unknown vfx type {typ!r}')
    return out, note


def text_commands(shot, text):
    """on_screen_text: centred in the top fifth, clear of the burned-in captions at the bottom"""
    t0, t1 = shot.t_of(0.0), shot.t_of(1.0)
    n = 'auto_text'
    return [cmd('layer.newText', text=text, name=n, position=[W / 2, round(H * 0.2)], size=78, fill='#FFFFFF', justify='center'),
            cmd('layer.style.add', style='dropShadow', layers=[n]),
            key(n, 'transform/opacity', t0 + 0.2, 0.0), key(n, 'transform/opacity', t0 + 0.7, 100.0),
            key(n, 'transform/opacity', max(t0 + 0.8, t1 - 0.3), 100.0), key(n, 'transform/opacity', t1 + 0.2, 0.0)]


# ---------------------------------------------------------------- the project file and keeping people's edits
def strip(o):
    if isinstance(o, dict):
        return {k: strip(v) for k, v in sorted(o.items()) if k not in ('uid', 'id', 'item', 'comment', 'selected', 'label')}
    if isinstance(o, list):
        return [strip(v) for v in o]
    return o


def layer_hash(layer):
    return hashlib.sha256(json.dumps(strip(layer), sort_keys=True).encode()).hexdigest()[:16]


def file_name(path):
    """The file's name in a path saved on Windows or on Linux: a project can come from the other one, and Linux doesn't
    split D:\\clips\\s02.mp4 (Windows rules split both)."""
    return PureWindowsPath(path).name


def comp_of(doc, name):
    for it in doc['items'].values():
        if it['name'] == name and it['kind']['type'] == 'Comp':
            return it
    return None


class EC:
    def __init__(self, exe):
        self.exe = exe

    def run(self, steps, project=None, save_as=None):
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(steps, f)
            fn = f.name
        args = [self.exe] + (['--project', str(project)] if project else ['--empty']) + ['run', '--commands', fn]
        args += ['--save-as', str(save_as)] if save_as else ['--save']
        r = sp.run(args, capture_output=True, text=True, timeout=600)
        Path(fn).unlink()
        if r.returncode != 0:
            raise RuntimeError(f'effectcraft-cli run failed:\n{(r.stderr or r.stdout)[-1500:]}')
        return r.stdout

    def render(self, project, comp, out, frame_t=None):
        if frame_t is not None:
            args = [self.exe, '--project', str(project), 'render-frame', '--comp', comp, '--time', str(frame_t), '--out', str(out)]
        else:
            args = [self.exe, '--project', str(project), 'render', '--comp', comp, '--out', str(out), '--format', 'h264',
                    '--bitrate', '20000', '--audio', 'off']
        r = sp.run(args, capture_output=True, text=True, timeout=7200)
        if r.returncode != 0:
            raise RuntimeError(f'effectcraft-cli render failed:\n{(r.stderr or r.stdout)[-1500:]}')
        return (r.stdout + r.stderr).strip().splitlines()[-2:]


AT = {'center': (0.5, 0.5), 'top': (0.5, 0.24), 'bottom': (0.5, 0.74), 'left': (0.27, 0.5), 'right': (0.73, 0.5),
      'top_left': (0.27, 0.26), 'top_right': (0.73, 0.26), 'bottom_left': (0.27, 0.72), 'bottom_right': (0.73, 0.72)}


# the burned-in captions sit at the bottom: two lines of captions.py's default style above its margin, plus a gap
CAPTION_TOP = H - (64 + 2 * 46 * 1.3 + 24)
EDGE = 40


def card_box(c):
    """(x, y, scale %) for a card: where `at` puts its middle, moved so the whole card stays inside the frame and above
    the captions (a card "at": "bottom" used to sit on them)"""
    ax, ay = AT[c['at']] if isinstance(c['at'], str) else c['at']
    sc = 100.0 * float(c['width']) * W / c['w']
    hw, hh = c['w'] * sc / 200, c['h'] * sc / 200
    x = min(max(ax * W, EDGE + hw), W - EDGE - hw) if 2 * hw < W - 2 * EDGE else W / 2
    y = min(max(ay * H, EDGE + hh), CAPTION_TOP - hh) if 2 * hh < CAPTION_TOP - EDGE else (EDGE + CAPTION_TOP) / 2
    return x, y, sc


def card_commands(c, name):
    """a hand-drawn card (PNG frames from tools/pages.py) placed at its time: c = an entry of OUT/work/cards/cards.json"""
    x, y, sc = card_box(c)
    first = Path(c['dir']) / 'frame00000.png'
    return [cmd('file.import', paths=[str(first)], sequence=True, frameRate=24, addToComp=True),
            cmd('layer.rename', name=name),
            cmd('time.set', time=round(c['t_on'], 4)), cmd('layer.timing', layers=[name], op='moveInToTime'),
            setp(name, 'transform/position', [round(x, 1), round(y, 1), 0.0]),
            setp(name, 'transform/scale', [round(sc, 3), round(sc, 3), 100.0])]


def panel_frame(out, pid, src, cw, env_of=None):
    """(focus, zoom) for a split or columns panel `cw` pixels wide: focus is the picture's x (0..1) that sits in the middle
    of the panel, zoom its size. A 3D scene frames its cast: the middle of the cast seen over the part the panel shows,
    made smaller (down to 0.55) when the cast is wider than the panel. A page scene keeps its middle."""
    sp = Path(out) / 'shots' / f'{pid}.shotspec.json'
    if not sp.exists():
        return 0.5, 1.0
    try:
        d = jload(sp)
        shot = Shot(sp, env_of(d) if env_of else None)
        leads = [o['name'] for o in d.get('objects', []) if o.get('group') == 'lead'] or \
                [o['name'] for o in d.get('objects', []) if o.get('group') not in ('ground', 'set', 'fx')]
        xs = []
        for name in leads:
            o = next(x for x in d['objects'] if x['name'] == name)
            h = max((sh.get('size') or [1, 1, 1])[2] for sh in o.get('shapes') or [{'size': [1, 1, 1]}])
            for t, x, y, ppm, _ in shot.track(name, 0.5 * h, shot.head, shot.head + shot.use, step=6):
                half = 0.35 * h * ppm                         # about half a body's width either side of its middle
                xs += [x - half, x + half]
        if not xs:
            return 0.5, 1.0
        lo, hi = max(0.0, min(xs)), min(float(W), max(xs))
        zoom = max(0.55, min(1.0, 0.92 * cw / max(1.0, hi - lo)))
        return round(((lo + hi) / 2) / W, 4), round(zoom, 3)
    except Exception as e:                                    # a frame it cannot work out keeps the old middle crop
        print(f'  panel {pid}: framing left at the middle ({e})')
        return 0.5, 1.0


def layout_layers(sc, clips, tm, work, ff, out=None, env_of=None):
    """{layer name: commands}: the other scenes' clips laid side by side over this scene's paper (its page clip):
    split (two halves), columns (three thirds) or triptych (three framed pictures). Each panel shows its scene's own part,
    holding the last frame if that scene is shorter; reveal_on_word makes a panel appear on a word.
    A panel shows the scene as rendered, before its cards and effects ("with_fx": true keeps them), framed on its cast
    (panel_frame); a panel may be {"scene": "s02", "focus": 0.4, "zoom": 0.8} to frame it by hand."""
    lay = sc['layout']
    typ, panels = lay['type'], lay.get('panels', [])
    reveal = lay.get('reveal_on_word') or [None] * len(panels)
    want, n = {}, len(panels)
    for i, pan in enumerate(panels):
        pan = pan if isinstance(pan, dict) else {'scene': pan}
        pid = pan['scene']
        src = dict(clips[pid])
        plate = Path(out) / 'clips' / f'{pid}.mp4' if out else None
        if plate is not None and plate.exists() and not pan.get('with_fx'):
            src['path'] = plate.resolve().as_posix()      # the clean plate: no cards cut in half at the divider
        name = f'auto_panel_{i + 1}'
        prep = work / f'{sc["id"]}_{pid}{"_fx" if pan.get("with_fx") else ""}.mp4'
        pre = max(0.0, tm.head - src['in_s']); start = max(0.0, src['in_s'] - tm.head)
        vf = (f'tpad=start_mode=clone:start_duration={pre:.3f}:stop_mode=clone:stop_duration={tm.total:.3f},'
              f'trim=duration={tm.total:.3f},setpts=PTS-STARTPTS')
        if not prep.exists() or prep.stat().st_mtime < Path(src['path']).stat().st_mtime:
            prep.parent.mkdir(parents=True, exist_ok=True)
            r = sp.run([ff, '-v', 'error', '-y', '-ss', f'{start:.3f}', '-i', src['path'], '-vf', vf, '-an', '-c:v', 'libx264', '-crf', '14',
                        '-preset', 'fast', '-pix_fmt', 'yuv420p', str(prep)], capture_output=True, text=True)
            if r.returncode != 0:
                raise SystemExit(f'layout {sc["id"]}: could not cut {pid}: {r.stderr[-400:]}')
        st = [cmd('file.import', paths=[str(prep)], addToComp=True), cmd('layer.rename', name=name)]
        if typ in ('split', 'columns'):
            cw = W / n
            focus, zoom = panel_frame(out, pid, src, cw, env_of) if out else (0.5, 1.0)
            focus, zoom = float(pan.get('focus', focus)), float(pan.get('zoom', zoom))
            # keep the panel filled: the picture's edge may not come inside the panel
            half = cw / 2 / (zoom * W)
            focus = min(max(focus, half), 1 - half) if half < 0.5 else 0.5
            print(f'  panel {i + 1} ({pid}): focus {focus:.2f}, zoom {zoom:.2f}')
            # the layer's anchor is its middle: moving it puts picture x = focus at the panel's middle
            st += [setp(name, 'transform/position', [round(cw * (i + 0.5) + (0.5 - focus) * W * zoom, 1), H / 2, 0.0]),
                   setp(name, 'transform/scale', [round(zoom * 100, 2), round(zoom * 100, 2), 100.0]),
                   cmd('layer.addMask', layer=name, shape='rect',
                       rect=[round(focus * W - cw / 2 / zoom, 1), 0, round(cw / zoom, 1), H])]
        else:                                  # triptych: three framed pictures in a row
            k = 0.3
            st += [setp(name, 'transform/position', [round(W / 2 + (i - (n - 1) / 2) * (W * k + 40), 1), round(H * 0.52, 1), 0.0]),
                   setp(name, 'transform/scale', [k * 100, k * 100, 100.0]), cmd('layer.style.add', style='stroke', layers=[name])]
        w = reveal[i] if i < len(reveal) else None
        if w:
            t = tm.word(w) - 0.1
            st += [key(name, 'transform/opacity', max(0.0, t - 0.01), 0.0), key(name, 'transform/opacity', t + 0.35, 100.0)]
        want[name] = st
    if typ == 'split' and lay.get('divider', True):
        want['auto_divider'] = [cmd('layer.newSolid', name='auto_divider', color='#EFE6D0', width=8, height=H)]
    return want


def wanted_layers(shot, sc, cards=(), layout=None):
    """{layer name: [commands]} for this scene, in order, plus notes"""
    want, notes = dict(layout or {}), {k: 'layout panel' for k in (layout or {})}
    for c in cards:
        name = f'auto_card_{c["n"]}'
        want[name] = card_commands(c, name)
        notes[name] = f'card "{c["text"]}" at {c["t_on"]:.2f} s'
    count = {}
    for i, cue in enumerate(sc.get('vfx', [])):
        count[cue['type']] = count.get(cue['type'], 0) + 1
        name = f'auto_{cue["type"]}_{count[cue["type"]]}'
        steps, note = cue_commands(shot, cue, name, seed=1000 + 37 * i + int(hashlib.sha1(sc['id'].encode()).hexdigest()[:4], 16) % 997)
        if steps:
            want[name] = steps
        notes[name] = note
    if (sc.get('on_screen_text') or '').strip():
        want['auto_text'] = text_commands(shot, sc['on_screen_text'].strip())
        notes['auto_text'] = repr(sc['on_screen_text'].strip())
    return want, notes


def layer_names(steps):
    """the layers a cue's commands make (ripples make three)"""
    return [s['params']['name'] for s in steps if s['command'].startswith('layer.new') or s['command'] == 'layer.rename']


def build_scene(ec, shot, sc, vfx_dir, clip, reset=(), log=print, cards=(), layout=None):
    sid = sc['id']
    comp = f'{sid}_vfx'
    proj = vfx_dir / f'{sid}.ecproj'
    side = vfx_dir / f'{sid}.auto.json'
    want, notes = wanted_layers(shot, sc, cards, layout)
    state = jload(side) if side.exists() and proj.exists() else {'layers': {}}
    steps, kept = [], []
    gone = [n for n in state.get('deleted', []) if 'all' not in reset and n not in reset and not any(n.startswith(r + '_') for r in reset)]
    if not proj.exists():
        steps += [cmd('comp.new', name=comp, width=W, height=H, frameRate=shot.fps, duration=round(shot.duration, 4), open=True, background=[0, 0, 0]),
                  cmd('file.import', paths=[str(clip)], addToComp=True)]
        have = {}
    else:
        doc = jload(proj)
        c = comp_of(doc, comp)
        if c is None:
            raise SystemExit(f'{proj}: no composition named {comp}')
        have = {L['name']: L for L in c['kind']['layers']}
        foot = [doc['items'][str(L['source']['item'])] for L in c['kind']['layers'] if L.get('source', {}).get('type') == 'Footage']
        steps.append(cmd('comp.open', comp=comp))
        steps.append(cmd('comp.settings', comp=comp, duration=round(shot.duration, 4)))
        for it in foot:                                # the clip may have been rendered again (new length, new path)
            if file_name(it['kind']['path']).startswith(sid) and it['kind']['path'] != str(clip):
                steps.append(cmd('file.replaceFootage', path=str(clip), item=it['id']))
            elif it['kind']['path'] == str(clip):
                steps.append(cmd('file.reloadFootage', items=[it['id']]))
        # a longer clip (a longer narration line) needs the shot's layer to run to the new end too, or the last part
        # of the scene is black (found by the expert reviews, Dec 21)
        shot_layers = [L['name'] for L in c['kind']['layers'] if L.get('source', {}).get('type') == 'Footage'
                       and file_name(doc['items'][str(L['source']['item'])]['kind']['path']).startswith(sid)
                       and Path(doc['items'][str(L['source']['item'])]['kind']['path']).suffix.lower() in ('.mp4', '.mov', '.mkv')]
        if shot_layers:
            steps.append(cmd('layer.timing', layers=shot_layers, out=round(shot.duration, 4)))
        drop = []
        for name, h in state['layers'].items():
            if name in have and ('all' in reset or name in reset or any(name.startswith(r + '_') for r in reset)):
                drop.append(name)                      # --reset: back to what the script says
            elif name not in have:
                gone.append(name)                      # you deleted it: leave it deleted
            elif layer_hash(have[name]) == h:
                drop.append(name)                      # untouched: made again from the script
            else:
                kept.append(name)                      # you changed it: keep yours
        if drop:
            steps.append(cmd('edit.clear', layers=drop))
            items = [have[n]['source']['item'] for n in drop if have[n].get('source', {}).get('type') == 'Footage']
            if items:                              # the footage of a card or panel made again goes too
                steps.append(cmd('project.delete', items=items))
    made = []
    for name, cs in want.items():
        names = layer_names(cs)
        if any(n in kept or n in gone for n in names):
            continue
        if any(n in have and n not in state['layers'] for n in names):
            log(f'  {name}: a layer of yours already has this name, so the cue is left out'); continue
        steps += cs; made += names
    ec.run(steps, project=proj if proj.exists() else None, save_as=None if proj.exists() else proj)
    doc = jload(proj)
    c = comp_of(doc, comp)
    layers = {L['name']: L for L in c['kind']['layers']}
    new_state = {'layers': {}, 'deleted': sorted(set(gone)), 'clip': str(clip), 'script_cues': len(want)}
    for n in made:
        if n in layers:
            new_state['layers'][n] = layer_hash(layers[n])
    for n in kept:
        new_state['layers'][n] = state['layers'][n]
    jsave(side, new_state)
    for name, note in notes.items():
        log(f'  {name}: {note}')
    if kept:
        log(f'  kept as you changed them in EffectCraft: {", ".join(kept)}')
    if gone:
        log(f'  you deleted these, so they stay out: {", ".join(gone)}')
    others = [n for n in layers if not n.startswith('auto_') and layers[n].get('source', {}).get('type') != 'Footage']
    if others:
        log(f'  your own layers, kept: {", ".join(others)}')
    return proj, comp


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('script'); ap.add_argument('--out', required=True); ap.add_argument('--only')
    ap.add_argument('--reset', default='', help='auto_ layers (comma list, or all) to make again from the script, throwing away your changes to them')
    ap.add_argument('--no-render', action='store_true'); ap.add_argument('--frame', type=float, help='render one still at this fraction instead')
    a = ap.parse_args(argv)
    script_path = Path(a.script).resolve()
    s = jload(script_path)
    out = Path(a.out)
    vfx_dir = script_path.parent / 'vfx'
    ec = EC(P('EFFECTCRAFT_CLI', 'effectcraft-cli'))
    clips_json = out / 'clips.json'
    clips = jload(clips_json)
    try:
        import script3d
    except Exception:
        script3d = None
    done = 0
    cards_all = jload(out / 'work' / 'cards' / 'cards.json') if (out / 'work' / 'cards' / 'cards.json').exists() else {}
    fps = int(s.get('fps', 24))
    order = [x for x in s['scenes'] if x.get('kind', '3d') != 'layout'] + [x for x in s['scenes'] if x.get('kind', '3d') == 'layout']
    for sc in order:                          # layouts last: they show the other scenes' finished clips
        sid = sc['id']
        kind = sc.get('kind', '3d')
        if a.only and sid not in a.only.split(','):
            continue
        cards = cards_all.get(sid, [])
        if not (sc.get('vfx') or cards or kind == 'layout' or (sc.get('on_screen_text') or '').strip() or (vfx_dir / f'{sid}.ecproj').exists()):
            continue
        vfx_dir.mkdir(exist_ok=True)
        if kind == '3d':
            env = None
            if script3d:
                ej = out / 'env' / sc['environment'] / 'env.json'
                if ej.exists():
                    env = script3d.Ground.from_json(jload(ej)['ground'])
            shot = Shot(out / 'shots' / f'{sid}.shotspec.json', env)
        else:
            shot = Clock(clips[sid], fps)
        clip = (out / 'clips' / f'{sid}.mp4').resolve()
        if not clip.exists():
            print(f'VFX {sid}: {clip} is not made yet (render or pages)'); return 1
        layout = None
        if kind == 'layout':
            import pages
            scenes_v1 = {x['id']: x for x in jload(out / f'{s["id"]}.scenes.v1.json')['scenes']}
            tm = pages.Timing(out, sid, clips[sid], scenes_v1[sid].get('vo_lead_s', 0.0))
            def env_of(d):
                ej = out / 'env' / (d.get('source') or {}).get('environment', '') / 'env.json'
                return script3d.Ground.from_json(jload(ej)['ground']) if script3d and ej.is_file() else None
            layout = layout_layers(sc, clips, tm, out / 'work' / 'layout', P('FFMPEG', 'ffmpeg'), out=out, env_of=env_of)
        print(f'VFX {sid}:')
        proj, comp = build_scene(ec, shot, sc, vfx_dir, clip, reset=[x for x in a.reset.split(',') if x], cards=cards, layout=layout)
        if a.frame is not None:
            png = out / 'work' / 'vfx' / f'{sid}_{a.frame:.2f}.png'
            png.parent.mkdir(parents=True, exist_ok=True)
            ec.render(proj, comp, png, frame_t=round(shot.t_of(a.frame), 3))
            print(f'  still -> {png}')
        elif not a.no_render:
            mp4 = out / 'clips' / f'{sid}_fx.mp4'
            tail = ec.render(proj, comp, mp4)
            print('  ' + (tail[0] if tail else ''))
            clips[sid]['path'] = mp4.resolve().as_posix()
            clips[sid]['vfx_project'] = proj.as_posix()
        done += 1
    jsave(clips_json, clips)
    print(f'VFX {done} scenes')
    return 0


if __name__ == '__main__':
    sys.exit(main())
