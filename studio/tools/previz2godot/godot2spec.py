"""Godot -> shot spec: write what a person changed in a built shot back into its shot spec and the project's edit file.

    python -I tools/previz2godot/godot2spec.py SHOT.edited.json [--project GODOT_PROJECT] [--rebuild]
    python -I tools/previz2godot/godot2spec.py --scene res://shots/X.tscn --project GODOT_PROJECT [--rebuild]

The first form reads what the editor button wrote (export_edits.gd); the second runs Godot headless to read a saved scene.

What is read back (see EDITING.md):
  * the camera: one Marker3D per key under EditKeys/Camera (position) and EditKeys/CameraTargets (look-at point); each
    camera marker's `key` meta holds t, lens, roll and easing. Added and deleted markers add and delete keys.
  * moves: markers under Keys_<object>/pos and Keys_<object>/rot (position or rotation of the object at that key).
  * everything that stands still: the object node's own position, rotation, scale and visibility.
Only real changes are kept (more than 0.1 mm or a few thousandths of a degree). Rotations come back as the spec's Euler
angles, unwrapped to the nearest turn of the old value, so a 270 degree turn stays 270, not -90.

The spec is updated in place. The edit file (the scene's `edits_path`, usually projects/<id>/edits/<scene>.json) keeps
only the edits, so tools/script3d.py can put them back on top when it regenerates the shot from the script.
With --rebuild, previz2godot.py rebuilds the shot from the updated spec (dense animation that matches the edits).
"""
import argparse, json, math, subprocess as sp, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools'))
import shotspec as ss  # noqa: E402
from paths import P  # noqa: E402

POS_TOL, ROT_TOL, NUM_TOL = 1e-4, 1e-4, 1e-4


def p_yz(p):
    """Godot (x, y, z) -> spec Z up (x, -z, y)"""
    return [round(p[0], 6), round(-p[2], 6), round(p[1], 6)]


def s_yz(s):
    return [round(s[0], 6), round(s[2], 6), round(s[1], 6)]


def rot_from_quat(q):
    """Godot quaternion -> Z-up rotation matrix"""
    return ss.mat_mul(ss.M_ZY_T, ss.mat_mul(ss.quat_to_mat(q), ss.M_ZY))


def euler_from(m):
    """R = Rz Ry Rx -> degrees (rx, ry, rz)"""
    sy = -m[2][0]
    if abs(sy) < 0.999999:
        ry = math.asin(max(-1.0, min(1.0, sy)))
        rx = math.atan2(m[2][1], m[2][2])
        rz = math.atan2(m[1][0], m[0][0])
    else:
        ry = math.copysign(math.pi / 2, sy)
        rx = 0.0
        rz = math.atan2(-m[0][1], m[1][1])
    return [math.degrees(rx), math.degrees(ry), math.degrees(rz)]


def unwrap(ang, ref):
    return [round(a + 360.0 * round((r - a) / 360.0), 4) for a, r in zip(ang, ref)]


def same_rot(euler_ref, m):
    r = ss.euler_xyz(euler_ref)
    return max(abs(r[i][j] - m[i][j]) for i in range(3) for j in range(3)) < ROT_TOL


def close(a, b, tol):
    return len(a) == len(b) and all(abs(x - y) <= tol for x, y in zip(a, b))


def read_markers(ms):
    return sorted(ms, key=lambda m: (float(m['key'].get('t', 0.0)), m['name']))


def camera_from(d, old_keys):
    cams = read_markers(d['camera'])
    tg = {m['name']: m for m in d['camera_targets']}
    out = []
    for i, m in enumerate(cams):
        k = m['key']
        t = tg.get(m['name'])
        if t is None:      # a duplicated camera marker without its own target: keep the look-at of the key it came from
            t = {'pos': ss.p_zy(old_keys[min(i, len(old_keys) - 1)]['target'])}
        key = {'t': round(float(k.get('t', 0.0)), 4), 'position': p_yz(m['pos']), 'target': p_yz(t['pos']),
               'lens': round(float(k.get('lens', 50)), 4), 'easing': str(k.get('easing', 'in_out_sine'))}
        if abs(float(k.get('roll', 0.0))) > 1e-9:
            key['roll'] = round(float(k['roll']), 4)
        out.append(key)
    return out


def cam_changed(a, b):
    if len(a) != len(b):
        return True
    for x, y in zip(a, b):
        if abs(x['t'] - y['t']) > NUM_TOL or not close(x['position'], y['position'], POS_TOL) or not close(x['target'], y['target'], POS_TOL):
            return True
        if abs(x.get('lens', 50) - y.get('lens', 50)) > NUM_TOL or abs(x.get('roll', 0) - y.get('roll', 0)) > NUM_TOL \
                or x.get('easing', 'in_out_sine') != y.get('easing', 'in_out_sine'):
            return True
    return False


def track_from(prop, markers, old):
    out = []
    oldv = [k[1] for k in old]
    for i, m in enumerate(read_markers(markers)):
        k = m['key']
        if prop == 'pos':
            v = p_yz(m['pos'])
        else:
            ref = oldv[min(i, len(oldv) - 1)] if oldv else [0, 0, 0]
            mat = rot_from_quat(m['quat'])
            v = ref if same_rot(ref, mat) else unwrap(euler_from(mat), ref)
        out.append([round(float(k.get('t', 0.0)), 4), v, str(k.get('easing', 'linear'))])
    return out


def track_changed(a, b):
    if len(a) != len(b):
        return True
    for x, y in zip(a, b):
        if abs(x[0] - y[0]) > NUM_TOL or not close(x[1], y[1], POS_TOL) or (x[2] if len(x) > 2 else 'linear') != (y[2] if len(y) > 2 else 'linear'):
            return True
    return False


def apply(d, spec, edits):
    """Returns a list of change lines; updates spec and edits in place."""
    changes = []
    old_cam = spec['camera']['keys']
    new_cam = camera_from(d, old_cam)
    if new_cam and cam_changed(new_cam, sorted(old_cam, key=lambda k: k['t'])):
        spec['camera']['keys'] = new_cam
        edits['camera'] = {'keys': new_cam}
        changes.append(f'camera: {len(new_cam)} keys (was {len(old_cam)})')
    by = {o['name']: o for o in spec['objects']}
    for o in d['objects']:
        so = by.get(o['name'])
        if so is None:
            continue
        anim = set(o.get('animated', []))
        rec = edits.setdefault('objects', {}).get(o['name'], {})
        if 'pos' not in anim:
            v = p_yz(o['pos'])
            if not close(v, so.get('pos', [0, 0, 0]), POS_TOL):
                changes.append(f'{o["name"]}: moved {so.get("pos", [0, 0, 0])} -> {v}')
                so['pos'] = rec['pos'] = v
        if 'rot' not in anim:
            ref = so.get('rot', [0, 0, 0])
            mat = rot_from_quat(o['quat'])
            if not same_rot(ref, mat):
                v = unwrap(euler_from(mat), ref)
                changes.append(f'{o["name"]}: turned {ref} -> {v}')
                so['rot'] = rec['rot'] = v
        if 'scale' not in anim:
            v = s_yz(o['scale'])
            if not close(v, so.get('scale', [1, 1, 1]), NUM_TOL):
                changes.append(f'{o["name"]}: scaled {so.get("scale", [1, 1, 1])} -> {v}')
                so['scale'] = rec['scale'] = v
        if 'visible' not in anim and bool(o.get('visible', True)) != bool(so.get('visible', True)):
            changes.append(f'{o["name"]}: {"shown" if o["visible"] else "hidden"}')
            so['visible'] = rec['visible'] = bool(o['visible'])
        if rec:
            edits['objects'][o['name']] = rec
    tracks = {(t['object'], t['prop']): t for t in spec.get('tracks', [])}
    for name, props in d['tracks'].items():
        for prop, markers in props.items():
            tr = tracks.get((name, prop))
            if tr is None or not markers:
                continue
            old = sorted(tr['keys'], key=lambda k: k[0])
            new = track_from(prop, markers, old)
            if track_changed(new, old):
                tr['keys'] = new
                edits.setdefault('tracks', {})[f'{name}.{prop}'] = new
                changes.append(f'{name}.{prop}: {len(new)} keys (was {len(old)})')
    if not edits.get('objects'):
        edits.pop('objects', None)
    return changes


def export_scene(project, scene):
    out = Path(tempfile.mkdtemp()) / 'edited.json'
    cmd = [P('GODOT'), '--headless', '--path', str(project), '--script', 'res://addons/previz2godot/export_edits_cli.gd', '--',
           '--scene', scene, '--out', str(out)]
    r = sp.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if not out.exists():
        raise SystemExit('export failed:\n' + (r.stdout + r.stderr)[-1500:])
    return json.loads(out.read_text(encoding='utf-8'))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('edited', nargs='?'); ap.add_argument('--scene'); ap.add_argument('--project')
    ap.add_argument('--spec', help='default: the spec the scene was built from'); ap.add_argument('--edits', help='default: the scene\'s edit file')
    ap.add_argument('--rebuild', action='store_true'); ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    if a.edited:
        d = json.loads(Path(a.edited).read_text(encoding='utf-8'))
    elif a.scene and a.project:
        d = export_scene(a.project, a.scene)
    else:
        ap.error('give SHOT.edited.json, or --scene with --project')
    for p in d.get('problems', []):
        print('NOTE', p)
    spec_path = Path(a.spec or d['spec_path'])
    edits_path = Path(a.edits or d.get('edits_path') or spec_path.with_suffix('.edits.json'))
    spec = json.loads(spec_path.read_text(encoding='utf-8'))
    edits = json.loads(edits_path.read_text(encoding='utf-8')) if edits_path.exists() else {}
    edits.update({'format': 'shot_edits.v1', 'shot': spec['id'], 'duration_s': spec['duration_s']})
    changes = apply(d, spec, edits)
    if not changes:
        print(f'EDITS {spec["id"]}: no changes')
        return 0
    for c in changes:
        print('  ' + c)
    if a.dry_run:
        print(f'EDITS {spec["id"]}: {len(changes)} changes (dry run, nothing written)')
        return 0
    spec_path.write_text(json.dumps(spec, indent=1), encoding='utf-8')
    edits_path.parent.mkdir(parents=True, exist_ok=True)
    edits_path.write_text(json.dumps(edits, indent=1), encoding='utf-8')
    print(f'EDITS {spec["id"]}: {len(changes)} changes -> {spec_path} and {edits_path}')
    if a.rebuild:
        if not a.project:
            print('--rebuild needs --project'); return 2
        cmd = [sys.executable, '-I', str(HERE / 'previz2godot.py'), str(spec_path), '--project', a.project, '--edits', str(edits_path)]
        if d.get('models', True):
            cmd.append('--models')
        r = sp.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        print((r.stdout + r.stderr).strip()[-1200:])
        return r.returncode
    return 0


if __name__ == '__main__':
    sys.exit(main())
