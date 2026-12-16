"""Validate a scene list against studio/schemas/scenes.v1.json, then check the rules a schema cannot say.

No jsonschema package is needed: the small checker below handles the subset the schema uses
(type, enum, const, required, properties, items, minItems, minimum, maximum, exclusiveMinimum, pattern, minLength, oneOf, $ref).

Usage:
  python -I validate_scenes.py scripts/ep01.scenes.v1.json [more.json ...] [--schema PATH] [--strict]
Exit code 0 = no errors (warnings allowed unless --strict), 1 = errors.
"""
import argparse, json, re, sys
from pathlib import Path

SCHEMA = Path(__file__).resolve().parents[1] / 'schemas' / 'scenes.v1.json'
HARD = ('cut', 'match')
OUTRO_OK = ('cut', 'fadeblack', 'fadewhite', 'dip', 'fade')


def _type_ok(v, t):
    if t == 'object': return isinstance(v, dict)
    if t == 'array': return isinstance(v, list)
    if t == 'string': return isinstance(v, str)
    if t == 'boolean': return isinstance(v, bool)
    if t == 'number': return isinstance(v, (int, float)) and not isinstance(v, bool)
    if t == 'integer': return isinstance(v, int) and not isinstance(v, bool)
    if t == 'null': return v is None
    return True


def check(value, schema, root, path='$'):
    """Return a list of 'path: message' strings."""
    errs = []
    if '$ref' in schema:
        node = root
        for part in schema['$ref'].lstrip('#/').split('/'):
            node = node[part]
        errs += check(value, node, root, path)
        extra = {k: v for k, v in schema.items() if k != '$ref'}
        return errs + (check(value, extra, root, path) if extra else [])
    if 'type' in schema:
        ts = schema['type'] if isinstance(schema['type'], list) else [schema['type']]
        if not any(_type_ok(value, t) for t in ts):
            return [f'{path}: expected {"/".join(ts)}, got {type(value).__name__}']
    if 'const' in schema and value != schema['const']:
        errs.append(f'{path}: must be {schema["const"]!r}')
    if 'enum' in schema and value not in schema['enum']:
        errs.append(f'{path}: {value!r} is not one of {schema["enum"]}')
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if 'minimum' in schema and value < schema['minimum']: errs.append(f'{path}: {value} < minimum {schema["minimum"]}')
        if 'maximum' in schema and value > schema['maximum']: errs.append(f'{path}: {value} > maximum {schema["maximum"]}')
        if 'exclusiveMinimum' in schema and value <= schema['exclusiveMinimum']:
            errs.append(f'{path}: {value} must be > {schema["exclusiveMinimum"]}')
    if isinstance(value, str):
        if 'minLength' in schema and len(value) < schema['minLength']: errs.append(f'{path}: too short')
        if 'pattern' in schema and not re.search(schema['pattern'], value): errs.append(f'{path}: {value!r} does not match {schema["pattern"]}')
    if isinstance(value, dict):
        for r in schema.get('required', []):
            if r not in value: errs.append(f'{path}: missing required "{r}"')
        for k, sub in schema.get('properties', {}).items():
            if k in value: errs += check(value[k], sub, root, f'{path}.{k}')
    if isinstance(value, list):
        if 'minItems' in schema and len(value) < schema['minItems']: errs.append(f'{path}: needs at least {schema["minItems"]} items')
        if 'items' in schema:
            for i, it in enumerate(value): errs += check(it, schema['items'], root, f'{path}[{i}]')
    if 'oneOf' in schema:
        ok = sum(1 for s in schema['oneOf'] if not check(value, s, root, path))
        if ok != 1: errs.append(f'{path}: must match exactly one of the allowed shapes (matched {ok})')
    return errs


def semantic(doc):
    """Rules across fields. Returns (errors, warnings)."""
    E, W = [], []
    sc = doc.get('scenes', [])
    seen = set()
    for i, s in enumerate(sc):
        sid = s.get('id', f'#{i}')
        where = f'scenes[{i}] ({sid})'
        if sid in seen: E.append(f'{where}: duplicate id')
        seen.add(sid)
        t = s.get('transition') or {}
        ty, ln = t.get('type'), t.get('length_s', 0)
        last = i == len(sc) - 1
        if ty in HARD and ln not in (0, 0.0): E.append(f'{where}: a {ty} is a hard join, length_s must be 0 (got {ln})')
        if ty and ty not in HARD and ln == 0: E.append(f'{where}: {ty} needs length_s > 0')
        if s.get('continues_into_next'):
            if last: E.append(f'{where}: continues_into_next on the last scene')
            elif ty not in HARD: E.append(f'{where}: continues_into_next means a match cut (hard join) but transition is {ty!r}; use "match" or drop the flag')
        if last and ty and ty not in OUTRO_OK: W.append(f'{where}: last scene has an outro transition {ty!r}; only fade/fadeblack/fadewhite/dip/cut make sense')
        if i == 0 and s.get('vo_lead_s'): W.append(f'{where}: vo_lead_s on the first scene has no earlier picture to lead under')
        if not last and ln:
            nxt = sc[i + 1].get('duration_s', 0)
            lim = 0.8 * min(s.get('duration_s', 0), nxt)
            if ln > lim: W.append(f'{where}: transition {ln}s will be clamped to {lim:.2f}s (80% of the shorter clip)')
            h_in = (sc[i + 1].get('handles_s') or {}).get('head_s', 0)
            if (t.get('anchor') or 'before') == 'before' and h_in < ln:
                W.append(f'{where}: no head handle on the next scene ({h_in}s < {ln}s): its first frame will be held during the blend')
    return E, W


def validate(doc, schema=None):
    schema = schema or json.loads(SCHEMA.read_text(encoding='utf-8'))
    errs = check(doc, schema, schema)
    if errs: return errs, []
    return semantic(doc)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('files', nargs='+'); ap.add_argument('--schema'); ap.add_argument('--strict', action='store_true')
    a = ap.parse_args()
    sch = json.loads(Path(a.schema or SCHEMA).read_text(encoding='utf-8'))
    bad = 0
    for f in a.files:
        E, W = validate(json.loads(Path(f).read_text(encoding='utf-8')), sch)
        print(f'{f}: {len(E)} error(s), {len(W)} warning(s)')
        for m in E: print('  ERROR', m)
        for m in W: print('  warn ', m)
        bad += bool(E) or (a.strict and bool(W))
    sys.exit(1 if bad else 0)
