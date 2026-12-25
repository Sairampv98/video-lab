"""The list of bone chains that may swing: tails, ears, wing tips and tentacles, which a spring can move after the clip.

    python -I tools/swing.py MODEL.glb [--out NEW.glb]

Finds chains of bones by their names, numbered from the root to the tip the way sheet3d (Sculpta) names them: tail_1 ..
tail_4, ear_l_1 .., wing_r_1 .. wing_r_5, tentacle_3_1 .. Each number must be a child (or grandchild) of the one
before it; a gap in the tree ends the chain. A chain needs two bones or more. Of a wing, only the outer half swings: the
inner half carries the flap. Legs, arms, spine, neck, head, hands and fingers are never in the list, whatever their
numbers. The list goes in the GLB's own extras, replacing any list there before, so a second run changes nothing:

    "swing": [{"first": "tail_1", "last": "tail_4", "stiffness": 0.5}]

stiffness runs from 0 (hangs loose) to 1 (does not swing). Writes to MODEL.glb unless --out is given. Nothing in Godot
reads the list yet.
"""
import argparse, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rig_clips as rc  # noqa: E402

STIFF = {'tail': 0.5, 'ear': 0.6, 'tentacle': 0.3, 'wing': 0.7}
NEVER = re.compile(r'(leg|arm|spine|neck|head|hand|foot|toe|clavicle|shoulder|hip|pelvis|thumb|index|middle|ring|pinky|finger|jaw|eye)', re.I)
NUMBERED = re.compile(r'^(?P<chain>.+?)[_.](?P<k>\d+)$')


def chains(doc):
    """[(kind, [node index from root to tip])] for every chain that may swing"""
    nodes = doc.get('nodes', [])
    up = {k: i for i, n in enumerate(nodes) for k in n.get('children', [])}
    groups = {}
    for i, n in enumerate(nodes):
        m = NUMBERED.match(n.get('name', ''))
        if not m:
            continue
        kind = re.split(r'[_.]', m['chain'].lower())[0]
        if kind not in STIFF or NEVER.search(n['name']):
            continue
        groups.setdefault((kind, m['chain']), []).append((int(m['k']), i))

    def below(a, b):            # is node b under node a in the tree?
        while b in up:
            b = up[b]
            if b == a:
                return True
        return False
    out = []
    for (kind, name), bones in sorted(groups.items(), key=lambda g: g[0][1]):
        bones.sort()
        run = [bones[0]]
        for k, i in bones[1:]:
            if k == run[-1][0] + 1 and below(run[-1][1], i):
                run.append((k, i))
                continue
            out.append((kind, [j for _, j in run])); run = [(k, i)]
        out.append((kind, [j for _, j in run]))
    found = []
    for kind, idx in out:
        if kind == 'wing':
            idx = idx[len(idx) // 2:]
        if len(idx) >= 2:
            found.append((kind, idx))
    return found


def swing_list(doc):
    nodes = doc['nodes']
    return [{'first': nodes[idx[0]]['name'], 'last': nodes[idx[-1]]['name'], 'stiffness': STIFF[kind]} for kind, idx in chains(doc)]


def mark(doc):
    """write the list into the GLB's extras; with no chain the key is taken out, so a plain body carries nothing"""
    found = swing_list(doc)
    ex = doc.setdefault('extras', {})
    if found:
        ex['swing'] = found
    else:
        ex.pop('swing', None)
        if not ex:
            doc.pop('extras')
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model'); ap.add_argument('--out')
    o = ap.parse_args()
    doc, binc = rc.read_glb(o.model)
    found = mark(doc)
    rc.write_glb(o.out or o.model, doc, binc)
    print(f'SWING {len(found)} chain(s): {json.dumps(found)}')


if __name__ == '__main__':
    main()
