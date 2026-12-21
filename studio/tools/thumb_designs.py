"""Thumbnail designs: 3 or 4 layered SVG pictures from the video's title and plot, editable in VectorCraft, and the
way back from the editor into code. Called by tools/thumbnail.py (the `thumbnail` stage); see studio/THUMBNAILS.md.

The design file is projects/<project>/thumbnails.json (schemas/thumbnail_designs.v1.json). An LLM writes it from
the script's title and scenes; if it is missing, `seed()` writes a plain first one from the same facts. Every design
is a list of layers, bottom first; each layer is one top-level <g id="..."> in the SVG:

    paper      hand-made paper (style cream / parchment / palm / night / note_*), vector stains and a vignette
    gradient   a straight colour fade (from, to, angle, box)
    frame      a frame of the finished video: {"scene": "s02", "at_s": 3.2} or {"pick": 1} (the frame picker's best)
    map        the story's places on the map pages' land outline (center, span_deg, route, pins, labels, style)
    character  a cast member or prop rendered with three.js from the video's own GLB, in a pose of its own clips
               (cast, clip, at, yaw, pitch, box [x, y, w, h], outline, align, flip)
    doodle     a sketch from tools/story/cardlib.js (name, box [x, y, size], style)
    text       words (text with \\n, x, y, size, font Inter or Kalam, fill, stroke, highlight [words], anchor, rotate)
    shape      rect / circle / arrow / burst / ribbon, drawn rough (rough.js) or clean (rough: false)
    svg        markup drawn by hand in the editor and kept as it is

Two-way: `build()` draws every design (tools/thumbs.mjs + tools/story/thumbs.html) into OUT/thumbnails/<id>/,
a vector_bridge asset folder: art.svg (what the editor opens), master.vectorcraft (when vectorcraft-cli is set up),
preview.png, layers.snapshot.json (what each layer looked like when it was built). After a person changes a design in
VectorCraft and saves, `sync()` exports art.svg from the master, compares each layer with the snapshot and writes the
change into thumbnails.json: a moved or scaled layer gets "transform", changed words "text" / "fill" / "size", a
removed layer "hidden": true, a new drawing becomes an "svg" layer, and a layer redrawn inside (a recoloured sketch,
an edited path) keeps the hand drawing as "frozen_svg" until `unfreeze` lets code draw it again. Rebuilding then
gives the same picture, and code can still change everything that was not frozen.
"""
import hashlib, json, os, re, shutil, struct, subprocess as sp, sys, time
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))
from paths import P  # noqa: E402

FORMAT = 'thumbnail_designs.v1'
FILE = 'thumbnails.json'
W, H = 1280, 720
SVG_NS = 'http://www.w3.org/2000/svg'
XL_NS = 'http://www.w3.org/1999/xlink'
ET.register_namespace('', SVG_NS)
ET.register_namespace('xlink', XL_NS)
TYPES = {'paper', 'gradient', 'frame', 'map', 'character', 'model', 'prop', 'doodle', 'text', 'shape', 'svg'}
DOODLES = {'pothi', 'jackals', 'crows', 'lion_hare_well', 'tortoise_monkey', 'croc', 'question', 'firefly', 'car', 'two_jackals'}


def jload(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def jsave(p, d):
    Path(p).write_text(json.dumps(d, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')


def save_doc(p, doc):
    """the design file, one layer to a line, so a person or an LLM reads and diffs it easily"""
    d1 = lambda v: json.dumps(v, ensure_ascii=False)
    lines = ['{']
    top = [k for k in doc if k != 'designs']
    for k in top:
        lines.append(f' {d1(k)}: {d1(doc[k])},')
    lines.append(' "designs": [')
    ds = []
    for d in doc.get('designs', []):
        head = ', '.join(f'{d1(k)}: {d1(v)}' for k, v in d.items() if k != 'layers')
        body = ',\n'.join('    ' + d1(l) for l in d.get('layers', []))
        ds.append('  {' + head + (',' if head else '') + '\n   "layers": [\n' + body + '\n   ]}')
    lines.append(',\n'.join(ds))
    lines.append(' ]')
    lines.append('}')
    Path(p).write_text('\n'.join(lines) + '\n', encoding='utf-8')


def sha(b):
    return hashlib.sha1(b).hexdigest()[:16]


# ---------------------------------------------------------------- the design file

def check(doc):
    """problems in a design file, as plain sentences (empty when fine)"""
    bad = []
    if doc.get('format') != FORMAT:
        bad.append(f'format should be {FORMAT}')
    ids = [d.get('id') for d in doc.get('designs', [])]
    if not ids:
        bad.append('no designs')
    if len(set(ids)) != len(ids):
        bad.append('two designs share an id')
    if doc.get('pick') and doc['pick'] not in ids:
        bad.append(f'pick {doc["pick"]} is not a design')
    for d in doc.get('designs', []):
        lids = [l.get('id') for l in d.get('layers', [])]
        if len(set(lids)) != len(lids):
            bad.append(f'{d["id"]}: two layers share an id')
        for l in d.get('layers', []):
            if not re.fullmatch(r'[A-Za-z][\w-]*', str(l.get('id', ''))):
                bad.append(f'{d["id"]}: layer id {l.get("id")!r} must start with a letter (letters, digits, _ and -)')
            if l.get('type', 'svg') not in TYPES:
                bad.append(f'{d["id"]}/{l.get("id")}: unknown type {l.get("type")}')
            if l.get('type') == 'doodle' and l.get('name') not in DOODLES and l.get('frozen_svg') is None:
                bad.append(f'{d["id"]}/{l["id"]}: no sketch called {l.get("name")} (have {", ".join(sorted(DOODLES))})')
            if l.get('type') in ('character', 'model', 'prop') and not l.get('box'):
                bad.append(f'{d["id"]}/{l["id"]}: a character needs a box [x, y, w, h]')
    return bad


def short_title(title, n=4):
    words = re.sub(r'[^\w\s\'-]', '', title or '').split()
    return ' '.join(words[:n]).upper()


def seed(script):
    """A plain first design file from the title, the cast, the places and the sketches the video already uses.
    It is a starting point: the real one is written (by an LLM or by hand) from the plot, see THUMBNAILS.md."""
    title = script.get('title') or script.get('id') or 'Untitled'
    cast = [c['id'] for c in script.get('characters', [])][:2]
    places = list((script.get('places') or {}).keys())
    sketches = []
    for sc in script.get('scenes', []):
        for p in ((sc.get('page') or {}).get('panels') or []):
            if isinstance(p, dict) and p.get('doodle') in DOODLES:
                sketches.append(p['doodle'])
    three_d = [sc['id'] for sc in script.get('scenes', []) if sc.get('kind', '3d') == '3d' and sc.get('cast')]
    words = short_title(title, 5).split()
    line2 = ' '.join(words[len(words) // 2:]) if len(words) > 2 else ''
    head = ' '.join(words[:len(words) // 2]) if len(words) > 2 else ' '.join(words)
    text = head + ('\n' + line2 if line2 else '')
    big = [words[-1]] if words else []
    designs = []
    if three_d:
        layers = [{'id': 'frame', 'type': 'frame', 'pick': 1, 'dim': 0.15},
                  {'id': 'shade', 'type': 'gradient', 'angle': 0, 'stops': [[0, '#000', 0.75], [0.6, '#000', 0]]},
                  {'id': 'title', 'type': 'text', 'text': text, 'x': 56, 'y': 300, 'size': 104, 'highlight': big}]
        designs.append({'id': 'frame_title', 'name': 'Best frame and title', 'idea': 'the strongest moment of the 3D scene, the title beside it', 'layers': layers})
    if cast:
        layers = [{'id': 'paper', 'type': 'paper', 'style': 'night'}]
        for i, c in enumerate(cast):
            layers.append({'id': f'cast_{c}', 'type': 'character', 'cast': c, 'clip': 'point' if i else 'talk', 'yaw': -30 if i == 0 else 30,
                           'box': [700 + i * 300, 120, 360, 580] if len(cast) > 1 else [760, 80, 480, 620], 'outline': '#ffffff'})
        layers.append({'id': 'title', 'type': 'text', 'text': text, 'x': 56, 'y': 260, 'size': 110, 'highlight': big})
        designs.append({'id': 'cast_title', 'name': 'The cast and the title', 'idea': 'the characters cut out on a dark page', 'layers': layers})
    if len(places) >= 2:
        layers = [{'id': 'map', 'type': 'map', 'style': 'night', 'route': places, 'labels': True,
                   'center': [sum(script['places'][p][0] for p in places) / len(places), sum(script['places'][p][1] for p in places) / len(places)],
                   'span_deg': 100},
                  {'id': 'title', 'type': 'text', 'text': text, 'x': 56, 'y': 600, 'size': 96, 'highlight': big}]
        if cast:
            layers.insert(1, {'id': f'cast_{cast[0]}', 'type': 'character', 'cast': cast[0], 'clip': 'idle', 'yaw': -25, 'box': [860, 140, 380, 580], 'outline': '#ffffff'})
        designs.append({'id': 'map_route', 'name': 'The journey on the map', 'idea': 'the route the story takes', 'layers': layers})
    if sketches:
        layers = [{'id': 'paper', 'type': 'paper', 'style': 'cream'},
                  {'id': 'sketch', 'type': 'doodle', 'name': sketches[0], 'box': [700, 120, 480]},
                  {'id': 'title', 'type': 'text', 'text': text, 'x': 56, 'y': 300, 'size': 104, 'font': 'Kalam', 'fill': '#2b2118', 'stroke': '#f3ead6', 'highlight': big, 'highlight_fill': '#a5521b'}]
        designs.append({'id': 'sketch_title', 'name': 'Hand-drawn', 'idea': 'one of the video\'s own sketches on paper', 'layers': layers})
    if not designs:
        designs.append({'id': 'title_only', 'name': 'Title', 'idea': 'just the title', 'layers': [
            {'id': 'paper', 'type': 'paper', 'style': 'night'},
            {'id': 'title', 'type': 'text', 'text': text, 'x': 640, 'y': 330, 'size': 120, 'anchor': 'middle', 'highlight': big}]})
    return {'format': FORMAT, 'written_by': 'thumb_designs.seed (a plain start: rewrite it from the plot)', 'title': title,
            'pick': designs[0]['id'], 'designs': designs[:4]}


def load(script_path, script, write_seed=True):
    """(path, doc, seeded)"""
    path = Path(script_path).parent / FILE
    if path.exists():
        doc = jload(path)
        return path, doc, False
    doc = seed(script)
    if write_seed:
        save_doc(path, doc)
    return path, doc, True


# ---------------------------------------------------------------- resolving files for the page

def glb_front_yaw(glb):
    """sculpta models face +X; other glTF models face +Z (yaw 0)"""
    try:
        b = Path(glb).read_bytes()[:200000]
        n = struct.unpack('<I', b[12:16])[0]
        gen = json.loads(b[20:20 + n]).get('asset', {}).get('generator', '')
    except Exception:
        return 0.0
    return 90.0 if 'sculpta' in gen or 'sculta' in gen else 0.0


def resolve(doc, script, out, frame_for=None):
    """the render spec for thumbs.html: the design file with every file turned into a /out/ address
    frame_for(layer) -> a jpg path under out (the frame picker grabs it)"""
    out = Path(out)
    spec = {'size': [W, H], 'places': script.get('places') or {}, 'designs': []}
    problems = []
    for d in doc['designs']:
        dd = {'id': d['id'], 'name': d.get('name', d['id']), 'layers': []}
        for l in d.get('layers', []):
            l = dict(l)
            t = l.get('type', 'svg')
            if l.get('frozen_svg') is None and not l.get('hidden'):
                if t in ('character', 'model', 'prop'):
                    mid = l.get('cast') or l.get('prop') or l.get('model_id')
                    glb = out / 'models' / f'{mid}.glb'
                    if not glb.exists():
                        problems.append(f'{d["id"]}/{l["id"]}: no model {glb}')
                        l['hidden'] = True
                    else:
                        l['model'] = '/out/' + glb.relative_to(out).as_posix()
                        l['front_yaw'] = glb_front_yaw(glb)
                elif t == 'frame':
                    jpg = frame_for(d['id'], l) if frame_for else None
                    if not jpg:
                        problems.append(f'{d["id"]}/{l["id"]}: no video frame to use')
                        l['hidden'] = True
                    else:
                        l['src'] = '/out/' + Path(jpg).relative_to(out).as_posix()
            dd['layers'].append(l)
        spec['designs'].append(dd)
    return spec, problems


def node_bin():
    return shutil.which('node') or 'node'


def draw(spec_path, out_dir, out_root):
    r = sp.run([node_bin(), str(HERE / 'thumbs.mjs'), '--spec', str(spec_path), '--out-dir', str(out_dir),
                '--out-root', str(out_root)], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900)
    if r.returncode != 0:
        raise SystemExit(f'THUMBNAIL: drawing the designs failed:\n{(r.stdout + r.stderr)[-1500:]}')
    return jload(Path(out_dir) / 'report.json')


def picture(svg_path, png_path, out_root):
    r = sp.run([node_bin(), str(HERE / 'thumbs.mjs'), '--svg', str(svg_path), '--png', str(png_path),
                '--out-root', str(out_root)], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
    if r.returncode != 0:
        raise SystemExit(f'THUMBNAIL: picture of {svg_path} failed:\n{(r.stdout + r.stderr)[-1200:]}')


# ---------------------------------------------------------------- VectorCraft

def vc_cli():
    """vectorcraft-cli: VECTORCRAFT_CLI in studio.env, or the Windows bundle's copy; None when neither is there"""
    v = os.environ.get('VECTORCRAFT_CLI') or _env('VECTORCRAFT_CLI')
    if v and Path(v).exists():
        return v
    try:
        import vector_bridge
        return vector_bridge.vc_cli()
    except BaseException:
        return None


def _env(name):
    try:
        return P(name, '')
    except SystemExit:
        return ''


def vc(args, timeout=300):
    r = sp.run([vc_cli()] + [str(a) for a in args], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


# ---------------------------------------------------------------- geometry: telling a move from a redraw

TF = re.compile(r'(matrix|translate|scale|rotate|skewX|skewY)\s*\(([^)]*)\)')
ID = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def mul(m, n):
    """m after n (SVG matrices a b c d e f)"""
    a, b, c, d, e, f = m
    A, B, C, D, E, F = n
    return (a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D, a * E + c * F + e, b * E + d * F + f)


def parse_tf(s):
    m = ID
    for kind, args in TF.findall(s or ''):
        v = [float(x) for x in re.split(r'[\s,]+', args.strip()) if x]
        if kind == 'matrix' and len(v) == 6:
            t = tuple(v)
        elif kind == 'translate':
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif kind == 'scale':
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif kind == 'rotate':
            import math
            r = math.radians(v[0]); co, si = math.cos(r), math.sin(r)
            t = (co, si, -si, co, 0, 0)
            if len(v) == 3:
                t = mul(mul((1, 0, 0, 1, v[1], v[2]), t), (1, 0, 0, 1, -v[1], -v[2]))
        elif kind in ('skewX', 'skewY'):
            import math
            k = math.tan(math.radians(v[0]))
            t = (1, 0, k, 1, 0, 0) if kind == 'skewX' else (1, k, 0, 1, 0, 0)
        else:
            continue
        m = mul(m, t)
    return m


def fmt_tf(m):
    a, b, c, d, e, f = (round(x, 4) for x in m)
    if b == 0 and c == 0 and a == d:
        tr = f'translate({e:g} {f:g})'
        return tr if a == 1 else f'{tr} scale({a:g})'
    return f'matrix({a:g} {b:g} {c:g} {d:g} {e:g} {f:g})'


def apply(m, x, y):
    a, b, c, d, e, f = m
    return (a * x + c * y + e, b * x + d * y + f)


PATH_TOK = re.compile(r'[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?')
ARGS = {'M': 2, 'L': 2, 'H': 1, 'V': 1, 'C': 6, 'S': 4, 'Q': 4, 'T': 2, 'A': 7, 'Z': 0}


def path_points(d):
    out, cx, cy, sx, sy, cmd = [], 0.0, 0.0, 0.0, 0.0, None
    toks = PATH_TOK.findall(d or '')
    i = 0
    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]; i += 1
            if cmd in 'Zz':
                cx, cy = sx, sy
                continue
        if cmd is None:
            break
        U, n = cmd.upper(), ARGS[cmd.upper()]
        if i + n > len(toks) or any(t.isalpha() for t in toks[i:i + n]):
            break
        v = [float(t) for t in toks[i:i + n]]
        i += n
        rel = cmd.islower()
        if U == 'H':
            cx = cx + v[0] if rel else v[0]; out.append((cx, cy))
        elif U == 'V':
            cy = cy + v[0] if rel else v[0]; out.append((cx, cy))
        elif U == 'A':
            cx, cy = (cx + v[5], cy + v[6]) if rel else (v[5], v[6]); out.append((cx, cy))
        else:
            pts = [(v[k] + (cx if rel else 0), v[k + 1] + (cy if rel else 0)) for k in range(0, n, 2)]
            out.extend(pts)
            cx, cy = pts[-1]
            if U == 'M':
                sx, sy = cx, cy
                cmd = 'l' if rel else 'L'
    return out


def flatten(g):
    """every point of a layer's drawing in page space (the group's own transform included)"""
    out = []

    def walk(e, m):
        m = mul(m, parse_tf(e.attrib.get('transform', '')))
        tag = _local(e.tag)
        A = e.attrib
        f = lambda k, dflt=0.0: _num(A.get(k, dflt)) if _num(A.get(k, dflt)) is not None else dflt
        if tag == 'path':
            out.extend(apply(m, x, y) for x, y in path_points(A.get('d')))
        elif tag in ('rect', 'image'):
            x, y, w, h = f('x'), f('y'), f('width'), f('height')
            out.extend(apply(m, px, py) for px, py in ((x, y), (x + w, y), (x, y + h), (x + w, y + h)))
        elif tag in ('circle', 'ellipse'):
            cx, cy = f('cx'), f('cy')
            rx, ry = (f('r'), f('r')) if tag == 'circle' else (f('rx'), f('ry'))
            out.extend(apply(m, px, py) for px, py in ((cx - rx, cy), (cx + rx, cy), (cx, cy - ry), (cx, cy + ry)))
        elif tag == 'line':
            out.extend((apply(m, f('x1'), f('y1')), apply(m, f('x2'), f('y2'))))
        elif tag in ('polygon', 'polyline'):
            v = [float(t) for t in re.split(r'[\s,]+', A.get('points', '').strip()) if t]
            out.extend(apply(m, v[k], v[k + 1]) for k in range(0, len(v) - 1, 2))
        elif tag == 'text':
            out.append(apply(m, f('x'), f('y')))
            return
        for c in e:
            walk(c, m)
    walk(g, ID)
    return out


GEO_ATTRS = {'x', 'y', 'width', 'height', 'cx', 'cy', 'r', 'rx', 'ry', 'd', 'points', 'x1', 'y1', 'x2', 'y2', 'transform',
             'stroke-width', 'font-size', 'id', 'gradientTransform'}


def _style(el, skip_text=False):
    """a layer without its geometry: what it is made of and how it is painted"""
    def walk(e, parent_has_text=False):
        tag = _local(e.tag)
        if skip_text and tag in ('text', 'tspan'):
            return ''
        has_text = any(_local(c.tag) == 'text' for c in e)
        if skip_text and parent_has_text and tag == 'path':
            return ''                                      # VectorCraft writes a text outline as a path beside it
        attrs = []
        for k, v in sorted(e.attrib.items()):
            k = _local(k)
            if k in GEO_ATTRS or k.startswith('data-'):
                continue
            if k == 'href' and v.startswith('data:'):
                v = 'data#' + sha(v.encode())
            attrs.append(f'{k}={v}')
        kids = ''.join(walk(c, has_text) for c in e)
        txt = '' if tag in ('text', 'tspan') and skip_text else (e.text or '').strip()
        return f'<{tag} {" ".join(attrs)}>{txt}{kids}</{tag}>'
    return sha(''.join(walk(c, any(_local(x.tag) == 'text' for x in el)) for c in el).encode())


def fit(base, now):
    """the even scale and move that takes the base points onto the new ones, or None"""
    if len(base) != len(now) or not base:
        return None
    bx = [p[0] for p in base]; by = [p[1] for p in base]
    nx = [p[0] for p in now]; ny = [p[1] for p in now]
    bw, bh = max(bx) - min(bx), max(by) - min(by)
    nw, nh = max(nx) - min(nx), max(ny) - min(ny)
    s = (nw + nh) / (bw + bh) if bw + bh > 1e-6 else 1.0
    tx, ty = min(nx) - s * min(bx), min(ny) - s * min(by)
    tol = max(1.0, 0.004 * max(nw, nh))
    if max(abs(s * p[0] + tx - q[0]) + abs(s * p[1] + ty - q[1]) for p, q in zip(base, now)) > 2 * tol:
        return None
    return (s, 0.0, 0.0, s, tx, ty)


# ---------------------------------------------------------------- reading a design's layers back

def _local(tag):
    return tag.rsplit('}', 1)[-1] if '}' in tag else tag


NUM = re.compile(r'-?\d+(?:\.\d+)?')


def _canon(el):
    """a layer's drawing as text that ignores what an editor rewrites without a change: number digits past one
    decimal, attribute order, data-* attributes, and image data (replaced by its hash)"""
    def walk(e):
        attrs = []
        for k, v in sorted(e.attrib.items()):
            k = _local(k)
            if k.startswith('data-') or (k == 'style' and not v.strip()):
                continue
            if k == 'href' and v.startswith('data:'):
                v = 'data#' + sha(v.encode())
            else:
                v = NUM.sub(lambda m: f'{round(float(m.group()), 1):g}', v)
            attrs.append(f'{k}={v}')
        kids = ''.join(walk(c) for c in e)
        return f'<{_local(e.tag)} {" ".join(attrs)}>{(e.text or "").strip()}{kids}</{_local(e.tag)}>'
    return ''.join(walk(c) for c in el)


def _texts(el):
    lines = []
    for t in el.iter():
        if _local(t.tag) == 'text':
            lines.append(''.join(t.itertext()).strip())
    return lines


def _first_text(el):
    for t in el.iter():
        if _local(t.tag) == 'text':
            return t
    return None


def layers_of(svg_path):
    """[(id, info)] for the top-level layers of a design SVG, in order (bottom first)"""
    root = ET.parse(str(svg_path)).getroot()
    out = []
    for g in root:
        i = g.attrib.get('id')
        if not i or _local(g.tag) in ('defs', 'style', 'title', 'desc', 'metadata'):
            continue
        ft = _first_text(g)
        info = {'tag': _local(g.tag), 'transform': g.attrib.get('transform', '').strip(), 'opacity': g.attrib.get('opacity', '').strip(),
                'visible': g.attrib.get('display', '') != 'none' and g.attrib.get('visibility', '') != 'hidden',
                'sig': sha(_canon(g).encode()), 'style': _style(g), 'pts': [[round(x, 2), round(y, 2)] for x, y in flatten(g)]}
        if ft is not None:
            info['text'] = '\n'.join(_texts(g))
            info['fill'] = ft.attrib.get('fill', '')
            info['size'] = ft.attrib.get('font-size', '')
            info['xy'], _ = _text_xy(ft)
            info['text_sig'] = sha(_canon_text(g).encode())
            info['rest'] = _style(g, skip_text=True)
            m = ID                                          # the first line's place and size on the page
            for e in _chain(g, ft):
                m = mul(m, parse_tf(e.attrib.get('transform', '')))
            ax, ay = apply(m, _num(ft.attrib.get('x', '0')) or 0.0, _num(ft.attrib.get('y', '0')) or 0.0)
            info['anchor'] = [round(ax, 2), round(ay, 2)]
            info['scale_page'] = round(abs(m[0] * m[3] - m[1] * m[2]) ** 0.5, 5)
            hl = []
            for t in g.iter():
                if _local(t.tag) == 'tspan' and t.attrib.get('fill') and t.attrib.get('fill') != info['fill'] and (t.text or '').strip():
                    hl.append(re.sub(r"[^\w']", '', t.text.strip()))
            info['highlight'] = hl
        out.append((i, info))
    return out


MATRIX = re.compile(r'^\s*(matrix|translate|scale)\(([^)]*)\)\s*$')


def _text_xy(t):
    """where a <text> starts, with a plain move or even scale in its own transform folded in (VectorCraft writes
    x=0 y=0 and puts the place in transform="matrix(1 0 0 1 x y)"); returns ([x, y] as text, scale)"""
    x, y = _num(t.attrib.get('x', '0')) or 0.0, _num(t.attrib.get('y', '0')) or 0.0
    tr = t.attrib.get('transform', '')
    m = MATRIX.match(tr) if tr else None
    if tr and not m:
        return [t.attrib.get('x', ''), t.attrib.get('y', '')], 1.0
    k = 1.0
    if m:
        v = [float(q) for q in re.split(r'[\s,]+', m.group(2).strip()) if q]
        if m.group(1) == 'translate':
            x, y = x + v[0], y + (v[1] if len(v) > 1 else 0)
        elif m.group(1) == 'scale':
            k = v[0]
            if len(v) > 1 and abs(v[1] - v[0]) > 1e-6:
                return [t.attrib.get('x', ''), t.attrib.get('y', '')], 1.0
            x, y = x * k, y * k
        else:
            a, b, c, d, e, f = v
            if abs(b) > 1e-6 or abs(c) > 1e-6 or abs(a - d) > 1e-6:
                return [t.attrib.get('x', ''), t.attrib.get('y', '')], 1.0
            k, x, y = a, a * x + e, d * y + f
    return [f'{round(x, 2):g}', f'{round(y, 2):g}'], k


def _chain(g, target):
    """the elements from g down to target, both included"""
    def find(e, path):
        if e is target:
            return path + [e]
        for c in e:
            r = find(c, path + [e])
            if r:
                return r
        return None
    return find(g, []) or [g, target]


def _canon_text(g):
    """a text layer without its words, fill, size and position: what else about it changed?"""
    c = ET.fromstring(ET.tostring(g))
    for t in c.iter():
        if _local(t.tag) in ('text', 'tspan'):
            for k in ('fill', 'font-size', 'x', 'y'):
                t.attrib.pop(k, None)
            if _local(t.tag) == 'text' and MATRIX.match(t.attrib.get('transform', '')):
                t.attrib.pop('transform', None)       # a plain move or scale is read as x, y and size
            t.text = ''
            for s in t:
                s.tail = ''
    return _canon(c)


def inner_markup(svg_path, layer_id):
    root = ET.parse(str(svg_path)).getroot()
    for g in root:
        if g.attrib.get('id') == layer_id:
            return ''.join(ET.tostring(c, encoding='unicode') for c in g).replace(f' xmlns="{SVG_NS}"', '').replace(f' xmlns:xlink="{XL_NS}"', '')
    return None


def _num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def edits(design, base, now, svg_path):
    """compare one design's layers (snapshot `base` vs saved `now`) and change `design` (the dict in the design file)
    to match; returns a list of plain sentences, one per change"""
    said = []
    layers = {l['id']: l for l in design['layers']}
    b, n = dict(base), dict(now)
    for lid, info in b.items():
        if lid not in layers:
            continue
        L = layers[lid]
        if lid not in n or not n[lid]['visible']:
            if not L.get('hidden'):
                L['hidden'] = True
                said.append(f'{lid}: removed in the editor, now hidden')
            continue
        cur = n[lid]
        if cur['opacity'] != info['opacity']:
            if cur['opacity']:
                L['opacity'] = _num(cur['opacity'])
            else:
                L.pop('opacity', None)
            said.append(f'{lid}: opacity {cur["opacity"] or 1}')
        if cur['sig'] == info['sig'] and cur['transform'] == info['transform']:
            continue
        M = parse_tf(L.get('transform', ''))
        if 'text' in cur and L.get('type') == 'text' and 'rest' in info and cur.get('rest') == info['rest']:
            if cur['text'] != info.get('text'):
                L['text'] = cur['text']
                said.append(f'{lid}: words now "{cur["text"]}"')
            if cur.get('highlight') != info.get('highlight'):
                L['highlight'] = cur.get('highlight') or []
                said.append(f'{lid}: coloured words {", ".join(L["highlight"]) or "none"}')
            if cur['fill'] != info.get('fill') and cur['fill']:
                L['fill'] = cur['fill']
                said.append(f'{lid}: colour {cur["fill"]}')
            if cur['size'] != info.get('size') and _num(cur['size']):
                L['size'] = _num(cur['size'])
                said.append(f'{lid}: size {cur["size"]}')
            k = cur['scale_page'] / info['scale_page'] if info.get('scale_page') else 1.0
            (bx, by), (cx, cy) = info['anchor'], cur['anchor']
            if abs(k - 1) > 0.01 or abs(cx - bx) + abs(cy - by) > 0.5:
                A = (k, 0.0, 0.0, k, cx - k * bx, cy - k * by)
                L['transform'] = fmt_tf(mul(A, M))
                said.append(f'{lid}: moved or resized ({L["transform"]})')
            continue
        if cur['style'] == info['style']:
            A = fit(info['pts'], cur['pts'])
            if A is not None:
                if abs(A[0] - 1) > 0.002 or abs(A[4]) + abs(A[5]) > 0.5:
                    L['transform'] = fmt_tf(mul(A, M))
                    said.append(f'{lid}: moved or resized ({L["transform"]})')
                continue
        L['frozen_svg'] = inner_markup(svg_path, lid)
        L['frozen_note'] = 'redrawn by hand in the editor; `thumbnail.py unfreeze` lets code draw it again'
        said.append(f'{lid}: redrawn by hand, kept as drawn (frozen)')
    # new layers drawn in the editor, and the order
    order = [lid for lid, _ in now]
    for i, lid in enumerate(order):
        if lid in layers:
            continue
        nid = re.sub(r'[^\w-]', '_', lid)
        nid = nid if re.match(r'[A-Za-z]', nid) else 'layer_' + nid
        while nid != lid and nid in layers:
            nid += '_'
        L = {'id': nid, 'type': 'svg', 'svg': inner_markup(svg_path, lid)}
        if n[lid]['transform']:
            L['transform'] = n[lid]['transform']
        layers[lid] = L
        said.append(f'{nid}: new drawing from the editor, kept')
    old = [l['id'] for l in design['layers']]
    new_list = [layers[lid] for lid in order if lid in layers]
    if [x for x in order if x in set(old)] != [x for x in old if x in set(order)]:
        said.append('layer order changed')
    for lid in old:           # layers not in the SVG (hidden) go back just above the layer that was below them
        if lid in set(order):
            continue
        ids = [y['id'] for y in new_list]
        below = [x for x in old[:old.index(lid)] if x in ids]
        new_list.insert(ids.index(below[-1]) + 1 if below else 0, layers[lid])
    design['layers'] = new_list
    return said


# ---------------------------------------------------------------- building and syncing

def folder(out, did):
    return Path(out) / 'thumbnails' / did


def file_sig(p):
    p = Path(p)
    return sha(p.read_bytes()) if p.exists() else None


def hand_edited(f):
    """has a person saved this design since it was last built or synced?"""
    snap = f / 'layers.snapshot.json'
    if not snap.exists():
        return False
    s = jload(snap)
    return file_sig(f / 'art.svg') != s.get('art_sig') or (s.get('master_sig') and file_sig(f / 'master.vectorcraft') != s.get('master_sig'))


def snapshot(f, editor):
    layers = layers_of(f / 'art.svg')
    jsave(f / 'layers.snapshot.json', {'synced': time.strftime('%Y-%m-%dT%H:%M:%S'), 'editor': editor,
                                       'art_sig': file_sig(f / 'art.svg'), 'master_sig': file_sig(f / 'master.vectorcraft'),
                                       'layers': [[i, x] for i, x in layers]})
    return layers


def manifest(f, did, editor, layers):
    man = {'format': 'vector_asset.v1', 'id': f'thumbnail_{did}', 'kind': 'static', 'editor': 'vectorcraft',
           'master': 'master.vectorcraft' if editor == 'vectorcraft' else 'art.svg', 'browser': {'svg': 'art.svg'},
           'anchors': [i for i, _ in layers], 'source': 'thumbnails.json (tools/thumb_designs.py)',
           'notes': 'a thumbnail design: edit in VectorCraft, save, then run tools/thumbnail.py sync'}
    jsave(f / 'asset.json', man)
    sh = f / 'sync.sh'
    sh.write_text('#!/bin/sh\n# after saving this design in VectorCraft (or editing art.svg): read the change back into thumbnails.json\n'
                  f'exec "{sys.executable}" -I "{HERE / "thumbnail.py"}" sync "{f.parent.parent}" --design {did}\n', encoding='utf-8')
    sh.chmod(0o755)
    (f / 'sync.cmd').write_text(f'@echo off\r\n"{sys.executable}" -I "{HERE / "thumbnail.py"}" sync "{f.parent.parent}" --design {did}\r\npause\r\n',
                                encoding='utf-8')


def publish(out, did, built_svg, built_png, use_vc=True, force=False):
    """put a freshly built design into its editor folder (unless a person has unsynced changes there)"""
    f = folder(out, did)
    f.mkdir(parents=True, exist_ok=True)
    if hand_edited(f) and not force:
        return f, 'kept', 'saved by hand since the last build: run `thumbnail.py sync` first, nothing overwritten'
    shutil.copyfile(built_svg, f / 'built.svg')
    shutil.copyfile(built_svg, f / 'art.svg')
    shutil.copyfile(built_png, f / 'preview.png')
    editor, note = 'svg', 'no vectorcraft-cli here: open art.svg in VectorCraft (or any SVG editor) and save it as SVG'
    if use_vc and vc_cli():
        master = f / 'master.vectorcraft'
        master.unlink(missing_ok=True)
        rc, o = vc(['convert', f / 'art.svg', master])
        if rc == 0 and master.exists():
            rc, o = vc(['run', '--in', master, '--export', f / 'art.svg'])      # the editor's own SVG is the diff base
            editor, note = 'vectorcraft', 'master.vectorcraft made'
        if rc != 0:
            editor, note = 'svg', f'vectorcraft-cli failed ({rc}): {o.strip()[-300:]}'
            shutil.copyfile(built_svg, f / 'art.svg')
            master.unlink(missing_ok=True)
    layers = snapshot(f, editor)
    manifest(f, did, editor, layers)
    return f, editor, note


def sync_design(out, doc, did):
    """read one edited design back; returns (changes, note)"""
    f = folder(out, did)
    snap = f / 'layers.snapshot.json'
    if not snap.exists():
        return [], 'never built'
    s = jload(snap)
    master = f / 'master.vectorcraft'
    note = ''
    if master.exists() and file_sig(master) != s.get('master_sig'):
        if not vc_cli():
            return [], 'master.vectorcraft changed but vectorcraft-cli is not set up here (VECTORCRAFT_CLI): export art.svg from VectorCraft instead'
        rc, o = vc(['run', '--in', master, '--export', f / 'art.svg'])
        if rc != 0:
            raise SystemExit(f'vectorcraft-cli could not export {master}: {o[-400:]}')
        note = 'exported from master.vectorcraft'
    elif master.exists() and file_sig(f / 'art.svg') != s.get('art_sig') and vc_cli():
        rc, o = vc(['convert', f / 'art.svg', master])           # the SVG was edited: the master follows it
        if rc == 0:
            rc, o = vc(['run', '--in', master, '--export', f / 'art.svg'])
        note = 'art.svg edited; master.vectorcraft remade from it'
    if file_sig(f / 'art.svg') == s.get('art_sig'):
        return [], 'no change'
    design = next(d for d in doc['designs'] if d['id'] == did)
    said = edits(design, s['layers'], layers_of(f / 'art.svg'), f / 'art.svg')
    return said, note or 'art.svg edited'


def contact(pngs, names, pick, path):
    from PIL import Image, ImageDraw, ImageFont
    n = len(pngs)
    cols = 2 if n > 1 else 1
    rows = (n + cols - 1) // cols
    tw, th = 640, 360
    sheet = Image.new('RGB', (tw * cols, (th + 34) * rows), (12, 12, 12))
    font = ImageFont.truetype(str(STUDIO / 'fonts' / 'Inter-SemiBold.otf'), 20)
    for i, (p, name) in enumerate(zip(pngs, names)):
        im = Image.open(p).convert('RGB').resize((tw, th), Image.LANCZOS)
        x, y = (i % cols) * tw, (i // cols) * (th + 34)
        sheet.paste(im, (x, y + 34))
        d = ImageDraw.Draw(sheet)
        d.text((x + 10, y + 6), name + ('   (the thumbnail)' if name.split(' ')[0] == pick else ''), fill=(255, 211, 77) if name.split(' ')[0] == pick else (230, 230, 230), font=font)
        if name.split(' ')[0] == pick:
            d.rectangle([x, y + 34, x + tw - 1, y + 34 + th - 1], outline=(255, 211, 77), width=5)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, 'JPEG', quality=86)
