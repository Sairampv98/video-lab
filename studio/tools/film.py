"""The checks of a film made from code, for Godot shots and for pages alike (the skill .claude/skills/film/SKILL.md says when).

    python -I tools/film.py stills VIDEO [--n 6] [--width 480] --out sheet.png
        six stills spread over the shot, each with its time, to look at before anything else
    python -I tools/film.py side BEFORE AFTER [--t 1.0,2.5] --out side.png
        before and after, side by side at the same times (videos or pictures), and how much of the picture changed
    python -I tools/film.py same godot PROJECT SHOT --frame N [--lead 24] [--res 480x270]
    python -I tools/film.py same page PAGE.html --t 2.5 [--res 640x360]
        the same time, the same picture: frame N drawn straight away and drawn after the frames before it (Godot), or a page
        seeked straight to t and played up to t frame by frame (capture.mjs --same); prints SAME or how many pixels differ
    python -I tools/film.py motion PROBES.json | SHOT.godot.json [--loop] [--json out.json]
        from probe points: sudden jumps in speed, points that slide while they should stand (on the floor, a character playing a
        standing clip), and the seam of a loop. A page writes probes with capture.mjs --probes; a Godot shot has them in its
        shots/<id>.godot.json (every object that moves, and the camera), and for a shot the feet of every character are played
        as the shot plays them: a foot that is down and moves along the floor slides
    python -I tools/film.py seam VIDEO
        a loop's seam in the picture: the step from the last frame to the first against the usual step between frames
    python -I tools/film.py sound FILE
        loudness and true peak (mix.py's measure) against mix.py's targets
    python -I tools/film.py qc VIDEO [--cuts 4.0,9.5] [--twos] [--mask MASK_VIDEO] [--keys 12] [--sheet keys.png] [--json out.json]
        a finished film, frame by frame: blank frames (all black or all white), a frame that repeats the one before while the
        picture around it moves (a stutter; with --twos a pose held two frames is fine, three is not), a jump in brightness
        that is not at a cut (--cuts, in seconds; a flash, a frame from the wrong place), and a sheet of key frames, each with
        its brightness and saturation and, with --mask (the same film drawn with --pass mask), the hue of the characters.
        Exit code 1 when something is wrong. Loudness and silence: `film.py sound` and `script3d.py verify`.

Probes (probes.v1): {"fps": 24, "loop": false, "probes": {"name": {"points": [[x, y(, z)], ...], "still": [[t0, t1], ...]}}}, one
point a frame. A point in `still` must not move then (a planted foot, a cup on a table).

What counts, the same for every shot: a speed jump is a change of speed between two frames larger than JUMP of the point's usual
moving speed (its 90th percentile) and larger than FLOOR of the scene's size a second; a slide is a still point moving more than SLIDE
of the scene's size; a seam is a last-to-first step more than SEAM times the usual step.
"""
import argparse
import json
import math
import subprocess as sp
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))

JUMP = 0.6        # of the usual moving speed, in one frame
FLOOR = 0.15      # of the scene's size a second: smaller changes are not seen
SLIDE = 0.005     # of the scene's size, over a still part
SEAM = 3.0        # times the usual step
SAME_PX = 2       # a pixel differs when a channel differs by more than this (0..255)
QC_WIDTH = 160    # qc reads every frame at this width
STILL_STEP = 0.25 # qc: a step between frames below this (mean of |difference|, 0..255) counts as no change
BRIGHT_JUMP = 18  # qc: a change of mean brightness (0..255) larger than this between two frames, away from a cut, is a jump
LOCOMOTION = ('walk', 'run', 'jog', 'sprint', 'crawl', 'swim', 'fly', 'jump', 'leap', 'dash', 'gallop', 'trot', 'canter', 'hop', 'roll',
              'fall', 'bounce', 'contact', 'throw', 'flinch', 'death')   # clips that may move the body: no slide is counted in them


def frame_at(video, t, width=None):
    import review as RV
    return RV.frame(video, t, width or 10000)


def picture(src, t, width=None):
    """a picture: the file itself, or the frame of a video at t"""
    p = Path(src)
    if p.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp'):
        im = Image.open(p).convert('RGB')
        return im.resize((width, round(im.height * width / im.width))) if width else im
    return frame_at(p, t, width)


def length(video):
    import review as RV
    return float(RV.probe(video).get('duration_s') or 0.0)


# ------------------------------------------------------------------ stills and before/after
def stills(video, n=6, width=480):
    """[(t, picture)] spread over the shot, never the very first or last frame"""
    d = length(video)
    return [(round(d * (k + 0.5) / n, 2), frame_at(video, d * (k + 0.5) / n, width)) for k in range(n)]


def sheet(tiles, cols=3):
    import review as RV
    return RV.grid([RV.label(im.copy(), text) for text, im in tiles if im is not None], cols)


def changed(a, b, tol=SAME_PX):
    """(share of pixels that differ by more than tol in any channel, the largest difference)"""
    if a.size != b.size:
        b = b.resize(a.size)
    d = np.asarray(ImageChops.difference(a.convert('RGB'), b.convert('RGB')), np.int16).max(2)
    return float((d > tol).mean()), int(d.max())


def side(before, after, times, width=640):
    rows, facts = [], []
    for t in times:
        a, b = picture(before, t, width), picture(after, t, width)
        if a is None or b is None:
            facts.append({'t': t, 'missing': 'before' if a is None else 'after'}); continue
        share, most = changed(a, b)
        facts.append({'t': t, 'changed': round(share, 4), 'most': most})
        rows += [(f'before {t:.2f} s', a), (f'after {t:.2f} s: {100 * share:.1f}% changed', b)]
    return sheet(rows, 2), facts


# ------------------------------------------------------------------ same time, same picture
def same_godot(project, shot, frame, lead=24, res='480x270', keep=None):
    """frame `frame` drawn on its own (the driver pre-rolls up to it) and after the `lead` frames before it"""
    keep = Path(keep or tempfile.mkdtemp(prefix='film_same_'))
    r2 = HERE / 'previz2godot' / 'render.py'
    # the look and renderer the shot is filmed with: a shot from a video script is outdoors; the project says its renderer
    d = json.loads((Path(project) / 'shots' / f'{shot}.godot.json').read_text(encoding='utf-8'))
    look = 'outdoor' if (d.get('palette') or {}).get('name') == 'outdoor' else 'pretty'
    cfg = (Path(project) / 'project.godot').read_text(encoding='utf-8') if (Path(project) / 'project.godot').exists() else ''
    renderer = 'gl_compatibility' if 'gl_compatibility' in cfg else 'mobile' if 'rendering_method="mobile"' in cfg else 'forward_plus'
    got = {}
    for name, start in (('alone', frame), ('after', max(0, frame - lead))):
        r = sp.run([sys.executable, '-I', str(r2), '--project', str(project), '--shot', shot, '--from', str(start), '--to', str(frame),
                    '--res', res, '--format', 'png', '--out', str(keep), '--name', name, '--min-free-gb', '0.5', '--label', f'film-same-{shot}',
                    '--look', look, '--renderer', renderer], capture_output=True, text=True, timeout=3600)
        files = sorted((keep / name).glob('frame*.png'))
        if r.returncode or not files:
            raise SystemExit(f'SAME {shot}: the render of frame {frame} ({name}) failed\n{(r.stdout + r.stderr)[-1500:]}')
        got[name] = files[-1]
    return got['alone'], got['after']


def same_page(page, t, res='640x360', keep=None):
    keep = Path(keep or tempfile.mkdtemp(prefix='film_same_'))
    r = sp.run(['node', str(HERE / 'capture.mjs'), '--page', str(page), '--res', res, '--same', f'{t}:{keep.as_posix()}'],
               capture_output=True, text=True, cwd=STUDIO)
    if r.returncode or not (keep / 'seek.png').exists():
        raise SystemExit(f'SAME {page}: capture failed\n{(r.stdout + r.stderr)[-1500:]}')
    return keep / 'seek.png', keep / 'play.png'


def same_verdict(a, b):
    if Path(a).read_bytes() == Path(b).read_bytes():
        return {'same': True, 'bytes': 'equal', 'changed': 0.0, 'most': 0}
    share, most = changed(Image.open(a), Image.open(b))
    return {'same': share == 0.0, 'bytes': 'differ', 'changed': round(share, 6), 'most': most}


# ------------------------------------------------------------------ motion numbers
def read_probes(path, loop=None):
    """probes.v1, or a Godot shot's godot.json turned into probes: each moving object and the camera, Godot axes (Y up); an object
    is still while its clip is a standing one"""
    d = json.loads(Path(path).read_text(encoding='utf-8'))
    if d.get('format') == 'probes.v1' or 'probes' in d:
        out = {'fps': d.get('fps', 24), 'loop': bool(d.get('loop')) if loop is None else loop, 'probes': {}}
        for k, v in d['probes'].items():
            out['probes'][k] = {'points': np.asarray(v['points'], float), 'still': v.get('still', [])}
        return out
    fps, frames = d['fps'], d['frames']
    clips = {c['node']: c['keys'] for c in d.get('clip_tracks', [])}
    probes = {}
    for tr in d.get('tracks', []):
        if tr['type'] != 'position_3d' or tr['node'] == '__target':
            continue
        P = np.asarray(tr['values'], float)
        if len(P) < 3:
            continue
        name = 'camera' if tr['node'] == '__camera' else tr['node']
        still, keys = [], clips.get(tr['node'], [])
        for i, (t0, clip) in enumerate(keys):
            t1 = keys[i + 1][0] if i + 1 < len(keys) else frames / fps
            if not any(w in str(clip).lower() for w in LOCOMOTION):
                still.append([float(t0) + 0.3, float(t1)])   # the cross-fade into it may still carry the last step
        probes[name] = {'points': P, 'still': [s for s in still if s[1] > s[0]]}
    moving = {t['node'] for t in d.get('tracks', [])} | set(clips)
    spots = [n['pos'] for n in d.get('nodes', []) if n.get('parent') is None and 'pos' in n and n['name'] in moving]
    spots.append(d.get('camera', {}).get('pos', [0, 0, 0]))
    size = float(max(np.ptp(np.asarray(spots, float), 0).max(), 1.0)) if spots else 1.0
    return {'fps': fps, 'loop': bool(loop), 'probes': probes, 'size': size}


def size_of(probes):
    if not probes:
        return 1.0
    allp = np.concatenate([p['points'][:, :3] if p['points'].shape[1] >= 3 else p['points'] for p in probes.values()])
    return float(max(np.ptp(allp, 0).max(), 1.0)) if len(allp) else 1.0


def motion(d, size=None):
    """{probe: {jumps: [[t, from m/s, to m/s]], slides: [[t0, t1, metres]], seam: {...}}}, and the size used"""
    fps, out = d['fps'], {}
    size = size or d.get('size') or size_of(d['probes'])
    for name, p in d['probes'].items():
        P = p['points']
        v = np.diff(P, axis=0) * fps                    # per frame, between frame i and i+1
        s = np.linalg.norm(v, axis=1)
        moving = s[s > 1e-6]
        usual = float(np.percentile(moving, 90)) if len(moving) else 0.0
        dv = np.linalg.norm(np.diff(v, axis=0), axis=1)
        limit = max(JUMP * usual, FLOOR * size)
        jumps = [[round(float(i + 1) / fps, 3), round(float(s[i]), 3), round(float(s[i + 1]), 3)] for i in np.nonzero(dv > limit)[0]]
        slides = []
        for t0, t1 in p.get('still', []):
            a, b = int(math.ceil(t0 * fps)), min(len(P) - 1, int(t1 * fps))
            if b - a < 2:
                continue
            path = float(np.linalg.norm(np.diff(P[a:b + 1], axis=0), axis=1).sum())
            if path > SLIDE * size:
                slides.append([round(t0, 3), round(t1, 3), round(path, 4)])
        one = {'usual_speed': round(usual, 3), 'jumps': jumps, 'slides': slides}
        if d.get('loop') and len(P) > 3:
            step = np.linalg.norm(np.diff(P, axis=0), axis=1)
            gap = float(np.linalg.norm(P[0] - P[-1]))
            typical = float(np.median(step[step > 1e-9])) if (step > 1e-9).any() else 0.0
            turn = float(np.linalg.norm((P[1] - P[0]) - (P[-1] - P[-2]))) * fps
            one['seam'] = {'gap': round(gap, 4), 'usual_step': round(typical, 4), 'speed_change': round(turn, 3),
                           'bad': bool(gap > SEAM * max(typical, 1e-3 * size) or turn > max(JUMP * usual, FLOOR * size))}
        out[name] = one
    return out, size


FOOT_SLIDE = 0.02   # of the character's height, over one time a foot is down
TOUCH = 0.003       # of the height: a sole this close to the floor touches it. A foot coming down or a low step scuffing past
                    # 1 cm up is not down (clip_check's GROUNDED, 1.2%, counts those as standing)
FADE = 0.3          # after a clip starts, the cross-fade into it (script3d gives 0.25 s) is not measured


def quat_rows(q):
    x, y, z, w = np.asarray(q, float).T
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
                     np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def feet(shot):
    """the feet of every character with a model in a Godot shot (shots/<id>.godot.json), played as the shot plays its clips and
    moved as the shot moves the character: {character: {foot: [[t0, t1, metres along the floor, % of its height]]}} for each time
    a foot is down and moves along the floor more than FOOT_SLIDE of the height. Cross-fades are left out."""
    import clip_check as CC
    shot = Path(shot)
    d = json.loads(shot.read_text(encoding='utf-8'))
    project, fps, frames = shot.parent.parent, d['fps'], d['frames']
    ts = np.arange(frames) / fps
    tracks = {(t['node'], t['type']): np.asarray(t['values'], float) for t in d.get('tracks', [])}
    clips = {c['node']: c['keys'] for c in d.get('clip_tracks', [])}
    out = {}
    for n in d.get('nodes', []):
        glb = (n.get('model') or {}).get('glb')
        if not glb or n['name'] not in clips or not (project / glb).exists():
            continue
        body = CC.Body(project / glb)
        soles = body.feet()
        if not soles:
            continue
        H, anims = body.H, {a.get('name'): a for a in body.doc.get('animations', [])}
        names, loops, keys = n.get('clips', {}), set(n.get('loop_clips', [])), clips[n['name']]
        pos = tracks.get((n['name'], 'position_3d'), np.repeat(np.asarray(n['pos'], float)[None], frames, 0))
        rot = tracks.get((n['name'], 'rotation_3d'), np.repeat(np.asarray(n.get('quat', [0, 0, 0, 1]), float)[None], frames, 0))
        k = float(np.mean(n.get('scale', [1, 1, 1])))
        R = quat_rows(rot)
        sel = np.unique(np.concatenate(list(soles.values())))
        V = np.zeros((frames, len(sel), 3)); low = {}; skip = np.zeros(frames, bool)
        for i, (t0, clip) in enumerate(keys):
            t1 = keys[i + 1][0] if i + 1 < len(keys) else frames / fps
            f = np.nonzero((ts >= t0 - 1e-9) & (ts < t1 - 1e-9))[0]
            if not len(f):
                continue
            skip[f[ts[f] < t0 + FADE]] = t0 > 0
            an = anims.get(names.get(clip, clip)) or anims.get(clip)
            if an is None:
                skip[f] = True; continue
            L = max(float(CC.accessor(body.doc, body.bin, s_['input'])[-1, 0]) for s_ in an['samplers'])
            tau = ts[f] - t0
            tau = np.mod(tau, L) if (clip in loops and L > 0) else np.minimum(tau, L)
            V[f] = body.skin(body.worlds(an, tau), sel)
        idx = {f: np.searchsorted(sel, s_) for f, s_ in soles.items()}
        world = np.einsum('tij,tvj->tvi', R, V * k) + pos[:, None, :]          # Godot: Y up, the floor is X and Z
        for f, ii in idx.items():
            low[f] = world[:, ii, 1].min(1)
        lowest = np.min(list(low.values()), 0)
        # the floor under it, from its own feet: the lowest a foot gets within half a second (a contact clip walks below its
        # node, a soft bed gives way, the ground is not level); a jump leaves the floor where the landings are
        w = max(1, int(0.5 * fps))
        floor = np.array([lowest[max(0, t - w):t + w + 1].min() for t in range(frames)])
        mine = {}
        for f, ii in idx.items():
            down = (low[f] - floor < TOUCH * H * k) & ~skip
            runs, start = [], None
            for t in range(frames):
                if down[t] and start is None:
                    start = t
                if (not down[t] or t == frames - 1) and start is not None:
                    end = t if down[t] else t - 1
                    if end > start:
                        runs.append((start, end))
                    start = None
            bad = []
            for a_, b_ in runs:
                moved = 0.0
                for t in range(a_, b_):
                    y = V[t, ii, 1]; c = ii[y <= y.min() + 0.004 * H]      # the part of the sole that is down
                    m = (world[t + 1, c] - world[t, c]).mean(0)
                    moved += math.hypot(m[0], m[2])
                if moved > FOOT_SLIDE * H * k:
                    bad.append([round(a_ / fps, 3), round(b_ / fps, 3), round(moved, 4), round(float(100 * moved / (H * k)), 1)])
            mine[f] = bad
        out[n['name']] = mine
    return out


def seam(video, samples=12):
    """(last-to-first picture change, the usual change between neighbouring frames) as shares of pixels"""
    import review as RV
    info = RV.probe(video)
    fps, d = float(info.get('fps') or 24), float(info.get('duration_s') or 0)
    first, last = frame_at(video, 0.0, 480), frame_at(video, max(0.0, d - 1.0 / fps), 480)
    steps = []
    for k in range(samples):
        t = d * (k + 0.5) / samples
        steps.append(changed(frame_at(video, t, 480), frame_at(video, t + 1.0 / fps, 480))[0])
    return changed(last, first)[0], float(np.median(steps))


def sound(path):
    import mix as MX
    I, TP = MX.measure(path)
    want = MX.TARGET
    return {'loudness_lufs': I, 'true_peak_dbtp': TP, 'target_lufs': want['I'], 'target_peak_dbtp': want['TP'],
            'ok': abs(I - want['I']) <= 1.0 and TP <= want['TP'] + 0.5}


# ------------------------------------------------------------------ qc: a finished film, frame by frame
def frames_of(video, width=QC_WIDTH):
    """every frame of a video as an (n, h, w, 3) uint8 array, at `width` pixels wide, and its frame rate"""
    import review as RV
    info = RV.probe(video)
    w = width; h = int(round(info['height'] * width / info['width'] / 2)) * 2
    r = sp.run([RV.FFMPEG, '-v', 'error', '-i', str(video), '-vf', f'scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
               capture_output=True, timeout=3600)
    a = np.frombuffer(r.stdout, np.uint8)
    return a.reshape(-1, h, w, 3), float(info.get('fps') or 24)


def hsv(a):
    """hue in degrees, saturation 0..1, value 0..1 of an (..., 3) uint8 array"""
    x = a.astype(np.float64) / 255.0
    mx, mn = x.max(-1), x.min(-1)
    d = mx - mn
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    hue = np.where(mx == r, (g - b) / (d + 1e-9) % 6, np.where(mx == g, (b - r) / (d + 1e-9) + 2, (r - g) / (d + 1e-9) + 4)) * 60
    return hue, np.where(mx > 0, d / (mx + 1e-9), 0), mx


def mean_hue(hue, sat, where):
    """the average hue (degrees) of the coloured pixels in `where`, or None"""
    pick = where & (sat > 0.15)
    if pick.sum() < 4:
        return None
    a = np.radians(hue[pick])
    return round(float(np.degrees(np.arctan2(np.sin(a).mean(), np.cos(a).mean())) % 360), 1)


def qc(video, cuts=(), twos=False, mask=None, keys=12):
    fr, fps = frames_of(video)
    n = len(fr)
    f = fr.astype(np.int16)
    luma = (fr[..., 0] * 0.299 + fr[..., 1] * 0.587 + fr[..., 2] * 0.114)
    bright = luma.mean((1, 2))
    step = np.abs(np.diff(f, axis=0)).mean((1, 2, 3)) if n > 1 else np.zeros(0)       # step[i]: frame i to i + 1
    cut_frames = {int(round(c * fps)) for c in cuts}
    near_cut = lambda i: any(abs(i - c) <= 1 for c in cut_frames)                    # noqa: E731
    moving = float(np.median(step[step > STILL_STEP])) if (step > STILL_STEP).any() else 0.0
    out = {'frames': n, 'fps': fps, 'blank': [], 'stutters': [], 'jumps': [], 'usual_step': round(moving, 2)}
    for i in range(n):
        if luma[i].std() < 2.0 and (bright[i] < 8 or bright[i] > 247):
            out['blank'].append(round(i / fps, 3))
    held = 2 if twos else 1                     # how many still steps in a row a held pose may take (twos: 1 step = 2 frames)
    big = 0.5 * moving
    i = 0
    while i < len(step):
        if step[i] <= STILL_STEP:
            j = i
            while j + 1 < len(step) and step[j + 1] <= STILL_STEP:
                j += 1
            run = j - i + 1                         # still steps in a row: frames i .. j + 1 are the same
            before = step[i - 1] if i > 0 else 0.0
            after = step[j + 1] if j + 1 < len(step) else 0.0
            if moving > 0 and before > big and after > big and run >= held and not (twos and run == 1):
                out['stutters'].append(round((i + 1) / fps, 3))
            i = j + 1
        else:
            i += 1
    for i in range(1, n):
        if abs(bright[i] - bright[i - 1]) > BRIGHT_JUMP and not near_cut(i):
            out['jumps'].append({'t': round(i / fps, 3), 'from': round(float(bright[i - 1]), 1), 'to': round(float(bright[i]), 1)})
    mk = frames_of(mask)[0] if mask else None
    out['keys'] = []
    for k in range(keys):
        i = min(n - 1, int((k + 0.5) * n / keys))
        hue, sat, _ = hsv(fr[i])
        key = {'t': round(i / fps, 2), 'brightness': round(float(bright[i]), 1), 'saturation': round(float(sat.mean()), 3)}
        if mk is not None and i < len(mk):
            key['character_hue'] = mean_hue(hue, sat, mk[i].mean(-1) > 128)
        out['keys'].append((key, i))
    out['ok'] = not (out['blank'] or out['stutters'] or out['jumps'])
    return out, fr


def qc_sheet(video, keys, cols=4, width=320):
    tiles = []
    for key, _i in keys:
        im = frame_at(video, key['t'] + 1e-3, width)
        text = f"{key['t']:.2f} s  Y {key['brightness']:.0f}  S {key['saturation']:.2f}" + \
            (f"  hue {key['character_hue']}" if key.get('character_hue') is not None else '')
        tiles.append((text, im))
    return sheet(tiles, cols)


# ------------------------------------------------------------------ the command line
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('stills'); a.add_argument('video'); a.add_argument('--n', type=int, default=6); a.add_argument('--width', type=int, default=480)
    a.add_argument('--out', required=True)
    a = sub.add_parser('side'); a.add_argument('before'); a.add_argument('after'); a.add_argument('--t', default=None); a.add_argument('--width', type=int, default=640)
    a.add_argument('--out', required=True)
    a = sub.add_parser('same'); a.add_argument('kind', choices=['godot', 'page']); a.add_argument('where'); a.add_argument('shot', nargs='?')
    a.add_argument('--frame', type=int); a.add_argument('--t', type=float); a.add_argument('--lead', type=int, default=24)
    a.add_argument('--res', default=None); a.add_argument('--keep', default=None)
    a = sub.add_parser('motion'); a.add_argument('probes'); a.add_argument('--loop', action='store_true', default=None); a.add_argument('--json')
    a = sub.add_parser('seam'); a.add_argument('video')
    a = sub.add_parser('sound'); a.add_argument('file')
    a = sub.add_parser('qc'); a.add_argument('video'); a.add_argument('--cuts', default=''); a.add_argument('--twos', action='store_true')
    a.add_argument('--mask'); a.add_argument('--keys', type=int, default=12); a.add_argument('--sheet'); a.add_argument('--json')
    a = ap.parse_args(argv)
    if a.cmd == 'stills':
        im = sheet([(f'{t:.2f} s', p) for t, p in stills(a.video, a.n, a.width)])
        im.save(a.out); print(f'STILLS {a.n} -> {a.out}')
    elif a.cmd == 'side':
        times = [float(x) for x in a.t.split(',')] if a.t else [0.0]
        im, facts = side(a.before, a.after, times, a.width)
        if im is not None:
            im.save(a.out)
        for f in facts:
            print('SIDE ' + json.dumps(f))
        print(f'SIDE -> {a.out}')
    elif a.cmd == 'same':
        if a.kind == 'godot':
            if a.shot is None or a.frame is None:
                ap.error('same godot PROJECT SHOT --frame N')
            x, y = same_godot(a.where, a.shot, a.frame, a.lead, a.res or '480x270', a.keep)
            what = f'{a.shot} frame {a.frame}, alone and after {a.lead} frames'
        else:
            if a.t is None:
                ap.error('same page PAGE --t T')
            x, y = same_page(a.where, a.t, a.res or '640x360', a.keep)
            what = f'{a.where} at {a.t} s, seeked and played'
        v = same_verdict(x, y)
        print(('SAME ' if v['same'] else 'DIFFERENT ') + what + ': ' + json.dumps(v) + f'; pictures {x} {y}')
        return 0 if v['same'] else 1
    elif a.cmd == 'motion':
        d = read_probes(a.probes, a.loop)
        got, size = motion(d)
        for k, v in got.items():
            bits = [f'usual {v["usual_speed"]} a second']
            bits.append(f'{len(v["jumps"])} speed jumps' + (f' at {[j[0] for j in v["jumps"][:6]]} s' if v['jumps'] else ''))
            bits.append(f'{len(v["slides"])} slides' + (f' {v["slides"][:3]}' if v['slides'] else ''))
            if 'seam' in v:
                bits.append(('BAD ' if v['seam']['bad'] else '') + f'seam gap {v["seam"]["gap"]}, usual step {v["seam"]["usual_step"]}')
            print(f'MOTION {k}: ' + ', '.join(bits))
        print(f'MOTION size {size:.3g}, {d["fps"]} fps, {len(got)} probes')
        if a.probes.endswith('.godot.json'):
            got = {'probes': got, 'feet': feet(a.probes)}
            for who, fs in got['feet'].items():
                print(f'FEET {who}: ' + ', '.join(f'{f} slides {len(v)} times' + (f' {v[:3]}' if v else '') for f, v in fs.items()))
        if a.json:
            Path(a.json).write_text(json.dumps({'size': size, **(got if 'feet' in got else {'probes': got})}, indent=1), encoding='utf-8')
    elif a.cmd == 'seam':
        s, usual = seam(a.video)
        print(f'SEAM last to first {100 * s:.2f}% of the picture changed, usual step {100 * usual:.2f}%' + (' BAD' if s > SEAM * max(usual, 0.002) else ''))
    elif a.cmd == 'qc':
        cuts = [float(x) for x in a.cuts.split(',') if x.strip()]
        got, _ = qc(a.video, cuts, a.twos, a.mask, a.keys)
        print(f"QC {got['frames']} frames at {got['fps']:g} fps, usual step {got['usual_step']}")
        print(f"QC blank frames: {len(got['blank'])}" + (f" at {got['blank'][:8]} s" if got['blank'] else ''))
        print(f"QC stutters (a frame repeated while the rest moves): {len(got['stutters'])}" + (f" at {got['stutters'][:8]} s" if got['stutters'] else ''))
        print(f"QC brightness jumps away from a cut: {len(got['jumps'])}" + (f" {got['jumps'][:4]}" if got['jumps'] else ''))
        for key, _i in got['keys']:
            print('QC key ' + json.dumps(key))
        if a.sheet:
            qc_sheet(a.video, got['keys']).save(a.sheet); print(f'QC sheet -> {a.sheet}')
        if a.json:
            Path(a.json).write_text(json.dumps({**got, 'keys': [k for k, _ in got['keys']]}, indent=1), encoding='utf-8')
        print('QC ok' if got['ok'] else 'QC BAD')
        return 0 if got['ok'] else 1
    elif a.cmd == 'sound':
        v = sound(a.file)
        print(('SOUND ok ' if v['ok'] else 'SOUND off ') + json.dumps(v))
        return 0 if v['ok'] else 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
