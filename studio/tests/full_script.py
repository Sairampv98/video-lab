"""A script with every field of the schema filled (spec desk-safe K1): the pages that save must keep what they do not show.

    full_script()        one dict: every property of schemas/video_script.v1.json has a value, nested ones too
    differences(a, b)    the paths where two scripts differ, e.g. ['title', 'scenes.0.camera.on']

The values are made so that the ids fit together: one character, one prop, one place with a water piece, a soft piece and a
flag, one scene with the character and the prop in it, speaking in a dialogue. They need not make a good film."""
import copy
import json
from pathlib import Path

SCHEMA = json.loads((Path(__file__).resolve().parents[1] / 'schemas' / 'video_script.v1.json').read_text(encoding='utf-8'))


def _res(n):
    while isinstance(n, dict) and '$ref' in n:
        n = n['$ref'].split('/')[1:]
        x = SCHEMA
        for k in n:
            x = x[k]
        n = x
    return n or {}


def fill(n, name=''):
    """a value for a schema node: the first of a list, a number in its range, words, one item of a list, every property"""
    n = _res(n)
    if 'const' in n:
        return n['const']
    if 'enum' in n:
        return n['enum'][-1] if name in ('kind',) and 'biped' in n['enum'] else n['enum'][0]
    for k in ('oneOf', 'anyOf'):
        if k in n:
            return fill(n[k][-1] if name in ('vo',) else n[k][0], name)
    t = n.get('type')
    if isinstance(t, list):
        t = t[0]
    if t == 'object' or 'properties' in n:
        return {k: fill(v, k) for k, v in (n.get('properties') or {}).items()}
    if t == 'array':
        one = fill(n.get('items') or {'type': 'string'}, name)
        return [copy.deepcopy(one) for _ in range(max(1, n.get('minItems', 1)))]
    if t == 'boolean':
        return True
    if t in ('number', 'integer'):
        lo, hi = n.get('minimum', n.get('exclusiveMinimum')), n.get('maximum', n.get('exclusiveMaximum'))
        v = n.get('default') if isinstance(n.get('default'), (int, float)) else None
        if v is None:
            v = (lo + 1) if lo is not None else (hi if hi is not None and hi < 1 else 1)
            if lo is not None and hi is not None:
                v = (lo + hi) / 2
        if t == 'integer':
            v = int(round(v))
        return v
    if n.get('pattern') == '^#[0-9A-Fa-f]{6}$':
        return '#336699'
    return f'some {name.replace("_", " ")}' if name else 'words'


def full_script():
    d = fill(SCHEMA)
    d['format'] = SCHEMA['properties'].get('format', {}).get('const', d.get('format'))
    d['id'] = 'full'
    d['title'] = 'Every field'
    c, p, e, s = d['characters'][0], d['props'][0], d['environments'][0], d['scenes'][0]
    c.update(id='hero', name='Hero', kind='biped', shelf=None)
    c.pop('shelf')
    c['holds'] = ['cup']
    c['materials'] = {'model': {'from': 'maps', 'folder': 'some folder', 'prompt': 'stone', 'negative': 'moss', 'seed': 3, 'set': {'a': 1},
                                'size': 512, 'tile': 0.5, 'tint': True, 'name': 'granite'}}
    p.update(id='cup', name='Cup', goes_on=None)
    p.pop('goes_on')
    e.update(id='shore', name='Shore', biome='temperate')
    pieces = e['set_pieces'] = [dict(e['set_pieces'][0], id='pond'), dict(e['set_pieces'][0], id='bed'),
                                dict(e['set_pieces'][0], id='flag1')]
    for piece, keep in zip(pieces, ('water', 'soft', 'flag')):
        for k in ('water', 'soft', 'flag', 'sheet', 'soft_ball'):
            if k != keep:
                piece.pop(k, None)
        piece['at'] = [1.0, 1.0]
        if keep == 'soft':
            piece['soft'] = piece.get('soft') if isinstance(piece.get('soft'), (dict, bool)) else True
    s.update(id='s01', environment='shore')
    s['vo'] = [{'who': 'Narrator', 'text': 'It begins.', 'voice': 'am_michael', 'speed': 1.0},
               {'who': 'Hero', 'text': 'Here I am.', 'voice': 'af_heart', 'speed': 1.1}]
    s['camera']['on'] = ['hero', 'cup', 'pond']
    s['camera'].pop('from', None)
    cast = s['cast'][0]
    cast.update(id='hero', at=[0.0, 0.0])
    for a in cast.get('actions', []):
        a.update(do='wave', prop='cup', to='hero')
    cast['holds'] = ['cup']
    s['cast'].append({'id': 'cup', 'at': [0.5, 0.0]})
    for x in s.get('contacts', []):
        x.update(do='bounce', who='hero', on='bed')
        x.pop('to', None)
    for k in ('voices',):
        if isinstance(d.get(k), dict):
            d[k] = {'Narrator': 'am_michael', 'Hero': 'af_heart'}
    return d


def differences(a, b, at=''):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                out.append(f'{at}{k}')
            else:
                out += differences(a[k], b[k], f'{at}{k}.')
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [x for i, (p, q) in enumerate(zip(a, b)) for x in differences(p, q, f'{at}{i}.')]
    return [] if a == b else [at.rstrip('.')]


if __name__ == '__main__':
    print(json.dumps(full_script(), indent=1))
