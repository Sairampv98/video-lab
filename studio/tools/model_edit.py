"""Hand edits of a character model in Blender that last: cut the mouth, the fingers or any surface with the Knife,
add bones, paint weights. Saving in Blender writes the model back, and every later run of the models stage uses it.

    python -I tools/model_edit.py open   SCRIPT.json CHARACTER --out OUT   copy the built model into the project and
                                                                        open it in Blender (BLENDER in studio.env)
    python -I tools/model_edit.py export SCRIPT.json CHARACTER           write the .glb again from the .blend, with no
                                                                        window (the models stage does this by itself
                                                                        when the .blend is newer)
    python -I tools/model_edit.py status SCRIPT.json                    which characters have hand edits
    python -I tools/model_edit.py drop   SCRIPT.json CHARACTER           put the edit aside (kept in models_edit/_old/);
                                                                        the next run builds from the pictures again

Files, kept with the project so the video rebuilds from them without an LLM:
    projects/<id>/models_edit/<character>.blend   your Blender file
    projects/<id>/models_edit/<character>.glb     written by Blender on every save; the models stage uses this in
                                                  place of the sheet3d build and the bone spec, then attaches props
                                                  and makes the clips as usual

What it starts from: the character as the models stage left it before props and clips (OUT/work/models/<id>/rigged.glb):
the sheet3d build with the bone spec applied, so the jaw, the eyes and the mouth are already there. Bones that you add
are listed by `bones.py list` for an LLM, and can be animated by "moves" in the bone spec (see rig_clips.py --moves).
"""
import argparse, json, os, shutil, subprocess as sp, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

# Runs inside Blender. Import with the "Blender" bone heuristic, which keeps every joint's own rotation on the way back
# out; export the skin, the materials and the custom properties (the face joints' "face" extras), no animation.
BLENDER_OPEN = r'''
import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]
glb, blend, new = a[0], a[1], a[2] == "1"
if new:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb, bone_heuristic="BLENDER")
    for ac in list(bpy.data.actions):
        bpy.data.actions.remove(ac)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
else:
    bpy.ops.wm.open_mainfile(filepath=blend)
def _back(*_):
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_extras=True, export_skins=True,
                              export_animations=False, export_yup=True, use_selection=False)
    print("video-lab: wrote", glb)
bpy.app.handlers.save_post.append(_back)
print("video-lab: editing", blend, "- every save writes", glb)
'''

BLENDER_EXPORT = r'''
import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.export_scene.gltf(filepath=a[0], export_format="GLB", export_extras=True, export_skins=True,
                          export_animations=False, export_yup=True, use_selection=False)
print("video-lab: wrote", a[0])
'''


def blender():
    from paths import P
    try:
        exe = P('BLENDER', '') or ''
    except (Exception, SystemExit):  # noqa: BLE001
        exe = ''
    exe = exe or shutil.which('blender') or ''
    if exe and (Path(exe).is_file() or shutil.which(exe)):
        return str(Path(exe)) if Path(exe).is_file() else shutil.which(exe)
    return None


def blender_py():
    """A Python with the bpy module (pip install bpy), for writing the .glb with no Blender install: BLENDER_PY in
    studio.env. Used only when BLENDER is not set; opening the window still needs Blender itself."""
    from paths import P
    try:
        exe = P('BLENDER_PY', '') or ''
    except (Exception, SystemExit):  # noqa: BLE001
        exe = ''
    return exe if exe and Path(exe).is_file() else None


def export_cmd(blend, glb):
    """The command that writes the .glb from the .blend with no window, or None when neither Blender nor bpy is set up"""
    exe = blender()
    if exe:
        return [exe, '-b', str(blend), '--python-expr', BLENDER_EXPORT, '--', str(glb)]
    py = blender_py()
    if py:
        code = 'import bpy, sys\nbpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--") + 2])\n' + BLENDER_EXPORT
        return [py, '-c', code, '--', str(glb), str(blend)]
    return None


def edit_dir(script):
    return Path(script).resolve().parent / 'models_edit'


def edited_model(script, cid, export=True):
    """The hand-edited GLB to use for a character, or None. When the .blend is newer than the .glb and Blender is set
    up, the .glb is written again first, so a .blend saved without its handler (or copied in) still counts."""
    d = edit_dir(script)
    glb, blend = d / f'{cid}.glb', d / f'{cid}.blend'
    if export and blend.exists() and (not glb.exists() or blend.stat().st_mtime > glb.stat().st_mtime + 1):
        cmd = export_cmd(blend, glb)
        if cmd:
            r = sp.run(cmd, capture_output=True, text=True)
            print(f'EDIT {cid}: .blend is newer, wrote the .glb again (rc {r.returncode})')
        else:
            print(f'EDIT {cid}: .blend is newer than the .glb, but Blender is not set up (BLENDER in studio.env); using the .glb')
    return glb if glb.exists() else None


def cmd_open(a):
    d = edit_dir(a.script)
    d.mkdir(parents=True, exist_ok=True)
    glb, blend = d / f'{a.character}.glb', d / f'{a.character}.blend'
    new = not blend.exists()
    if new:
        src = Path(a.out) / 'work' / 'models' / a.character / 'rigged.glb'
        if not src.exists():
            print(f'EDIT {a.character}: no built model at {src}; run the models stage first')
            return 1
        shutil.copyfile(src, glb)
    exe = blender()
    if not exe:
        print(f'EDIT {a.character}: Blender is not set up (BLENDER in studio.env). Open {glb} in Blender by hand, save it '
              f'as {blend}, and export glTF Binary to {glb} with Custom Properties ticked and Animation off.')
        return 2
    cmd = [exe, '--python-expr', BLENDER_OPEN, '--', str(glb), str(blend), '1' if new else '0']
    if os.environ.get('MODEL_EDIT_DRYRUN'):
        print('EDIT would run: ' + ' '.join(cmd[:1] + cmd[3:]))
        return 0
    sp.Popen(cmd)
    print(f'EDIT {a.character}: Blender opened on {blend}. Every Ctrl+S writes {glb}; then run the pipeline from models.')
    return 0


def cmd_export(a):
    d = edit_dir(a.script)
    glb, blend = d / f'{a.character}.glb', d / f'{a.character}.blend'
    if not blend.exists():
        print(f'EDIT {a.character}: no {blend}')
        return 1
    cmd = export_cmd(blend, glb)
    if not cmd:
        print('EDIT: Blender is not set up (BLENDER, or BLENDER_PY for a Python with bpy, in studio.env)')
        return 2
    r = sp.run(cmd)
    print(f'EDIT {a.character}: wrote {glb}' if r.returncode == 0 else f'EDIT {a.character}: export failed (rc {r.returncode})')
    return r.returncode


def cmd_status(a):
    d = edit_dir(a.script)
    found = sorted({p.stem for p in d.glob('*.glb')} | {p.stem for p in d.glob('*.blend')}) if d.exists() else []
    for c in found:
        g, b = d / f'{c}.glb', d / f'{c}.blend'
        print(f'{c}: ' + ', '.join(x for x in [f'.glb {time.ctime(g.stat().st_mtime)}' if g.exists() else '',
                                                f'.blend {time.ctime(b.stat().st_mtime)}' if b.exists() else ''] if x))
    if not found:
        print('no hand edits')
    return 0


def cmd_drop(a):
    d = edit_dir(a.script)
    old = d / '_old' / time.strftime('%Y%m%d_%H%M%S')
    moved = 0
    for ext in ('.glb', '.blend', '.blend1'):
        f = d / f'{a.character}{ext}'
        if f.exists():
            old.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), str(old / f.name))
            moved += 1
    print(f'EDIT {a.character}: {moved} file(s) moved to {old}' if moved else f'EDIT {a.character}: nothing to drop')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    x = sub.add_parser('open'); x.add_argument('script'); x.add_argument('character'); x.add_argument('--out', required=True)
    x = sub.add_parser('export'); x.add_argument('script'); x.add_argument('character')
    x = sub.add_parser('status'); x.add_argument('script')
    x = sub.add_parser('drop'); x.add_argument('script'); x.add_argument('character')
    a = ap.parse_args(argv)
    return {'open': cmd_open, 'export': cmd_export, 'status': cmd_status, 'drop': cmd_drop}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
