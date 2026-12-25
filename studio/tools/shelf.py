"""A shelf of ready characters: Mesh2Motion's own models with bones (CC0 1.0 only), each playing its own body's clips.

    python tools/shelf.py list                 every character on the shelf, and whether it is here
    python tools/shelf.py get [ID ...]         fetch them (all when no ID) from Mesh2Motion's repo on GitHub, by sha256, and
                                               draw each one's picture; into SHELF_DIR (default dl/anim/shelf), where git
                                               doesn't look
    python tools/shelf.py pictures             the pictures of those that are here, side by side (shelf.png in SHELF_DIR)

In a script a character takes one with "shelf": "fox". The models step uses that model instead of building one from
pictures: it is turned to face +X, scaled to the character's height_m, and gets its own body's Mesh2Motion clips as they
are (retarget_clips.copy_clips), so it stands, walks and runs at once. The credit goes into models.json and the video's
credits. The list, with where each model comes from and who made it, is pins/mesh2motion-shelf.json; the models left out
(not CC0, or a body with no clips to walk) are listed there with the reason.
"""
import argparse
import difflib
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import P, STUDIO  # noqa: E402

PINS = STUDIO / 'pins' / 'mesh2motion-shelf.json'


def catalogue():
    """the shelf's list; SHELF_PINS names another file in the same form (a shelf of your own, or a test's)"""
    return json.loads(Path(P('SHELF_PINS', str(PINS))).read_text(encoding='utf-8'))


def folder():
    return Path(P('SHELF_DIR', str(STUDIO.parent / 'dl' / 'anim' / 'shelf')))


def entries():
    """{id: {name, rig, file, by, sha256}}"""
    return catalogue()['characters']


def credit(cid):
    e = entries()[cid]
    return f'{e["name"]}' + (f' by {e["by"]}' if e['by'] != 'Mesh2Motion' else '') + ', from the Mesh2Motion library (CC0 1.0)'


def problem(cid):
    """why this id can not be taken from the shelf, or None"""
    every = entries()
    if cid in every:
        return None
    left = catalogue().get('left_out', {})
    if cid in left:
        return f'"{cid}" is not on the shelf: {left[cid]}'
    near = difflib.get_close_matches(str(cid), every, 4, 0.5)
    return f'there is no "{cid}" on the shelf' + (f'; near it: {", ".join(near)}' if near else '') + ' (tools/shelf.py list)'


def path(cid):
    """the model of a shelf character, checked against its sha256; ValueError when it is not here or not the one pinned"""
    why = problem(cid)
    if why:
        raise ValueError(why)
    p = folder() / f'{cid}.glb'
    if not p.is_file():
        raise ValueError(f'the shelf character "{cid}" is not here yet: python tools/shelf.py get {cid}')
    if hashlib.sha256(p.read_bytes()).hexdigest() != entries()[cid]['sha256']:
        raise ValueError(f'{p} is not the model pinned for "{cid}": python tools/shelf.py get {cid}')
    return p


def picture(cid):
    p = folder() / f'{cid}.png'
    return p if p.is_file() else None


def problems(d):
    """mistakes with "shelf" in a script, in the words script3d.py check prints"""
    out = []
    for c in d.get('characters', []):
        if c.get('shelf') is not None:
            why = problem(c['shelf'])
            if why:
                out.append(f'character {c.get("id")}: shelf: {why}')
    for p in d.get('props', []):
        if p.get('shelf') is not None:
            out.append(f'prop {p.get("id")}: shelf is for characters')
    return out


def get(ids=None, to=None, say=print):
    """fetch the shelf characters (all when ids is None) that are missing or not the ones pinned; returns those not found"""
    cat, to = catalogue(), Path(to or folder())
    want = {k: v for k, v in cat['characters'].items() if ids is None or k in ids}
    bad = [k for k in ids or [] if k not in cat['characters']]
    if bad:
        raise ValueError('; '.join(problem(k) for k in bad))
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    left = {k: v for k, v in want.items() if not (to / f'{k}.glb').is_file() or sha(to / f'{k}.glb') != v['sha256']}
    if left:
        to.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            git = lambda *a: subprocess.run(['git', '-C', tmp, '-c', 'core.autocrlf=false', *a], check=True)
            git('init', '-q'); git('remote', 'add', 'origin', cat['source'] + '.git')
            git('fetch', '-q', '--depth', '1', 'origin', cat['commit'])
            git('checkout', '-q', cat['commit'], '--', *sorted({v['file'] for v in left.values()}))
            for k, v in list(left.items()):
                f = Path(tmp) / v['file']
                if f.is_file() and sha(f) == v['sha256']:
                    shutil.copyfile(f, to / f'{k}.glb'); del left[k]
    for k in want:
        if k not in left and not (to / f'{k}.png').is_file():
            draw(to / f'{k}.glb', to / f'{k}.png')
    say(f'SHELF {len(want) - len(left)} of {len(want)} in {to}' + (f'; not found: {", ".join(sorted(left))}' if left else ''))
    return sorted(left)


def draw(glb, png):
    """a picture of one character from three quarters (tools/model_views.mjs, cut to that view)"""
    from PIL import Image
    node = shutil.which('node') or 'node'
    with tempfile.TemporaryDirectory() as tmp:
        sheet = Path(tmp) / 'views.png'
        r = subprocess.run([node, str(HERE / 'model_views.mjs'), str(glb), '--out', str(sheet), '--facing', 'z'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode != 0 or not sheet.is_file():
            print(f'SHELF {glb.stem}: WARN no picture ({(r.stdout + r.stderr).strip()[-200:]})')
            return None
        im = Image.open(sheet)
        w, h = im.size
        im.crop((w // 4, 0, w // 2, h // 2)).save(png)
    return png


def pictures(out=None):
    """the pictures of the characters that are here, in rows of six with their ids (for choosing by eye)"""
    from PIL import Image, ImageDraw
    got = [(k, picture(k)) for k in entries() if picture(k)]
    if not got:
        raise ValueError('no pictures yet: python tools/shelf.py get')
    t = 200
    sheet = Image.new('RGB', (6 * t, ((len(got) + 5) // 6) * (t + 20)), (233, 236, 240))
    d = ImageDraw.Draw(sheet)
    for i, (k, p) in enumerate(got):
        x, y = (i % 6) * t, (i // 6) * (t + 20)
        sheet.paste(Image.open(p).convert('RGB').resize((t, t)), (x, y))
        d.text((x + 6, y + t + 3), k, fill=(30, 30, 30))
    out = Path(out or folder() / 'shelf.png')
    sheet.save(out)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('list', 'get', 'pictures'))
    ap.add_argument('ids', nargs='*')
    a = ap.parse_args(argv)
    if a.cmd == 'list':
        for k, v in entries().items():
            here = (folder() / f'{k}.glb').is_file()
            print(f'{k:18} {v["name"]:20} {v["rig"]:7} by {v["by"]:15} {"here" if here else "not fetched"}')
        for k, why in catalogue().get('left_out', {}).items():
            print(f'left out: {k}: {why}')
        return 0
    try:
        if a.cmd == 'get':
            return 1 if get(a.ids or None) else 0
        print(f'SHELF {pictures()}')
        return 0
    except (ValueError, subprocess.CalledProcessError) as e:
        print(f'SHELF {e}')
        return 2


if __name__ == '__main__':
    sys.exit(main())
