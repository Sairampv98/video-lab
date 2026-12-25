"""Trial of 25 Dec 2026: eyeballs and lids for a carved head (a cartoon, an animal), where GNM's face does not fit.

    python eyes_trial.py BUILD_FOLDER OUT.glb        then studio/tools/model_views.mjs OUT.glb --head --shapes eyeBlinkLeft=1

For each painted eye: its outline is measured in the front picture and laid on the skin; a shallow cap (the eyeball, on a bone of its own, painted from the
picture) takes its place and the skin under it goes back; a lid lies folded on the upper edge, where it has no area, and unfolds over the cap by the shape
eyeBlinkLeft or eyeBlinkRight, so clips and shots drive it like any other face. The cap is shallow because a shape moves points in straight lines: over a
round ball the lid would go through it. New nodes: eye_l, eye_r, lids. Not in the studio yet: see docs/CHARACTER_REQUIREMENTS.md.
"""
import sys
import numpy as np
from PIL import Image
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
from scipy.ndimage import gaussian_filter, label, map_coordinates
from scipy.spatial import cKDTree
from dev_paths import STUDIO
sys.path.insert(0, str(STUDIO / "tools"))
import bones as BB, gnm_head as gh, rig_clips as rc  # noqa: E402

LARGER = 1.15          # the opening against the painted eye


def outline(im, x, y, w):
    """pixels (x, y) of the painted eye near x, y: one piece that differs from the skin around it"""
    x0, y0 = int(x - w), int(y - w)
    c = im[y0:int(y + w), x0:int(x + w)]
    yy, xx = np.mgrid[:c.shape[0], :c.shape[1]] + .5
    yy, xx = yy + y0, xx + x0
    far = np.hypot(xx - x, yy - y) / w
    diff = np.abs(c - np.median(c[(far > .5) & (far < 1)], 0)).sum(2)
    lab, n = label(diff > .5 * np.quantile(diff[far < .5], .97))
    best = None
    for k in range(1, n + 1):
        q = lab == k
        if q.sum() < 30 or q[[0, -1]].any() or q[:, [0, -1]].any():
            continue
        s = q.sum() / (1 + (np.hypot(xx[q].mean() - x, yy[q].mean() - y) / (.25 * w)) ** 2)
        if best is None or s > best[0]:
            best = s, np.c_[xx[q], yy[q]]
    return None if best is None else best[1]


def grid(n, m, ring=False):
    """triangles of n x m points"""
    q = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n - 1) for j in range(m if ring else m - 1)]
    return np.array([t for a, b, c, d in q for t in ((a, b, c), (a, c, d))])


def facing(P, G, d):
    return G if (gh.normals(P, G) @ d).mean() > 0 else G[:, ::-1]


def one_eye(old, e, im, H, moved):
    V, N = old.V, old.N
    ph, pw = im.shape[:2]
    px = ph / H
    spots = outline(im, e["at"][2] * px + pw / 2, (H - e["at"][1]) * px, 1.5 * e["width"] * px)
    if spots is None:
        raise SystemExit(f"no painted eye found near {e['at']}")
    # laid on the skin that looks forward
    fwd = np.flatnonzero((N[:, 0] > .1) & (abs(V[:, 1] - e["at"][1]) < 3 * e["width"]) & (abs(V[:, 2] - e["at"][2]) < 3 * e["width"]) & (V[:, 0] > e["at"][0] - 3 * e["width"]))
    i = fwd[cKDTree(V[fwd][:, 1:]).query(np.c_[H - spots[:, 1] / px, (spots[:, 0] - pw / 2) / px])[1]]
    mid, d = V[i].mean(0), N[i].mean(0)
    d /= np.linalg.norm(d)
    # its own axes: how long, how high, how slanted
    q = V[i] - mid
    q -= (q @ d)[:, None] * d
    w, ax = np.linalg.eigh(q.T @ q / len(q))
    side, up = ax[:, 2], ax[:, 1]
    if abs(side[1]) > abs(up[1]):
        side, up, w = up, side, w[[0, 2, 1]]
    level = np.array([0, 1., 0]) - d[1] * d
    level /= np.linalg.norm(level)
    k = np.clip((np.sqrt(w[2] / w[1]) - 1.1) / .3, 0, 1)         # a round eye has no slant
    up = level * (1 - k) + up * np.sign(up[1]) * k
    up /= np.linalg.norm(up)
    side = np.cross(up, d)
    a, b = (2 * LARGER * np.sqrt(np.mean((q @ x) ** 2)) for x in (side, up))
    q = V - mid
    X, Y, Z = q @ side, q @ up, q @ d
    loc = np.flatnonzero((np.hypot(X / a, Y / b) < 2.4) & (abs(Z) < 2 * max(a, b)) & (N @ d > .2))
    flat = np.c_[X[loc], Y[loc]]
    near, any_ = LinearNDInterpolator(flat, Z[loc]), NearestNDInterpolator(flat, Z[loc])

    def skin(x, y):
        z = near(x, y)
        return np.where(np.isfinite(z), z, any_(x, y))
    bend = np.linalg.lstsq(np.c_[np.ones(len(loc)), flat, (flat ** 2).sum(1)], Z[loc], rcond=None)[0][3]
    R = 1 / (max(-2 * bend, 0) + 1 / (6 * max(a, b)))          # a little rounder than the skin there
    dome = lambda x, y: R * np.sqrt(np.maximum(1 - (x ** 2 + y ** 2) / R ** 2, 0)) - R
    t = np.linspace(0, 2 * np.pi, 64, endpoint=False)
    rim = np.median(skin(a * np.cos(t), b * np.sin(t)) - dome(a * np.cos(t), b * np.sin(t))) + .0004 * H
    ball = lambda x, y: rim + dome(x, y)
    space = lambda x, y, z: mid + x[:, None] * side + y[:, None] * up + z[:, None] * d
    inside = loc[np.hypot(X[loc] / a, Y[loc] / b) < 1]
    moved[inside] += (np.minimum(Z[inside], ball(X[inside], Y[inside]) - .0012 * H) - Z[inside])[:, None] * d

    r, t = np.meshgrid(np.linspace(0, 1.18, 16), np.linspace(0, 2 * np.pi, 40, endpoint=False), indexing="ij")
    x, y = (r * a * np.cos(t)).ravel(), (r * b * np.sin(t)).ravel()
    P = space(x, y, ball(x, y))
    s = 128
    g = (np.arange(s) + .5) / s * 2.4 - 1.2
    gx, gy = (k.ravel() for k in np.meshgrid(g * a, -g * b))
    q = space(gx, gy, ball(gx, gy))
    pic = np.stack([map_coordinates(im[..., k], [(H - q[:, 1]) * px - .5, q[:, 2] * px + pw / 2 - .5], order=1, mode="nearest") for k in range(3)], 1).reshape(s, s, 3)

    U, T = np.meshgrid(np.sin(np.linspace(-np.pi / 2, np.pi / 2, 33)) * .999, np.linspace(0, 1, 13), indexing="ij")
    edge = LARGER * b * np.sqrt(1 - U ** 2)
    lx, top, ly = (LARGER * a * U).ravel(), edge.ravel(), (edge - 2 * edge * T).ravel()
    floor = lambda x, y: np.where(np.hypot(x / a, y / b) < 1, ball(x, y), skin(x, y))
    rest, shut = floor(lx, top) + .0003 * H, floor(lx, ly) + .0008 * H
    for _ in range(4):
        for k in np.linspace(.2, 1, 17):                         # clear of the ball half way too
            y = top + k * (ly - top)
            shut += np.maximum(floor(lx, y) + .0003 * H - rest - k * (shut - rest), 0) / k
    shut = gaussian_filter(shut.reshape(U.shape), .8).ravel()
    out = np.hypot(X[loc] / a, Y[loc] / b)
    ring = loc[(out > 1.3) & (out < 2)]
    far, near_ = cKDTree(np.c_[X[ring] / a, Y[ring] / b]).query(np.c_[lx / a, ly / b], k=24)
    k = 1 / (far + .05) ** 2
    colour = (old.seen[ring][near_] * k[..., None]).sum(1) / k.sum(1)[:, None]
    low = np.clip((T.ravel() - .9) / .1, 0, 1)[:, None]          # a dark edge below, or a shut eye would not be seen
    colour = colour * (1 - .75 * low)
    A, B = space(lx, top, rest), space(lx, ly, shut)
    print(f"  {2000 * a:.0f} x {2000 * b:.0f} mm, slanted {np.degrees(np.arcsin(side[1])):.0f} degrees, facing {d.round(2)}, ball radius {1000 * R:.0f} mm")
    return dict(P=P, G=facing(P, grid(16, 40, True), d), uv=np.c_[x_uv(r, t, 0), x_uv(r, t, 1)], pic=pic, centre=mid + d * (rim - R),
                lid=A, close=B - A, LG=facing(B, grid(33, 13), d), LN=gh.normals(B, facing(B, grid(33, 13), d)), colour=colour)


def x_uv(r, t, k):
    """where a point of the cap is in its picture"""
    c = (r * (np.cos(t), -np.sin(t))[k]).ravel()
    return (c + 1.2) / 2.4


def main(build, out):
    old = gh.Old(build + "/model.glb")
    m, moved = old.m, old.V.copy()
    H, views = gh.read_build(build)
    im = np.asarray(Image.open(next(v for v in views if v["name"] == "front")["picture"]).convert("RGB")) / 255.
    f = BB.find_face(m)
    f = f[0] if isinstance(f, tuple) else f
    eyes = {}
    for e in f["eyes"]:
        name = "eye_l" if e["at"][2] < 0 else "eye_r"
        eyes[name] = one_eye(old, e, im, H, moved)
        m.add_joint(name, "head", eyes[name]["centre"], {"face": {"kind": "eye", "closed_scale": 1, "lids": "shapes"}})
    w = gh.Writer(m.doc, m.binc)
    old.prim["attributes"]["POSITION"] = w.raw(moved.astype(np.float32), "VEC3", 34962)
    gh.bind(m.doc, w, m)
    names = m.names()
    one = lambda n, bone: np.eye(len(names))[names.index(bone)][None].repeat(n, 0)
    for n, e in eyes.items():
        w.node(n, e["G"], w.attributes(e["P"], gh.normals(e["P"], e["G"]), one(len(e["P"]), n), e["uv"]), w.material(n, .25, e["pic"]))
    all_ = list(eyes.items())
    at = np.cumsum([0] + [len(e["lid"]) for _, e in all_])
    S = np.zeros((2, at[-1], 3))
    for i, (n, e) in enumerate(all_):
        S[int(n == "eye_r"), at[i]:at[i + 1]] = e["close"]
    join = lambda k: np.concatenate([e[k] for _, e in all_])
    w.node("lids", np.concatenate([e["LG"] + o for (_, e), o in zip(all_, at)]), w.attributes(join("lid"), join("LN"), one(at[-1], "head"), None, gh.linear(join("colour"))),
           w.material("lids", .75), S, ["eyeBlinkLeft", "eyeBlinkRight"])
    m.doc["materials"][-1]["doubleSided"] = True
    rc.write_glb(out, m.doc, m.binc)
    print("wrote", out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
