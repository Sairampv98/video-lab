"""Joint notes for props with moving parts: a lid, a door, a wheel, a drawer.

A moving part is a node of its own whose origin is the pivot it turns or slides about. Its note lives in the node's extras:

    "joint": {"kind": "hinge", "axis": [0, 1, 0], "limits": [0, 110], "mass_kg": 2.0, "parent": "body"}

  kind     hinge (turns about the axis, limits in degrees), slide (moves along the axis, limits in metres),
           ball (turns any way about the pivot, limits optional: the largest swing in degrees), fixed (does not move)
  axis     in the part's own axes, as it stands at rest; any length, it is only a direction
  limits   [least, most] from the rest pose, which is 0
  free     true for a hinge that turns round and round (a wheel): it has no limits
  mass_kg  for the physics later
  parent   the name of the node the part is held by (it moves with it)

    python -I tools/joints.py add MODEL.glb --part lid --pivot X,Y,Z --kind hinge --axis=-1,0,0 --limits 0,110
                                    [--mass 2] [--parent body] [--out NEW.glb]
    python -I tools/joints.py from MODEL.glb NOTES.json [--out NEW.glb]
    python -I tools/joints.py list MODEL.glb
    python -I tools/joints.py check MODEL.glb

add: the pivot is in metres in the model's own space (Y up). The part's origin is moved to the pivot and its points the
other way, so nothing moves at rest; children of the part keep their places too. Without --parent, the part's parent in
the node tree is used. Writes to MODEL.glb unless --out is given. Write a list
that starts with a minus with an equals sign: --axis=-1,0,0.
from: adds every note of a JSON list, each {"part", "pivot", "kind", "axis", "limits", "mass_kg", "parent", "free"},
as studio/samples/props keeps them beside a prop's sculta script (KIND.joints.json).
list: one line per part with a note. check: one plain sentence per fault, and exit code 1 if there is any.
Nothing in Godot reads the notes yet.
"""
import argparse, copy, json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rig_clips as rc  # noqa: E402

KINDS = ('hinge', 'slide', 'ball', 'fixed')
UNITS = {'hinge': 'degrees', 'slide': 'metres', 'ball': 'degrees'}


def parents(doc):
    up = {}
    for i, n in enumerate(doc['nodes']):
        for k in n.get('children', []):
            up[k] = i
    return up


def world(doc, i, up=None):
    """the node's matrix in the model's space"""
    up = parents(doc) if up is None else up
    m = rc.local_matrix(doc['nodes'][i])
    while i in up:
        i = up[i]
        m = rc.local_matrix(doc['nodes'][i]) @ m
    return m


def find(doc, name):
    hits = [i for i, n in enumerate(doc['nodes']) if n.get('name') == name]
    if not hits:
        raise SystemExit(f'there is no node called "{name}"; the nodes are: ' + ', '.join(n.get('name', '?') for n in doc['nodes']))
    return hits[0]


def move_origin(doc, binc, i, pivot):
    """Put node i's origin on the pivot (model space) without moving anything: the node moves to the pivot, its mesh and
    its children move back by the same amount."""
    n = doc['nodes'][i]
    if 'skin' in n:
        raise SystemExit(f'"{n.get("name")}" is skinned: a part with bones is moved by its bones, not by a joint note')
    w = world(doc, i)
    pl = (np.linalg.inv(w) @ np.r_[np.asarray(pivot, float), 1.0])[:3]        # the pivot in the part's own axes
    if np.linalg.norm(pl) < 1e-9:
        return
    m = rc.local_matrix(n)
    if 'matrix' in n:
        m[:3, 3] += m[:3, :3] @ pl
        n['matrix'] = [float(x) for x in m.T.reshape(-1)]
    else:
        n['translation'] = [float(x) for x in np.asarray(n.get('translation', [0, 0, 0]), float) + m[:3, :3] @ pl]
    if 'mesh' in n:
        users = [k for k, o in enumerate(doc['nodes']) if o.get('mesh') == n['mesh']]
        mesh = doc['meshes'][n['mesh']]
        if len(users) > 1:                  # another node shows the same mesh: this part gets a copy of its own
            mesh = copy.deepcopy(mesh); doc['meshes'].append(mesh); n['mesh'] = len(doc['meshes']) - 1
        done = {}
        for p in mesh['primitives']:
            a = p['attributes']['POSITION']
            if a not in done:
                v = np.asarray(rc.accessor(doc, binc, a), np.float64) - pl
                done[a] = rc.add_accessor(doc, binc, v, 'VEC3')
                doc['accessors'][done[a]].update(min=[float(x) for x in v.min(0)], max=[float(x) for x in v.max(0)])
            p['attributes']['POSITION'] = done[a]
        binc[:] = rc.compact(doc, binc)      # the old points are dropped; compact hands back the bytes that are left
    for k in n.get('children', []):
        c = doc['nodes'][k]
        if 'matrix' in c:
            cm = rc.local_matrix(c); cm[:3, 3] -= pl
            c['matrix'] = [float(x) for x in cm.T.reshape(-1)]
        else:
            c['translation'] = [float(x) for x in np.asarray(c.get('translation', [0, 0, 0]), float) - pl]


def add(doc, binc, part, pivot, kind, axis=(0, 1, 0), limits=None, mass_kg=1.0, parent=None, free=False):
    i = find(doc, part)
    if parent is None:
        up = parents(doc)
        parent = doc['nodes'][up[i]].get('name') if i in up else None
    move_origin(doc, binc, i, pivot)
    note = {'kind': kind, 'axis': [float(x) for x in axis], 'mass_kg': float(mass_kg), 'parent': parent}
    if limits is not None:
        note['limits'] = [float(x) for x in limits]
    if free:
        note['free'] = True
    doc['nodes'][i].setdefault('extras', {})['joint'] = note
    return note


def from_note(doc, binc, n):
    """add one note written as a JSON object (see `from`)"""
    return add(doc, binc, n['part'], n['pivot'], n['kind'], n.get('axis', (0, 1, 0)), n.get('limits'), n.get('mass_kg', 1.0),
               n.get('parent'), n.get('free', False))


def notes(doc):
    return [(n.get('name', f'node {i}'), n['extras']['joint']) for i, n in enumerate(doc['nodes']) if isinstance(n.get('extras', {}).get('joint'), dict)]


def check(doc):
    names = {n.get('name') for n in doc['nodes']}
    out = []
    for part, j in notes(doc):
        kind = j.get('kind')
        if kind not in KINDS:
            out.append(f'"{part}" has the kind "{kind}", which is none of {", ".join(KINDS)}.')
            continue
        axis = j.get('axis')
        if kind != 'fixed' and (not isinstance(axis, list) or len(axis) != 3 or np.linalg.norm(np.asarray(axis, float)) < 1e-9):
            out.append(f'"{part}" needs an axis of three numbers that are not all 0.')
        lim = j.get('limits')
        if j.get('free') and (kind != 'hinge' or lim is not None):
            out.append(f'"{part}" turns freely, so it must be a hinge without limits.')
        elif kind in ('hinge', 'slide') and lim is None and not j.get('free'):
            out.append(f'"{part}" is a {kind} without limits: give the least and the most, in {UNITS[kind]}.')
        elif lim is not None and kind == 'fixed':
            out.append(f'"{part}" is fixed, so its limits mean nothing: take them out or choose another kind.')
        elif lim is not None and kind == 'ball' and (len(lim) not in (1, 2) or lim[-1] <= 0):
            out.append(f'"{part}" is a ball joint: its limit is the largest swing, one number of degrees over 0.')
        elif lim is not None and kind in ('hinge', 'slide'):
            if len(lim) != 2:
                out.append(f'"{part}" needs two limits, the least and the most, in {UNITS[kind]}.')
            elif lim[0] > lim[1]:
                out.append(f'"{part}" has its limits the wrong way round: {lim[0]:g} is more than {lim[1]:g}; the least comes first.')
            elif not lim[0] <= 0 <= lim[1]:
                out.append(f'"{part}" cannot stand where it was modelled: 0 is not between its limits {lim[0]:g} and {lim[1]:g}.')
        if j.get('parent') is None:
            out.append(f'"{part}" is held by nothing: give it a parent.')
        elif j['parent'] not in names:
            out.append(f'"{part}" is held by "{j["parent"]}", but there is no node of that name.')
        elif j['parent'] == part:
            out.append(f'"{part}" cannot be held by itself.')
        m = j.get('mass_kg')
        if m is not None and not (isinstance(m, (int, float)) and m > 0):
            out.append(f'"{part}" weighs {m} kg: a mass must be more than 0.')
    return out


def turn(doc, part, amount):
    """a copy of the model with the part turned (degrees) or slid (metres) by amount along its axis, from the rest pose"""
    doc = copy.deepcopy(doc)
    i = find(doc, part)
    n, j = doc['nodes'][i], doc['nodes'][i]['extras']['joint']
    m = rc.local_matrix(n)
    if j['kind'] == 'hinge':
        m[:3, :3] = m[:3, :3] @ rc.q_mat(rc.q_axis(j['axis'], amount))
    elif j['kind'] == 'slide':
        a = np.asarray(j['axis'], float)
        m[:3, 3] += m[:3, :3] @ (a / np.linalg.norm(a) * amount)
    else:
        raise ValueError(f'a {j["kind"]} joint does not turn by one amount')
    for k in ('translation', 'rotation', 'scale'):
        n.pop(k, None)
    n['matrix'] = [float(x) for x in m.T.reshape(-1)]
    return doc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('add'); a.add_argument('model'); a.add_argument('--part', required=True); a.add_argument('--pivot', required=True)
    a.add_argument('--kind', choices=KINDS, required=True); a.add_argument('--axis', default='0,1,0'); a.add_argument('--limits')
    a.add_argument('--mass', type=float, default=1.0); a.add_argument('--parent'); a.add_argument('--out')
    f = sub.add_parser('from'); f.add_argument('model'); f.add_argument('notes'); f.add_argument('--out')
    for c in ('list', 'check'):
        sub.add_parser(c).add_argument('model')
    o = ap.parse_args()
    doc, binc = rc.read_glb(o.model)
    if o.cmd == 'add':
        nums = lambda s: [float(x) for x in s.split(',')]
        note = add(doc, binc, o.part, nums(o.pivot), o.kind, nums(o.axis), nums(o.limits) if o.limits else None, o.mass, o.parent)
        rc.write_glb(o.out or o.model, doc, binc)
        print(f'JOINT {o.part}: {note}')
        for s in check(doc):
            print('  ' + s)
    elif o.cmd == 'from':
        for n in json.loads(Path(o.notes).read_text(encoding='utf-8')):
            print(f'JOINT {n["part"]}: {from_note(doc, binc, n)}')
        rc.write_glb(o.out or o.model, doc, binc)
        for s in check(doc):
            print('  ' + s)
    elif o.cmd == 'list':
        for part, j in notes(doc):
            print(f'{part}: {j}')
        if not notes(doc):
            print('no part has a joint note')
    else:
        faults = check(doc)
        for s in faults:
            print(s)
        if not faults:
            print(f'{len(notes(doc))} joint notes, all in order')
        sys.exit(1 if faults else 0)


if __name__ == '__main__':
    main()
