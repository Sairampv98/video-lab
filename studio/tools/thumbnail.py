"""Thumbnail: 3 or 4 designed pictures for the video's page, from its title and plot, and the one picked as
thumbnail.jpg (1280x720, under 2 MB, what YouTube takes). CPU only. Details: studio/THUMBNAILS.md.

    python -I tools/thumbnail.py SCRIPT.json --video OUT/graded.mkv --timeline OUT/timeline.json --out OUT
        -> OUT/thumbnails/<design>/art.svg        a layered SVG (one <g id> per layer) to change in VectorCraft
           OUT/thumbnails/<design>/master.vectorcraft   the same, in VectorCraft's own format (when vectorcraft-cli is set up)
           OUT/thumbnails/<design>/preview.png    the picture
           OUT/thumbnail.jpg                      the design the file picks ("pick")
           OUT/thumbnail.json                     what was made, and from what
           OUT/work/thumbnail/candidates.jpg      all designs side by side, for the review desk
    python -I tools/thumbnail.py sync OUT [--design ID]
        after a design was changed and saved in VectorCraft (or art.svg edited): writes the change into the project's
        thumbnails.json (so a rebuild keeps it), redraws the picture from the edited SVG and refreshes thumbnail.jpg
    python -I tools/thumbnail.py pick OUT DESIGN
        makes another design the thumbnail at once (the review desk's Choices page uses it)
    python -I tools/thumbnail.py unfreeze OUT DESIGN LAYER
        a layer redrawn by hand is kept as drawn ("frozen"); this lets code draw it again
    python -I tools/thumbnail.py SCRIPT.json ... --frame-only
        the older picture: the best frame of the video with the title on its quietest side

The designs come from projects/<project>/thumbnails.json (tools/thumb_designs.py has the format). If the file is
missing, a plain one is written from the title, cast, places and sketches; the real one is written from the plot.
Characters are drawn with three.js from the video's own models, sketches with the cards' rough.js library, maps from
the map pages' land outline, so the thumbnail looks like the video.

The frame picker (still here) chooses video frames for "frame" layers: it looks at two frames a second of the graded
video (before the captions are burned in), leaves out the first and last second, every transition, the end card and
every moment a hand-drawn card is on screen, and scores each frame by how sharp, colourful and well lit it is, with a
bonus for 3D scenes, for characters seen big (found from the shot's own camera) and for a quiet side for the text.
In a 3D scene it then frames the characters closer (up to 1.6x). Same video, same pick.

The script's "thumbnail" object steers --frame-only (all optional):
    {"text": "The hare who beat a lion", "scene": "s02", "at_s": 4.5, "highlight": ["lion"], "side": "left", "zoom": true}
"""
import argparse, json, shutil, subprocess as sp, sys, time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))
from paths import P  # noqa: E402

W, H = 1280, 720
SW, SH = 480, 270                       # the size the frames are scored at
FONT = STUDIO / 'fonts' / 'Inter-Black.otf'
YELLOW = (255, 211, 77)
MAX_BYTES = 2 * 1024 * 1024


def jload(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def sample_frames(video, fps=2.0):
    """every 1/fps seconds, small RGB frames: (times, frames[n, SH, SW, 3] uint8)"""
    r = sp.run([P('FFMPEG', 'ffmpeg'), '-v', 'error', '-i', str(video), '-vf', f'fps={fps},scale={SW}:{SH}:flags=area',
                '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
    if r.returncode != 0:
        raise SystemExit(f'THUMBNAIL: cannot read {video}: {r.stderr.decode(errors="replace")[-400:]}')
    n = len(r.stdout) // (SW * SH * 3)
    frames = np.frombuffer(r.stdout[:n * SW * SH * 3], np.uint8).reshape(n, SH, SW, 3)
    return (np.arange(n) + 0.5) / fps, frames


def clip_time(sc, t):
    """video time -> the time in the scene's own clip (the clip starts in_s before the part the video shows)"""
    return t - sc['start_s'] + float(sc['clip'].get('in_s', 0.0))


def card_windows(out, tl):
    """[(start, end)] in video time while a hand-drawn card is on screen: a thumbnail with a card on it has two texts"""
    cj = Path(out) / 'work' / 'cards' / 'cards.json'
    wins = []
    if cj.exists():
        by = {x['id']: x for x in tl['scenes']}
        for sid, cards in jload(cj).items():
            sc = by.get(sid)
            for c in cards if sc else []:
                a = sc['start_s'] + float(c['t_on']) - float(sc['clip'].get('in_s', 0.0))
                wins.append((a - 0.2, a + float(c['duration']) + 0.2))
    return wins


def blocked(tl, t, pad=0.5, cards=()):
    """inside the first or last second, a transition, the outro or a card?"""
    if t < 1.0 or t > tl['total_s'] - 1.0:
        return True
    if any(a <= t <= b for a, b in cards):
        return True
    fps = tl['fps']
    for b in tl.get('boundaries', []):
        a0 = b.get('win_start_f', b['cut_f']) / fps - pad
        a1 = b['cut_f'] / fps + b.get('overlap_s', 0) + pad
        if a0 <= t <= a1:
            return True
    o = tl.get('outro')
    if o and t >= o.get('start_f', tl['total_f']) / fps - pad:
        return True
    return False


def scene_at(tl, t):
    for sc in tl['scenes']:
        if sc['start_s'] <= t < sc['end_s']:
            return sc
    return tl['scenes'][-1]


class Cast:
    """where the characters of a 3D scene are on screen: from its shot spec, the same camera Godot rendered"""
    def __init__(self, out):
        self.out, self.shots = Path(out), {}
        try:
            import vfx, script3d
            self.vfx, self.s3 = vfx, script3d
        except Exception:
            self.vfx = None

    def shot(self, sid):
        if sid not in self.shots:
            sp_ = self.out / 'shots' / f'{sid}.shotspec.json'
            self.shots[sid] = None
            if self.vfx and sp_.exists():
                d = jload(sp_)
                ej = self.out / 'env' / (d.get('source') or {}).get('environment', '') / 'env.json'
                env = self.s3.Ground.from_json(jload(ej)['ground']) if ej.is_file() else None
                leads = [(o['name'], max((x.get('size') or [1, 1, 1])[2] for x in o.get('shapes') or [{'size': [1, 1, 1]}]))
                         for o in d.get('objects', []) if o.get('group') == 'lead']
                self.shots[sid] = (self.vfx.Shot(sp_, env), leads)
        return self.shots[sid]

    def boxes(self, sc, t):
        """[(x0, y0, x1, y1)] in 1920x1080 pixels, one per character in front of the camera"""
        sh = self.shot(sc['id'])
        if not sh:
            return []
        shot, leads = sh
        tc = clip_time(sc, t)
        cam = shot.spec.camera(tc)
        out = []
        for name, h in leads:
            try:
                foot = self.vfx.project(cam, shot.point(name, 0.0, tc))
                head = self.vfx.project(cam, shot.point(name, h, tc))
            except Exception:
                continue
            if not foot or not head:
                continue
            half = 0.3 * h * foot[3]
            out.append((min(foot[0], head[0]) - half, head[1] - 0.05 * h * foot[3], max(foot[0], head[0]) + half, foot[1]))
        return [b for b in out if b[2] > 0 and b[0] < 1920 and b[3] > 0 and b[1] < 1080]


def features(fr):
    """sharpness, colourfulness, exposure and the detail on each half (for where the text can go)"""
    f = fr.astype(np.float32) / 255
    g = 0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2]
    lap = np.abs(4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:])
    sharp = float(lap.var())
    rg, yb = f[..., 0] - f[..., 1], 0.5 * (f[..., 0] + f[..., 1]) - f[..., 2]
    colour = float(np.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2))
    mean = float(g.mean())
    clip = float(((g < 0.02) | (g > 0.98)).mean())
    exposure = -abs(mean - 0.45) * 2 - clip * 3
    half = lap.shape[1] // 2
    left, right = float(lap[:, :half].mean()), float(lap[:, half:].mean())
    return {'sharp': sharp, 'colour': colour, 'exposure': exposure, 'left': left, 'right': right}


def z(xs):
    xs = np.asarray(xs, np.float64)
    return (xs - xs.mean()) / (xs.std() + 1e-9)


def cast_area(boxes):
    """the part of the frame the characters' boxes cover (0..1), clipped to the frame"""
    if not boxes:
        return 0.0
    x0, y0 = max(0, min(b[0] for b in boxes)), max(0, min(b[1] for b in boxes))
    x1, y1 = min(1920, max(b[2] for b in boxes)), min(1080, max(b[3] for b in boxes))
    return max(0.0, (x1 - x0) * (y1 - y0)) / (1920 * 1080)


def choose(times, frames, tl, kinds, opt, cards=(), cast=None):
    """[(score, t, scene id, side, feats)] best first, no two within 1.5 s of each other"""
    want = opt.get('scene')
    cand = []
    for t, fr in zip(times, frames):
        sc = scene_at(tl, t)
        if blocked(tl, t, cards=cards) or (want and sc['id'] != want):
            continue
        ft = features(fr)
        ft['cast'] = cast_area(cast.boxes(sc, t)) if cast and kinds.get(sc['id'], '3d') == '3d' else 0.0
        cand.append((t, sc['id'], ft))
    if not cand:
        raise SystemExit('THUMBNAIL: no frame to choose from' + (f' in scene {want}' if want else ''))
    sh = z([np.log(c[2]['sharp'] + 1e-6) for c in cand])
    co = z([c[2]['colour'] for c in cand])
    out = []
    for (t, sid, ft), s1, s2 in zip(cand, sh, co):
        quiet = min(ft['left'], ft['right']) / (max(ft['left'], ft['right']) + 1e-9)     # 0: one side much quieter
        score = (0.8 * s1 + 1.0 * s2 + 1.5 * ft['exposure'] + (0.8 if kinds.get(sid, '3d') == '3d' else 0.0)
                 + 0.4 * (1 - quiet) + 3.0 * min(ft['cast'], 0.3))       # characters seen big
        side = 'left' if ft['left'] <= ft['right'] else 'right'
        out.append((round(float(score), 3), round(float(t), 2), sid, side, ft))
    out.sort(key=lambda x: (-x[0], x[1]))
    kept = []
    for c in out:                                   # the next best are other moments, not the next half second
        if all(abs(c[1] - k[1]) >= 1.5 for k in kept):
            kept.append(c)
    return kept


def frame_on_cast(boxes, max_zoom=1.6):
    """a 16:9 crop (x, y, w, h in 1920x1080 pixels) that holds every character with room around them, at most
    max_zoom closer than the shot; None keeps the whole frame"""
    if not boxes:
        return None
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    # room for the text beside them: the crop is at least 1.9 times as wide as the characters
    w = max((x1 - x0) * 1.9, (y1 - y0) * 1.25 * 16 / 9, 1920 / max_zoom)
    w = min(w, 1920.0)
    h = w * 9 / 16
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    x = min(max(cx - w / 2, 0), 1920 - w)
    y = min(max(cy - h / 2, 0), 1080 - h)
    return (round(x), round(y), round(w), round(h)) if w < 1919 else None


def grab(video, t, crop=None):
    """the frame at t seconds, full size (or the crop of it), scaled to 1280x720"""
    vf = (f'crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]},' if crop else '') + f'scale={W}:{H}:flags=lanczos'
    r = sp.run([P('FFMPEG', 'ffmpeg'), '-v', 'error', '-ss', f'{t:.3f}', '-i', str(video), '-frames:v', '1',
                '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
    if r.returncode != 0 or len(r.stdout) < W * H * 3:
        raise SystemExit(f'THUMBNAIL: cannot read the frame at {t:.2f} s')
    return Image.fromarray(np.frombuffer(r.stdout[:W * H * 3], np.uint8).reshape(H, W, 3))


def lay_out(text, box_w, box_h, max_lines=3):
    """the biggest font size at which the words fit in max_lines lines inside the box: (size, lines)"""
    words = text.split()
    for size in range(150, 39, -4):
        font = ImageFont.truetype(str(FONT), size)
        lines, cur = [], ''
        for w in words:
            trial = (cur + ' ' + w).strip()
            if font.getlength(trial) <= box_w or not cur:
                cur = trial
            else:
                lines.append(cur); cur = w
        lines.append(cur)
        tall = len(lines) * size * 1.08
        if len(lines) <= max_lines and tall <= box_h and all(font.getlength(x) <= box_w for x in lines):
            return size, lines
    font = ImageFont.truetype(str(FONT), 40)
    return 40, [text]


REGIONS = {'left': (0.0, 0.0, 0.5, 1.0), 'right': (0.5, 0.0, 1.0, 1.0), 'top': (0.0, 0.0, 1.0, 0.36),
           'bottom': (0.0, 0.64, 1.0, 1.0)}


def pick_side(im, boxes):
    """where the text goes: the side (left, right, top or bottom) with the least detail and no character on it"""
    g = np.asarray(im.convert('L').resize((320, 180)), np.float32) / 255
    lap = np.zeros_like(g)
    lap[1:-1, 1:-1] = np.abs(4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:])
    cast = np.zeros_like(g)
    for x0, y0, x1, y1 in boxes:
        cast[max(0, int(y0 / H * 180)):max(0, int(y1 / H * 180)), max(0, int(x0 / W * 320)):max(0, int(x1 / W * 320))] = 1
    cost = {}
    for name, (a0, b0, a1, b1) in REGIONS.items():
        r = (slice(int(b0 * 180), int(b1 * 180)), slice(int(a0 * 320), int(a1 * 320)))
        cost[name] = float(lap[r].mean() / (lap.mean() + 1e-6)) + 4.0 * float(cast[r].mean()) \
            + (0.15 if name in ('top', 'bottom') else 0.0)          # a side gives the words more room
    return min(cost, key=cost.get), cost


def draw_text(im, text, side, highlight):
    """the title on one side, over a soft gradient: white, dark outline, a shadow; highlight words in yellow"""
    across = side in ('top', 'bottom')
    box_w, box_h = (int(W * 0.9), int(H * 0.32)) if across else (int(W * 0.5), int(H * 0.72))
    size, lines = lay_out(text, box_w, box_h, max_lines=2 if across else 3)
    font = ImageFont.truetype(str(FONT), size)
    # the gradient: darker toward the text's edge, gone before the middle of the picture
    n = int((H if across else W) * (0.5 if across else 0.62))
    g = np.linspace(0.68, 0.0, n) ** 1.3
    shade = np.zeros((H, W), np.float32)
    if side == 'left':
        shade[:, :n] = g
    elif side == 'right':
        shade[:, W - n:] = g[::-1]
    elif side == 'top':
        shade[:n, :] = g[:, None]
    else:
        shade[H - n:, :] = g[::-1][:, None]
    base = np.asarray(im, np.float32) * (1 - shade[..., None])
    im = Image.fromarray(base.clip(0, 255).astype(np.uint8))
    lh = size * 1.08
    if across:
        y0 = H * 0.06 if side == 'top' else H * 0.94 - lh * len(lines)
    else:
        y0 = (H - lh * len(lines)) / 2
    x_edge = int(W * 0.055)
    hi = {w.lower().strip('.,!?') for w in highlight}
    shadow = Image.new('L', (W, H), 0)
    sd = ImageDraw.Draw(shadow)
    pieces = []
    for i, ln in enumerate(lines):
        lw = font.getlength(ln)
        x = x_edge if side == 'left' else W - x_edge - lw if side == 'right' else (W - lw) / 2
        y = y0 + i * lh
        sd.text((x + size * 0.05, y + size * 0.07), ln, font=font, fill=200)
        cx = x
        for w in ln.split(' '):
            pieces.append((cx, y, w, YELLOW if w.lower().strip('.,!?') in hi else (255, 255, 255)))
            cx += font.getlength(w + ' ')
    shadow = shadow.filter(ImageFilter.GaussianBlur(size * 0.08))
    im = Image.composite(Image.new('RGB', (W, H), (0, 0, 0)), im, shadow.point(lambda v: int(v * 0.7)))
    d = ImageDraw.Draw(im)
    for x, y, w, col in pieces:
        d.text((x, y), w, font=font, fill=col, stroke_width=max(3, int(size * 0.075)), stroke_fill=(20, 14, 8))
    return im, {'size': size, 'lines': lines}


def save_jpeg(im, path):
    for q in (92, 88, 84, 80, 75):
        im.save(path, 'JPEG', quality=q, optimize=True, progressive=True)
        if path.stat().st_size <= MAX_BYTES:
            return q
    return q


def contact(video, best, chosen_t, path):
    """the best six frames in a 3 x 2 grid with their scene, time and score; the chosen one framed in yellow"""
    tiles = []
    for score, t, sid, side, _ in best[:6]:
        im = grab(video, t).resize((426, 240), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 425, 26], fill=(0, 0, 0))
        d.text((6, 4), f'{sid}  {t:.1f} s  score {score:.2f}', fill=(255, 255, 255),
               font=ImageFont.truetype(str(STUDIO / 'fonts' / 'Inter-SemiBold.otf'), 15))
        if abs(t - chosen_t) < 1e-3:
            d.rectangle([0, 0, 425, 239], outline=YELLOW, width=5)
        tiles.append(im)
    sheet = Image.new('RGB', (426 * 3, 240 * 2), (12, 12, 12))
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % 3) * 426, (i // 3) * 240))
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, 'JPEG', quality=85)


def frame_only(a):
    s = jload(a.script)
    opt = s.get('thumbnail') or {}
    tl = jload(a.timeline)
    out = Path(a.out)
    kinds = {x['id']: x.get('kind', '3d') for x in s.get('scenes', [])}
    text = (opt.get('text') or s.get('title') or '').strip()
    times, frames = sample_frames(a.video)
    cast = Cast(out)
    best = choose(times, frames, tl, kinds, opt, cards=card_windows(out, tl), cast=cast)
    if opt.get('at_s') is not None:                  # a time given by hand: into the scene, or into the video
        t = float(opt['at_s']) + (next(x['start_s'] for x in tl['scenes'] if x['id'] == opt['scene']) if opt.get('scene') else 0.0)
        pick = (None, round(t, 2), scene_at(tl, t)['id'], None, None)
    else:
        pick = best[0]
    score, t, sid, _, _ = pick
    sc = next(x for x in tl['scenes'] if x['id'] == sid)
    boxes = cast.boxes(sc, t) if kinds.get(sid, '3d') == '3d' else []
    crop = frame_on_cast(boxes) if opt.get('zoom', True) else None
    im = grab(a.video, t, crop)
    cx, cy, cw, ch = crop or (0, 0, 1920, 1080)
    tb = [((x0 - cx) * W / cw, (y0 - cy) * H / ch, (x1 - cx) * W / cw, (y1 - cy) * H / ch) for x0, y0, x1, y1 in boxes]
    side, cost = pick_side(im, tb)
    if opt.get('side') in REGIONS:
        side = opt['side']
    info = {'size': 0, 'lines': []}
    if text:
        im, info = draw_text(im, text, side, opt.get('highlight') or [])
    dst = out / 'thumbnail.jpg'
    q = save_jpeg(im, dst)
    contact(a.video, best, t, out / 'work' / 'thumbnail' / 'candidates.jpg')
    rep = {'time_s': t, 'scene': sid, 'score': score, 'chosen_by': 'hand' if opt.get('at_s') is not None else 'score',
           'crop': list(crop) if crop else None, 'characters': len(boxes), 'side_costs': {k: round(v, 3) for k, v in cost.items()},
           'text': text, 'side': side, 'font_px': info['size'], 'lines': info['lines'], 'jpeg_quality': q,
           'bytes': dst.stat().st_size, 'size': [W, H],
           'next_best': [{'time_s': b[1], 'scene': b[2], 'score': b[0]} for b in best[1:6]]}
    (out / 'thumbnail.json').write_text(json.dumps(rep, indent=1) + '\n', encoding='utf-8')
    print(f'THUMBNAIL {dst}: {sid} at {t:.2f} s (score {score}), text on the {side} in {len(info["lines"])} line(s), '
          f'{dst.stat().st_size // 1024} KB')
    return 0



class Frames:
    """the frame picker, run once and only when a design has a frame layer"""
    def __init__(self, video, tl, script, out):
        self.video, self.tl, self.s, self.out = video, tl, script, Path(out)
        self.best = None
        self.kinds = {x['id']: x.get('kind', '3d') for x in script.get('scenes', [])}
        self.cast = Cast(out)

    def ranked(self):
        if self.best is None:
            times, frames = sample_frames(self.video)
            self.best = choose(times, frames, self.tl, self.kinds, {}, cards=card_windows(self.out, self.tl), cast=self.cast)
        return self.best

    def __call__(self, did, layer):
        if layer.get('scene') and layer.get('at_s') is not None:
            t = float(layer['at_s']) + next(x['start_s'] for x in self.tl['scenes'] if x['id'] == layer['scene'])
        elif layer.get('time_s') is not None:
            t = float(layer['time_s'])
        else:
            best = self.ranked()
            if layer.get('scene'):
                best = [b for b in best if b[2] == layer['scene']] or best
            n = max(1, int(layer.get('pick', 1)))
            t = best[min(n, len(best)) - 1][1]
        sc = scene_at(self.tl, t)
        boxes = self.cast.boxes(sc, t) if self.kinds.get(sc['id'], '3d') == '3d' else []
        crop = frame_on_cast(boxes) if layer.get('zoom', True) else None
        jpg = self.out / 'work' / 'thumbnail' / 'frames' / f'{did}_{layer["id"]}.jpg'
        jpg.parent.mkdir(parents=True, exist_ok=True)
        grab(self.video, t, crop).save(jpg, 'JPEG', quality=92)
        layer['_used'] = {'time_s': round(t, 2), 'scene': sc['id'], 'crop': list(crop) if crop else None}
        return jpg


def build(a, only=None, force=False):
    """draw the designs (all, or the ids in `only`) into their editor folders; force: overwrite unsynced hand edits
    (the sync calls this after it has read them)"""
    import thumb_designs as TD
    s = jload(a.script)
    tl = jload(a.timeline)
    out = Path(a.out)
    path, doc, seeded = TD.load(a.script, s)
    old = jload(out / 'thumbnail.json') if only and (out / 'thumbnail.json').exists() else {}
    bad = TD.check(doc)
    if bad:
        raise SystemExit('THUMBNAIL: ' + str(path) + ' has problems:\n  ' + '\n  '.join(bad))
    work = out / 'work' / 'thumbnail'
    work.mkdir(parents=True, exist_ok=True)
    frames = Frames(a.video, tl, s, out)
    used = {}

    def frame_for(did, layer):
        key = f'{did}/{layer["id"]}'
        jpg = out / 'work' / 'thumbnail' / 'frames' / f'{did}_{layer["id"]}.jpg'
        if only and jpg.exists() and key in old.get('frames', {}):     # a sync: the frame layer is as it was
            used[key] = old['frames'][key]
            return jpg
        jpg = frames(did, layer)
        used[key] = layer.pop('_used')
        return jpg
    draw_doc = dict(doc, designs=[d for d in doc['designs'] if not only or d['id'] in only])
    spec, problems = TD.resolve(draw_doc, s, out, frame_for)
    TD.jsave(work / 'render_spec.json', spec)
    ddir = work / 'designs'
    if ddir.exists():
        shutil.rmtree(ddir)
    rep = TD.draw(work / 'render_spec.json', ddir, out)
    by = {d['id']: d for d in rep['designs']}
    designs, pngs, names = [], [], []
    before = {x['id']: x for x in old.get('designs', [])}
    for d in doc['designs']:
        if only and d['id'] not in only:
            if d['id'] in before:
                designs.append(before[d['id']])
            pngs.append(TD.folder(out, d['id']) / 'preview.png')
            names.append(f'{d["id"]}  {d.get("name", "")}')
            continue
        f, editor, note = TD.publish(out, d['id'], ddir / f'{d["id"]}.svg', ddir / f'{d["id"]}.png',
                                     use_vc=not a.no_vectorcraft, force=force)
        designs.append({'id': d['id'], 'name': d.get('name', d['id']), 'idea': d.get('idea', ''), 'folder': str(f), 'editor': editor,
                        'note': note, 'svg_bytes': by[d['id']].get('svg_bytes'), 'layers': by[d['id']]['layers']})
        pngs.append(f / 'preview.png')
        names.append(f'{d["id"]}  {d.get("name", "")}')
        if editor == 'kept':
            print(f'THUMBNAIL {d["id"]}: {note}')
    pick = doc.get('pick') or doc['designs'][0]['id']
    dst = out / 'thumbnail.jpg'
    q = save_jpeg(Image.open(TD.folder(out, pick) / 'preview.png').convert('RGB'), dst)
    TD.contact(pngs, names, pick, work / 'candidates.jpg')
    if only:
        used = dict(old.get('frames', {}), **used)
    info = {'design_file': str(Path(path).resolve()), 'script': str(Path(a.script).resolve()), 'video': str(Path(a.video).resolve()),
            'timeline': str(Path(a.timeline).resolve()), 'seeded': seeded, 'pick': pick, 'designs': designs, 'frames': used,
            'problems': problems, 'js_errors': rep.get('js_errors', 0), 'vectorcraft': TD.vc_cli() is not None and not a.no_vectorcraft,
            'jpeg_quality': q, 'bytes': dst.stat().st_size, 'size': [W, H]}
    (out / 'thumbnail.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf-8')
    for p_ in problems:
        print('WARN', p_)
    if seeded:
        print(f'THUMBNAIL: no {TD.FILE} yet, wrote a plain one at {path}: rewrite it from the plot (THUMBNAILS.md)')
    print(f'THUMBNAIL {dst}: {len(designs)} designs, picked {pick}, {dst.stat().st_size // 1024} KB; '
          f'edit in {out / "thumbnails"} then run thumbnail.py sync')
    return 1 if rep.get('js_errors') else 0


def sync(out, only=None):
    import thumb_designs as TD
    out = Path(out)
    info = jload(out / 'thumbnail.json')
    dfile = Path(info['design_file'])
    doc = jload(dfile)
    changed = []
    for d in doc['designs']:
        if only and d['id'] != only:
            continue
        said, note = TD.sync_design(out, doc, d['id'])
        print(f'SYNC {d["id"]}: {note}')
        for x in said:
            print('  ' + x)
        if said:
            changed.append(d['id'])
    if not changed:
        return 0
    bad = TD.check(doc)
    if bad:
        raise SystemExit('SYNC: the edited design file would have problems:\n  ' + '\n  '.join(bad))
    TD.save_doc(dfile, doc)
    # code draws the changed designs again from the updated file: the picture is what a rebuild gives, so what you
    # see now is what you keep (a frozen layer is drawn from its hand drawing)
    ns = argparse.Namespace(script=info['script'], video=info['video'], timeline=info['timeline'], out=str(out), no_vectorcraft=False)
    build(ns, only=set(changed), force=True)
    print(f'SYNC: {dfile} updated ({", ".join(changed)}) and drawn again from it')
    return 0


def pick(out, did):
    """make another design the thumbnail: the design file's pick, thumbnail.jpg and the sheet, at once (no redraw)"""
    import thumb_designs as TD
    out = Path(out)
    info = jload(out / 'thumbnail.json')
    dfile = Path(info['design_file'])
    doc = jload(dfile)
    ids = [d['id'] for d in doc['designs']]
    if did not in ids:
        raise SystemExit(f'no design {did} (have {", ".join(ids)})')
    png = TD.folder(out, did) / 'preview.png'
    if not png.exists():
        raise SystemExit(f'design {did} is not drawn yet: run the thumbnail step')
    doc['pick'] = did
    TD.save_doc(dfile, doc)
    dst = out / 'thumbnail.jpg'
    info['jpeg_quality'] = save_jpeg(Image.open(png).convert('RGB'), dst)
    info['bytes'], info['pick'] = dst.stat().st_size, did
    TD.contact([TD.folder(out, i) / 'preview.png' for i in ids], [f'{d["id"]}  {d.get("name", "")}' for d in doc['designs']],
               did, out / 'work' / 'thumbnail' / 'candidates.jpg')
    (out / 'thumbnail.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf-8')
    print(f'PICK {did}: {dst} ({dst.stat().st_size // 1024} KB)')
    return 0


def unfreeze(out, did, lid):
    import thumb_designs as TD
    info = jload(Path(out) / 'thumbnail.json')
    dfile = Path(info['design_file'])
    doc = jload(dfile)
    L = next(l for l in next(d for d in doc['designs'] if d['id'] == did)['layers'] if l['id'] == lid)
    if L.pop('frozen_svg', None) is None:
        print(f'{did}/{lid} was not frozen')
        return 0
    L.pop('frozen_note', None)
    TD.save_doc(dfile, doc)
    print(f'{did}/{lid}: code draws it again on the next build')
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == 'sync':
        ap = argparse.ArgumentParser(prog='thumbnail.py sync')
        ap.add_argument('out'); ap.add_argument('--design')
        a = ap.parse_args(argv[1:])
        return sync(a.out, a.design)
    if argv and argv[0] == 'pick':
        ap = argparse.ArgumentParser(prog='thumbnail.py pick')
        ap.add_argument('out'); ap.add_argument('design')
        a = ap.parse_args(argv[1:])
        return pick(a.out, a.design)
    if argv and argv[0] == 'unfreeze':
        ap = argparse.ArgumentParser(prog='thumbnail.py unfreeze')
        ap.add_argument('out'); ap.add_argument('design'); ap.add_argument('layer')
        a = ap.parse_args(argv[1:])
        return unfreeze(a.out, a.design, a.layer)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('script'); ap.add_argument('--video', required=True); ap.add_argument('--timeline', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--frame-only', action='store_true', help='the older picture: best frame and title')
    ap.add_argument('--no-vectorcraft', action='store_true', help='make the SVGs only, no master.vectorcraft')
    a = ap.parse_args(argv)
    return frame_only(a) if a.frame_only else build(a)


if __name__ == '__main__':
    sys.exit(main())
