"""A dressed person with a skeleton and a face that moves, made from words by MakeHuman (its MPFB add-on for Blender).

    python -I tools/makehuman.py make --words "an old heavy man with short hair in a work suit and a hat" --out man.glb
    python -I tools/makehuman.py make --words "a tall young woman, long hair, casual, blue eyes; height=0.8" --seed 7 --out w.glb
    python -I tools/makehuman.py list                    the words it knows, and the clothes, hair and skins on this computer
    python -I tools/makehuman.py setup                   install it: MPFB from extensions.blender.org and two CC0 packs (282 MB)

For people from nobody's picture: extras, a crowd, a stand-in with a real face. A certain person from pictures is
sheet3d's work. Takes about 15 seconds. In a script: "model_from": "makehuman", "model_prompt": "<the words>".

The words are looked up, not understood: whatever is not in `list` is ignored and named in the output. NAME=VALUE sets
one of MakeHuman's own sliders (gender age muscle weight proportions height, 0 to 1) or a part by its file name
(hair=bob01, clothes=male_casualsuit03+shoes02). The seed gives the face; seed 0 is MakeHuman's average face.

The GLB: metres, Y up, facing +X, sheet3d's bone names (so rig_clips.py, retarget_clips.py and the Godot plugin work on it),
nodes body, clothes_NAME, hair, eyebrows, eyelashes, teeth, tongue, eye_l and eye_r on bones of their own, five toes on each foot, and the 52 face
shapes ARKit names (eyeBlinkLeft, jawOpen, mouthPucker ...) on every mesh that moves with the face.
Skin hidden by clothes is cut away; --whole keeps it, for a person who takes the shoes off.
The person is always dressed.

Licence: what it makes is CC0 (the packs' own words). MPFB is GPL-3.0 and only runs, nothing of it is copied here.
Its folder: MAKEHUMAN_DIR, else <GEN3D_DIR>/makehuman. It keeps a Blender profile of its own, your Blender stays as it is.
"""
import argparse, hashlib, json, os, re, shutil, subprocess as sp, sys, tempfile, time, urllib.request, zipfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import P  # noqa: E402
import rig_clips as rc  # noqa: E402

PACKS = {'system_assets': ('https://files2.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip', 'clothes/shoes01',
                           'b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107'),
         'faceunits01': ('https://files2.makehumancommunity.org/functional/faceunits01.zip', 'targets/faceunits/jawOpen.target',
                         'd113107bd7eb59f3af4df6fc0ec29bfcc593f496d0b336aec14f086a80ce7146')}
SLIDERS = ('gender', 'age', 'muscle', 'weight', 'proportions', 'height')

# word -> what it sets. Longer entries are looked up first, so "work suit" is not read as "suit".
WORDS = {
    'woman': {'gender': 0.0}, 'women': {'gender': 0.0}, 'female': {'gender': 0.0}, 'girl': {'gender': 0.0, 'age': .3}, 'lady': {'gender': 0.0},
    'man': {'gender': 1.0}, 'men': {'gender': 1.0}, 'male': {'gender': 1.0}, 'boy': {'gender': 1.0, 'age': .3}, 'guy': {'gender': 1.0},
    'grandmother': {'gender': 0.0, 'age': .95}, 'grandfather': {'gender': 1.0, 'age': .95},
    'child': {'age': .19}, 'teenager': {'age': .36}, 'teenage': {'age': .36}, 'young': {'age': .5}, 'middle-aged': {'age': .72}, 'old': {'age': .92}, 'elderly': {'age': .97},
    'tall': {'height': .78}, 'short': {'height': .25}, 'heavy': {'weight': .85}, 'fat': {'weight': .95}, 'overweight': {'weight': .8}, 'thin': {'weight': .2}, 'slim': {'weight': .32},
    'skinny': {'weight': .1}, 'muscular': {'muscle': .9}, 'strong': {'muscle': .78}, 'weak': {'muscle': .25},
    'african': {'race': 'african'}, 'asian': {'race': 'asian'}, 'caucasian': {'race': 'caucasian'}, 'european': {'race': 'caucasian'},
    'bald': {'hair': None}, 'afro': {'hair': 'afro01'}, 'bob': {'hair': 'bob01'}, 'braid': {'hair': 'braid01'}, 'long hair': {'hair': 'long01'},
    'ponytail': {'hair': 'ponytail01'}, 'short hair': {'hair': 'short02'}, 'hat': {'hat': 'fedora01'}, 'fedora': {'hat': 'fedora01'},
    'work suit': {'wear': 'work'}, 'overalls': {'wear': 'work'}, 'dungarees': {'wear': 'work'}, 'suit': {'wear': 'elegant'}, 'elegant': {'wear': 'elegant'}, 'dress': {'wear': 'elegant'},
    'casual': {'wear': 'casual'}, 'jeans': {'wear': 'casual'}, 'sports suit': {'wear': 'sport'}, 'sports': {'wear': 'sport'}, 'sporty': {'wear': 'sport'}, 'barefoot': {'shoes': None},
    'blue eyes': {'eyes': 'blue'}, 'green eyes': {'eyes': 'green'}, 'brown eyes': {'eyes': 'brown'}, 'grey eyes': {'eyes': 'grey'}, 'gray eyes': {'eyes': 'grey'},
}
WEAR = {'female': {'casual': 'female_casualsuit01', 'elegant': 'female_elegantsuit01', 'sport': 'female_sportsuit01', 'work': 'male_worksuit01'},
        'male': {'casual': 'male_casualsuit04', 'elegant': 'male_elegantsuit01', 'sport': 'male_casualsuit02', 'work': 'male_worksuit01'}}
SHOES = {'casual': 'shoes02', 'elegant': 'shoes01', 'sport': 'shoes02', 'work': 'shoes01'}
FILLER = set('a an the and with in of on who that is has wears wearing person people hair eyes clothes shoes very quite her his their some'.split())

# MakeHuman's bones -> sheet3d's. A bone that is not here gives its mesh to the nearest one above it that is.
BONES = {'root': 'spine_1', 'spine03': 'spine_2', 'neck01': 'neck', 'head': 'head', 'jaw': 'jaw'}
for _s, _o in (('L', 'l'), ('R', 'r')):
    BONES.update({f'clavicle.{_s}': f'clavicle_{_o}', f'upperarm01.{_s}': f'arm_1_{_o}', f'lowerarm01.{_s}': f'arm_2_{_o}', f'wrist.{_s}': f'hand_{_o}',
                  f'upperleg01.{_s}': f'leg_1_{_o}', f'lowerleg01.{_s}': f'leg_2_{_o}', f'foot.{_s}': f'leg_3_{_o}', f'eye.{_s}': f'eye_{_o}'})
    BONES.update({f'finger{n}-{k}.{_s}': f'{f}_{k}_{_o}' for n, f in enumerate(('thumb', 'index', 'middle', 'ring', 'pinky'), 1) for k in (1, 2, 3)})
    BONES.update({f'toe{n}-{k}.{_s}': f'toe{n}_{k}_{_o}' for n in range(1, 6) for k in (1, 2, 3)})


def folder():
    base = os.environ.get('GEN3D_DIR') or P('GEN3D_DIR', '') or Path(P('STUDIO_OUT')) / 'models' / 'gen3d'
    return Path(os.environ.get('MAKEHUMAN_DIR') or P('MAKEHUMAN_DIR', '') or Path(base) / 'makehuman')


def data():
    return folder() / 'profile' / 'mpfb' / 'data'


def have(kind):
    d = data() / kind
    return sorted(x.name for x in d.iterdir() if x.is_dir() and x.name != 'materials') if d.is_dir() else []


def read_words(words):
    """({slider or part: value}, [words it does not know])"""
    got, text = {}, ' ' + words.lower() + ' '
    for k, v in re.findall(r'\b([a-z_]+)\s*=\s*([\w.+-]+)', text):
        got[k] = v
    text = re.sub(r'\b[a-z_]+\s*=\s*[\w.+-]+', ' ', text)
    set_by_hand = set(got)
    for w in sorted(WORDS, key=len, reverse=True):
        text, n = re.subn(r'(?<![\w-])' + re.escape(w) + r'(?![\w-])', ' ', text)
        if n:
            got.update({k: v for k, v in WORDS[w].items() if k not in set_by_hand and (k not in got or k != 'age')})
    return got, [w for w in re.findall(r'[a-z][a-z-]+', text) if w not in FILLER]


def plan(words, seed=1, whole=False):
    """the wish makehuman_blender.py makes, from the words"""
    got, unknown = read_words(words)
    bad = sorted(set(got) - set(SLIDERS) - {'race', 'hair', 'hat', 'wear', 'shoes', 'eyes', 'clothes', 'skin'})
    if bad:
        raise SystemExit(f'MAKEHUMAN: no setting {", ".join(bad)} (have {", ".join(SLIDERS)}, race, hair, hat, wear, shoes, eyes, clothes, skin)')
    macro = {}
    for k in SLIDERS:
        try:
            macro[k] = float(got[k]) if k in got else {'gender': float(seed % 2)}.get(k, .5)
        except ValueError:
            raise SystemExit(f'MAKEHUMAN: {k}={got[k]} is not a number from 0 to 1')
        if not 0 <= macro[k] <= 1:
            raise SystemExit(f'MAKEHUMAN: {k}={got[k]} is outside 0 to 1')
    races = ('asian', 'caucasian', 'african')
    race = got.get('race') or races[seed % 3]
    if race not in races:
        raise SystemExit(f'MAKEHUMAN: race={race} is not one of {", ".join(races)}')
    macro['race'] = {r: 1.0 if r == race else 0.0 for r in races}
    sex = 'male' if macro['gender'] > .5 else 'female'
    wear = got.get('wear', 'casual')
    if wear not in SHOES:
        raise SystemExit(f'MAKEHUMAN: wear={wear} is not one of {", ".join(SHOES)}')
    clothes = [c for c in str(got.get('clothes') or '').split('+') if c]
    if not any('suit' in c for c in clothes):               # always dressed
        clothes.insert(0, WEAR[sex][wear])
    if not any('shoes' in c for c in clothes) and got.get('shoes', 'x') not in (None, 'none'):
        clothes.append(got.get('shoes') or SHOES[wear])
    if got.get('hat'):
        clothes.append(got['hat'])
    hair = got['hair'] if 'hair' in got else ('short02' if sex == 'male' else 'bob01')
    parts = [('eyes', 'high-poly', 'eyes'), ('eyebrows', 'eyebrow001', 'eyebrows'), ('eyelashes', 'eyelashes01', 'eyelashes'),
             ('teeth', 'teeth_base', 'teeth'), ('tongue', 'tongue01', 'tongue')]
    if hair and hair != 'none':
        parts.append(('hair', hair, 'hair'))
    parts += [('clothes', c, 'clothes_' + c) for c in clothes]
    age = 'young' if macro['age'] < .62 else 'middleage' if macro['age'] < .82 else 'old'
    return {'macro': macro, 'skin': got.get('skin') or f'{age}_{race}_{sex}', 'eye_picture': got.get('eyes') or 'brown', 'parts': parts,
            'face': int(seed), 'whole': bool(whole)}, unknown


# ---------------------------------------------------------------- the GLB
def fold_bones(doc, binc):
    """MakeHuman's 163 bones become sheet3d's: dropped bones give their mesh to the kept one above, and every joint's own axes
    lie along the world's, as sheet3d's do (the clips are written for that). Nothing moves in the rest pose."""
    nodes = doc['nodes']
    parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
    rig = rc.Rig(doc)
    was = [np.array(rig.world[i]) for i in range(len(nodes))]
    at = [m[:3, 3] for m in was]
    joints = {j for s in doc['skins'] for j in s['joints']}

    def above(i):
        while i is not None and not (i in joints and nodes[i]['name'] in BONES):
            i = parent.get(i)
        return i
    root = next(i for i in joints if nodes[i]['name'] == 'root')
    keep = [i for i in range(len(nodes)) if i in joints and nodes[i]['name'] in BONES]
    meshes = [i for i, n in enumerate(nodes) if 'mesh' in n]
    order = keep + meshes
    new = {o: k for k, o in enumerate(order)}
    out = []
    for i in keep:
        up = above(parent.get(i))
        out.append({'name': BONES[nodes[i]['name']], 'translation': [float(x) for x in (at[i] if up is None else at[i] - at[up])],
                    'children': [new[k] for k in keep if k != i and above(parent.get(k)) == i]})
    for n in out:
        if not n['children']:
            n.pop('children')
    out += [{k: v for k, v in nodes[i].items() if k in ('name', 'mesh', 'skin')} for i in meshes]
    old = doc['skins'][0]['joints']
    ibm = rc.accessor(doc, binc, doc['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)       # glTF writes matrices column by column
    slot = {i: k for k, i in enumerate(keep)}
    done = set()
    for s in doc['skins']:
        if s['joints'] != old:
            raise SystemExit('MAKEHUMAN: the parts do not share one skeleton')
    to = np.array([slot[above(j) if above(j) is not None else root] for j in old])
    for m in doc['meshes']:
        for p in m['primitives']:
            k = p['attributes'].get('JOINTS_0')
            if k is None or k in done:
                continue
            done.add(k)
            a = doc['accessors'][k]
            j = to[rc.accessor(doc, binc, k).astype(int)].astype(np.uint8)
            a.update(bufferView=add_view(doc, binc, j.tobytes()), componentType=5121, byteOffset=0)
    ib = np.array([was[i] @ ibm[old.index(i)] for i in keep])
    ib[:, :3, 3] -= np.array([at[i] for i in keep])
    ib = ib.transpose(0, 2, 1).reshape(-1, 16).astype('<f4')
    doc['accessors'].append({'bufferView': add_view(doc, binc, ib.tobytes()), 'componentType': 5126, 'count': len(keep), 'type': 'MAT4'})
    doc['skins'] = [{'joints': list(range(len(keep))), 'inverseBindMatrices': len(doc['accessors']) - 1, 'skeleton': new[root], 'name': 'armature'}]
    for n in out:
        if 'skin' in n:
            n['skin'] = 0
    doc['nodes'] = out
    names = {n['name']: i for i, n in enumerate(out)}
    for s in 'lr':                                   # where a held prop sits: in the palm
        h, f = names.get('hand_' + s), names.get('middle_1_' + s)
        if h is not None and f is not None:
            out.append({'name': 'grip_' + s, 'translation': [.8 * x for x in out[f]['translation']]})
            out[h].setdefault('children', []).append(len(out) - 1)
    out.append({'name': 'armature', 'children': [new[root]]})
    doc['scenes'] = [{'nodes': [len(out) - 1] + [new[i] for i in meshes]}]
    doc['scene'] = 0


def straighten_arms(doc, binc, bend=.18):
    """MakeHuman stands with its forearms held out in front, and every clip would keep them there: the forearms are turned into
    line with the upper arms, a little forward, and that becomes the rest pose (skin, clothes and joints together)"""
    rig = rc.Rig(doc)
    skin = doc['skins'][0]
    turn, moved = {}, {}
    for s in 'lr':
        a, e, h = (rig.idx(f'{n}_{s}') for n in ('arm_1', 'arm_2', 'hand'))
        now, want = rig.pos(h) - rig.pos(e), rig.pos(e) - rig.pos(a)
        now, want = now / np.linalg.norm(now), want / np.linalg.norm(want) + np.array([bend, 0, 0])
        want /= np.linalg.norm(want)
        ax, c = np.cross(now, want), float(now @ want)
        k = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        r = np.eye(3) + k + k @ k / (1 + c)                         # the shortest turn from `now` to `want`
        todo, o = [e], np.array(rig.pos(e))
        while todo:
            i = todo.pop()
            turn[i], moved[i] = (r, o - r @ o), o + r @ (np.array(rig.pos(i)) - o)
            todo += doc['nodes'][i].get('children', [])
    parent = {c: i for i, n in enumerate(doc['nodes']) for c in n.get('children', [])}
    at = {i: moved.get(i, np.array(rig.pos(i))) for i in range(len(doc['nodes']))}
    for i in moved:
        doc['nodes'][i]['translation'] = [float(x) for x in at[i] - at[parent[i]]]
    R = np.array([turn[j][0] if j in turn else np.eye(3) for j in skin['joints']])
    T = np.array([turn[j][1] if j in turn else np.zeros(3) for j in skin['joints']])
    done = {}
    for m in doc['meshes']:
        for p in m['primitives']:
            at_ = p['attributes']
            if 'JOINTS_0' not in at_:
                continue
            j, w = rc.accessor(doc, binc, at_['JOINTS_0']).astype(int), rc.accessor(doc, binc, at_['WEIGHTS_0'])
            w = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
            if not (np.isin(j, [k for k, x in enumerate(skin['joints']) if x in turn]) & (w > 0)).any():
                continue
            r = np.einsum('vk,vkab->vab', w, R[j])
            for name in ('POSITION', 'NORMAL'):
                if name in at_ and at_[name] not in done:
                    v = np.einsum('vab,vb->va', r, rc.accessor(doc, binc, at_[name]))
                    v = v + np.einsum('vk,vka->va', w, T[j]) if name == 'POSITION' else v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
                    done[at_[name]] = rc.add_accessor(doc, binc, v, 'VEC3')
                    if name == 'POSITION':
                        doc['accessors'][done[at_[name]]].update(min=[float(x) for x in v.min(0)], max=[float(x) for x in v.max(0)])
                if name in at_:
                    at_[name] = done[at_[name]]
    ib = np.tile(np.eye(4), (len(skin['joints']), 1, 1))
    ib[:, 3, :3] = [-at[i] for i in skin['joints']]                # the joints' axes lie along the world's; glTF writes column by column
    skin['inverseBindMatrices'] = rc.add_accessor(doc, binc, ib.reshape(-1, 16), 'MAT4')


def add_view(doc, binc, raw):
    while len(binc) % 4:
        binc.append(0)
    doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(binc), 'byteLength': len(raw)})
    binc += raw
    return len(doc['bufferViews']) - 1


def materials(doc):
    """MPFB hands every material over as see-through, and then nothing is drawn in the right order: skin, eyes and teeth are solid,
    clothes, hair, brows and lashes are cut out by their picture"""
    for n in doc['nodes']:
        if 'mesh' not in n:
            continue
        cut = {'hair': .35, 'eyebrows': .35, 'eyelashes': .35}.get(n['name'], .5 if n['name'].startswith('clothes') else None)
        for p in doc['meshes'][n['mesh']]['primitives']:
            m = doc['materials'][p['material']]
            m['name'] = n['name']
            for k in ('alphaMode', 'alphaCutoff'):
                m.pop(k, None)
            m['doubleSided'] = cut is not None
            if cut is not None:
                m.update(alphaMode='MASK', alphaCutoff=cut)
            if n['name'].startswith('eye_'):
                m['pbrMetallicRoughness']['roughnessFactor'] = .08              # wet


def finish(raw, out, wish, words, seed):
    doc, binc = rc.read_glb(raw)
    fold_bones(doc, binc)
    straighten_arms(doc, binc)
    materials(doc)
    binc = rc.compact(doc, binc)
    for n in doc['nodes']:
        if n['name'] == 'jaw':
            n['extras'] = {'face': {'kind': 'jaw', 'open_deg': 9}}
        elif n['name'] in ('eye_l', 'eye_r') and 'mesh' not in n:
            n['extras'] = {'face': {'kind': 'eye', 'closed_scale': 1, 'lids': 'shapes'}}      # real lids close, the eye keeps its size
    doc.setdefault('asset', {})['extras'] = {'made_by': 'MakeHuman (MPFB), CC0', 'words': words, 'seed': seed, 'macro': wish['macro']}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rc.write_glb(out, doc, binc)
    return doc


def make(words, out, seed=1, whole=False, log=print):
    if not (folder() / 'profile' / 'extensions' / 'blender_org' / 'mpfb').is_dir():
        raise SystemExit(f'MAKEHUMAN: not installed in {folder()}; run: python -I tools/makehuman.py setup')
    wish, unknown = plan(words, seed, whole)
    for kind, name, _ in wish['parts']:
        if not (data() / kind / name).is_dir():
            raise SystemExit(f'MAKEHUMAN: no {kind} {name} (have {", ".join(have(kind))})')
    for kind, name in (('skins', wish['skin']),):
        if not (data() / kind / name).is_dir():
            raise SystemExit(f'MAKEHUMAN: no skin {name} (have {", ".join(have(kind))})')
    if not (data() / 'eyes' / 'materials' / f'{wish["eye_picture"]}_eye.png').is_file():
        raise SystemExit(f'MAKEHUMAN: no eye colour {wish["eye_picture"]}')
    if unknown:
        log(f'MAKEHUMAN: does not know {", ".join(sorted(set(unknown)))}; "makehuman.py list" shows the words it knows')
    t = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / 'wish.json').write_text(json.dumps(wish), encoding='utf-8')
        raw = Path(tmp) / 'raw.glb'
        r = sp.run([P('BLENDER'), '-b', '--python-exit-code', '3', '--python', str(HERE.parent / 'gen3d' / 'adapters' / 'makehuman_blender.py'), '--',
                    str(Path(tmp) / 'wish.json'), str(raw)], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600,
                   env={**os.environ, 'BLENDER_USER_RESOURCES': str(folder() / 'profile')})
        if r.returncode or not raw.exists():
            raise SystemExit(f'MAKEHUMAN: Blender failed (exit {r.returncode})\n{(r.stdout + r.stderr)[-1500:]}')
        for line in r.stdout.splitlines():
            if line.startswith('MAKEHUMAN'):
                log(line)
        doc = finish(raw, out, wish, words, seed)
    log(f'MAKEHUMAN wrote {out}: {len(doc["skins"][0]["joints"])} bones, {Path(out).stat().st_size / 1e6:.1f} MB, {time.time() - t:.0f} s')
    return wish


def setup(log=print):
    """MPFB into a Blender profile of its own, and MakeHuman's two CC0 packs"""
    d = folder()
    prof = d / 'profile'
    prof.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, 'BLENDER_USER_RESOURCES': str(prof)}
    if not (prof / 'extensions' / 'blender_org' / 'mpfb').is_dir():
        log('MAKEHUMAN: installing MPFB from extensions.blender.org')
        r = sp.run([P('BLENDER'), '--online-mode', '--command', 'extension', 'install', '--sync', '--enable', 'mpfb'], capture_output=True, text=True, env=env, timeout=900)
        if not (prof / 'extensions' / 'blender_org' / 'mpfb').is_dir():
            raise SystemExit(f'MAKEHUMAN: Blender did not install MPFB\n{(r.stdout + r.stderr)[-800:]}')
    for name, (url, probe, sha) in PACKS.items():
        if (data() / probe).exists():
            continue
        z = d / f'{name}.zip'
        if not z.exists():
            log(f'MAKEHUMAN: fetching {url}')
            part = z.with_suffix('.part')
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=120) as r, open(part, 'wb') as f:
                shutil.copyfileobj(r, f)
            part.replace(z)
        if hashlib.sha256(z.read_bytes()).hexdigest() != sha:
            raise SystemExit(f'MAKEHUMAN: {z} is not the file this was tested with (another sha256); nothing unpacked')
        with zipfile.ZipFile(z) as f:
            f.extractall(data())
        if not (data() / probe).exists():
            raise SystemExit(f'MAKEHUMAN: {z} does not hold {probe}')
    log(f'MAKEHUMAN ready in {d}')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    m = sub.add_parser('make')
    m.add_argument('--words', required=True); m.add_argument('--out', required=True); m.add_argument('--seed', type=int, default=1); m.add_argument('--whole', action='store_true')
    sub.add_parser('list'); sub.add_parser('setup')
    a = ap.parse_args(argv)
    if a.cmd == 'setup':
        setup()
    elif a.cmd == 'list':
        print('words:', ', '.join(sorted(WORDS)))
        for k in ('clothes', 'hair', 'skins'):
            print(f'{k}:', ', '.join(have(k)) or 'none here; run setup')
    else:
        make(a.words, a.out, a.seed, a.whole)
    return 0


if __name__ == '__main__':
    sys.exit(main())
