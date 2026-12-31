"""One character through the whole chain of tools, as one shot (batch 81; docs/TOOL_CHAIN.md).

    python -I tools/chain3d.py shot PERSON.glb --layout LAYOUT.json --out DIR [--as THING] [--seconds 10] [--walk-m 4]
                               [--off material3d,detail3d,anim3d,film,check] [--returned RDIR | --standin] [--res 960x540]

PERSON.glb is a person built by sheet3d (the models step's out/models/<id>.glb, or work/models/<id>/rigged.glb). The steps, in
the order the tools need each other:

  1 parts       asset_parts.py: the model's parts, face shapes and clips (parts.json); at the end the same list of the shot's
                model, and a sentence for each part or clip the chain lost
  2 material3d  material3d.py layout: a texture layout for every part, its colours in a picture
  3 detail3d    detail3d.py views of the laid model (face, hands, shirt, trousers, shoes), each with request.txt for an image model;
                then apply with the returned pictures (--returned: <view>.png each). No image model runs here: --standin draws
                stand-ins (fine stripes fixed on the body, so the maps show where detail went); without either the step stops
                after the views and the model goes on without fine detail (it waits for the pictures)
  4 anim3d      anim3d.py check, --fix of what is safe, and our clips (rig_clips.py; the kit hands' fist of batch 80)
  5 scene       scene_builder.py dress: the layout's person (its subject, or --as) is this model; the shot is SECONDS long:
                the person walks WALK metres towards the camera at the slow walk's own speed and stops where the layout puts
                it, then stands; the camera follows it with the layout's shot words
  6 film        Godot draws the shot (previz2godot/render.py, the outdoor look), ffmpeg joins the frames (shot.mp4)
  7 check       shot_check.py on the film: its findings as they are (check/shot_check.html, .json, .png)

Every step keeps its result in DIR/<n>_<step>/ with key.json: a fingerprint of what went in (the files' bytes, the options, the source
of the tools it runs and of this file). A step whose fingerprint has not changed is not run again; a change runs that step and the ones after
it. --off STEP leaves a step out: its input goes on unchanged (parts and check only read, so leaving them out changes nothing
else). Nothing here is called by the films of script3d.py: without this command every film stays as it was.

What was already joined before this file (batch 81 looked first): material3d -> detail3d (apply reads material3d's layout), and
asset_parts -> the desk's Parts page. What this file joins: the rest, and two things the tools did not do alone: a person from
sheet3d faces +X, so its turn in the shot is the layout's turn minus 90 degrees (scene_builder stands props and shelf people as
they are), and the person's box is as high as the model, so the clips' steps are not scaled.
"""
import argparse, hashlib, json, math, shutil, subprocess as sp, sys, time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))

STEPS = ('parts', 'material3d', 'detail3d', 'anim3d', 'scene', 'film', 'check')
SOURCES = {'parts': ['asset_parts.py'], 'material3d': ['material3d.py'], 'detail3d': ['detail3d.py', 'material3d.py'],
           'anim3d': ['anim3d.py', 'rig_clips.py', 'kit_fist.py'], 'scene': ['scene_builder.py'],
           'film': ['previz2godot/render.py', 'previz2godot/previz2godot.py'], 'check': ['shot_check.py']}
STANDIN_PERIOD = 0.004       # metres between the stand-in's fine stripes
FPS = 24


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def fingerprint(step, files, options):
    """what went into a step: the bytes of its input files, its options and the source of the tools it runs"""
    d = {'step': step, 'files': {Path(f).name: sha(f) for f in files}, 'options': options,
         'tools': {s: sha(HERE / s) for s in SOURCES[step] + ['chain3d.py']}}
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest(), d


class Chain:
    def __init__(self, out, off=(), log=print):
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.off = set(off)
        self.log = log
        self.ran, self.kept, self.hand = [], [], []      # steps run, steps whose result was kept, steps that need a hand

    def folder(self, step):
        return self.out / f'{STEPS.index(step) + 1}_{step}'

    def run(self, step, files, options, make, result):
        """make(folder) runs the step; `result` is the file it leaves in the folder. Returns that file's path, kept when the
        fingerprint is the one of the last run"""
        f = self.folder(step)
        key, info = fingerprint(step, files, options)
        kf = f / 'key.json'
        res = f / result
        if res.exists() and kf.exists() and json.loads(kf.read_text(encoding='utf-8')).get('key') == key:
            self.kept.append(step)
            self.log(f'CHAIN {step}: kept (nothing that goes in has changed)')
            return res
        if f.exists():
            shutil.rmtree(f)
        f.mkdir(parents=True)
        t0 = time.time()
        make(f)
        if not res.exists():
            raise SystemExit(f'CHAIN {step}: made no {result}')
        kf.write_text(json.dumps(dict(info, key=key, seconds=round(time.time() - t0, 1)), indent=1), encoding='utf-8')
        self.ran.append(step)
        self.log(f'CHAIN {step}: done in {time.time() - t0:.1f} s')
        return res


# ---------------------------------------------------------------- the steps

def parts_of(path):
    import asset_parts as AP
    return AP.info(path)


def standin_detail(view):
    """a returned picture drawn by us in place of an image model's: the close-up with fine light and dark stripes fixed on the
    body (STANDIN_PERIOD apart in height), so it passes the check and the maps show where the detail went"""
    from PIL import Image
    cam = json.loads((view / 'camera.json').read_text(encoding='utf-8'))
    dep = np.load(view / 'depth.npy')
    img = np.asarray(Image.open(view / 'colour.png').convert('RGB')).astype(np.float32)
    h, w = dep.shape
    t = 18.0 / cam['lens_mm']
    ys, xs = np.mgrid[0:h, 0:w] + 0.5
    d = np.nan_to_num(dep, nan=1.0)
    pc = np.stack([(2 * xs / w - 1) * t * d, (1 - 2 * ys / h) * t * w / h * d, -d], -1)
    v = np.asarray(cam['view'])
    wp = (pc - v[:3, 3]) @ v[:3, :3]
    mod = 1 + 0.12 * np.sin(2 * np.pi * wp[..., 1] / STANDIN_PERIOD)
    out = np.where(np.isfinite(dep)[..., None], np.clip(img * mod[..., None], 0, 255), img)
    return Image.fromarray(out.astype(np.uint8))


def turn_xy(deg, v):
    a = math.radians(deg)
    return np.array([math.cos(a) * v[0] - math.sin(a) * v[1], math.sin(a) * v[0] + math.cos(a) * v[1]])


def walk_speed(glb, clip):
    from layers import read_glb
    doc, _ = read_glb(glb)
    return float(((doc.get('extras') or {}).get('clips') or {}).get('walk_speeds_mps', {}).get(clip, 0.0))


def make_scene(folder, person, layout_path, who, seconds, walk_m, res, log):
    """the layout dressed with this person, made into a shot of `seconds` (scene_builder.dress, then the walk and the camera)"""
    import scene_builder as SB
    import script3d as S3
    lay = json.loads(Path(layout_path).read_text(encoding='utf-8'))
    who = who or lay.get('subject')
    t = next((x for x in lay['things'] if x['name'] == who), None)
    if t is None:
        raise SystemExit(f'the layout has no thing called {who!r}')
    lo, hi = SB.glb_box(person)
    # the box as high as the model, so the clips' steps are not scaled; turned by -90 degrees, the model's depth (its x) lies
    # along the layout's y and its width (its z) across
    t['size_m'] = [round(float(hi[2] - lo[2]), 3), round(float(hi[0] - lo[0]), 3), round(float(hi[1] - lo[1]), 3)]
    for k in ('shelf', 'prop'):
        t.pop(k, None)
    t['glb'] = str(Path(person).resolve())
    lay['subject'] = who
    lp = folder / 'layout.json'
    lp.write_text(json.dumps(lay, indent=1), encoding='utf-8')
    project = folder / 'godot'
    SB.dress(lp, project, log=log)
    spec_path = project / 'layouts' / f"layout_{lay.get('place', 'place')}_dressed.shotspec.json"
    spec = json.loads(spec_path.read_text(encoding='utf-8'))
    L = SB.Layout.load(lp)
    obj = next(o for o in spec['objects'] if o['name'] == who)
    off = obj['meta']['offset']
    turn = float(t.get('turn_deg', 0.0)) - 90.0            # sheet3d's people face +X; the layout's 0 faces the camera (-y)
    end = np.array(L.boxes[who]['mid'][:2], float)
    z0 = float(L.boxes[who]['mid'][2] - L.boxes[who]['half'][2])
    front = turn_xy(float(t.get('turn_deg', 0.0)), [0.0, -1.0])     # the way it faces, in the layout
    speed = walk_speed(person, 'walk_slow') or 0.8
    walk_s = min(walk_m / speed, max(0.0, seconds - 3.0))
    start = end - front * speed * walk_s

    def pivot(p):
        q = p - turn_xy(turn, off[:2])
        return [round(float(q[0]), 4), round(float(q[1]), 4), round(z0 - off[2], 4)]
    obj['pos'], obj['rot'] = pivot(start), [0, 0, turn]
    obj['shapes'][0]['at'] = [round(off[0], 5), round(off[1], 5), round(off[2] + t['size_m'][2] / 2, 5)]
    obj['shapes'][0]['size'] = [t['size_m'][2] * 0.3, t['size_m'][2] * 0.3, t['size_m'][2]]   # the stand-in: a box round the body, turned with it
    obj['clips'] = {'walk_slow': 'walk_slow', 'idle': 'idle'}
    obj['loop_clips'] = ['walk_slow', 'idle']
    obj['xfade'] = 0.3
    stop = round(walk_s, 3)
    spec['tracks'] = [{'object': who, 'prop': 'pos', 'keys': [[0.0, pivot(start), 'linear'], [stop, pivot(end), 'linear'],
                                                               [float(seconds), pivot(end), 'linear']]},
                      {'object': who, 'prop': 'clip', 'keys': [[0.0, 'walk_slow' if stop > 0 else 'idle'], [stop, 'idle']]}]

    class Flat:
        def at(self, x, y):
            return 0.0
    cam = dict(lay.get('shot') or {'shot': 'medium'})
    cam.setdefault('push', 0.0)
    cam.setdefault('on', [who])
    sub = {'id': who, 'height': float(t['size_m'][2]),
           'keys': [[0.0, [float(start[0]), float(start[1]), z0]], [stop, [float(end[0]), float(end[1]), z0]],
                    [float(seconds), [float(end[0]), float(end[1]), z0]]]}
    spec['camera']['keys'] = S3.camera_keys({'camera': cam}, [sub], Flat(), float(seconds), 0.0, float(seconds))
    spec['duration_s'] = float(seconds)
    spec['fps'] = FPS
    spec['id'] = 'chain_shot'
    out = project / 'layouts' / 'chain_shot.shotspec.json'
    out.write_text(json.dumps(spec, indent=1), encoding='utf-8')
    r = sp.run([sys.executable, '-I', str(HERE / 'previz2godot' / 'previz2godot.py'), str(out), '--project', str(project), '--models'],
               capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'previz2godot stopped: {(r.stdout + r.stderr)[-600:]}')
    shutil.copyfile(out, folder / 'shot.shotspec.json')
    log(f'SCENE {who} walks {np.linalg.norm(end - start):.2f} m at {speed:.2f} m/s for {stop:.1f} s, then stands; {seconds} s in all')


def make_film(folder, project, res, log):
    from paths import P
    tmp = folder / 'frames'
    r = sp.run([sys.executable, '-I', str(HERE / 'previz2godot' / 'render.py'), '--project', str(project), '--shot', 'chain_shot',
                '--look', 'outdoor', '--res', res, '--out', str(tmp), '--name', 'f'], capture_output=True, text=True)
    frames = sorted((tmp / 'f').glob('frame*.png'))
    if r.returncode or not frames:
        raise SystemExit(f'Godot drew no frames: {(r.stdout + r.stderr)[-800:]}')
    ff = P('FFMPEG', shutil.which('ffmpeg') or 'ffmpeg')
    lst = folder / 'frames.txt'
    lst.write_text(''.join(f"file '{p.as_posix()}'\nduration {1 / FPS:.6f}\n" for p in frames), encoding='utf-8')
    r = sp.run([ff, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-r', str(FPS), '-c:v', 'libx264',
                '-pix_fmt', 'yuv420p', '-crf', '20', str(folder / 'shot.mp4')], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'ffmpeg stopped: {r.stderr[-400:]}')
    shutil.rmtree(tmp, ignore_errors=True)                 # the film holds them
    lst.unlink()
    log(f'FILM {len(frames)} frames -> {folder / "shot.mp4"}')


def shot(person, layout, out, who=None, seconds=10.0, walk_m=4.0, off=(), returned=None, standin=False, res='960x540', log=print):
    """the whole chain; returns a summary dict (also written to OUT/chain.json)"""
    import material3d as M3
    import detail3d as D3
    import anim3d as A3
    ch = Chain(out, off, log)
    person = Path(person).resolve()
    summary = {'person': person.name, 'layout': Path(layout).name, 'off': sorted(ch.off), 'steps': {}}
    before = parts_of(person)
    if 'parts' not in ch.off:
        def mk(f):
            (f / 'parts.json').write_text(json.dumps(before, indent=1), encoding='utf-8')
        ch.run('parts', [person], {}, mk, 'parts.json')
        log(f"PARTS {len(before.get('parts', []))} parts, {len(before.get('shapes', []))} face shapes, {len(before.get('clips', []))} clips")
    cur = person
    if 'material3d' not in ch.off:
        cur = ch.run('material3d', [cur], {'density': 1024}, lambda f: M3.layout(cur, f / 'laid.glb', log=log), 'laid.glb')
    if 'detail3d' not in ch.off:
        if 'material3d' in ch.off:
            log('CHAIN detail3d: left out, it needs material3d\'s layout (material3d is off)')
        else:
            rets = sorted(Path(returned).glob('*.png')) if returned else []
            opts = {'standin': bool(standin), 'returned': {p.name: sha(p) for p in rets}}
            laid = cur

            def mk(f):
                D3.views(laid, f / 'views', log=log)
                vds = sorted(p for p in (f / 'views').iterdir() if (p / 'camera.json').exists())
                pics = {p.stem: p for p in rets}
                if standin:
                    (f / 'standin').mkdir()
                    for v in vds:
                        standin_detail(v).save(f / 'standin' / f'{v.name}.png')
                        pics[v.name] = f / 'standin' / f'{v.name}.png'
                if pics:
                    D3.apply(laid, vds, pics, f / 'detailed.glb', log=log)
                else:
                    shutil.copyfile(laid, f / 'detailed.glb')
                    (f / 'WAITING.txt').write_text('No returned pictures: each views/<part>/request.txt asks an image model for finer '
                                                   'detail. Put the pictures in a folder as <view>.png and run again with --returned.\n',
                                                   encoding='utf-8')
            cur = ch.run('detail3d', [cur], opts, mk, 'detailed.glb')
            if (ch.folder('detail3d') / 'WAITING.txt').exists():
                ch.hand.append('detail3d: the close-ups wait for an image model\'s pictures (request.txt in each view)')
            elif standin:
                ch.hand.append('detail3d: the close-ups are our drawn stand-ins, not an image model\'s pictures')
    if 'anim3d' not in ch.off:
        src = cur

        def mk(f):
            probs, mended = A3.check(src, fix_out=f / 'fixed.glb', log=log)
            (f / 'check.json').write_text(json.dumps({'problems': probs, 'mended': mended}, indent=1), encoding='utf-8')
            if not mended:
                (f / 'fixed.glb').unlink()                 # nothing to mend: the clips go on the model as it came
            if A3.clips(f / 'fixed.glb' if mended else src, f / 'animated.glb', log=log):
                raise SystemExit('CHAIN anim3d: rig_clips.py added no clips')
        cur = ch.run('anim3d', [cur], {}, mk, 'animated.glb')
        c = json.loads((ch.folder('anim3d') / 'check.json').read_text(encoding='utf-8'))
        summary['anim3d'] = c
    model = cur
    if 'scene' in ch.off:
        log('CHAIN scene: left out; no shot')
    else:
        spec = ch.run('scene', [model, layout], {'as': who, 'seconds': seconds, 'walk_m': walk_m},
                      lambda f: make_scene(f, model, layout, who, seconds, walk_m, res, log), 'shot.shotspec.json')
        project = ch.folder('scene') / 'godot'
        film = None
        if 'film' not in ch.off:
            film = ch.run('film', [spec, model], {'res': res}, lambda f: make_film(f, project, res, log), 'shot.mp4')
        if 'check' not in ch.off and film:
            import shot_check as SC
            sj = json.loads(spec.read_text(encoding='utf-8'))
            subj = sj['objects'] and [o['name'] for o in sj['objects'] if o.get('group') == 'lead']
            shot_words = (json.loads(Path(layout).read_text(encoding='utf-8')).get('shot') or {}).get('shot')

            def mk(f):
                r = SC.check_shot(spec, film, subjects=subj, shot_type=shot_words)
                s = SC.report([r], lambda s_, i: (film, i), f, r['id'])
                (f / 'summary.json').write_text(json.dumps(s, indent=1, default=str), encoding='utf-8')
            ch.run('check', [film, spec], {'shot': shot_words}, mk, 'summary.json')
            res_ = json.loads((ch.folder('check') / 'shot_check.json').read_text(encoding='utf-8'))
            summary['check'] = res_
    after = parts_of(model)
    lost = [f'the part {p} is gone' for p in before.get('parts', []) if p not in after.get('parts', [])] + \
           [f'the face shape {p} is gone' for p in before.get('shapes', []) if p not in after.get('shapes', [])] + \
           [f'the clip {p} is gone' for p in before.get('clips', []) if p not in after.get('clips', [])]
    for x in lost:
        log(f'PARTS {x}')
    summary.update(ran=ch.ran, kept=ch.kept, hand=ch.hand, lost=lost, model=str(model))
    (Path(out) / 'chain.json').write_text(json.dumps(summary, indent=1, default=str), encoding='utf-8')
    log(f"CHAIN ran {', '.join(ch.ran) or 'nothing'}; kept {', '.join(ch.kept) or 'nothing'}"
        + (f"; left out {', '.join(sorted(ch.off))}" if ch.off else '') + ''.join(f'\nCHAIN needs a hand: {h}' for h in ch.hand))
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('shot')
    s.add_argument('person'); s.add_argument('--layout', required=True); s.add_argument('--out', required=True)
    s.add_argument('--as', dest='who'); s.add_argument('--seconds', type=float, default=10.0); s.add_argument('--walk-m', type=float, default=4.0)
    s.add_argument('--off', default='', help='steps to leave out: ' + ', '.join(STEPS))
    s.add_argument('--returned', help='the image model\'s pictures for detail3d, <view>.png each')
    s.add_argument('--standin', action='store_true', help='detail3d with our drawn stand-in pictures (no image model)')
    s.add_argument('--res', default='960x540')
    a = ap.parse_args(argv)
    off = [x for x in a.off.split(',') if x]
    bad = [x for x in off if x not in STEPS]
    if bad:
        ap.error(f'no step {", ".join(bad)}; the steps are {", ".join(STEPS)}')
    s = shot(a.person, a.layout, a.out, a.who, a.seconds, a.walk_m, off, a.returned, a.standin, a.res)
    return 0 if (s.get('check') or {}).get('ok', True) else 1


if __name__ == '__main__':
    sys.exit(main())
