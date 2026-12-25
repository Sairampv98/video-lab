"""Fits Google's GNM head (Apache-2.0) to the pictures of a sheet3d build. Called by tools/gnm_head.py, never by hand:

    GNM_CACHE_DIR=... PYTHONPATH=<the GNM repo> <GNM's own python> gnm_fit.py JOB.json OUT.npz

JOB.json: {"height": metres, "head": metres from the top of the picture down to the neck joint, "views": [{"name", "picture", "mask",
"yaw"}], "refuse_over": the largest uncertainty of the front picture, "leave_out_over": the same for the other pictures}.
yaw is sheet3d's: 0 front, 90 the character's left side, 180 back, -90 its right side.

1. The landmark model finds 729 points of a face in each picture and says how sure it is of them (in pixels of a 448 pixel crop).
   Not sure on the front picture means: this is no realistic human face, and the tool stops (exit 4).
2. Least squares over all pictures that are sure enough: who it is (identity), the look on the face (expression), where the head is and how
   it is turned, and how far each angled picture is really turned (a drawn "45 degrees" is often less).
3. OUT.npz holds everything tools/gnm_head.py needs, in the model's own space (metres, Y up, facing +X, the left side at -Z), so
   that nothing after this step needs GNM.

The same pictures give the same file: there is no chance in it.
"""
import hashlib, json, os, sys, time

import numpy as np
from PIL import Image

SUMS = {'v4_0/gnm_head.npz': '89bfb586614cf9baf7afbbe552877d6e96ea9d1877117fb8d01ebca0b0a2fc44',
        'v4_0/gnm_openxr_head.npz': '92b12b276fa9612c529ff58ff68847691ba31ec3551f498f8f7e32a5dc544229',
        'prediction/v4_0/landmarks/head/edge_xxs/model.tflite': '3bc19356b095dd4973e9781c771eb0838787f7dc5c3e1544b56c7670d01cb174'}
CROP = 448                       # the picture size the landmark model works on
# ARKit's 52 names and the shapes of GNM's OpenXR head that make each of them
SIDES = {'browDown': 'brow_lowerer', 'browOuterUp': 'outer_brow_raiser', 'cheekSquint': 'cheek_raiser', 'eyeBlink': 'eyes_closed', 'eyeLookDown': 'eyes_look_down',
         'eyeLookUp': 'eyes_look_up', 'eyeSquint': 'lid_tightener', 'eyeWide': 'upper_lid_raiser', 'mouthDimple': 'dimpler', 'mouthFrown': 'lip_corner_depressor',
         'mouthLowerDown': 'lower_lip_depressor', 'mouthPress': 'lip_pressor', 'mouthSmile': 'lip_corner_puller', 'mouthStretch': 'lip_stretcher',
         'mouthUpperUp': 'upper_lip_raiser', 'noseSneer': 'nose_wrinkler'}
ARKIT = {f'{a}{s}': [f'{g}_{s[0].lower()}'] for a, g in SIDES.items() for s in ('Left', 'Right')}
ARKIT.update({'eyeLookInLeft': ['eyes_look_right_l'], 'eyeLookOutLeft': ['eyes_look_left_l'], 'eyeLookInRight': ['eyes_look_left_r'], 'eyeLookOutRight': ['eyes_look_right_r'],
              'browInnerUp': ['inner_brow_raiser_l', 'inner_brow_raiser_r'], 'cheekPuff': ['cheek_puff_l', 'cheek_puff_r'],
              'jawForward': ['jaw_thrust'], 'jawLeft': ['jaw_sideways_left'], 'jawRight': ['jaw_sideways_right'], 'jawOpen': ['jaw_drop'],
              'mouthClose': ['lips_toward'], 'mouthFunnel': ['lip_funneler_lb', 'lip_funneler_lt', 'lip_funneler_rb', 'lip_funneler_rt'],
              'mouthLeft': ['mouth_left'], 'mouthRight': ['mouth_right'], 'mouthPucker': ['lip_pucker_l', 'lip_pucker_r'],
              'mouthRollLower': ['lip_suck_lb', 'lip_suck_rb'], 'mouthRollUpper': ['lip_suck_lt', 'lip_suck_rt'],
              'mouthShrugLower': ['chin_raiser_b'], 'mouthShrugUpper': ['chin_raiser_t'], 'tongueOut': ['tongue_out']})


def turn(r):
    """the matrix of a rotation vector"""
    a = np.linalg.norm(r)
    if a < 1e-9:
        return np.eye(3)
    k = r / a
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def camera(yaw):
    """GNM's space (left +x, up +y, forward +z) to a picture's right and up, in metres; and how that changes with the yaw (radians)"""
    c, s = np.cos(yaw), np.sin(yaw)
    return np.array([[c, 0, -s], [0, 1, 0]]), np.array([[-s, 0, -c], [0, 0, 0]])


def head_crop(view, height, head):
    """the head of a picture on white, as a square of CROP pixels: the picture, its left and top edge and its scale in the original"""
    im = Image.open(view['picture']).convert('RGB')
    m = Image.open(view['mask']).convert('L').resize(im.size)
    im = Image.composite(im, Image.new('RGB', im.size, 'white'), m)
    W, H = im.size
    k = 1.25 * head / height * H                                   # the head and a little of the neck
    box = m.point(lambda x: 255 * (x > 128)).crop((0, 0, W, int(.7 * k))).getbbox() or (0, 0, W, 1)
    x0, y0 = int((box[0] + box[2]) / 2 - k / 2), int(-.1 * k)
    pad = int(k)
    big = Image.new('RGB', (W + 2 * pad, H + 2 * pad), 'white')
    big.paste(im, (pad, pad))
    k = int(k)
    return big.crop((x0 + pad, y0 + pad, x0 + pad + k, y0 + pad + k)).resize((CROP, CROP), Image.BICUBIC), x0, y0, k / CROP, W, H


def solve(base, B, ni, obs):
    """the head whose points lie on those of the pictures. base: the points of the mean head; B: how each of its numbers moves them, the first
    ni are who it is, the others the look on the face; obs: for each picture its yaw (degrees), points uv (metres, right and up) and their weights w.
    Gives the numbers, the turn (a rotation vector), each picture's shift, each picture's real yaw (radians), and the steps it took"""
    at, ne = np.arange(len(base)), len(B) - ni
    n, nv = ni + ne, len(obs)
    size = n + 3 + 3 * nv                                          # shape, turn, then for each picture: right, up, yaw
    p, r, T, yaw = np.zeros(n), np.zeros(3), np.zeros((nv, 2)), np.radians([v['yaw'] for v in obs])
    hold = np.r_[np.full(ni, 6.), np.full(ne, 9.6), np.zeros(3 + 3 * nv)] + 1e-9
    for k, v in enumerate(obs):                                    # front and sides are what they say, a drawn 45 degrees can be 40
        hold[n + 3 + 3 * k + 2] = 1e12 if v['yaw'] in (0, 90, -90) else 1 / np.radians(4) ** 2
    drift = np.zeros(nv)
    for step in range(40):
        R = turn(r)
        q = base + np.tensordot(p, B, 1)
        A, y = np.zeros((size, size)), np.zeros(size)
        for k, v in enumerate(obs):
            P, dP = camera(yaw[k] + drift[k])
            miss = v['uv'] - (q @ R.T @ P.T + T[k])
            w = v['w'] / np.sqrt(1 + (np.linalg.norm(miss, axis=1) * v['w'] / 2) ** 2)      # points that are far off count less
            J = np.zeros((len(at), 2, size))
            J[:, :, :n] = np.einsum('ij,pnj->nip', P @ R, B)
            for h in range(3):
                J[:, :, n + h] = np.cross(np.eye(3)[h], q @ R.T) @ P.T
            J[:, :, n + 3 + 3 * k:n + 5 + 3 * k] = np.eye(2)
            J[:, :, n + 5 + 3 * k] = q @ R.T @ dP.T
            J, miss = (J * w[:, None, None]).reshape(-1, size), (miss * w[:, None]).ravel()
            A += J.T @ J
            y += J.T @ miss
        now = np.r_[p, np.zeros(3), np.c_[np.zeros((nv, 2)), drift].ravel()]
        d = np.linalg.solve(A + np.diag(hold), y - hold * now)
        p += d[:n]
        r = r + d[n:n + 3]
        T += d[n + 3:].reshape(nv, 3)[:, :2]
        drift += d[n + 3:].reshape(nv, 3)[:, 2]
        if abs(d).max() < 1e-5:
            break
    return p, r, T, yaw + drift, step + 1


def main(job, out):
    from gnm.prediction.models import catalog
    from gnm.prediction.predictors import landmarks
    from gnm.prediction.predictors.detectors import iterative_detector
    from gnm.shape import gnm_numpy
    t0 = time.time()
    V4, HEAD = gnm_numpy.GNMMajorVersion.V4, gnm_numpy.GNMVariant.HEAD
    model = landmarks.LandmarkModel.from_remote(version=V4, variant=HEAD, preset=catalog.LandmarkModelPreset.EDGE_XXS)
    find = iterative_detector.IterativeDetector(model=model)
    height, obs, sure = job['height'], [], {}
    for v in sorted(job['views'], key=lambda v: abs(v['yaw'])):    # the front first: it decides
        crop, x0, y0, px, W, H = head_crop(v, height, job['head'])
        a = np.asarray(crop)
        try:
            got = model.predict_from_image(a, roi=model.roi_from_box(find.predict_from_image(a)[0]))
            xy, sg = np.asarray(got.image_coordinates[0], float), np.asarray(got.image_sigmas[0], float)
            sure[v['name']] = round(float(np.median(sg)), 2)
        except Exception as e:                                     # no face in this picture
            sure[v['name']] = 99.0
            print(f'GNM: no face found in the {v["name"]} picture ({str(e)[:80]})')
        if v['yaw'] == 0 and sure[v['name']] > job['refuse_over']:
            print(f'GNM refused: uncertainty {sure[v["name"]]} on the front picture, at most {job["refuse_over"]} for a realistic human face')
            return 4
        if sure[v['name']] > job['leave_out_over']:
            continue
        m = height / H                                             # metres per pixel
        uv = np.c_[(x0 + xy[:, 0] * px - W / 2) * m, height - (y0 + xy[:, 1] * px) * m]
        obs.append(dict(v, uv=uv, w=1 / np.maximum(sg.mean(1) * px * m, .0008)))
    if not any(v['yaw'] == 0 for v in obs):
        print('GNM refused: there is no front picture')
        return 4
    print('GNM: uncertainty', ', '.join(f'{k} {x}' for k, x in sure.items()), f'({time.time() - t0:.0f} s)')

    # the head: a mean, who it is, the look on the face; all linear
    kw = dict(version=V4, cache_dir=os.environ['GNM_CACHE_DIR'])
    g = gnm_numpy.GNM.from_remote(variant=HEAD, **kw)
    at = np.asarray(model.decoder.metadata.landmark_indices).ravel()
    ni, ne = g.identity_dim, g.expression_dim
    v0 = np.asarray(g(), float)
    who = np.stack([np.asarray(g(identity=e)) - v0 for e in np.eye(ni, dtype=np.float32)])
    look = np.stack([np.asarray(g(expression=e)) - v0 for e in np.eye(ne, dtype=np.float32)])
    B, base = np.concatenate([who[:, at], look[:, at]]), v0[at]
    p, r, T, yaw, steps = solve(base, B, ni, obs)
    nv = len(obs)
    R = turn(r)
    q = base + np.tensordot(p, B, 1)
    off = {v['name']: round(1000 * float(np.median(np.linalg.norm(v['uv'] - (q @ R.T @ camera(yaw[k])[0].T + T[k]), axis=1))), 1) for k, v in enumerate(obs)}
    wide = float(np.sqrt((p[:ni] ** 2).mean()))
    print(f'GNM: fitted in {steps} steps, points off by {off} mm, pictures really turned',
          ', '.join(f'{v["name"]} {np.degrees(yaw[k]):.0f}' for k, v in enumerate(obs)), f', identity {wide:.2f} times the usual spread')

    # to the model's space. Sideways and up are known from the front; forward from the pictures from the side
    front = [v['yaw'] for v in obs].index(0)
    # (T_right = tx cos(yaw) - tz sin(yaw)). The middle of a side picture is the middle of the model; that of an angled one is not
    rows = [(abs(obs[k]['yaw']) == 90, -np.sin(yaw[k]), T[k][0] - T[front][0] * np.cos(yaw[k])) for k in range(nv) if k != front]
    rows = np.array([x[1:] for x in rows if x[0]] or [x[1:] for x in rows] or [(1., 0.)])
    back = float(rows.prod(1).sum() / (rows[:, 0] ** 2).sum())
    move = np.array([T[front][0], T[front][1], back])
    M = np.array([[0, 0, 1.], [0, 1, 0], [-1, 0, 0]])              # left +x, forward +z  ->  forward +X, left -Z
    place = lambda v: (v @ R.T + move) @ M.T
    ox = gnm_numpy.GNM.from_remote(variant=gnm_numpy.GNMVariant.OPENXR_HEAD, **kw)
    names, rest = list(ox.expression_names), np.asarray(ox(), float)
    unit = {x: np.asarray(ox(expression=np.eye(len(names), dtype=np.float32)[names.index(x)])) - rest for v in ARKIT.values() for x in v}
    shapes = np.stack([sum(unit[x] for x in ARKIT[a]) @ R.T @ M.T for a in ARKIT])
    joints = np.asarray(g.joint_positions_bind_pose(p[:ni].astype(np.float32)))
    np.savez(out, neutral=place(v0 + np.tensordot(p[:ni], who, 1)).astype(np.float32), look=(np.tensordot(p[ni:], look, 1) @ R.T @ M.T).astype(np.float32),
             triangles=np.asarray(g.triangles).astype(np.int32), uv=np.asarray(g.triangle_uvs).astype(np.float32),
             groups=(np.asarray(g.vertex_groups) > .5), group_names=np.array([str(x) for x in g.vertex_group_names]),
             shapes=shapes.astype(np.float32), shape_names=np.array(list(ARKIT)), joints=place(joints), joint_names=np.array([str(x) for x in g.joint_names]),
             views=np.array([v['name'] for v in obs]), view_yaw=yaw, view_shift=np.array([T[k] - camera(yaw[k])[0] @ move for k in range(nv)]),
             uncertainty=np.array(json.dumps(sure)), off_mm=np.array(json.dumps(off)), spread=wide)
    print(f'GNM: done in {time.time() - t0:.0f} s')
    return 0


def fetch():
    """loads every model once, so that they are on this computer (tools/gnm_head.py setup)"""
    from gnm.prediction.models import catalog
    from gnm.prediction.predictors import landmarks
    from gnm.shape import gnm_numpy
    V4, V = gnm_numpy.GNMMajorVersion.V4, gnm_numpy.GNMVariant
    landmarks.LandmarkModel.from_remote(version=V4, variant=V.HEAD, preset=catalog.LandmarkModelPreset.EDGE_XXS)
    for v in (V.HEAD, V.OPENXR_HEAD):
        gnm_numpy.GNM.from_remote(version=V4, variant=v, cache_dir=os.environ['GNM_CACHE_DIR'])
    base = os.environ['GNM_CACHE_DIR']
    for name, want in SUMS.items():
        with open(os.path.join(base, name), 'rb') as f:
            if hashlib.sha256(f.read()).hexdigest() != want:
                print(f'GNM: {name} is not the file this was tested with (another sha256)')
                return 1
    return 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--fetch']:
        sys.exit(fetch())
    with open(sys.argv[1], encoding='utf-8') as f:
        JOB = json.load(f)
    sys.exit(main(JOB, sys.argv[2]))
