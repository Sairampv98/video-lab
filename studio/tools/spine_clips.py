"""Swimming and slithering: clips for a body without legs (a fish, a shark, a snake), made from its chain of bones.

Called by rig_clips.py when a model has no legs; it can also run alone:

    python -I tools/spine_clips.py MODEL.glb --out MODEL_ANIM.glb [--clips idle,swim] [--report clips.json]

The body is the line of bones from the head to the tip of the tail: up from the head through neck and spine to the bone
they share (spine_1, which stays as it is), then down the tail (sheet3d's legless builds: spine_*, neck_*, head*,
tail_1 .. tail_N; side fins fin_*_l / fin_*_r). A body with fins is a fish, one without is a snake.

  * swim (fish, 1 s loop): a wave runs from the head to the tail and grows towards the tip; one wave along the body.
    The side fins keep still.
  * slither (snake, 1.6 s loop): a wave of the same size along the whole body, one and a half waves long.
  * idle (3 s loop): the same wave, a third as large and half as fast.
Each joint turns about the vertical (the character's +Y, in its own rest axes); the wave's bend at a joint is the bend
of a sine curve whose sideways size is a tenth of the body for the fish's tail tip and 7 % for the snake. The clips
loop in place; the speed at which the shot should move the body is in the GLB's extras (`clips`, as the walk's is):
the wave's speed times 0.6 for a fish (water gives) and 0.9 for a snake (the ground holds).
"""
import argparse, json, math, re, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rig_clips as rc  # noqa: E402

FPS = 24
KINDS = {   # cycle s, waves along the body, sideways size (part of the body's length), size at the head (part of the tip's), slip
    'swim': (1.0, 1.0, 0.10, 0.15, 0.6),
    'slither': (1.6, 1.5, 0.07, 1.0, 0.9),
}
LOCOMOTION = re.compile(r'^(walk|walk_slow|walk_fast|turn|swim|slither)$')


def body(rig):
    """[(joint index, its place along the body 0 head .. 1 tail tip, +1 or -1)], the fixed shared bone, the length.
    -1 marks the joints between the shared bone and the head: their children lie towards the head, so a bend that is
    the same in a frame going from head to tail is the other way round for them."""
    names = {n.get('name', ''): i for i, n in enumerate(rig.doc['nodes'])}
    tails = sorted((int(m[1]), i) for n, i in names.items() if (m := re.match(r'^tail_(\d+)$', n)))
    heads = [i for n, i in names.items() if re.match(r'^head(_\d+)?$', n)]
    if not tails or not heads:
        return None
    tip, head = tails[-1][1], max(heads, key=lambda i: len(up_path(rig, i)))
    to_tip, to_head = up_path(rig, tip), up_path(rig, head)          # from the node up to the top of the tree
    shared = next((i for i in to_tip if i in to_head), None)
    if shared is None:
        return None
    front = to_head[:to_head.index(shared)]                           # head .. the joint just below the shared bone
    back = list(reversed(to_tip[:to_tip.index(shared)]))              # the joint below the shared bone .. tail tip
    line = front + [shared] + back
    pts = np.array([rig.pos(i) for i in line])
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    length = float(run[-1])
    if length < 1e-6:
        return None
    s = run / length
    joints = [(i, float(s[k]), -1) for k, i in enumerate(front)] + [(i, float(s[len(front) + 1 + k]), 1) for k, i in enumerate(back)]
    step = {i: (run[min(k + 1, len(run) - 1)] - run[max(k - 1, 0)]) / 2 for k, i in enumerate(line)}
    return joints, shared, length, step


def head_back(rig, shared, front, deg, key):
    """degrees about the vertical that turn the shared bone so the head, bent by the front joints, is back on the line
    from the shared bone through the head at rest"""
    root = rig.pos(shared)
    pts = {j: rig.pos(j).copy() for j in front}
    for j in reversed(front):                     # from the shared bone towards the head: each turn carries what lies beyond
        R = rc.q_mat(rc.q_axis((0, 1, 0), deg[j][key]))
        at = pts[j].copy()
        for i in front[:front.index(j)]:
            pts[i] = at + R @ (pts[i] - at)
    now, was = pts[front[0]] - root, rig.pos(front[0]) - root
    now[1] = was[1] = 0
    return math.degrees(math.atan2(np.cross(now, was)[1], float(np.dot(now, was))))


def up_path(rig, i):
    out = [i]
    while i in rig.parent:
        i = rig.parent[i]
        out.append(i)
    return out


def is_fish(rig):
    return any(re.match(r'^fin_', n.get('name', '')) for n in rig.doc['nodes'])


def make(rig, kind, which):
    """{clip name: {'times', 'rot': {joint: [quaternion per key]}}} and the report"""
    found = body(rig)
    if found is None:
        return {}, None
    joints, shared, length, step = found
    front = [j for j, _, sign in joints if sign < 0]          # head .. the joint below the shared bone
    cycle, waves, size, head_part, slip = KINDS[kind]
    k = 2 * math.pi * waves / length                     # radians of wave per metre along the body
    clips = {}
    for name in which:
        idle = name == 'idle'
        T = cycle * (3.0 if idle else 1.0)
        scale = 1 / 3 if idle else 1.0
        n = max(2, round(T * FPS))
        times = np.linspace(0, T, n + 1)
        deg = {}                                                # degrees about the vertical, per joint and key
        for j, s, sign in joints:
            grow = head_part + (1 - head_part) * s * s          # 1 all along for the snake; from 15 % to 100 % for the fish
            bend = scale * size * length * grow * k * k * step[j]     # radians at this joint: curvature of the sine times the bone's share
            deg[j] = [math.degrees(sign * bend * math.sin(2 * math.pi * t / T - k * s * length)) for t in times[:-1]]
        # the shared bone turns the whole body so the head stays on its line, as a swimming body's recoil does
        deg[shared] = [head_back(rig, shared, front, deg, key) for key in range(len(times) - 1)]
        rot = {}
        for j, d in deg.items():
            axis = rc.local_axis(rig, j, (0, 1, 0))
            keys = [rc.q_axis(axis, a) for a in d]
            keys.append(keys[0].copy())                         # the loop closes exactly
            rot[j] = keys
        clips['idle' if idle else kind] = {'times': times, 'rot': rot}
    speed = slip * (2 * math.pi / k) / cycle
    report = {'kind': 'fish' if kind == 'swim' else 'snake', 'body_m': round(length, 4), 'cycle_s': cycle,
              'speeds_mps': {kind: round(speed, 4)}, 'joints': len(joints)}
    return clips, report


def add(doc, binc, wanted):
    """Add the clips to the model; the names a walking body would get (walk, turn ...) become swim or slither.
    Returns the report, or None when the body has no head-to-tail line of bones."""
    rig = rc.Rig(doc)
    kind = 'swim' if is_fish(rig) else 'slither'
    which = (['idle'] if 'idle' in wanted else []) + ([kind] if any(LOCOMOTION.match(w) for w in wanted) else [])
    clips, report = make(rig, kind, which or ['idle', kind])
    if not clips:
        return None
    anims = doc.setdefault('animations', [])
    anims[:] = [a for a in anims if a.get('name') not in clips]
    for name, c in clips.items():
        tin = rc.add_accessor(doc, binc, c['times'], 'SCALAR')
        samplers, channels = [], []
        for j, keys in c['rot'].items():
            r0, vals = rig.rest_rot(j), []
            for q in keys:
                q = rc.q_mul(r0, q)
                if vals and float(np.dot(vals[-1], q)) < 0:
                    q = -q
                vals.append(q / np.linalg.norm(q))
            samplers.append({'input': tin, 'output': rc.add_accessor(doc, binc, np.array(vals), 'VEC4'), 'interpolation': 'LINEAR'})
            channels.append({'sampler': len(samplers) - 1, 'target': {'node': j, 'path': 'rotation'}})
        anims.append({'name': name, 'samplers': samplers, 'channels': channels})
    report['clips'] = {k: round(float(v['times'][-1]), 3) for k, v in clips.items()}
    doc.setdefault('extras', {})['clips'] = {'lengths_s': report['clips'], 'speeds_mps': report['speeds_mps']}
    return report


def run(doc, binc, a):
    """what rig_clips.py calls for a model without legs (a: its parsed arguments); True when clips were written"""
    report = add(doc, binc, a.clips.split(','))
    if report is None:
        return False
    rc.write_glb(a.out, doc, binc)
    if getattr(a, 'report', None):
        Path(a.report).write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(f'CLIPS {Path(a.out).name}: {", ".join(report["clips"])}; no legs: a {report["kind"]} of {report["body_m"]} m along '
          f'{report["joints"]} joints, cycle {report["cycle_s"]} s, speed {", ".join(f"{k} {v} m/s" for k, v in report["speeds_mps"].items())}')
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model'); ap.add_argument('--out', required=True); ap.add_argument('--clips', default='idle,swim'); ap.add_argument('--report')
    a = ap.parse_args()
    doc, binc = rc.read_glb(a.model)
    if not run(doc, binc, a):
        print(f'CLIPS {a.model}: no line of bones from a head to a tail (head, tail_1 ...), nothing added')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
