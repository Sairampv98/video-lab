"""A made-up head that we know exactly, filmed the way face-3d-skill's recording guide asks: once around the calm face, then 14 faces into the lens.

    FACE3D=<face-3d-skill clone>  ~/.cache/face-3d/venv/bin/python -I face_testhead.py OUT_DIR [--seconds-orbit 48] [--only stills]
    TESTHEAD_GNM=gnm_head.npz  ...                 the same films of our GNM head (written by gnm_testhead.py)

Writes OUT_DIR/orbit.mp4, OUT_DIR/moods.mp4, OUT_DIR/truth.npz (rest points in cm, every mood's offsets, the cameras).

Why not our GNM head: its models come only from huggingface.co, which this cloud computer may not reach (28 Dec 2026).
So the head is ICT's generic head (MIT, fetched by the skill's own setup) with a random identity of our own seed, PLUS a warp of our own
that no ICT identity can make (longer nose, wider jaw, a bump on the forehead, ears further out). The skill fits ICT shapes, so the part
of the warp it cannot reach shows how far it really measures and how far it only falls back on its model.
Skin, hair, lips, brows and iris are painted procedurally here, from the rest-pose position, so they stick to the skin when it moves.
Only the skill's compiled rasteriser and camera formula are used (imported from the clone, nothing copied).
"""
import argparse, importlib, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np

SKILL = os.environ.get('FACE3D', os.path.expanduser('~/.claude/skills/face-3d'))
sys.path.insert(0, os.path.join(SKILL, 'scripts', 'lib'))
_core = importlib.import_module('core')          # the skill's own camera model and rasteriser, from its clone (FACE3D)
_proj = importlib.import_module('project')
project, raster, tris, normals = _core.project, _core.raster, _core.tris, _core.normals
CACHE, EYE_L, EYE_R, GUMS, TEETH_UP, TEETH_LO, NSKIN = (getattr(_proj, k) for k in 'CACHE EYE_L EYE_R GUMS TEETH_UP TEETH_LO NSKIN'.split())

W, H, F = 1080, 1920, 1500.0
FPS = 30
# The faces of the recording guide, as ICT expression weights. Names without _L/_R mean both sides.
FACES = [
    ('calm', {}),
    ('smile', dict(mouthSmile=.6, cheekSquint=.25, mouthClose=.1)),
    ('happy', dict(mouthSmile=1, jawOpen=.18, mouthUpperUp=.55, mouthLowerDown=.35, cheekSquint=.6, eyeSquint=.3)),
    ('shut', dict(eyeBlink=1)),
    ('laugh', dict(mouthSmile=.9, jawOpen=.55, mouthUpperUp=.35, cheekSquint=.7, eyeSquint=.5)),
    ('sad', dict(mouthFrown=.85, browInnerUp=.75, mouthShrugLower=.35)),
    ('angry', dict(browDown=.95, noseSneer=.45, mouthPress=.55, eyeSquint=.3)),
    ('surprised', dict(browInnerUp=.9, browOuterUp=.9, eyeWide=.8, jawOpen=.55)),
    ('worried', dict(browInnerUp=.85, mouthStretch=.35, mouthFrown=.25)),
    ('skeptical', dict(browOuterUp_L=.95, browInnerUp_L=.45)),
    ('wink', dict(eyeBlink_L=1, cheekSquint_L=.45, mouthSmile_L=.3)),
    ('kiss', dict(mouthPucker=.95, mouthFunnel=.3)),
    ('sleepy', dict(eyeBlink=.55, browDown=.15)),
    ('open', dict(jawOpen=1, mouthStretch=.3)),
]
LIGHT = np.array([.25, .45, .86])


def rng_noise(X, freqs, seed):
    """a smooth random pattern in space: sums of plane waves, one band per frequency (waves per cm)"""
    rng = np.random.default_rng(seed)
    out = []
    for f in freqs:
        o = np.zeros(len(X))
        for _ in range(10):
            d = rng.normal(size=3)
            o += np.sin(X @ (d / np.linalg.norm(d) * 2 * np.pi * f) + rng.uniform(0, 6.3))
        out.append(o / 10 ** .5)
    return out


def head(ict, seed=21):
    """rest points (cm) of the made-up head, and the part of it that is our own warp"""
    g = ict['v'].astype(float)
    a = np.random.default_rng(seed).normal(0, .6, 100) * np.linspace(1, .35, 100)
    V = g + np.einsum('k,kvc->vc', a, ict['I'].astype(float))
    lm = V[ict['lm']]                       # 68 landmark vertices of ICT, iBUG order
    tip = lm[30]
    warp = np.zeros_like(V)
    near = np.exp(-((V - tip) ** 2).sum(1) / (2 * 1.1 ** 2))
    warp[:, 2] += .32 * near                 # nose tip 3.2 mm further out
    warp[:, 1] -= .18 * near                 # and 1.8 mm lower
    chin_y = lm[8][1]
    jaw = np.clip((lm[33][1] - V[:, 1]) / (lm[33][1] - chin_y), 0, 1) * (V[:, 2] > -4)
    warp[:, 0] += .045 * V[:, 0] * jaw ** 1.5     # jaw up to 4.5 % wider
    bump = np.array([2.2, 7.8, 0]) + np.array([0, 0, 1]) * 0
    fore = V[np.argmin(((V[:NSKIN] - (lm[24] + [0, 2.5, 0])) ** 2).sum(1))]
    warp += np.exp(-((V - fore) ** 2).sum(1) / (2 * 1.6 ** 2))[:, None] * .22 * np.array([0, 0, 1])   # 2.2 mm bump over the left brow
    ear = (np.abs(V[:, 0]) > 6.5) & (V[:, 2] < 2) & (V[:, 1] > -3) & (V[:, 1] < 5)
    warp[ear, 0] += .25 * np.sign(V[ear, 0])                                                        # ears 2.5 mm further out
    keep = np.zeros(len(V), bool)
    keep[:NSKIN] = True                       # only the outer skin is warped; eyes, teeth and mouth stay where ICT puts them
    warp[~keep] = 0
    return a, V + warp, warp


def moods(ict):
    """offsets (cm) of every face of the guide"""
    ex = [str(x) for x in ict['ex']]
    E = ict['E'].astype(float)
    out = {}
    for name, recipe in FACES:
        D = np.zeros_like(E[0])
        for n, w in recipe.items():
            D += w * (E[ex.index(n)] if n in ex else E[ex.index(n + '_L')] + E[ex.index(n + '_R')])
        out[name] = D
    return out


def paint(ict, V):
    """linear albedo of every vertex, and which vertices are hair"""
    g = ict['v']
    n = len(V)
    i = np.arange(n)
    col = np.tile([.46, .27, .19], (n, 1))
    lm = V[ict['lm']]
    hair = (g[:, 1] > 8.4 - .22 * np.clip(g[:, 2], 0, 9)) | (g[:, 2] < -2.0)
    hair &= (g[:, 1] > -3.5) & (i < NSKIN)
    hair &= ~((np.abs(g[:, 0]) > 6.6) & (g[:, 1] < 4.2) & (g[:, 2] > -3.2))
    hair &= ~((g[:, 2] > 5) & (g[:, 1] < 8.2))
    col[hair] = [.045, .03, .02]
    for k in (range(17, 22), range(22, 27)):            # brows along the landmark lines
        line = np.concatenate([np.linspace(lm[a], lm[b], 6) for a, b in zip(list(k)[:-1], list(k)[1:])])
        d = np.min(np.linalg.norm(V[:NSKIN, None] - line[None], axis=2), 1)
        col[:NSKIN][d < .35] = [.06, .04, .03]
    lip = np.concatenate([np.linspace(lm[a], lm[b], 5) for a, b in zip(range(48, 59), range(49, 60))])
    d = np.min(np.linalg.norm(V[:NSKIN, None] - lip[None], axis=2), 1)
    col[:NSKIN][d < .3] = [.40, .15, .13]
    col[GUMS] = [.38, .11, .10]
    col[TEETH_UP] = col[TEETH_LO] = [.66, .6, .5]
    for s in (EYE_L, EYE_R):
        q = np.arange(s.start, s.stop)
        c = V[s].mean(0)
        r = np.hypot(V[s][:, 0] - c[0], V[s][:, 1] - c[1])
        front = V[s][:, 2] > c[2]
        col[q] = [.62, .6, .57]
        col[q[front & (r < .6)]] = [.12, .18, .10]      # green-brown iris
        col[q[front & (r < .22)]] = .005
    return col, hair


def camera(yaw, pitch, dist, aim=(0, .5, 2.)):
    y, p = np.radians([yaw, pitch])
    middle = np.array(aim, float)
    C = middle + dist * np.array([np.sin(y) * np.cos(p), np.sin(p), np.cos(y) * np.cos(p)])
    z = (C - middle) / np.linalg.norm(C - middle)
    x = np.cross([0, 1, 0], z)
    x /= np.linalg.norm(x)
    R = np.stack([x, np.cross(z, x), z])
    return dict(R=R, t=-R @ C, f=F, k1=0., cx=W / 2, cy=H / 2, w=W, h=H)


_S = {}
GNM = os.environ.get('TESTHEAD_GNM')          # a file gnm_testhead.py wrote: then the head is our GNM head, not ICT


def load():
    """the head of the films: V, D {mood: offsets}, col, hair, tri"""
    if GNM:
        z = np.load(GNM)
        return dict(V=z['V'], D={str(k): d for k, d in zip(z['names'], z['D'])}, col=z['col'], hair=z['hair'], tri=z['tri'].astype(np.int32))
    ict = dict(np.load(os.path.join(CACHE, 'ict.npz')))
    _, V, _ = head(ict)
    col, hair = paint(ict, V)
    return dict(V=V, D=moods(ict), col=col, hair=hair.astype(float), tri=tris(ict['f'][ict['mat'] <= 7]))


def picture(job):
    """one frame in sRGB bytes (RGB): job = (mood weights {name: w}, yaw, pitch, distance)"""
    if not _S:
        _S.update(load())
        _S['X0'] = _S['V'].copy()
        sky = np.random.default_rng(9)
        dirs, ph = sky.normal(size=(40, 3)), sky.uniform(0, 6.3, 40)
        lon, lat = np.meshgrid(np.linspace(-np.pi, np.pi, 1024), np.linspace(-np.pi / 2, np.pi / 2, 512))
        d = np.stack([np.cos(lat) * np.sin(lon), np.sin(lat), np.cos(lat) * np.cos(lon)], -1)
        _S['sky'] = .45 + .06 * np.sin(d @ dirs[:20].T * 8 + ph[:20]).sum(-1) / 4 + .04 * np.sin(d @ dirs[20:].T * 30 + ph[20:]).sum(-1) / 4
    mix, yaw, pitch, dist = job
    V = _S['V'].copy()
    for k, w in mix.items():
        V += w * _S['D'][k]
    c = camera(yaw, pitch, dist)
    tri = _S['tri']
    i, b, _ = raster(project(V, c), tri, W, H)
    m = i >= 0
    t = tri[i[m]]
    w = np.concatenate([1 - b[m].sum(1, keepdims=True), b[m]], 1)

    def at(A):
        return (A[t] * (w[..., None] if A.ndim > 1 else w)).sum(1)
    N = at(normals(V, tri))
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    X0 = at(_S['X0'])
    hair = at(_S['hair'])
    fine, mid, spots, pores = rng_noise(X0, [.4, 1.5, 4.0, 9.0], 3)
    albedo = at(_S['col'])
    skin = 1 + .07 * fine + .06 * mid - .10 * np.clip(spots - .8, 0, 1) * 3 - .05 * np.clip(pores, 0, None)
    strands = 1 + .35 * rng_noise(X0 * [1, .15, 1], [6.0], 4)[0]
    albedo *= np.where(hair > .5, strands, skin)[:, None]
    lam = np.clip(N @ LIGHT, 0, 1)
    shade = .30 + .70 * lam + .12 * np.clip(N @ [-.6, .2, .4], 0, 1)
    rgb = np.clip(albedo * shade[:, None] * 1.35, 0, 1)
    # far background: a painted room 3 m away, so it slides behind the head as the phone moves
    ys, xs = np.mgrid[0:H, 0:W]
    d = np.stack([(xs - c['cx']) / F, -(ys - c['cy']) / F, -np.ones_like(xs, float)], -1)
    d = d @ c['R']
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    lon = np.arctan2(d[..., 0], d[..., 2])
    lat = np.arcsin(np.clip(d[..., 1], -1, 1))
    bg = _S['sky'][((lat / np.pi + .5) * 511).astype(int), ((lon / np.pi / 2 + .5) * 1023).astype(int)]
    img = np.repeat(bg[..., None], 3, 2) * [.95, .93, .88]
    img[m] = rgb
    srgb = np.where(img <= .0031308, 12.92 * img, 1.055 * np.clip(img, 0, 1) ** (1 / 2.4) - .055)
    return (np.clip(srgb, 0, 1) * 255 + .5).astype(np.uint8)


def film(path, jobs, procs):
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
           '-color_trc', 'bt709', path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with ProcessPoolExecutor(procs) as pool:
        for im in pool.map(picture, jobs, chunksize=4):
            p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit('ffmpeg failed')
    print(path, len(jobs), 'frames', flush=True)


def orbit_path(seconds):
    """three passes ear to ear (yaw +-85), at the height of the face, lower (camera looks up) and higher; 30 cm away"""
    n = int(seconds * FPS)
    jobs = []
    for k in range(n):
        s = k / n * 3
        p, u = int(s), s - int(s)
        pitch = [0, -20, 20][p]
        if u < .06 and p:                                  # glide to the next height between passes
            pitch = [0, -20, 20][p - 1] + ([0, -20, 20][p] - [0, -20, 20][p - 1]) * u / .06
        jobs.append(({}, 85 * np.sin(2 * np.pi * u), pitch, 30))
    return jobs


def moods_path():
    """each face: 0.5 s in, 3 s held, 0.5 s out, 1 s calm; camera 40 cm in front with a slight sway of the hand"""
    jobs = [({}, 0, 0, 40)] * (2 * FPS)
    for name, _ in FACES[1:]:
        ramp = [min(1, k / 15) for k in range(15)] + [1] * 90 + [max(0, 1 - k / 15) for k in range(15)] + [0] * 30
        jobs += [({name: u} if u else {}, 0, 0, 40) for u in ramp]
    return [(m, .6 * np.sin(k / 23), .4 * np.cos(k / 31), 40 + .3 * np.sin(k / 41)) for k, (m, _, _, _) in enumerate(jobs)]


def shifted(job):
    """moods film, cheaply: every face strength is drawn once at the fixed camera; the hand's sway is a small shift of the picture.
    Whole pixels here; the films in the bundle were made with a sub-pixel shift (OpenCV), so a remade film differs by up to half a pixel"""
    key, dx, dy = job
    im = _CACHE[key]
    x, y = int(round(dx)), int(round(dy))
    pad = np.pad(im, ((8, 8), (8, 8), (0, 0)), mode='reflect')
    return np.ascontiguousarray(pad[8 - y:8 - y + H, 8 - x:8 - x + W])


_CACHE = {}


def moods_cached(path, procs):
    jobs = moods_path()
    keys = [(tuple(sorted((k, round(u * 15) / 15) for k, u in m.items())), ) for m, _, _, _ in jobs]
    unique = sorted(set(keys))
    with ProcessPoolExecutor(procs) as pool:
        for key, im in zip(unique, pool.map(picture, [(dict(k[0]), 0, 0, 40) for k in unique])):
            _CACHE[key] = im
    print(f'{len(unique)} different pictures for {len(jobs)} frames', flush=True)
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
           '-color_trc', 'bt709', path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for k, key in enumerate(keys):
        p.stdin.write(shifted((key, 6 * np.sin(k / 23), 4 * np.cos(k / 31))).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit('ffmpeg failed')
    print(path, len(jobs), 'frames', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--seconds-orbit', type=float, default=48)
    ap.add_argument('--procs', type=int, default=3)
    ap.add_argument('--only', choices=['orbit', 'moods', 'truth', 'stills'])
    o = ap.parse_args()
    os.makedirs(o.out, exist_ok=True)
    if GNM:
        h = load()
        V, D, warp, a = h['V'], h['D'], np.zeros_like(h['V']), np.load(GNM)['identity']
    else:
        ict = dict(np.load(os.path.join(CACHE, 'ict.npz')))
        a, V, warp = head(ict)
        D = moods(ict)
    orbit, faces = orbit_path(o.seconds_orbit), moods_path()
    np.savez(os.path.join(o.out, 'truth.npz'), V=V, warp=warp, a=a, names=np.array(list(D)), D=np.stack(list(D.values())),
             orbit=np.array([(y, p, d) for _, y, p, d in orbit]), focal=F, size=(W, H))
    if not GNM:
        warp_mm = np.linalg.norm(warp[:NSKIN], axis=1) * 10
        print(f'warp outside ICT: max {warp_mm.max():.1f} mm, over 1 mm on {(warp_mm > 1).mean() * 100:.0f} % of the outer skin')
    if o.only == 'truth':
        return
    if o.only == 'stills':
        from PIL import Image
        shots = [picture(({}, y, 0, 30)) for y in (-85, -45, 0, 45, 85)] + [picture(({n: 1}, 0, 0, 40)) for n in ('happy', 'surprised', 'wink', 'kiss', 'open')]
        Image.fromarray(np.concatenate([np.concatenate(shots[:5], 1), np.concatenate(shots[5:], 1)], 0)).resize((5 * 216, 2 * 384)).save(os.path.join(o.out, 'stills.jpg'))
        return
    if o.only in (None, 'orbit'):
        film(os.path.join(o.out, 'orbit.mp4'), orbit, o.procs)
    if o.only in (None, 'moods'):
        moods_cached(os.path.join(o.out, 'moods.mp4'), o.procs)


if __name__ == '__main__':
    main()
