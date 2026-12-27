"""Pose a person with a skeleton by joint angles and save the posed model (cloud batch 40).

    python -I tools/pose_person.py MODEL.glb POSES.json POSE OUT.glb

POSES.json (projects/cc0_poses/poses.json) lists for each pose the joints to move, in order: turned about a world axis by
some degrees, or swung to point along a direction. Every pose starts from its "arms_away" pose. Only the joints' rotations
change; the mesh, skin and everything else stay as they are, so the saved file is the true model in that pose and any
glTF reader (sheet_views.mjs for the pictures, true_distance.py for the measure) shows it the same way. Prints where each
moved joint ends up, so a pose can be checked without pictures.
"""
import json, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig_clips import local_matrix, mat_quat, q_axis, q_mul, read_glb, write_glb  # noqa: E402


def worlds(doc):
    """Each node's world matrix and its parent."""
    nodes, up, world = doc['nodes'], {}, {}
    for i, n in enumerate(nodes):
        for c in n.get('children', ()):
            up[c] = i

    def walk(i, m):
        world[i] = m @ local_matrix(nodes[i])
        for c in nodes[i].get('children', ()):
            walk(c, world[i])
    for i in doc['scenes'][doc.get('scene', 0)]['nodes']:
        walk(i, np.eye(4))
    return world, up


def rot_of(m):
    """The rotation in a matrix that may also scale."""
    r = m[:3, :3] / np.linalg.norm(m[:3, :3], axis=0)
    return mat_quat(r)


def q_inv(q):
    return np.array([-q[0], -q[1], -q[2], q[3]])


def q_between(a, b):
    """The shortest turn that takes direction a to direction b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    ax = np.cross(a, b)
    if np.linalg.norm(ax) < 1e-9:
        return np.array([0.0, 0.0, 0.0, 1.0])
    return q_axis(ax, np.degrees(np.arctan2(np.linalg.norm(ax), a @ b)))


def turn_joint(doc, name, q_world):
    """Turn one joint by a rotation given in world space; its children follow."""
    nodes = doc['nodes']
    i = next((k for k, n in enumerate(nodes) if n.get('name', '').lower() == name.lower()), None)
    if i is None:
        raise ValueError(f'no joint {name}')
    world, up = worlds(doc)
    qp = rot_of(world[up[i]]) if i in up else np.array([0.0, 0.0, 0.0, 1.0])
    n = nodes[i]
    if 'matrix' in n:          # keep it as translation, rotation and scale from here on
        m = local_matrix(n); s = np.linalg.norm(m[:3, :3], axis=0)
        n.pop('matrix'); n['translation'] = list(m[:3, 3]); n['scale'] = list(s); n['rotation'] = list(mat_quat(m[:3, :3] / s))
    q0 = np.array(n.get('rotation', [0, 0, 0, 1]), float)
    q = q_mul(q_mul(q_mul(q_inv(qp), q_world), qp), q0)
    n['rotation'] = [float(x) for x in q / np.linalg.norm(q)]
    return i


def where(doc, i):
    w, _ = worlds(doc)
    return w[i][:3, 3]


def pose(doc, steps):
    nodes = doc['nodes']
    by = {n.get('name', '').lower(): k for k, n in enumerate(nodes)}
    for step in steps:
        name, how = step[0], step[1]
        i = by[name.lower()]
        if how == 'turn':
            turn_joint(doc, name, q_axis(step[2], step[3]))
        elif how == 'point':
            kids = [c for c in nodes[i].get('children', ()) if 'mesh' not in nodes[c]]
            if not kids:
                raise ValueError(f'{name} has no child joint to point with')
            # the child that lies farthest along the joint is the one it points at (a hand's middle finger, not its thumb)
            far = max(kids, key=lambda c: np.linalg.norm(where(doc, c) - where(doc, i)))
            turn_joint(doc, name, q_between(where(doc, far) - where(doc, i), np.asarray(step[2], float)))
        else:
            raise ValueError(f'{name}: turn or point, not {how}')
    return doc


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    if len(a) != 4:
        print(__doc__)
        return 2
    doc, binc = read_glb(a[0])
    poses = json.loads(Path(a[1]).read_text(encoding='utf-8'))['poses']
    if a[2] not in poses:
        print('poses: ' + ', '.join(poses))
        return 2
    steps = poses['arms_away'] + ([] if a[2] == 'arms_away' else poses[a[2]])
    pose(doc, steps)
    by = {n.get('name', '').lower(): k for k, n in enumerate(doc['nodes'])}
    for name in dict.fromkeys(s[0] for s in steps):
        print(f'{name:12} at ' + ' '.join(f'{x:+.3f}' for x in where(doc, by[name.lower()])))
    write_glb(a[3], doc, binc)
    print('wrote ' + a[3])
    return 0


if __name__ == '__main__':
    sys.exit(main())
