"""numpy-only helpers for the GNM research: a bind-pose evaluator for the .npz shape models and a small z-buffer renderer.
Written for this research; it reads GNM's published .npz files, it is not GNM's code."""
import numpy as np
from PIL import Image

class Shape:
    def __init__(self, path):
        z = np.load(path, allow_pickle=False)
        self.z = z
        g = lambda k: z[k]
        self.T, self.JT = g('template_vertex_positions'), g('template_joint_positions')
        self.B, self.JB, self.E = g('vertex_identity_basis'), g('joint_identity_basis'), g('expression_basis')
        self.tris, self.idn, self.exn = g('triangles'), list(g('identity_names')), list(g('expression_names'))
        self.groups = {n: g('vertex_groups')[i] for i, n in enumerate(g('vertex_group_names'))}
        self.joint_names = list(g('joint_names'))
        self.parents = g('joint_parent_indices')
        self.skel = g('skeletal_pca_mapping') if 'skeletal_pca_mapping' in z.files else None

    def verts(self, identity=None, expression=None):
        v = self.T.copy()
        if identity is not None: v = v + np.tensordot(identity, self.B, 1)
        if expression is not None: v = v + np.tensordot(expression, self.E, 1)
        return v

    def joints(self, identity=None):
        return self.JT + (np.tensordot(identity, self.JB, 1) if identity is not None else 0)

    def colours(self):
        n = len(self.T); c = np.tile(np.array([.80, .60, .50]), (n, 1))
        def paint(name, rgb, w=None):
            if name in self.groups:
                a = self.groups[name][:, None] if w is None else w
                c[:] = c * (1 - a) + np.array(rgb) * a
        for name, rgb in [('upper_lip', (.62, .32, .32)), ('lower_lip', (.64, .34, .33)), ('gums', (.75, .40, .42)), ('teeth', (.92, .90, .84)),
                          ('tongue', (.72, .36, .38)), ('scleras', (.93, .93, .90)), ('irises', (.30, .20, .12)), ('pupils', (.03, .03, .03))]:
            paint(name, rgb)
        return c

def render(v, tris, col, size=512, yaw=0.0, pitch=0.0, fit=None, hide=None, light=(0.4, 0.5, 1.0), bg=(1, 1, 1), focal=None):
    """orthographic (focal None) or pinhole render; the camera looks at the model's +Z face. fit=(centre(3), half-height metres)"""
    cy, sy, cp, sp = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch)
    R = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.eye(3)
    R = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ R
    if fit is None:
        lo, hi = v.min(0), v.max(0); fit = ((lo + hi) / 2, (hi - lo)[1] * .55)
    c, half = fit
    p = (v - c) @ R.T
    if focal is None:
        s = size / (2 * half); x = p[:, 0] * s + size / 2; y = -p[:, 1] * s + size / 2; z = p[:, 2]
    else:
        d = half * focal; zz = d - p[:, 2]; s = size / 2 * focal
        x = p[:, 0] / zz * s + size / 2; y = -p[:, 1] / zz * s + size / 2; z = -zz
    t = tris if hide is None else tris[~hide]
    a, b, cc = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
    fn = np.cross(b - a, cc - a); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
    vn = np.zeros_like(p); np.add.at(vn, t[:, 0], fn); np.add.at(vn, t[:, 1], fn); np.add.at(vn, t[:, 2], fn)
    vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
    L = np.array(light, float); L /= np.linalg.norm(L)
    shade = np.clip(vn @ L, 0, 1) * .75 + .25
    vc = col * shade[:, None]
    img = np.ones((size, size, 3)) * np.array(bg); zb = np.full((size, size), -np.inf); vis = np.full((size, size), -1)
    X, Y, Z = x[t], y[t], z[t]
    x0 = np.clip(np.floor(X.min(1)), 0, size - 1).astype(int); x1 = np.clip(np.ceil(X.max(1)), 0, size - 1).astype(int)
    y0 = np.clip(np.floor(Y.min(1)), 0, size - 1).astype(int); y1 = np.clip(np.ceil(Y.max(1)), 0, size - 1).astype(int)
    for i in np.nonzero((x1 >= x0) & (y1 >= y0))[0]:
        xs, ys = np.meshgrid(np.arange(x0[i], x1[i] + 1) + .5, np.arange(y0[i], y1[i] + 1) + .5)
        (ax, bx, cx), (ay, by, cy_) = X[i], Y[i]
        den = (by - cy_) * (ax - cx) + (cx - bx) * (ay - cy_)
        if abs(den) < 1e-12: continue
        l0 = ((by - cy_) * (xs - cx) + (cx - bx) * (ys - cy_)) / den
        l1 = ((cy_ - ay) * (xs - cx) + (ax - cx) * (ys - cy_)) / den
        l2 = 1 - l0 - l1
        m = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
        if not m.any(): continue
        zz = l0 * Z[i, 0] + l1 * Z[i, 1] + l2 * Z[i, 2]
        yy, xx = (ys[m] - .5).astype(int), (xs[m] - .5).astype(int)
        zm = zz[m]; ok = zm > zb[yy, xx]
        if not ok.any(): continue
        yy, xx, zm = yy[ok], xx[ok], zm[ok]
        zb[yy, xx] = zm; vis[yy, xx] = i
        cv = vc[t[i]]
        img[yy, xx] = l0[m][ok, None] * cv[0] + l1[m][ok, None] * cv[1] + l2[m][ok, None] * cv[2]
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)), (x, y), zb > -np.inf
