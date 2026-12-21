"""Change a few keys of a hand-formatted JSON file and keep the rest of its text as it was (the review desk's saves).

    raw2 = json_patch.update(raw, ['characters', 'id=bhasuraka'], {'model_from': 'sf3d', 'layers': None})

The object is found by a path of keys and `id=` picks in lists. A key with the value None is taken out. A changed value
is written on one line in place of the old one; a new key goes after the object's last key, on its own line, with the
indent of the line above. The result is checked: if it doesn't read back as exactly the wanted data (a file laid out
in a way this does not follow), the whole file is written again with an indent of two, so the data is always right.
"""
import json, re

_ws = re.compile(r'\s*')
_dec = json.JSONDecoder()


def _skip(raw, i):
    return _ws.match(raw, i).end()


def _members(raw, i):
    """the members of the object or array that opens at raw[i]: [(key or index, key start, value start, value end)],
    and the index of its closing bracket"""
    out, close = [], '}' if raw[i] == '{' else ']'
    j, n = _skip(raw, i + 1), 0
    if raw[j] == close:
        return out, j
    while True:
        if close == '}':
            key, k_end = _dec.raw_decode(raw, j)
            k_start = j
            j = _skip(raw, k_end)
            assert raw[j] == ':'
            j = _skip(raw, j + 1)
        else:
            key, k_start = n, j
        _, v_end = _dec.raw_decode(raw, j)
        out.append((key, k_start, j, v_end))
        n += 1
        j = _skip(raw, v_end)
        if raw[j] == ',':
            j = _skip(raw, j + 1)
            continue
        assert raw[j] == close
        return out, j


def _find(raw, path):
    i = _skip(raw, 0)
    for step in path:
        mem, _ = _members(raw, i)
        if isinstance(step, str) and step.startswith('id=') and raw[i] == '[':
            want = step[3:]
            hit = next(m for m in mem if raw[m[2]] == '{' and json.loads(raw[m[2]:m[3]]).get('id') == want)
        else:
            hit = next(m for m in mem if m[0] == step)
        i = hit[2]
    return i


def _apply(doc, path, changes):
    o = doc
    for step in path:
        if isinstance(step, str) and step.startswith('id=') and isinstance(o, list):
            o = next(x for x in o if isinstance(x, dict) and x.get('id') == step[3:])
        else:
            o = o[step]
    for k, v in changes.items():
        if v is None:
            o.pop(k, None)
        else:
            o[k] = v
    return doc


def update(raw, path, changes):
    want = _apply(json.loads(raw), path, changes)
    try:
        new = raw
        for k, v in changes.items():
            i = _find(new, path)
            mem, close = _members(new, i)
            hit = next((m for m in mem if m[0] == k), None)
            text = json.dumps(v, ensure_ascii=False)
            if hit and v is None:
                idx = mem.index(hit)
                if idx > 0:                       # take out ", "key": value" from the end of the one before
                    a, b = mem[idx - 1][3], hit[3]
                else:                             # the first one: take out "key": value, and what follows up to the next
                    a = hit[1]
                    b = mem[1][1] if len(mem) > 1 else hit[3]
                new = new[:a] + new[b:]
            elif hit:
                new = new[:hit[2]] + text + new[hit[3]:]
            elif v is not None:
                if mem:
                    last_end = mem[-1][3]
                    line_start = new.rfind('\n', 0, mem[-1][1]) + 1
                    indent = new[line_start:mem[-1][1]] if new[line_start:mem[-1][1]].strip() == '' else \
                        re.match(r'\s*', new[line_start:]).group(0)
                    new = new[:last_end] + ',\n' + indent + json.dumps(k) + ': ' + text + new[last_end:]
                else:
                    new = new[:close] + json.dumps(k) + ': ' + text + new[close:]
        if json.loads(new) == want:
            return new
    except (StopIteration, AssertionError, ValueError, IndexError):
        pass
    return json.dumps(want, indent=2, ensure_ascii=False) + '\n'
