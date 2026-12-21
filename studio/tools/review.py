"""Review stops for pipeline.py: a contact sheet per stage, a review page and fix notes.

pipeline.py calls this module; you can also build the sheets on their own:
  python -I tools/review.py sheet STAGE_ID OUT_DIR FILE [FILE ...]

What a contact sheet shows, by the kind of file a stage left behind:
  video  (.mp4 .mkv .mov .webm)  one file: 8 frames across its length; several: the middle frame of each (up to 24)
  sound  (.wav .mp3 .flac .ogg)  a waveform with length, peak and RMS; loudness (LUFS, true peak) for up to 3 files
  model  (.glb)                  a clay render from the front, three-quarter and side (no Blender needed)
  picture (.png .jpg .webp)      thumbnails
  data   (.json)                 the numbers in it (top-level values and list lengths)
  text   (anything else)         the first lines
Everything goes to OUT/review/<stage>/sheet.jpg and summary.json. When a sheet is rebuilt, the old one is kept
as prev.jpg and summary.json lists what changed (files and numbers), so a fix round can be checked against the last.

Fix notes live in OUT/review/notes.md, one '## stage' section per stage, one '- [ ] note' line per note. You, an
editor or an LLM can edit that file by hand; pipeline.py note/resolve/notes read and write the same file.
No network, no GPU: ffmpeg, numpy and Pillow only.
"""
import html
import io
import json
import math
import re
import shutil
import struct
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))

VIDEO = {'.mp4', '.mkv', '.mov', '.webm', '.avi'}
AUDIO = {'.wav', '.mp3', '.flac', '.ogg', '.m4a'}
MODEL = {'.glb'}
IMAGE = {'.png', '.jpg', '.jpeg', '.webp'}
DATA = {'.json'}
W = 1280
BG, PANEL, INK, DIM, ACC = (17, 22, 29), (27, 34, 44), (230, 237, 243), (139, 152, 165), (126, 224, 195)


def now():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def tool(name):
    try:
        from paths import P
        v = P(name, '')
        if v:
            return v
    except (Exception, SystemExit):  # noqa: BLE001
        pass
    return name.lower()


FFMPEG, FFPROBE = tool('FFMPEG'), tool('FFPROBE')


def font(size):
    for f in ('DejaVuSans.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 'C:/Windows/Fonts/segoeui.ttf',
              'C:/Windows/Fonts/arial.ttf', '/System/Library/Fonts/Supplemental/Arial.ttf'):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


F_BIG, F_MID, F_SMALL = font(22), font(15), font(12)


def kind_of(p):
    s = Path(p).suffix.lower()
    return ('video' if s in VIDEO else 'audio' if s in AUDIO else 'model' if s in MODEL else
            'image' if s in IMAGE else 'data' if s in DATA else 'text')


def human(n):
    return f'{n / 1e6:.1f} MB' if n >= 1e6 else f'{n / 1e3:.0f} kB'


# ---------------------------------------------------------------- probing
def probe(path):
    try:
        r = subprocess.run([FFPROBE, '-v', 'error', '-show_entries',
                            'format=duration:stream=codec_type,width,height,avg_frame_rate,sample_rate,channels',
                            '-of', 'json', str(path)], capture_output=True, text=True, timeout=60)
        d = json.loads(r.stdout or '{}')
    except Exception:  # noqa: BLE001
        return {}
    info = {'duration_s': round(float(d.get('format', {}).get('duration') or 0), 2)}
    for s in d.get('streams', []):
        if s.get('codec_type') == 'video' and 'width' not in info:
            info['width'], info['height'] = s.get('width'), s.get('height')
            num, _, den = (s.get('avg_frame_rate') or '0/1').partition('/')
            try:
                info['fps'] = round(float(num) / float(den or 1), 2)
            except (ValueError, ZeroDivisionError):
                pass
        elif s.get('codec_type') == 'audio' and 'sample_rate' not in info:
            info['sample_rate'], info['channels'] = int(s.get('sample_rate') or 0), s.get('channels')
    info['has_audio'] = 'sample_rate' in info
    return info


def frame(path, t, width):
    r = subprocess.run([FFMPEG, '-v', 'error', '-ss', f'{max(0.0, t):.3f}', '-i', str(path), '-frames:v', '1',
                        '-vf', f'scale={width}:-2', '-f', 'image2pipe', '-vcodec', 'png', '-'],
                       capture_output=True, timeout=120)
    if r.returncode or not r.stdout:
        return None
    return Image.open(io.BytesIO(r.stdout)).convert('RGB')


RATE = 48000


def samples(path):
    """-> (mono mix for the waveform, peak over every channel) at 48 kHz, no level change."""
    r = subprocess.run([FFMPEG, '-v', 'error', '-i', str(path), '-ac', '2', '-ar', str(RATE), '-af', 'pan=stereo|c0=c0|c1=c1',
                        '-f', 'f32le', '-'], capture_output=True, timeout=300)
    if r.returncode:
        r = subprocess.run([FFMPEG, '-v', 'error', '-i', str(path), '-ac', '2', '-ar', str(RATE), '-f', 'f32le', '-'],
                           capture_output=True, timeout=300)
    x = np.frombuffer(r.stdout, dtype='<f4').reshape(-1, 2) if r.returncode == 0 else np.zeros((0, 2), 'f4')
    return x.mean(1), (float(np.abs(x).max()) if len(x) else 0.0)


def loudness(path):
    r = subprocess.run([FFMPEG, '-nostats', '-hide_banner', '-i', str(path), '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True, errors='replace', timeout=600)
    tail = r.stderr[r.stderr.rfind('Summary:'):] if 'Summary:' in r.stderr else ''
    out = {}
    m = re.search(r'I:\s*(-?[\d.]+|-inf)\s*LUFS', tail)
    if m and m.group(1) != '-inf':
        out['lufs'] = float(m.group(1))
    m = re.search(r'Peak:\s*(-?[\d.]+|-inf)\s*dBFS', tail)
    if m and m.group(1) != '-inf':
        out['true_peak_db'] = float(m.group(1))
    m = re.search(r'LRA:\s*([\d.]+)\s*LU', tail)
    if m:
        out['lra'] = float(m.group(1))
    return out


# ---------------------------------------------------------------- GLB clay render
COMP = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def read_glb(path):
    b = Path(path).read_bytes()
    if b[:4] != b'glTF':
        raise ValueError('not a GLB')
    off, doc, binc = 12, None, b''
    while off + 8 <= len(b):
        clen, ctype = struct.unpack_from('<I4s', b, off)
        if ctype == b'JSON':
            doc = json.loads(b[off + 8:off + 8 + clen].decode('utf-8'))
        elif ctype == b'BIN\x00':
            binc = b[off + 8:off + 8 + clen]
        off += 8 + clen
    return doc, binc


def accessor(g, binc, i):
    a = g['accessors'][i]
    if 'bufferView' not in a or a.get('sparse'):
        return None
    bv = g['bufferViews'][a['bufferView']]
    dt = np.dtype('<' + COMP[a['componentType']])
    n = NCOMP[a['type']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride') or dt.itemsize * n
    arr = np.ndarray((a['count'], n), dtype=dt, buffer=binc, offset=off, strides=(stride, dt.itemsize))
    return np.array(arr, dtype=np.float64 if a['componentType'] == 5126 else np.int64)


def node_matrix(nd):
    if 'matrix' in nd:
        return np.array(nd['matrix'], dtype=float).reshape(4, 4).T
    t = np.array(nd.get('translation', [0, 0, 0]), float)
    x, y, z, w = nd.get('rotation', [0, 0, 0, 1])
    s = np.array(nd.get('scale', [1, 1, 1]), float)
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    m = np.eye(4)
    m[:3, :3] = r * s
    m[:3, 3] = t
    return m


def glb_triangles(path):
    """-> (tris N x 3 x 3 world positions, colours N x 3 in 0..1, info)"""
    g, binc = read_glb(path)
    nodes, meshes, mats = g.get('nodes', []), g.get('meshes', []), g.get('materials', [])
    scene = g.get('scenes', [{}])[g.get('scene', 0)] if g.get('scenes') else {'nodes': list(range(len(nodes)))}
    tris, cols = [], []

    def walk(i, parent):
        nd = nodes[i]
        m = parent @ node_matrix(nd)
        if 'mesh' in nd:
            for prim in meshes[nd['mesh']].get('primitives', []):
                if prim.get('mode', 4) != 4 or 'POSITION' not in prim.get('attributes', {}):
                    continue
                pos = accessor(g, binc, prim['attributes']['POSITION'])
                if pos is None:
                    continue
                idx = accessor(g, binc, prim['indices']).ravel() if 'indices' in prim else np.arange(len(pos))
                idx = idx[: len(idx) // 3 * 3].reshape(-1, 3)
                wp = (np.c_[pos, np.ones(len(pos))] @ m.T)[:, :3]
                tris.append(wp[idx])
                c = [0.78, 0.76, 0.72]
                if 'material' in prim and prim['material'] < len(mats):
                    pbr = mats[prim['material']].get('pbrMetallicRoughness', {})
                    f = pbr.get('baseColorFactor', [1, 1, 1, 1])[:3]
                    if f != [1, 1, 1] or 'baseColorTexture' not in pbr:
                        c = f
                cols.append(np.tile(np.array(c, float), (len(idx), 1)))
        for ch in nd.get('children', []):
            walk(ch, m)

    for r in scene.get('nodes', []):
        walk(r, np.eye(4))
    if not tris:
        return np.zeros((0, 3, 3)), np.zeros((0, 3)), {'triangles': 0}
    t = np.concatenate(tris)
    lo, hi = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
    return t, np.concatenate(cols), {'triangles': int(len(t)), 'size_m': [round(float(v), 3) for v in hi - lo],
                                     'skins': len(g.get('skins', [])), 'animations': len(g.get('animations', []))}


def clay(tris, cols, yaw_deg, size=256, budget=2_500_000, seed=0):
    """Orthographic clay render of triangles turned by yaw about +Y, seen from +Z, by z-buffered sample splats."""
    img = np.zeros((size, size, 3), np.uint8)
    img[:] = (52, 58, 68)
    if len(tris) == 0:
        return Image.fromarray(img)
    a = math.radians(yaw_deg)
    rot = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    p = tris @ rot.T
    flat = p.reshape(-1, 3)
    lo, hi = flat.min(0), flat.max(0)
    span = max(hi[0] - lo[0], hi[1] - lo[1], 1e-6)
    sc = (size * 0.9) / span
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    light = np.array([-0.45, 0.6, 0.66])
    shade = 0.28 + 0.72 * np.abs(n @ light)
    e1, e2 = p[:, 1, :2] - p[:, 0, :2], p[:, 2, :2] - p[:, 0, :2]
    area = 0.5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) * sc * sc
    k = np.maximum(1, np.ceil(area * 5.0)).astype(np.int64)
    if k.sum() > budget:
        k = np.maximum(1, (k * budget / k.sum()).astype(np.int64))
    ti = np.repeat(np.arange(len(p)), k)
    rng = np.random.default_rng(seed)
    u, v = rng.random(len(ti)), rng.random(len(ti))
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    pts = p[ti, 0] + u[:, None] * (p[ti, 1] - p[ti, 0]) + v[:, None] * (p[ti, 2] - p[ti, 0])
    pts = np.concatenate([pts, flat])
    ti = np.concatenate([ti, np.repeat(np.arange(len(p)), 3)])
    x = ((pts[:, 0] - cx) * sc + size / 2).astype(np.int64)
    y = (size / 2 - (pts[:, 1] - cy) * sc).astype(np.int64)
    ok = (x >= 0) & (x < size) & (y >= 0) & (y < size)
    x, y, z, ti = x[ok], y[ok], pts[ok, 2], ti[ok]
    order = np.argsort(z)            # far (small z) first, near written last wins
    x, y, ti = x[order], y[order], ti[order]
    col = (np.clip(cols[ti] * shade[ti, None], 0, 1) * 255).astype(np.uint8)
    img[y, x] = col
    # fill single-pixel gaps between splats: an empty pixel with 6+ filled neighbours takes their mean
    mask = np.zeros((size, size), bool)
    mask[y, x] = True
    pad = np.pad(mask, 1)
    padi = np.pad(img.astype(np.int32), ((1, 1), (1, 1), (0, 0)))
    cnt, acc = np.zeros((size, size), np.int32), np.zeros((size, size, 3), np.int32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                m = pad[1 + dy:1 + dy + size, 1 + dx:1 + dx + size]
                cnt += m
                acc += padi[1 + dy:1 + dy + size, 1 + dx:1 + dx + size] * m[..., None]
    hole = ~mask & (cnt >= 6)
    img[hole] = (acc[hole] / cnt[hole, None]).astype(np.uint8)
    return Image.fromarray(img)


# ---------------------------------------------------------------- drawing helpers
def label(im, text, xy=(6, 4), f=None):
    d = ImageDraw.Draw(im)
    f = f or F_SMALL
    bb = d.textbbox(xy, text, font=f)
    d.rectangle((bb[0] - 3, bb[1] - 2, bb[2] + 3, bb[3] + 2), fill=(0, 0, 0))
    d.text(xy, text, font=f, fill=INK)
    return im


def text_tile(title, lines, width, max_lines=10):
    lines = [l[:140] for l in lines][:max_lines]
    h = 30 + 17 * max(1, len(lines)) + 8
    im = Image.new('RGB', (width, h), PANEL)
    d = ImageDraw.Draw(im)
    d.text((10, 7), title, font=F_MID, fill=ACC)
    for i, l in enumerate(lines):
        d.text((10, 30 + 17 * i), l, font=F_SMALL, fill=INK)
    return im


def grid(tiles, cols, gap=6):
    if not tiles:
        return None
    tw = max(t.width for t in tiles)
    rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
    hs = [max(t.height for t in r) for r in rows]
    im = Image.new('RGB', (cols * tw + (cols - 1) * gap, sum(hs) + gap * (len(rows) - 1)), BG)
    y = 0
    for r, h in zip(rows, hs):
        for j, t in enumerate(r):
            im.paste(t, (j * (tw + gap), y))
        y += h + gap
    return im


def wave_img(x, width, height, peak_db=None):
    im = Image.new('RGB', (width, height), PANEL)
    d = ImageDraw.Draw(im)
    mid = height // 2
    d.line((0, mid, width, mid), fill=(60, 70, 82))
    if len(x):
        cols = np.array_split(x, width)
        for i, c in enumerate(cols):
            if len(c):
                a, b = float(c.min()), float(c.max())
                d.line((i, mid - b * (mid - 4), i, mid - a * (mid - 4)), fill=(63, 184, 255))
        # clipping marks
        for i, c in enumerate(cols):
            if len(c) and float(np.abs(c).max()) >= 0.999:
                d.line((i, 0, i, 5), fill=(255, 93, 93))
    return im


def flatten_numbers(doc, prefix='', depth=0, out=None):
    out = [] if out is None else out
    if isinstance(doc, dict):
        for k, v in doc.items():
            key = f'{prefix}{k}'
            if isinstance(v, bool) or v is None:
                out.append((key, v))
            elif isinstance(v, (int, float)):
                out.append((key, v))
            elif isinstance(v, str):
                if len(v) <= 48 and '/' not in v and '\\' not in v:
                    out.append((key, v))
            elif isinstance(v, list):
                out.append((key + '[]', len(v)))
            elif isinstance(v, dict) and depth < 1:
                flatten_numbers(v, key + '.', depth + 1, out)
    elif isinstance(doc, list):
        out.append((prefix + '[]', len(doc)))
    return out


# ---------------------------------------------------------------- the sheet
def file_sig(p):
    """Size and a hash of the whole file (or of its first, middle and last MB when it is over 64 MB), so a stage
    that re-ran and wrote the same bytes does not show up as changed."""
    import hashlib
    p = Path(p)
    n = p.stat().st_size
    h = hashlib.sha1()
    with open(p, 'rb') as fh:
        if n <= 64 << 20:
            for chunk in iter(lambda: fh.read(1 << 20), b''):
                h.update(chunk)
        else:
            for off in (0, n // 2, n - (1 << 20)):
                fh.seek(off)
                h.update(fh.read(1 << 20))
    return f'{n}:{h.hexdigest()[:16]}'


def build_sheet(stage, title, files, out_dir, tail=None, wall_s=None):
    """Make out_dir/sheet.jpg and out_dir/summary.json for one stage. Returns the summary."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    prev = None
    if (out_dir / 'summary.json').exists():
        try:
            prev = json.loads((out_dir / 'summary.json').read_text(encoding='utf-8'))
        except Exception:  # noqa: BLE001
            prev = None
    files = [Path(f) for f in files if Path(f).is_file()]
    by = {}
    for f in files:
        by.setdefault(kind_of(f), []).append(f)
    facts, sections = {}, []

    vids = by.get('video', [])
    if len(vids) == 1:
        f = vids[0]
        info = probe(f)
        facts[f.name] = info
        dur = info.get('duration_s') or 0
        shots = [frame(f, dur * (i + 0.5) / 8, 312) for i in range(8)]
        tiles = [label(s, f'{dur * (i + 0.5) / 8:5.1f}s') for i, s in enumerate(shots) if s is not None]
        sections.append((f'{f.name}  {info.get("width")}x{info.get("height")}  {info.get("fps")} fps  {dur:.2f} s'
                         + ('  + sound' if info.get('has_audio') else ''), grid(tiles, 4)))
    elif vids:
        tiles = []
        for f in vids[:24]:
            info = probe(f)
            facts[f.name] = info
            s = frame(f, (info.get('duration_s') or 0) / 2, 312)
            if s is not None:
                tiles.append(label(s, f'{f.stem}  {info.get("duration_s", 0):.1f}s'))
        more = f'  (first 24 of {len(vids)})' if len(vids) > 24 else ''
        sections.append((f'{len(vids)} clips, middle frame of each{more}', grid(tiles, 4)))

    auds = by.get('audio', [])
    if auds:
        tiles = []
        wide = len(auds) <= 2
        for f in auds[:24]:
            x, peak = samples(f)
            info = {'duration_s': round(len(x) / RATE, 2)}
            if len(x):
                info['peak_db'] = round(20 * math.log10(max(1e-9, peak)), 1)
                info['rms_db'] = round(20 * math.log10(max(1e-9, float(np.sqrt(np.mean(x.astype(np.float64) ** 2))))), 1)
            if len(auds) <= 3:
                info.update(loudness(f))
            facts[f.name] = info
            w = W if wide else 312
            im = wave_img(x, w, 110 if wide else 70)
            extra = f'  {info["lufs"]} LUFS  TP {info.get("true_peak_db")} dB' if 'lufs' in info else ''
            label(im, f'{f.name}  {info["duration_s"]}s  peak {info.get("peak_db")} dB{extra}')
            tiles.append(im)
        sections.append(('sound', grid(tiles, 1 if wide else 4)))

    mods = by.get('model', [])
    if mods:
        tiles = []
        for f in mods[:8]:
            try:
                tris, cols, info = glb_triangles(f)
            except Exception as e:  # noqa: BLE001
                facts[f.name] = {'error': str(e)}
                continue
            facts[f.name] = info
            views = [clay(tris, cols, yaw, 200) for yaw in (0, 45, 90)]
            strip = grid(views, 3, gap=2)
            label(strip, f'{f.stem}  {info["triangles"]} tris  {info["size_m"]} m'
                         + (f'  {info["skins"]} skin' if info.get('skins') else '')
                         + (f'  {info["animations"]} anim' if info.get('animations') else ''))
            tiles.append(strip)
        sections.append(('models in clay, turned 0, 45 and 90 degrees', grid(tiles, 2)))

    imgs = by.get('image', [])
    if imgs:
        tiles = []
        for f in imgs[:24]:
            try:
                im = Image.open(f).convert('RGB')
            except Exception:  # noqa: BLE001
                continue
            facts[f.name] = {'width': im.width, 'height': im.height}
            im.thumbnail((312, 312))
            tile = Image.new('RGB', (312, 200), PANEL)
            im.thumbnail((312, 200))
            tile.paste(im, ((312 - im.width) // 2, (200 - im.height) // 2))
            tiles.append(label(tile, f.name))
        sections.append(('pictures', grid(tiles, 4)))

    data = by.get('data', [])
    if data:
        tiles = []
        for f in data[:12]:
            try:
                nums = flatten_numbers(json.loads(f.read_text(encoding='utf-8')))
            except Exception as e:  # noqa: BLE001
                nums = [('error', str(e)[:80])]
            facts[f.name] = {k: v for k, v in nums[:40]}
            tiles.append(text_tile(f'{f.name}  ({human(f.stat().st_size)})', [f'{k}: {v}' for k, v in nums], 627, 12))
        sections.append(('numbers', grid(tiles, 2)))

    texts = by.get('text', [])
    if texts:
        tiles = []
        for f in texts[:8]:
            try:
                lines = [l for l in f.read_text(encoding='utf-8', errors='replace').splitlines() if l.strip()]
            except Exception:  # noqa: BLE001
                lines = []
            facts[f.name] = {'lines': len(lines)}
            tiles.append(text_tile(f'{f.name}  ({len(lines)} lines)', lines, 627, 9))
        sections.append(('text', grid(tiles, 2)))

    for f in files:
        facts.setdefault(f.name, {})['size'] = f.stat().st_size

    # what changed since the last sheet
    changed = []
    sigs = {f.name: file_sig(f) for f in files}
    if prev:
        old = prev.get('files', {})
        for name, sig in sigs.items():
            if name not in old:
                changed.append(f'new file {name}')
            elif old[name] != sig and re.fullmatch(r'\d+:[0-9a-f]{16}', old[name] or ''):   # older sheets kept mtimes
                diffs = []
                for k, v in facts.get(name, {}).items():
                    ov = prev.get('facts', {}).get(name, {}).get(k)
                    if k != 'size' and ov is not None and ov != v and not isinstance(v, (list, dict)):
                        diffs.append(f'{k} {ov} -> {v}')
                changed.append(f'{name} changed' + (': ' + ', '.join(diffs[:4]) if diffs else ''))
        for name in old:
            if name not in sigs:
                changed.append(f'gone {name}')

    # compose
    head_h = 64
    blocks = []
    for cap, im in sections:
        if im is None:
            continue
        cap_im = Image.new('RGB', (W, 26), BG)
        ImageDraw.Draw(cap_im).text((2, 5), cap, font=F_MID, fill=DIM)
        if im.width > W:
            im = im.resize((W, round(im.height * W / im.width)))
        blocks += [cap_im, im]
    if changed:
        blocks.append(text_tile('changed since the last review', changed, W, 8))
    if tail:
        blocks.append(text_tile('last lines of the tool', list(tail)[-6:], W, 6))
    if not blocks:
        blocks.append(text_tile('nothing to look at', ['this stage left no files'], W, 2))
    H = head_h + sum(b.height + 8 for b in blocks) + 10
    sheet = Image.new('RGB', (W + 32, H), BG)
    d = ImageDraw.Draw(sheet)
    d.text((16, 12), f'{stage}  -  {title}', font=F_BIG, fill=INK)
    sub = f'{len(files)} files  ·  {human(sum(f.stat().st_size for f in files))}' + (f'  ·  {wall_s} s' if wall_s else '') + f'  ·  {now()}'
    d.text((16, 40), sub, font=F_SMALL, fill=DIM)
    y = head_h
    for b in blocks:
        sheet.paste(b, (16, y))
        y += b.height + 8
    if (out_dir / 'sheet.jpg').exists():
        shutil.copyfile(out_dir / 'sheet.jpg', out_dir / 'prev.jpg')
    sheet.save(out_dir / 'sheet.jpg', quality=86)
    summary = dict(format='review_sheet.v1', stage=stage, title=title, built=now(), files=sigs, facts=facts,
                   changed=changed, sheet='sheet.jpg', prev='prev.jpg' if (out_dir / 'prev.jpg').exists() else None)
    if prev:
        (out_dir / 'prev.json').write_text(json.dumps(prev, indent=1) + '\n', encoding='utf-8')
    (out_dir / 'summary.json').write_text(json.dumps(summary, indent=1, default=str) + '\n', encoding='utf-8')
    return summary


# ---------------------------------------------------------------- fix notes (notes.md)
NOTE = re.compile(r'^\s*-\s*\[( |x|X)\]\s*(.+?)\s*$')
HEAD = re.compile(r'^##\s+(\S+)')


def notes_path(out):
    return Path(out) / 'review' / 'notes.md'


def read_notes(out):
    """-> {stage: [{'done': bool, 'text': str}]} in file order."""
    p = notes_path(out)
    res, cur = {}, None
    if not p.exists():
        return res
    for line in p.read_text(encoding='utf-8').splitlines():
        m = HEAD.match(line)
        if m:
            cur = m.group(1)
            res.setdefault(cur, [])
            continue
        m = NOTE.match(line)
        if m and cur:
            res[cur].append({'done': m.group(1) != ' ', 'text': m.group(2)})
    return res


def write_notes(out, notes, job_name='job', order=None):
    p = notes_path(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    stages = list(order or []) + [s for s in notes if s not in (order or [])]
    lines = [f'# Review notes: {job_name}', '',
             '<!-- One "## stage" section per stage. A note is a line "- [ ] what to fix". Tick it "- [x]" once it is',
             '     fixed. pipeline.py fix re-runs from the first stage with an open note. Edit by hand or with',
             '     pipeline.py note / resolve; both work on this same file. -->', '']
    for s in stages:
        if not notes.get(s):
            continue
        lines.append(f'## {s}')
        lines += [f'- [{"x" if n["done"] else " "}] {n["text"]}' for n in notes[s]]
        lines.append('')
    p.write_text('\n'.join(lines), encoding='utf-8')
    return p


def open_notes(out):
    return {s: [n for n in ns if not n['done']] for s, ns in read_notes(out).items() if any(not n['done'] for n in ns)}


# ---------------------------------------------------------------- review page
def review_page(st, out, job_path, notes):
    """OUT/review/index.html: every stage's sheet, what changed, its notes and the commands to answer."""
    out = Path(out)
    jp = Path(job_path).as_posix()
    py = 'python -I tools/pipeline.py'
    parts = []
    for i, s in enumerate(st['stages'], 1):
        rv = s.get('review') or {}
        state = rv.get('state', 'not reviewed')
        sheet = out / 'review' / s['id'] / 'sheet.jpg'
        summ = {}
        if (out / 'review' / s['id'] / 'summary.json').exists():
            summ = json.loads((out / 'review' / s['id'] / 'summary.json').read_text(encoding='utf-8'))
        img = (f'<a href="{s["id"]}/sheet.jpg"><img src="{s["id"]}/sheet.jpg" loading="lazy"></a>' if sheet.exists()
               else '<p class="dim">no sheet yet</p>')
        prev = (f'<details><summary>last sheet, before the newest run</summary><img src="{s["id"]}/prev.jpg" loading="lazy"></details>'
                if (out / 'review' / s['id'] / 'prev.jpg').exists() else '')
        changed = ''.join(f'<li>{html.escape(c)}</li>' for c in summ.get('changed', []))
        changed = f'<ul class="changed">{changed}</ul>' if changed else ''
        ns = ''.join(f'<li class="{"done" if n["done"] else "open"}">{"&#10003;" if n["done"] else "&#9675;"} {html.escape(n["text"])}</li>'
                     for n in notes.get(s['id'], []))
        ns = f'<ul class="notes">{ns}</ul>' if ns else ''
        cmd_ok = f'{py} approve "{jp}" {s["id"]}'
        parts.append(
            f'<section id="{s["id"]}" class="{html.escape(state)}"><h2><span class="n">{i}</span> {html.escape(s["id"])} '
            f'<span class="chip {html.escape(state)}">{html.escape(state)}</span>'
            f'{"" if s["title"] == s["id"] else " <small>" + html.escape(s["title"]) + "</small>"}</h2>'
            f'{changed}{ns}{img}{prev}'
            f'<div class="answer"><code>{html.escape(cmd_ok)}</code> <button data-c="{html.escape(cmd_ok)}">copy</button>'
            f'<br><input placeholder="what should change here?" data-stage="{s["id"]}"> <button class="note">copy note command</button></div>'
            f'</section>')
    css = ('body{margin:0;background:#0d1117;color:#e6edf3;font:15px/1.45 Segoe UI,Inter,system-ui,sans-serif}'
           'header{padding:18px 26px;border-bottom:1px solid #222b36;background:#11161d}h1{margin:0;font-size:21px}'
           '.dim{color:#8b98a5}section{margin:18px 26px;padding:14px 16px;background:#11161d;border:1px solid #202a35;border-radius:9px}'
           'section.waiting{border-color:#3fb8ff}section.notes{border-color:#ffb020}h2{margin:0 0 8px;font-size:17px}'
           'h2 small{color:#8b98a5;font-weight:400}.n{display:inline-block;width:24px;height:24px;border-radius:50%;background:#1f2a37;text-align:center;font-size:12px;line-height:24px}'
           '.chip{font-size:11px;text-transform:uppercase;padding:1px 8px;border-radius:9px;background:#6b7280;color:#0d1117;font-weight:700}'
           '.chip.approved{background:#2ec46b}.chip.waiting{background:#3fb8ff}.chip.notes{background:#ffb020}'
           'img{max-width:100%;border-radius:6px;margin-top:8px}ul{margin:6px 0;padding-left:18px}.changed{color:#ffd27a}'
           '.notes .open{color:#ffb020}.notes .done{color:#6b7280;text-decoration:line-through}'
           '.answer{margin-top:8px;font-size:13px}code{background:#0a0e13;padding:2px 6px;border-radius:4px}'
           'input{width:60%;margin-top:6px;background:#0a0e13;color:#e6edf3;border:1px solid #2b3644;border-radius:5px;padding:5px}'
           'button{background:#1f2a37;color:#e6edf3;border:1px solid #2b3644;border-radius:5px;padding:3px 9px;cursor:pointer}')
    js = ('document.querySelectorAll("button[data-c]").forEach(b=>b.onclick=()=>navigator.clipboard.writeText(b.dataset.c));'
          'document.querySelectorAll("button.note").forEach(b=>b.onclick=()=>{const i=b.previousElementSibling;'
          f'const t=i.value.replace(/"/g,"\'");navigator.clipboard.writeText(`{py} note "{jp}" ${{i.dataset.stage}} "${{t}}"`);b.textContent="copied"}});')
    open_n = sum(1 for ns in notes.values() for n in ns if not n['done'])
    page = (f'<!doctype html><html><head><meta charset="utf-8"><title>review - {html.escape(st["name"])}</title>'
            f'<style>:root{{color-scheme:dark}}{css}</style></head><body><header><h1>Review: {html.escape(st["title"] or st["name"])}</h1>'
            f'<div class="dim">{st["progress"]["done"]} / {st["progress"]["total"]} stages done &middot; {open_n} open fix notes &middot; '
            f'notes file: <code>review/notes.md</code> &middot; built {now()}</div>'
            f'<div class="dim">Answer each stage: <code>approve</code> it, or add a note and run <code>{py} fix "{html.escape(jp)}"</code>.</div></header>'
            + '\n'.join(parts) + f'<script>{js}</script></body></html>\n')
    (out / 'review').mkdir(parents=True, exist_ok=True)
    (out / 'review' / 'index.html').write_text(page, encoding='utf-8')
    return out / 'review' / 'index.html'


def main():
    if len(sys.argv) >= 4 and sys.argv[1] == 'sheet':
        s = build_sheet(sys.argv[2], sys.argv[2], sys.argv[4:], sys.argv[3])
        print(json.dumps({k: s[k] for k in ('stage', 'changed')}, indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main())
