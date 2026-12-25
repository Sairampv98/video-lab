"""Shot spec -> an equivalent Godot 4.8 scene, plus paths.json for the camera (the owner's flythrough format).

    python -I tools/previz2godot/previz2godot.py SPEC.json --project GODOT_PROJECT [--out res://shots/<id>.tscn]
           [--models] [--paths OUT/paths.json] [--keep-json]

What it writes (all general; nothing here knows what the shot is about):
  * <id>.tscn  root Node3D (shot_driver.gd) with:
      - one Node3D per spec object, same names and parent chain; its origin is the object's pivot
      - StandIn/  MeshInstance3D per previz shape (BoxMesh, SphereMesh, CylinderMesh), coloured like the previz
      - with --models: the object's GLB (whole scene, or one named node of it saved as a mesh .res), StandIn hidden
      - Label3D per spec label (text added in Godot, OFL fonts from the project's fonts/ folder)
      - ShotCamera (Camera3D, keep_aspect = width, so fov = 2 atan(18 / lens) like the previz)
      - ShotAnimation (AnimationPlayer) with one animation named after the shot: a position_3d / rotation_3d /
        scale_3d track for every animated object and for the camera, a fov value track, visible tracks, and
        transition_request value tracks for character clips (AnimationTree per character, built from 'clips')
  * EditKeys/  the editable layer: a Marker3D per camera key (and its look-at point) and per object key; move them in
      the editor, then save back with the editor button or tools/previz2godot/godot2spec.py (see EDITING.md)
  * paths.json  {"<id>": {"seconds", "fps", "keys": [[t, position, target, lens, easing], ...]}} in Godot Y-up units
Tracks are baked at every frame (dense), from the same evaluator the previz uses (shotspec.py), so frame f in Godot
shows exactly frame f of the previz. shot_driver.gd seeks the animation to frame / fps on every drawn frame, so Movie
Maker renders are deterministic and can start at any frame (--from).
"""
import argparse, json, math, subprocess as sp, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools'))
import shotspec as ss  # noqa: E402
from paths import P  # noqa: E402

ADDON = HERE / 'godot_addon'
SOFT = HERE.parent / 'tinynedo' / 'godot_addon'      # cloth and hair, copied only into projects that use them


def r6(v):
    return [round(x, 6) for x in v]


def node_xform(b_zup, o_zup):
    """Z-up affine (basis with scale, origin) -> Godot position, quaternion, scale."""
    by = ss.basis_zy(b_zup)
    sc = [math.sqrt(sum(by[r][c] ** 2 for r in range(3))) for c in range(3)]
    rot = [[by[r][c] / (sc[c] or 1e-9) for c in range(3)] for r in range(3)]
    return r6(ss.p_zy(o_zup)), r6(ss.mat_to_quat(rot)), r6(sc)


def meta_value(key, v):
    """'set:' values go to Godot as they are, except 'offset' (a Z-up world vector of a follow object)"""
    if key == 'offset' and isinstance(v, list):
        return r6(ss.p_zy(v))
    return round(v, 6) if isinstance(v, float) else v


def quat_fix(prev, q):
    """keep successive quaternions on the same hemisphere, so Godot's interpolation never takes the long way"""
    if prev and sum(a * b for a, b in zip(prev, q)) < 0:
        return [-x for x in q]
    return q


def build_json(spec, models, project):
    d = spec.d
    out = {'id': d['id'], 'fps': spec.fps, 'frames': spec.frames, 'duration': spec.duration, 'models': models,
           'nodes': [], 'labels': [], 'camera': {}, 'tracks': [], 'clip_tracks': [], 'events': spec.events(),
           'palette': d.get('palette', {}), 'floor': d.get('floor', True), 'floor_color': d.get('floor_color', '#E9E2D4')}
    if d.get('on_twos'):
        out['on_twos'] = True                        # characters' clips on twos (shot_driver.gd)
    has_model = {o['name'] for o in spec.objects if o.get('model')}
    for o in spec.order:
        pos, q, sc = node_xform(*ss.trs(o.get('pos', [0, 0, 0]), o.get('rot', [0, 0, 0]), o.get('scale', [1, 1, 1])))
        n = {'name': o['name'], 'parent': o.get('parent'), 'pos': pos, 'quat': q, 'scale': sc, 'meta': o.get('meta', {}),
             'visible': bool(o.get('visible', True)), 'shapes': [], 'model': o.get('model'),
             'hide_with_models': bool(o.get('stand_in_for') in has_model), 'clips': o.get('clips'), 'xfade': o.get('xfade', 0.3),
             'loop_clips': o.get('loop_clips', ['idle', 'look']),
             'follow': o.get('follow'), 'rig': o.get('rig'), 'attach': o.get('attach'), 'props': {k: meta_value(k, v) for k, v in o.get('props', {}).items()}}
        n['props']['shot_group'] = spec.group_id(o)     # lead, second, crowd ...: the anime look draws these as cel (anime_look.gd)
        if o.get('bends') or o.get('body'):          # what cloth and hair need (tools/bends.py), solved while it renders
            n['bends'], n['body'] = o.get('bends', []), o.get('body', [])
        if o.get('sway'):                            # a tree in the wind (tree_wind.gd)
            n['sway'] = o['sway']
        if o.get('meadow'):                          # blades and flowers (meadow.gd, tools/meadow.py)
            n['meadow'] = o['meadow']
        if o.get('sign'):                            # a neon sign (neon_sign.gd)
            n['sign'] = o['sign']
        if o.get('rain'):                            # streaks, crowns, rings and lying drops (rain.gd, tools/rain.py)
            n['rain'] = dict(o['rain'], streak_s=round(0.5 / spec.fps, 5))
        if o.get('face'):
            n['face'] = o['face']          # jaw and blinks from the voice (face_player.gd)
        for sh in o.get('shapes', []):
            spos, sq, ssc = node_xform(*ss.trs(sh.get('at', [0, 0, 0]), sh.get('rot', [0, 0, 0]), [1, 1, 1]))
            size = sh['size']
            n['shapes'].append({'prim': sh['prim'], 'pos': spos, 'quat': sq,
                                'size': r6(ss.s_zy(size)) if sh['prim'] != 'cyl' else r6([size[0], size[2], size[1]]),
                                'color': sh.get('color', '#9aa3ad'), 'group': spec.group_id(o)})
        out['nodes'].append(n)
    for lb in d.get('labels', []):
        b = ss.mat_mul(ss.M_ZY, ss.euler_xyz(lb.get('rot', [0, 0, 0])))   # label-local axes -> Godot parent axes
        out['labels'].append({**lb, 'pos': r6(ss.p_zy(lb['at'])), 'quat': r6(ss.mat_to_quat(b))})
    # dense tracks: every animated object property, every frame
    fr_t = [f / spec.fps for f in range(spec.frames)]
    for o in spec.order:
        name = o['name']
        anim = [p for p in ('pos', 'rot', 'scale') if spec.animated(name, p)]
        if anim:
            pos_k, rot_k, sc_k, prev = [], [], [], None
            for t in fr_t:
                p, q, s = node_xform(*spec.local(name, t))
                q = quat_fix(prev, q); prev = q
                pos_k.append(p); rot_k.append(q); sc_k.append(s)
            if 'pos' in anim: out['tracks'].append({'node': name, 'type': 'position_3d', 'values': pos_k})
            if 'rot' in anim: out['tracks'].append({'node': name, 'type': 'rotation_3d', 'values': rot_k})
            if 'scale' in anim: out['tracks'].append({'node': name, 'type': 'scale_3d', 'values': sc_k})
        if spec.animated(name, 'visible'):
            out['tracks'].append({'node': name, 'type': 'visible', 'keys': [[k[0], bool(k[1])] for k in spec.tracks[(name, 'visible')]]})
        for (tn, tp) in spec.tracks:              # 'set:<key>' tracks -> node metadata <key>, dense like the rest
            if tn == name and tp.startswith('set:'):
                out['tracks'].append({'node': name, 'type': 'meta', 'name': tp[4:],
                                      'values': [meta_value(tp[4:], spec.prop(name, tp, t)) for t in fr_t]})
        if spec.animated(name, 'clip'):
            out['clip_tracks'].append({'node': name, 'keys': [[k[0], k[1]] for k in spec.tracks[(name, 'clip')]]})
    cam_pos, cam_rot, cam_fov, tgt_pos, prev = [], [], [], [], None
    for t in fr_t:
        c = spec.camera(t)
        py, ty = ss.p_zy(c['position']), ss.p_zy(c['target'])
        q = quat_fix(prev, ss.mat_to_quat(ss.look_basis_yup(py, ty, c['roll']))); prev = q
        cam_pos.append(r6(py)); cam_rot.append(r6(q)); cam_fov.append(round(ss.hfov_deg(c['lens']), 5)); tgt_pos.append(r6(ty))
    out['camera'] = {'pos': cam_pos[0], 'quat': cam_rot[0], 'fov': cam_fov[0], 'target': tgt_pos[0]}
    out['tracks'] += [{'node': '__camera', 'type': 'position_3d', 'values': cam_pos},
                      {'node': '__camera', 'type': 'rotation_3d', 'values': cam_rot},
                      {'node': '__camera', 'type': 'fov', 'values': cam_fov},
                      {'node': '__target', 'type': 'position_3d', 'values': tgt_pos}]
    if spec.focus(0.0) is not None:              # a real lens: shot_look.gd turns these into the depth of field (tools/lens.py)
        fo = [spec.focus(t) for t in fr_t]
        out['tracks'] += [{'node': '__camera', 'type': 'meta', 'name': 'focus_m', 'values': [round(f[0], 5) for f in fo]},
                          {'node': '__camera', 'type': 'meta', 'name': 'f_stop', 'values': [round(f[1], 4) for f in fo]}]
        out['camera'].update(focus_m=round(fo[0][0], 5), f_stop=round(fo[0][1], 4))
    return out


def edit_layer(spec, spec_path, edits_path):
    """What the editable layer of a built shot holds (Godot axes): one marker per camera key and per object key, plus every
    object's rest transform, so export_edits.gd can write a person's changes in the editor back to the spec (godot2spec.py)."""
    cam = []
    for k in spec.cam_keys:
        cam.append({'t': k['t'], 'pos': r6(ss.p_zy(k['position'])), 'target': r6(ss.p_zy(k['target'])), 'lens': k.get('lens', 50),
                    'roll': k.get('roll', 0), 'easing': k.get('easing', 'in_out_sine')})
    objs = []
    for o in spec.order:
        name = o['name']
        tracks = {}
        for prop in ('pos', 'rot'):
            keys = spec.tracks.get((name, prop))
            if not keys:
                continue
            out = []
            for k in keys:
                t = k[0]
                pos = k[1] if prop == 'pos' else spec.prop(name, 'pos', t)
                rot = k[1] if prop == 'rot' else spec.prop(name, 'rot', t)
                p, q, _ = node_xform(*ss.trs(pos, rot, [1, 1, 1]))
                out.append({'t': t, 'pos': p, 'quat': q, 'easing': k[2] if len(k) > 2 else 'linear'})
            tracks[prop] = out
        objs.append({'name': name, 'parent': o.get('parent'), 'animated': sorted(p for p in ('pos', 'rot', 'scale', 'visible') if spec.animated(name, p)),
                     'tracks': tracks})
    return {'spec_path': str(Path(spec_path).resolve()), 'edits_path': str(Path(edits_path).resolve()) if edits_path else '',
            'camera': cam, 'objects': objs}


def paths_json(spec):
    keys = []
    for k in spec.cam_keys:
        keys.append([k['t'], r6(ss.p_zy(k['position'])), r6(ss.p_zy(k['target'])), k.get('lens', 50), k.get('easing', 'in_out_sine')])
    return {'_help': ('One entry per shot. Each key is [seconds, camera position, look-at point, lens mm, easing], in Godot units '
                      '(Y is up), the same layout as the owner\'s flythrough paths.json plus lens and easing. Between keys the '
                      'camera moves with the key\'s easing (shotspec.py), not a Hermite spline; play it with '
                      'addons/previz2godot/paths_player.gd for an exact match with the shot.'),
            spec.d['id']: {'title': spec.d.get('title', ''), 'seconds': spec.duration, 'fps': spec.fps, 'sensor_mm': 36,
                           'keys': keys}}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec'); ap.add_argument('--project', required=True)
    ap.add_argument('--out', default=None); ap.add_argument('--models', action='store_true')
    ap.add_argument('--paths', default=None); ap.add_argument('--keep-json', action='store_true')
    ap.add_argument('--edits', default=None, help='the project file that keeps edits made in Godot (godot2spec.py writes it)')
    a = ap.parse_args()
    spec = ss.Spec(a.spec)
    proj = Path(a.project).resolve()
    sid = spec.d['id']
    out = a.out or f'res://shots/{sid}.tscn'
    # the addon (builder, driver, paths player) is copied into the project so the scene can use the driver
    dst = proj / 'addons' / 'previz2godot'
    dst.mkdir(parents=True, exist_ok=True)
    for f in ADDON.iterdir():
        if f.is_file():
            (dst / f.name).write_bytes(f.read_bytes())
    if any(o.get('bends') for o in spec.objects):
        for f in SOFT.rglob('*'):
            t = proj / 'addons' / 'godot_tinynedo' / f.relative_to(SOFT)
            if f.is_file() and (not t.exists() or t.read_bytes() != f.read_bytes()):
                t.parent.mkdir(parents=True, exist_ok=True)
                t.write_bytes(f.read_bytes())
    data = build_json(spec, a.models, proj)
    data['edit'] = edit_layer(spec, a.spec, a.edits)
    data['edit']['models'] = bool(a.models)
    # the editor button (editor_plugin.gd) runs godot2spec.py with this Python
    (dst / 'tools.json').write_text(json.dumps({'python': sys.executable, 'godot2spec': str(HERE / 'godot2spec.py')}, indent=1), encoding='utf-8')
    jpath = proj / 'shots' / f'{sid}.godot.json'
    jpath.parent.mkdir(parents=True, exist_ok=True)
    jpath.write_text(json.dumps(data), encoding='utf-8')
    pj = Path(a.paths) if a.paths else proj / 'shots' / f'{sid}.paths.json'
    pj.write_text(json.dumps(paths_json(spec), indent=1), encoding='utf-8')
    cmd = [P('GODOT'), '--headless', '--path', str(proj), '--script', 'res://addons/previz2godot/build_scene.gd', '--',
           '--in', str(jpath), '--out', out]
    r = sp.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    log = (r.stdout + r.stderr).strip().splitlines()
    print('\n'.join(l for l in log if 'BUILD' in l or 'ERROR' in l or 'WARNING' in l or 'SCRIPT' in l)[-4000:])
    if not a.keep_json:
        pass   # the JSON is small and documents the bake; it stays next to the scene
    print('paths.json ->', pj)
    sys.exit(0 if r.returncode == 0 and any('BUILD OK' in l for l in log) else 1)
