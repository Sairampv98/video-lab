"""The library (spec/library/SPEC.md): every asset kept once, with one kind of name, and found again by words.

    python -I tools/library.py where                          the library folder (VIDEO_LAB_LIBRARY, tools/paths.py)
    python -I tools/library.py find "red fox" [--kind character] [--licence CC0-1.0] [--film last_ferry] [-n 10] [--json]
    python -I tools/library.py keep FILE [FILE ...] --kind character --name character/fox-winter-coat --title "Fox in a winter coat"
           [--words "fox winter coat orange"] [--licence CC0-1.0] [--private | --public] [--made-for FILM] [--tool T]
           [--prompt P] [--seed S] [--source URL] [--credit C] [--notes N] [--preview PICTURE] [--next-version]
    python -I tools/library.py show NAME[@vN]
    python -I tools/library.py index                          build the list again from the cards alone (A11)
    python -I tools/library.py check                          files that are missing or changed (A11)

Look here before making something new: `library.py find` gives the same order as the desk's Library page (A12).

The folder: LIBRARY/<kind>/<what-variant>/v1/ holds the files, asset.json (the card) and preview.png. A name is
kind/what-variant in small letters a to z, numbers and "-", and says what it is, never the film or the date. A kept
version never changes; a change is kept as the next version. The same files are never kept twice (A8): keeping them
again answers with the card that is there. LIBRARY/index.json is only a list made from the cards, and can be deleted.

A licence is never guessed: unknown stays unknown, and an asset with an unknown licence counts as private. No model and
no internet: search is words, with small typing mistakes forgiven ("foks" finds the fox).
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import time
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paths  # noqa: E402

KINDS = ('character', 'prop', 'place', 'material', 'picture', 'movement', 'sound', 'music', 'voice', 'web-scene',
         'manim-scene', 'look')
NAME = re.compile(r'^(' + '|'.join(re.escape(k) for k in KINDS) + r')/[a-z0-9]+(-[a-z0-9]+)*$')
INDEX = 'index.json'
PICTURE = ('.png', '.jpg', '.jpeg', '.webp')
SOUND = ('.wav', '.mp3', '.ogg', '.flac')


def root():
    """A1: the one library folder of this computer (tools/paths.py library())"""
    return paths.library()


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def slug(t):
    return re.sub(r'[^a-z0-9]+', '-', str(t or '').lower()).strip('-')


def split(name):
    """'character/fox@v2' -> ('character/fox', 2); no @ -> (name, None)"""
    name, _, v = str(name).partition('@')
    return name, (int(v.lstrip('v')) if v else None)


def folder(name, version):
    return root() / name / f'v{version}'


# ---------------------------------------------------------------- the cards and the list made from them (A11)
def cards():
    """every card in the library, as it is on disk"""
    r = root()
    if not r.is_dir():
        return
    for p in sorted(r.glob('*/*/v*/asset.json')):
        try:
            c = json.loads(p.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        c['_folder'] = p.parent.as_posix()
        yield c


def entry(c):
    """the list's line for one card: what search, filters and the page need"""
    f = Path(c['_folder'])
    prev = next((f / n for n in ('preview.png', 'preview.jpg') if (f / n).exists()), None)
    films = [x for x in [c.get('made_for')] + list(c.get('used_in') or []) if x]
    return {'name': c.get('name'), 'version': int(c.get('version', 1)), 'title': c.get('title', ''), 'kind': c.get('kind', ''),
            'words': c.get('words', []), 'notes': c.get('notes', ''), 'licence': c.get('licence') or 'unknown',
            'private': bool(c.get('private', True)), 'made_for': c.get('made_for', ''), 'used_in': sorted(set(films)),
            'bytes': sum(int(x.get('bytes', 0)) for x in c.get('files', [])), 'files': c.get('files', []),
            'kept': c.get('kept', ''), 'preview': prev.as_posix() if prev else None, 'folder': f.as_posix()}


def build_index():
    """A11: the list, from the cards alone"""
    es = [entry(c) for c in cards()]
    r = root()
    if r.is_dir():
        tmp = r / (INDEX + '.part')
        tmp.write_text(json.dumps({'format': 'library_index.v1', 'built': time.strftime('%Y-%m-%d %H:%M:%S'), 'entries': es},
                                  ensure_ascii=False) + '\n', encoding='utf-8')
        tmp.replace(r / INDEX)
    _CACHE.clear()
    return es


_CACHE = {}


def entries():
    """the list, built from the cards when it is missing or cannot be read"""
    p = root() / INDEX
    try:
        key = (p.as_posix(), p.stat().st_mtime_ns)
    except OSError:
        return build_index() if root().is_dir() else []
    if _CACHE.get('key') != key:
        try:
            es = json.loads(p.read_text(encoding='utf-8'))['entries']
        except (OSError, ValueError, KeyError):
            return build_index()
        _CACHE.clear()
        _CACHE.update(key=key, entries=es, searcher=None)
    return _CACHE['entries']


def check():
    """A11: every file that is missing or changed, and cards the list does not know -> list of lines"""
    bad = []
    for c in cards():
        f = Path(c['_folder'])
        for x in c.get('files', []):
            p = f / x['file']
            if not p.is_file():
                bad.append(f"{c.get('name')} v{c.get('version')}: {x['file']} is missing")
            elif p.stat().st_size != x.get('bytes') or sha256(p) != x.get('sha256'):
                bad.append(f"{c.get('name')} v{c.get('version')}: {x['file']} was changed")
    known = {(e['name'], e['version']) for e in entries()}
    have = {(c.get('name'), int(c.get('version', 1))) for c in cards()}
    bad += [f'{n} v{v}: the list does not know it (library.py index)' for n, v in sorted(have - known)]
    bad += [f'{n} v{v}: in the list, but its card is gone (library.py index)' for n, v in sorted(known - have)]
    return bad


# ---------------------------------------------------------------- search (A4, A5): words, forgiving small mistakes
WEIGHTS = (('name', 3.0), ('title', 2.5), ('words', 2.0), ('kind', 1.5), ('notes', 1.0), ('films', 1.0))


def tokens(t):
    if isinstance(t, (list, tuple)):
        t = ' '.join(map(str, t))
    return [w for w in re.split(r'[^a-z0-9]+', str(t or '').lower()) if w]


def stem(w):
    for end in ('ies', 'es', 's'):
        if len(w) > len(end) + 2 and w.endswith(end):
            return w[:-len(end)] + ('y' if end == 'ies' else '')
    return w


def distance(a, b, most):
    """Damerau-Levenshtein (adjacent swaps count 1), stopping once it passes most"""
    if abs(len(a) - len(b)) > most:
        return most + 1
    prev2, prev = None, list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
            if prev2 is not None and i > 1 and j > 1 and ca == b[j - 2] and a[i - 2] == cb:
                cur[j] = min(cur[j], prev2[j - 2] + 1)
        if min(cur) > most:
            return most + 1
        prev2, prev = prev, cur
    return prev[-1]


def likeness(q, t):
    """how well a typed word fits a word of a card: 1 the same, less for a start, a plural or a small mistake"""
    if q == t:
        return 1.0
    sq, st = stem(q), stem(t)
    if sq == st:
        return 0.95
    if len(q) >= 3 and t.startswith(q):
        return 0.8
    if len(q) >= 4:
        d = distance(sq, st, 2)
        if d == 1:
            return 0.7
        if d == 2 and len(q) >= 7:
            return 0.5
    if len(t) >= 4 and len(q) > len(t) and q.startswith(t):
        return 0.5
    return 0.0


class Searcher:
    """the words of every card, gathered once; a query compares its words with the words there are, not with every card"""
    def __init__(self, es):
        self.es = es
        self.field_words = []
        vocab = set()
        for e in es:
            fw = {'name': set(tokens(e['name'])), 'title': set(tokens(e['title'])), 'words': set(tokens(e['words'])),
                  'kind': set(tokens(e['kind'])), 'notes': set(tokens(e['notes'])), 'films': set(tokens(e['used_in']))}
            fw['_title'] = tokens(e['title'])              # in order: a word early in the title is what it is about
            fw['_all'] = set().union(*(fw[f] for f, _ in WEIGHTS))
            self.field_words.append(fw)
            for f, _ in WEIGHTS:
                vocab |= fw[f]
        self.vocab = sorted(vocab)

    def find(self, query, kind=None, licence=None, film=None, n=20, every_version=False):
        qs = tokens(query)
        like = [{t: s for t in self.vocab for s in [likeness(q, t)] if s > 0} for q in qs]
        vocab = set(self.vocab)
        joined = [[(q[:i], q[i:]) for i in range(3, len(q) - 2) if q[:i] in vocab and q[i:] in vocab] if len(q) >= 6 else [] for q in qs]
        hits = []
        for e, fw in zip(self.es, self.field_words):
            if kind and e['kind'] != kind or licence and e['licence'] != licence or film and film not in e['used_in']:
                continue
            score, matched = 0.0, 0
            for m, parts in zip(like, joined):
                best = 0.0
                for field, w in WEIGHTS:
                    for t in fw[field]:
                        s = m.get(t)
                        if s and s * w > best:
                            best = s * w
                if not best and any(a in fw['_all'] and b in fw['_all'] for a, b in parts):
                    best = 0.9 * 2.0                    # "teacup": two words of the card written as one
                score += best
                matched += best > 0
            if qs and not matched:
                continue
            if qs and matched == len(qs):
                score *= 1.25                   # every word found
            first = next((i for i, t in enumerate(fw['_title']) if any(m.get(t) for m in like)), 99)
            hits.append((-round(score, 6), first, e['name'], -e['version'], e))
        hits.sort(key=lambda h: h[:4])
        out, seen = [], set()
        for h in hits:
            e = h[4]
            if not every_version and e['name'] in seen:
                continue                         # the newest version stands for its name
            seen.add(e['name'])
            out.append(dict(e, score=round(-h[0], 3), versions=sum(1 for x in self.es if x['name'] == e['name'])))
            if len(out) >= n:
                break
        return out


def find(query, kind=None, licence=None, film=None, n=20):
    """A4, A5, A12: the assets for these words, best first; the desk's Library page and the command give this same order"""
    es = entries()
    s = _CACHE.get('searcher')
    if s is None or s.es is not es:
        s = Searcher(es)
        if _CACHE.get('entries') is es:
            _CACHE['searcher'] = s
    return s.find(query, kind, licence, film, n)


# ---------------------------------------------------------------- keeping (A2, A8)
def glb_facts(p):
    """for 3D: height, triangles, skeleton, face shapes and movements, read from the file alone"""
    import glbinfo
    try:
        i = glbinfo.info(p)
        _, doc = glbinfo.read_glb(p)
    except Exception:  # noqa: BLE001
        return {}
    faces = sorted({n for m in doc.get('meshes', []) for n in (m.get('extras') or {}).get('targetNames', [])})
    lo, hi = i.get('local_bounds_min'), i.get('local_bounds_max')
    return {'height_m': round(hi[1] - lo[1], 3) if lo and hi else None, 'triangles': i['triangles'],
            'skeleton': {'joints': i['joints']} if i['skins'] else None, 'face_shapes': faces, 'movements': i['animations']}


def sound_seconds(p):
    try:
        with wave.open(str(p), 'rb') as w:
            return round(w.getnframes() / float(w.getframerate()), 2)
    except (wave.Error, OSError, EOFError, ZeroDivisionError):
        return None


def make_preview(files, given, dst):
    """preview.png: the picture given, else the first picture kept, else a waveform of the first sound; None without PIL"""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    src = Path(given) if given and Path(given).is_file() else next((Path(f) for f in files if Path(f).suffix.lower() in PICTURE), None)
    try:
        if src is not None:
            im = Image.open(src); im.thumbnail((480, 480)); im.convert('RGB').save(dst / 'preview.png')
            return dst / 'preview.png'
        snd = next((Path(f) for f in files if Path(f).suffix.lower() == '.wav'), None)
        if snd is not None:
            import array
            with wave.open(str(snd), 'rb') as w:
                if w.getsampwidth() != 2:
                    return None
                a = array.array('h', w.readframes(min(w.getnframes(), w.getframerate() * 60)))
                ch = w.getnchannels()
            a = a[::ch] if ch > 1 else a
            im = Image.new('RGB', (480, 120), (13, 17, 23)); g = ImageDraw.Draw(im)
            step = max(1, len(a) // 480)
            for x in range(min(480, len(a) // step or 1)):
                chunk = a[x * step:(x + 1) * step] or [0]
                h = max(abs(v) for v in chunk) / 32768 * 58
                g.line([(x, 60 - h), (x, 60 + h)], fill=(126, 200, 255))
            im.save(dst / 'preview.png')
            return dst / 'preview.png'
    except Exception:  # noqa: BLE001  - a file that no picture can be made of keeps no preview
        return None
    return None


def same_files(hashes):
    """A8: the kept asset whose files are these very files (by hash), or None"""
    want = sorted(hashes)
    for e in entries():
        if sorted(x.get('sha256') for x in e.get('files', [])) == want:
            return e
    return None


def free_name(name):
    """name, or name-2, name-3 ... when it is taken"""
    have = {e['name'] for e in entries()}
    n, got = 2, name
    while got in have:
        got, n = f'{name}-{n}', n + 1
    return got


def keep(files, kind, name, title, words=(), licence='unknown', private=None, made_for='', made_by=None, source='',
         credit='', notes='', preview=None, next_version=False, facts=None):
    """A2, A8: keep these files under this name -> {'kept': True, 'entry'} or, when the same files are kept already,
    {'kept': False, 'same': entry}. ValueError with the reason in words"""
    files = [Path(f) for f in files]
    if not files:
        raise ValueError('give the files to keep')
    for f in files:
        if not f.is_file():
            raise ValueError(f'{f} is not a file')
    if len({f.name for f in files}) != len(files):
        raise ValueError('two of the files have the same name')
    if kind not in KINDS:
        raise ValueError(f'the kind "{kind}" is not one of: {", ".join(KINDS)}')
    if not NAME.match(str(name or '')) or not name.startswith(kind + '/'):
        raise ValueError(f'a name is {kind}/what-variant in small letters a to z, numbers and "-", such as {kind}/fox-winter-coat')
    if not str(title or '').strip():
        raise ValueError('give the asset a title')
    hashes = {f: sha256(f) for f in files}
    same = same_files(hashes.values())
    if same:
        return {'ok': True, 'kept': False, 'same': same,
                'out': f'It is in the library already as {same["name"]} v{same["version"]} ("{same["title"]}"), so it was not kept twice.'}
    versions = sorted(e['version'] for e in entries() if e['name'] == name)
    if versions and not next_version:
        old = next(e for e in entries() if e['name'] == name)
        raise ValueError(f'the name {name} is kept already, for "{old["title"]}": give it another name, such as {free_name(name)}, '
                         'or keep it as the next version of that one')
    version = (versions[-1] + 1) if versions else 1
    dst = folder(name, version)
    if dst.exists():
        raise ValueError(f'{dst} is there already: library.py index, then try again')
    words = [w for w in (tokens(words) if isinstance(words, str) else [x for w in words for x in tokens(w)])]
    licence = (licence or 'unknown').strip() or 'unknown'
    private = True if licence == 'unknown' else bool(private) if private is not None else False
    dst.mkdir(parents=True)
    try:
        for f in files:
            shutil.copy2(f, dst / f.name)
        prev = make_preview([dst / f.name for f in files], preview, dst)
        extra = dict(facts or {})
        glb = next((f for f in files if f.suffix.lower() == '.glb'), None)
        if glb is not None:
            extra = {**glb_facts(dst / glb.name), **extra}
        snd = next((f for f in files if f.suffix.lower() in SOUND), None)
        if snd is not None and 'seconds' not in extra:
            extra['seconds'] = sound_seconds(dst / snd.name)
        card = {'format': 'library_asset.v1', 'name': name, 'version': version, 'title': str(title).strip(), 'kind': kind,
                'words': words, 'notes': notes or '', 'files': [{'file': f.name, 'bytes': f.stat().st_size, 'sha256': hashes[f]} for f in files],
                'made_by': made_by or {}, 'made_for': made_for or '', 'used_in': [], 'licence': licence, 'private': private,
                'source': source or '', 'credit': credit or '', 'kept': time.strftime('%Y-%m-%d %H:%M'),
                'preview': prev.name if prev else None, **({'3d': {k: v for k, v in extra.items() if k != 'seconds'}} if glb else {}),
                **({'seconds': extra['seconds']} if extra.get('seconds') is not None else {})}
        (dst / 'asset.json').write_text(json.dumps(card, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    except Exception:
        shutil.rmtree(dst, ignore_errors=True)
        raise
    build_index()
    e = next(x for x in entries() if x['name'] == name and x['version'] == version)
    return {'ok': True, 'kept': True, 'entry': e, 'out': f'Kept as {name} v{version}.'}


def show(name):
    n, v = split(name)
    es = sorted((e for e in entries() if e['name'] == n), key=lambda e: e['version'])
    if not es:
        raise ValueError(f'there is no {n} in the library')
    e = es[-1] if v is None else next((x for x in es if x['version'] == v), None)
    if e is None:
        raise ValueError(f'{n} has no v{v}; it has ' + ', '.join(f"v{x['version']}" for x in es))
    return json.loads((Path(e['folder']) / 'asset.json').read_text(encoding='utf-8'))


def line(e):
    size = e['bytes'] / 1e6
    return (f"{e['name']} v{e['version']}  {e['title']}  [{e['kind']}, {e['licence']}{', private' if e['private'] else ''}, "
            f"{size:.1f} MB]" + (f"  used in: {', '.join(e['used_in'])}" if e['used_in'] else ''))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('where')
    f = sub.add_parser('find'); f.add_argument('words', nargs='?', default='')
    f.add_argument('--kind', choices=KINDS); f.add_argument('--licence'); f.add_argument('--film'); f.add_argument('-n', type=int, default=10)
    f.add_argument('--json', action='store_true')
    k = sub.add_parser('keep'); k.add_argument('files', nargs='+')
    k.add_argument('--kind', required=True, choices=KINDS); k.add_argument('--name', required=True); k.add_argument('--title', required=True)
    k.add_argument('--words', default=''); k.add_argument('--licence', default='unknown')
    g = k.add_mutually_exclusive_group(); g.add_argument('--private', action='store_true'); g.add_argument('--public', action='store_true')
    for x in ('--made-for', '--tool', '--prompt', '--seed', '--source', '--credit', '--notes', '--preview'):
        k.add_argument(x, default='')
    k.add_argument('--next-version', action='store_true')
    s = sub.add_parser('show'); s.add_argument('name')
    sub.add_parser('index'); sub.add_parser('check')
    a = ap.parse_args(argv)
    try:
        if a.cmd == 'where':
            print(root()); return 0
        if a.cmd == 'find':
            got = find(a.words, a.kind, a.licence, a.film, a.n)
            if a.json:
                print(json.dumps([{k: v for k, v in e.items() if k != 'files'} for e in got], indent=1, ensure_ascii=False))
            else:
                print('\n'.join(line(e) for e in got) if got else f'Nothing in the library fits "{a.words}" ({root()}).')
            return 0
        if a.cmd == 'keep':
            made_by = {k: v for k, v in (('tool', a.tool), ('prompt', a.prompt), ('seed', a.seed)) if v}
            r = keep(a.files, a.kind, a.name, a.title, a.words, a.licence, True if a.private else False if a.public else None,
                     a.made_for, made_by, a.source, a.credit, a.notes, a.preview or None, a.next_version)
            print(r['out']); return 0
        if a.cmd == 'show':
            print(json.dumps(show(a.name), indent=1, ensure_ascii=False)); return 0
        if a.cmd == 'index':
            print(f'LIBRARY list built from {len(build_index())} cards in {root()}'); return 0
        if a.cmd == 'check':
            bad = check()
            print('\n'.join(bad) if bad else f'LIBRARY OK: every file of {len(entries())} cards is there and unchanged')
            return 1 if bad else 0
    except ValueError as e:
        print(f'LIBRARY: {e}'); return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
