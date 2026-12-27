"""How do the finished models look beside the true person? python looks.py RESULTS_DIR [--truth more.json] [--extra NAME=AB_DIR]

Draws every model that score.py turned, and the true person, from eight sides with the same cameras: grey under one light, and with its colours without any light. Writes
RESULTS_DIR/looks/WHO.png (one column for each tool: grey above, colour below) and RESULTS_DIR/looks.json:
  outline  share that both outlines fill, in percent, mean of the eight views         head_outline  the same for the top 13 percent
  bend     mean angle between the directions of the two surfaces, in degrees          head_bend
  colour   mean colour difference (CIE76) against the true person, None: the tool gives no colour. A tool that keeps the light and shadow of its picture
           loses here too: the pictures themselves are 4 to 8 away from the colours without light
  given    against the pictures the tool was given or that were drawn for it: outline and colour. Good here and bad against the true person means that the pictures were wrong.
Only what changed is drawn again. The true people as in score.py. Set VIDEO_LAB to the main clone."""
import argparse, io, json, os, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ni

LAB = Path(os.environ.get('VIDEO_LAB', Path(__file__).resolve().parents[3])); sys.path.insert(0, str(LAB / 'sheet3d/devtools')); sys.path.insert(0, str(Path(__file__).resolve().parent))
import true_distance as T  # noqa: E402
from views_score import cover, lab, picture  # noqa: E402

ANGLES = {'front': 0, 'a45': 45, 'left': 90, 'a135': 135, 'back': 180, 'a-135': 225, 'right': 270, 'a-45': 315}; H, W, N = 300, 330, 900000
GREY = ('hunyuan', 'triposg', 'hi3dgen')          # and what is built with them: shape only; the light meshes (_low) lost their colours on the way
FOUR = ('front', 'left', 'back', 'right')


def lin(c): return np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c > .0031308, 1.055 * c ** (1 / 2.4) - .055, 12.92 * c)


def paint(path):
    """for every point of T.load, in its order: place on the picture, own colour, material; and the materials' pictures"""
    d, b = T.read_glb(str(path)); pics = {}

    def acc(i):
        a = d['accessors'][i]; v = d['bufferViews'][a['bufferView']]; t = np.dtype(T.KIND[a['componentType']]); w = T.WIDE[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); s = v.get('byteStride') or t.itemsize * w
        r = np.lib.stride_tricks.as_strided(np.frombuffer(b, np.uint8, offset=o)[: s * (a['count'] - 1) + t.itemsize * w], (a['count'], t.itemsize * w), (s, 1)); x = np.frombuffer(r.tobytes(), t).reshape(a['count'], w)
        return x / np.iinfo(t).max if t.kind in 'iu' else x.astype(float)
    seen, todo = set(), list(d['scenes'][d.get('scene', 0)]['nodes'])
    while todo: i = todo.pop(); seen.add(i); todo += d['nodes'][i].get('children', ())
    U, C, M = [], [], []; any_colour = False
    for i, n in enumerate(d['nodes']):
        if 'mesh' not in n or i not in seen: continue
        for pr in d['meshes'][n['mesh']]['primitives']:
            at = pr['attributes']; k = d['accessors'][at['POSITION']]['count']; m = pr.get('material', -1); q = d['materials'][m].get('pbrMetallicRoughness', {}) if m >= 0 else {}; f = np.array(q.get('baseColorFactor', (1, 1, 1, 1))[:3])
            C.append(acc(at['COLOR_0'])[:, :3] * f if 'COLOR_0' in at else np.tile(f, (k, 1))); any_colour |= 'COLOR_0' in at or np.ptp(f) > 0
            t = q.get('baseColorTexture'); U.append(acc(at[f"TEXCOORD_{t.get('texCoord', 0)}"])[:, :2] if t else np.zeros((k, 2))); M.append(np.full(k, m if t else -1))
            if t and m not in pics:
                tex = d['textures'][t['index']]; v = d['bufferViews'][d['images'][tex['source'] if 'source' in tex else tex['extensions']['EXT_texture_webp']['source']]['bufferView']]; o = v.get('byteOffset', 0)
                im = Image.open(io.BytesIO(bytes(b[o:o + v['byteLength']]))).convert('RGB'); im.thumbnail((1024, 1024)); pics[m] = lin(np.asarray(im) / 255.); any_colour = True
    return np.concatenate(U), np.concatenate(C), np.concatenate(M), pics, any_colour


def shots(path, arms, turned):
    """{view: (outline, direction of the surface, colour)}, and whether the model has colours of its own"""
    p, f, _ = T.load(path, arms); uv, col, mat, pics, own = paint(path)
    if not turned: p = np.c_[p[:, 2], p[:, 1], -p[:, 0]]                    # the true people look along +Z, the built ones along +X
    p = (p - (p.max(0) + p.min(0)) / 2) / np.ptp(p[:, 1])
    a, b, c = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]; g = np.cross(b - a, c - a); area = np.linalg.norm(g, axis=1); r = np.random.default_rng(1); t = r.choice(len(f), N, p=area / area.sum())
    u, v = r.random(N), r.random(N); o = u + v > 1; u[o], v[o] = 1 - u[o], 1 - v[o]; w = np.c_[1 - u - v, u, v]; F = f[t]; mix = lambda x: np.einsum('nk,nkj->nj', w, x[F])
    q, n = mix(p), g[t] / np.maximum(area[t], 1e-12)[:, None]; k = mix(col); uvs, m = mix(uv), mat[F[:, 0]]
    for i, im in pics.items():
        s = m == i; h, l = im.shape[:2]; k[s] = k[s] * im[np.clip((uvs[s, 1] % 1 * h).astype(int), 0, h - 1), np.clip((uvs[s, 0] % 1 * l).astype(int), 0, l - 1)]
    k, out = srgb(k) * 255, {}
    for name, deg in ANGLES.items():
        d = np.radians(deg); eye = np.array([np.cos(d), 0, -np.sin(d)]); side = np.array([-np.sin(d), 0, -np.cos(d)]); near = q @ eye
        x, y = np.round(q @ side * (H - 1) + W / 2).astype(int), np.round((.5 - q[:, 1]) * (H - 1)).astype(int); ok = (x >= 0) & (x < W); far = np.full((H, W), -9.); np.maximum.at(far, (y[ok], x[ok]), near[ok])
        top = ok.copy(); top[ok] = near[ok] > far[y[ok], x[ok]] - .008       # what lies in front, not what lies behind it
        e = np.c_[n @ side, n[:, 1], n @ eye]; e *= np.where(e[:, 2:] < 0, -1, 1); D, K, cnt = np.zeros((H, W, 3)), np.zeros((H, W, 3)), np.zeros((H, W)); at = (y[top], x[top])
        np.add.at(cnt, at, 1); np.add.at(D, at, e[top]); np.add.at(K, at, k[top]); has = cnt > 0; full = ni.binary_fill_holes(ni.binary_closing(np.pad(has, 3)))[3:-3, 3:-3]
        if (full & ~has).any(): i = ni.distance_transform_edt(~has, return_distances=False, return_indices=True); D, K, cnt = D[i[0], i[1]], K[i[0], i[1]], cnt[i[0], i[1]]
        soft = lambda z: ni.gaussian_filter(z * full[..., None], (1.2, 1.2, 0)) / np.maximum(ni.gaussian_filter(full * 1., 1.2), 1e-6)[..., None]
        D = soft(D / np.maximum(cnt, 1)[..., None]); D /= np.maximum(np.linalg.norm(D, axis=2, keepdims=True), 1e-9); out[name] = full, D.astype(np.float32), (K / np.maximum(cnt, 1)[..., None]).astype(np.float32)
    return out, own


def compare(A, B, own):
    R = {k: [] for k in ('outline', 'head_outline', 'bend', 'head_bend', 'colour')}; h = round(.13 * H)
    for v in ANGLES:
        (a, da, ca), (b, db, cb) = A[v], B[v]; s = cover(a, b, 12)[1]; b, db, cb = (np.roll(z, s, 1) for z in (b, db, cb)); both = a & b; w = np.degrees(np.arccos(np.clip((da * db).sum(2), -1, 1)))
        R['outline'].append(100 * both.sum() / (a | b).sum()); R['bend'].append(w[both].mean()); c, s = cover(a[:h], b[:h], 12); R['head_outline'].append(100 * c); x = a[:h] & np.roll(b[:h], s, 1)
        R['head_bend'].append(np.degrees(np.arccos(np.clip((da[:h] * np.roll(db[:h], s, 1)).sum(2), -1, 1)))[x].mean() if x.any() else 90)
        if own: i = ni.binary_erosion(both, iterations=2); R['colour'].append(np.linalg.norm(lab(ni.gaussian_filter(ca, (1.5, 1.5, 0)))[i] - lab(ni.gaussian_filter(cb, (1.5, 1.5, 0)))[i], axis=1).mean())
    return {k: round(float(np.mean(x)), 1) if x else None for k, x in R.items()}


def given(root, model, who, B, own):
    base = model.removesuffix('_b'); src = base.rsplit('_', 1)[0] if base.endswith(('_mv', '_3d')) and base not in ('hunyuan_mv', 'pixal3d_mv') else None; L = []
    for v in FOUR if src or base in ('hunyuan_mv', 'pixal3d_mv', 'trellis8') else ('front',):
        f = root / 't4/out' / (src + ('_b' if model.endswith('_b') else '')) / f'{who}_{v}.png' if src and v != 'front' else root / 'in' / f'{who}_{v}.png'
        if not f.exists(): continue
        a, ca = picture(f); m, _, k = B[v]; y, x = np.nonzero(m); im = np.dstack([k, m * 255.])[y.min():y.max() + 1, x.min():x.max() + 1].clip(0, 255).astype(np.uint8); z = io.BytesIO(); Image.fromarray(im, 'RGBA').save(z, 'PNG'); z.seek(0)
        b, cb = picture(z); c, s = cover(a, b); b, cb = np.roll(b, s, 1), np.roll(cb, s, 1); i = ni.binary_erosion(a & b, iterations=2)
        L.append((100 * c, np.linalg.norm(lab(ni.gaussian_filter(ca, (1.5, 1.5, 0)))[i] - lab(ni.gaussian_filter(cb, (1.5, 1.5, 0)))[i], axis=1).mean()))
    return {'outline': round(float(np.mean([x[0] for x in L])), 1), 'colour': round(float(np.mean(c)), 1) if own and (c := [x[1] for x in L if np.isfinite(x[1])]) else None, 'views': len(L)} if L else None


def column(S, own):
    """grey from four sides, then colour from three"""
    c = Image.new('RGB', (190, 7 * H), 'white'); cut = lambda z: z[:, (W - 190) // 2:(W + 190) // 2]
    for i, v in enumerate(('front', 'a45', 'left', 'back', *(('front', 'left', 'back') if own else ()))):
        m, d, k = (cut(z) for z in S[v]); L = np.array([-.35, .5, .79]); s = 45 + 175 * np.clip(d @ L, 0, 1)
        g = np.repeat(s[..., None], 3, 2) if i < 4 else k; c.paste(Image.fromarray(np.where(m[..., None], g, 214 if i < 4 else 235).clip(0, 255).astype(np.uint8)), (0, i * H))
    if not own: ImageDraw.Draw(c).text((40, 4 * H + 140), 'no colour', (120, 120, 120), ImageFont.load_default(20))
    return c


def one(job):
    root, who, true, arms, models, old = job; root = Path(root); A, own = shots(true, arms, False); D = root / 'looks/columns'; D.mkdir(parents=True, exist_ok=True); column(A, own).save(D / f'{who}_true.png'); out = {}
    for m, f in models:
        t = Path(f).stat().st_mtime
        if old.get(m, {}).get('from') == t and (D / f'{who}_{m}.png').exists(): out[m] = old[m]; continue
        try: B, own = shots(f, 0, True)
        except Exception as e: print(f'{who} {m} left out: {e!r}', file=sys.stderr, flush=True); continue          # one unreadable model must not stop the others
        own = own and not (m.startswith(GREY) or m.endswith('_low') or m.endswith(('_mv', '_mv_b')) and m != 'pixal3d_mv')
        out[m] = {**compare(A, B, own), 'given': given(root, m, who, B, own), 'from': t}; column(B, own).save(D / f'{who}_{m}.png')
    order = sorted(out, key=lambda m: out[m]['bend'] + (100 - out[m]['outline'])); s = Image.new('RGB', (200 * (len(order) + 1), 7 * H + 60), 'white'); d = ImageDraw.Draw(s); font = ImageFont.load_default(17)
    for i, m in enumerate(['true', *order]):
        s.paste(Image.open(D / f'{who}_{m}.png'), (i * 200, 60)); d.text((i * 200 + 4, 4), m, 'black', font)
        if m != 'true': r = out[m]; d.text((i * 200 + 4, 26), f"{r['outline']:.0f} %  {r['bend']:.0f}\u00b0" + (f"  col {r['colour']:.0f}" if r['colour'] is not None else ''), (90, 90, 90), font)
    s.save(root / 'looks' / f'{who}.png'); return who, out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('dir'); ap.add_argument('--truth'); ap.add_argument('--extra', action='append', default=[]); ap.add_argument('--people'); a = ap.parse_args(); root = Path(a.dir); ab = root / 'dl/sheet3d_tests/tools/ab'
    who = {w: (str(Path(T.SRC) / f'{n}.glb'), 50) for w, (n, h) in T.WHO.items()} | ({w: (f, d) for w, (f, h, d) in json.loads(Path(a.truth).read_text()).items()} if a.truth else {})
    dirs = {d.name: d for d in ab.iterdir() if d.is_dir()} | {x.split('=', 1)[0]: Path(x.split('=', 1)[1]) for x in a.extra}; f = root / 'looks.json'; res = json.loads(f.read_text()) if f.exists() else {}; jobs = []
    for w, (g, arms) in who.items():
        M = [(m, str(d / w / 'model.glb')) for m, d in sorted(dirs.items()) if (d / w / 'model.glb').exists() and not m.startswith(('scan_low', 'true_low'))]
        if M and Path(g).exists() and (not a.people or w in a.people.split(',')): jobs.append((str(root), w, g, arms, M, res.get(w, {})))
    with ProcessPoolExecutor(4) as ex:
        for w, r in ex.map(one, jobs):
            res[w] = r; f.write_text(json.dumps(res, indent=1) + '\n'); print(w)
            for m, x in sorted(r.items(), key=lambda q: q[1]['bend']): print(f"   {m:12} outline {x['outline']:5.1f}  bend {x['bend']:4.1f}  head {x['head_outline']:5.1f} {x['head_bend']:4.1f}  colour {x['colour']}  given {x['given']}", flush=True)
