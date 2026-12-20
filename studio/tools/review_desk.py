"""Review desk: a desktop window for the pipeline's review stops, with Edit buttons that open the right program.

    python -I tools/review_desk.py JOB.json [--port 8770] [--no-window]
    python -I tools/pipeline.py desk JOB.json            (the same)

It serves a page on 127.0.0.1 only (with a one-time key in the address) and opens it in Chrome's app mode, so it
looks like a desktop program. For each stage it shows the contact sheet and every asset the stage made: clips play,
sound plays, models turn in 3D (three.js), pictures and text show as they are. Pick one asset for the left pane and
one for the right to see two at once, or flip between them (space bar).

Each asset has Edit buttons. A button opens the program that owns that kind of file on the exact file:
    Godot        the shot's scene (godot/shots/sNN.tscn) in the editor of the job's Godot project
    EffectCraft  the scene's effects project (projects/<id>/vfx/sNN.ecproj)
    Shotcut      the whole edit, exported by editor_export.py; on save it is read back by editor_import.py
    Blender      a model (.glb); saving the .blend also writes the .glb back
    Audacity     a sound file          Text editor  script.json, look.json, page specs, captions
Programs come from studio.env: GODOT (or GODOT_EDITOR), EFFECTCRAFT (or the GUI next to EFFECTCRAFT_CLI), SHOTCUT,
BLENDER, AUDACITY, IMAGE_EDITOR, TEXT_EDITOR. A missing program is named on its button, with the file to open by hand.

After you save in the program, the desk sees the file change and marks the asset "saved"; or press "Keep as is".
"Re-render" then re-runs the pipeline from the first stage your edits feed (with --review end, so the new sheets
come back with the old ones beside them). Pictures: the desk shows your original pictures next to the prompt text
of each character, prop and place; change the description, save it to the script, make new pictures in your image
model with the new prompts, drop them on the desk, and re-render from the models.

Nothing here talks to the internet. The page can only open the programs above on files of this job.
"""
import argparse
import json
import mimetypes
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))
import pipeline as PL  # noqa: E402
import review as RV    # noqa: E402

DESK_HTML = HERE / 'review_desk' / 'desk.html'
VIEW_KINDS = {'video', 'audio', 'model', 'image', 'data', 'text'}


def now():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def env(name, default=''):
    try:
        from paths import P
        return P(name, default) or default
    except (Exception, SystemExit):  # noqa: BLE001
        return default


# ---------------------------------------------------------------- programs
BLENDER_SAVE_BACK = r'''
import bpy, sys
glb = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
def _back(*_):
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB")
    print("review desk: wrote", glb)
bpy.app.handlers.save_post.append(_back)
'''


def found(exe):
    if not exe:
        return None
    if Path(exe).is_file():
        return str(exe)
    return shutil.which(exe)


def program(editor):
    """-> (exe or None, how to name it). A program that is set but not on this computer counts as not set up."""
    exe, name = _program(editor)
    if editor == 'godot' and not found(exe):
        exe = env('GODOT')
    return found(exe), name


def _program(editor):
    win = os.name == 'nt'
    if editor == 'godot':
        exe = env('GODOT_EDITOR') or env('GODOT')
        if exe.endswith('godot-xvfb.sh'):
            exe = os.environ.get('GODOT_BIN') or shutil.which('godot') or exe
        return exe or None, 'Godot'
    if editor == 'effectcraft':
        exe = env('EFFECTCRAFT')
        if not exe and env('EFFECTCRAFT_CLI'):
            cli = Path(env('EFFECTCRAFT_CLI'))
            gui = cli.with_name('effectcraft.exe' if cli.suffix == '.exe' else 'effectcraft')
            exe = str(gui) if gui.exists() else ''
        return exe or None, 'EffectCraft'
    if editor == 'shotcut':
        return env('SHOTCUT') or None, 'Shotcut'
    if editor in ('blender', 'model_edit'):
        return env('BLENDER') or shutil.which('blender'), 'Blender'
    if editor == 'audacity':
        return env('AUDACITY') or shutil.which('audacity'), 'Audacity'
    if editor == 'image':
        return env('IMAGE_EDITOR') or shutil.which('krita') or shutil.which('gimp'), 'picture editor'
    if editor == 'text':
        return env('TEXT_EDITOR') or ('notepad.exe' if win else shutil.which('code') or shutil.which('gedit')
                                      or shutil.which('xdg-open')), 'text editor'
    return None, editor


def launch_cmd(e, out):
    """The command line for one edit action. Every path in it comes from the job, never from the page."""
    exe, _ = program(e['editor'])
    f = e['file']
    if e['editor'] == 'godot':
        return [exe, '-e', '--path', e['project'], e.get('res') or f]
    if e['editor'] == 'blender':
        return [exe, '--python-expr', BLENDER_SAVE_BACK, '--', f]
    if e['editor'] == 'model_edit':
        return [sys.executable, '-I', str(HERE / 'model_edit.py'), 'open', e['script'], e['character'], '--out', str(out)]
    return [exe, f]


# ---------------------------------------------------------------- what each stage offers
def stage_index(job):
    return {s['id']: i for i, s in enumerate(job['stages'])}


def next_stage(job, sid):
    ids = [s['id'] for s in job['stages']]
    return ids[ids.index(sid) + 1] if sid in ids and ids.index(sid) + 1 < len(ids) else sid


def ed(editor, file, rerun, note='', **kw):
    exe, name = program(editor)
    d = dict(editor=editor, label=f'Edit in {name}', file=Path(file).as_posix(), rerun=rerun, note=note,
             ready=bool(exe), program=name)
    d.update(kw)
    if not exe:
        d['label'] = f'{name} not set up'
    return d


SCRIPT_STAGES = {'check': 'check', 'pictures': 'pictures', 'models': 'models', 'env': 'env', 'vo': 'vo', 'voice': 'vo',
                 'shots': 'shots', 'pages': 'pages', 'vfx': 'vfx', 'sfx': 'sfx', 'mix': 'mix', 'captions': 'vo'}


def source_edits(job, stage, here):
    """The files a stage is made from (the script, the look): editing them is the lasting way to change the stage."""
    here = Path(here)
    sid = stage['id']
    res = []
    if (here / 'script.json').exists() and sid in SCRIPT_STAGES and SCRIPT_STAGES[sid] in stage_index(job):
        res.append(ed('text', here / 'script.json', SCRIPT_STAGES[sid], 'the video script: lasting changes go here'))
    if sid == 'grade' and (here / 'look.json').exists():
        res.append(ed('text', here / 'look.json', 'grade', 'the colour look'))
    return res


def script_scene_kinds(here):
    p = Path(here) / 'script.json'
    if not p.exists():
        return {}
    d = json.loads(p.read_text(encoding='utf-8'))
    return {sc['id']: sc.get('kind', '3d') for sc in d.get('scenes', [])}


def script_characters(here):
    p = Path(here) / 'script.json'
    if not p.exists():
        return set()
    return {c['id'] for c in json.loads(p.read_text(encoding='utf-8')).get('characters', [])}


def assets_for(job, ctx, stage, out, here):
    """Every file of the stage worth a look, with the edits that change it and the stage to re-run after."""
    sid = stage['id']
    files = PL.review_files(stage, ctx)
    script = Path(here) / 'script.json'
    kinds = script_scene_kinds(here)
    proj = Path(out) / 'godot'
    vfx = Path(here) / 'vfx'
    nxt = next_stage(job, sid)
    res = []
    custom = stage.get('edit') or []
    for f in files:
        k = RV.kind_of(f)
        edits = []
        name = f.stem
        scene = re.match(r'(s\d+)', name)
        scene = scene.group(1) if scene else None
        chars = script_characters(here)
        if k == 'model' and f.parent == Path(out) / 'models' and name in chars \
                and (Path(out) / 'work' / 'models' / name / 'rigged.glb').exists():
            # a character: cut the mouth, the fingers or any surface and add bones in Blender, kept on every rebuild
            edits.append(ed('model_edit', Path(here) / 'models_edit' / f'{name}.glb', 'models',
                            'opens the character in Blender (Knife: K; bones in the armature\'s Edit Mode; weights in '
                            'Weight Paint). Every save writes models_edit/' + name + '.glb, which the models stage then '
                            'uses on every run', character=name, script=script.as_posix()))
        elif k == 'model':
            edits.append(ed('blender', f, 'godot' if 'godot' in stage_index(job) else nxt,
                            'saving the .blend writes this .glb back. A later run of this stage rebuilds the model, '
                            'so lasting changes belong in the script or the pictures'))
        if f.suffix == '.tscn' and proj.exists():
            edits.append(ed('godot', f, 'render', 'press the video-lab Save edits button in Godot to keep them',
                            project=proj.as_posix(),
                            res='res://' + f.relative_to(proj).as_posix() if proj in f.parents else f.as_posix()))
        if k == 'video' and scene:
            if name.endswith('_fx') and (vfx / f'{scene}.ecproj').exists():
                edits.append(ed('effectcraft', vfx / f'{scene}.ecproj', 'vfx', 'the effects of this scene; the vfx stage keeps your edits'))
            elif kinds.get(scene, '3d') == '3d' and (proj / 'shots' / f'{scene}.tscn').exists():
                edits.append(ed('godot', proj / 'shots' / f'{scene}.tscn', 'render',
                                'press the video-lab Save edits button in Godot to keep them',
                                project=proj.as_posix(), res=f'res://shots/{scene}.tscn'))
        if f.suffix == '.ecproj':
            edits.append(ed('effectcraft', f, 'vfx'))
        if k == 'audio' and sid not in ('deliver',):
            edits.append(ed('audacity', f, nxt, 'a hand edit of this sound file; a later run of this stage replaces it'))
        if k == 'image':
            edits.append(ed('image', f, nxt))
        if sid in ('plan', 'join') and k == 'video':
            edits.append(ed('shotcut', Path(out) / 'edit' / f'{job.get("name", "job")}.mlt', 'validate',
                            'cuts, order, lengths and transitions; read back into the scene list when you save',
                            prepare='shotcut_export', after='shotcut_import'))
        if f.name == 'captions.ass':
            edits.append(ed('text', f, 'deliver', 'a hand edit of the captions; a later captions run replaces it'))
        if not script.exists() and k in ('data', 'text') and f.suffix != '.tscn':
            edits.append(ed('text', f, nxt))
        for c in custom:
            for pat in c.get('files', []):
                for hit in PL.match_files(PL.expand(pat, ctx)):
                    if c.get('for') in (None, '*', f.name):
                        edits.append(ed(c.get('editor', 'text'), hit, c.get('rerun', sid), c.get('note', '')))
        res.append(dict(id=f'{sid}:{f.name}', stage=sid, name=f.name, kind=k, path=f.as_posix(), edits=edits,
                        size=f.stat().st_size, mtime=f.stat().st_mtime))
    return res


# ---------------------------------------------------------------- pictures and prompts
CODE = re.compile(r'```\n(.*?)```', re.S)


def prompt_sets(here, out):
    """For each character, prop and place: the user's own pictures and the prompts PICTURES.md gave for them."""
    here, out = Path(here), Path(out)
    sp = here / 'script.json'
    if not sp.exists():
        return []
    d = json.loads(sp.read_text(encoding='utf-8'))
    pics = here / 'pictures'
    sets = []
    groups = [('characters', ['look', 'clothes', 'hair_or_fur', 'tail', 'notes']), ('props', ['look']),
              ('environments', ['look'])]
    for group, fields in groups:
        for item in d.get(group, []):
            iid = item['id']
            imgs = []
            folder = pics / iid
            if folder.is_dir():
                imgs = sorted(p.as_posix() for p in folder.iterdir() if p.suffix.lower() in RV.IMAGE)
            imgs += sorted(p.as_posix() for p in pics.glob(f'{iid}*') if p.is_file() and p.suffix.lower() in RV.IMAGE)
            md = out / 'pictures' / f'{iid}.md'
            prompts = []
            if md.exists():
                txt = md.read_text(encoding='utf-8')
                for m in CODE.finditer(txt):
                    before = txt[:m.start()].rstrip().splitlines()[-1:] or ['']
                    fn = re.findall(r'`([^`]+\.(?:png|jpg))`', before[0] + txt[max(0, m.start() - 300):m.start()])
                    prompts.append({'for': fn[-1] if fn else '', 'text': m.group(1).strip()})
            sets.append(dict(group=group, id=iid, name=item.get('name', iid), fields={f: item.get(f, '') for f in fields},
                             pictures=imgs, prompts=prompts, md=md.as_posix() if md.exists() else None))
    return sets


def save_fields(here, group, iid, fields):
    sp = Path(here) / 'script.json'
    raw = sp.read_text(encoding='utf-8')
    d = json.loads(raw)
    for item in d.get(group, []):
        if item.get('id') == iid:
            for k, v in fields.items():
                if k in item or k in ('look', 'clothes', 'hair_or_fur', 'tail', 'notes'):
                    item[k] = str(v)
            break
    else:
        raise KeyError(f'{group}/{iid} not in the script')
    indent = 1 if raw.startswith('{\n "') else 2
    shutil.copyfile(sp, sp.with_suffix('.json.bak'))
    sp.write_text(json.dumps(d, indent=indent, ensure_ascii=False) + '\n', encoding='utf-8')


def save_picture(here, iid, view, data):
    """Put a new picture in pictures/<id>/<view>.<ext>, keeping the old one in pictures/<id>/_old/<time>/."""
    ext = '.png' if data[:8] == b'\x89PNG\r\n\x1a\n' else '.jpg' if data[:3] == b'\xff\xd8\xff' else \
        '.webp' if data[8:12] == b'WEBP' else None
    if not ext:
        raise ValueError('only PNG, JPEG or WebP pictures')
    if not re.fullmatch(r'[A-Za-z0-9_\-]{1,40}', view) or not re.fullmatch(r'[A-Za-z0-9_\-]{1,60}', iid):
        raise ValueError('bad picture name')
    folder = Path(here) / 'pictures' / iid
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    for old in folder.glob(view + '.*'):
        if old.suffix.lower() in RV.IMAGE:
            keep = folder / '_old' / stamp
            keep.mkdir(parents=True, exist_ok=True)
            shutil.move(str(old), keep / old.name)
    (folder / (view + ext)).write_bytes(data)
    return (folder / (view + ext)).as_posix()


# ---------------------------------------------------------------- the desk's own state
class Desk:
    def __init__(self, job_path):
        self.job_path = Path(job_path).resolve()
        self.job, _, self.out, self.ctx = PL.load_job(self.job_path)
        self.here = self.job_path.parent
        self.state_path = self.out / 'review' / 'desk.json'
        self.lock = threading.Lock()
        self.proc = None
        self.log_path = self.out / 'review' / 'desk_run.log'
        self.dry = bool(os.environ.get('REVIEW_DESK_DRYRUN'))
        self.roots = [self.out.resolve(), self.here.resolve(), (STUDIO / 'node_modules' / 'three').resolve()]
        pics = self.here / 'pictures'
        if pics.exists():
            self.roots.append(pics.resolve())

    def load(self):
        if self.state_path.exists():
            try:
                return json.loads(self.state_path.read_text(encoding='utf-8'))
            except Exception:  # noqa: BLE001
                pass
        return {'edits': {}, 'launches': []}

    def save(self, st):
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps(st, indent=1) + '\n', encoding='utf-8')

    def allowed(self, p):
        try:
            rp = Path(p).resolve()
        except OSError:
            return False
        if any(rp == r or r in rp.parents for r in self.roots):
            return True
        # the user's own pictures may be links to files elsewhere: allow pictures by where they are listed
        lex = Path(os.path.normpath(os.path.abspath(p)))
        pics = Path(os.path.normpath(os.path.abspath(self.here / 'pictures')))
        return pics in lex.parents and lex.suffix.lower() in RV.IMAGE

    def stage(self, sid):
        return next((s for s in self.job['stages'] if s['id'] == sid), None)

    def snapshot(self):
        recs = PL.load_recs(self.out)
        st = PL.build_status(self.job, self.out, self.ctx, recs)
        notes = RV.read_notes(self.out)
        mine = self.load()
        stages = []
        for v in st['stages']:
            s = self.stage(v['id'])
            assets = assets_for(self.job, self.ctx, s, self.out, self.here) if v['state'] in ('done', 'present', 'drift') else []
            for a in assets:
                for e in a['edits']:
                    rec = mine['edits'].get(e['file'])
                    if rec:
                        try:
                            m = Path(e['file']).stat().st_mtime
                        except OSError:
                            m = 0
                        if rec['status'] == 'open' and m > rec['opened_mtime'] + 0.5:
                            rec['status'], rec['saved_at'] = 'saved', now()
                        e['status'] = rec['status']
            sources = source_edits(self.job, s, self.here)
            for e in sources:
                rec = mine['edits'].get(e['file'])
                if rec:
                    e['status'] = rec['status']
            summ = self.out / 'review' / v['id'] / 'summary.json'
            stages.append(dict(id=v['id'], title=v['title'], tool=v['tool'], state=v['state'], review=v.get('review'),
                               sheet=(self.out / 'review' / v['id'] / 'sheet.jpg').as_posix()
                               if (self.out / 'review' / v['id'] / 'sheet.jpg').exists() else None,
                               prev=(self.out / 'review' / v['id'] / 'prev.jpg').as_posix()
                               if (self.out / 'review' / v['id'] / 'prev.jpg').exists() else None,
                               changed=json.loads(summ.read_text(encoding='utf-8')).get('changed', []) if summ.exists() else [],
                               notes=notes.get(v['id'], []), assets=assets, sources=sources))
        self.save(mine)
        running = self.proc is not None and self.proc.poll() is None
        return dict(job=self.job.get('name'), title=self.job.get('title'), headline=st['headline'], stages=stages,
                    edits=mine['edits'], prompts=prompt_sets(self.here, self.out), running=running,
                    log=self.tail(), dry=self.dry)

    def tail(self, n=40):
        if not self.log_path.exists():
            return []
        return self.log_path.read_text(encoding='utf-8', errors='replace').splitlines()[-n:]

    # actions -------------------------------------------------------------
    def find_edit(self, asset_id, file):
        sid = asset_id.split(':', 1)[0]
        s = self.stage(sid)
        if not s:
            raise KeyError('no such stage')
        if asset_id == sid + ':*':
            for e in source_edits(self.job, s, self.here):
                if e['file'] == file:
                    return {'stage': sid, 'id': asset_id}, e
        for a in assets_for(self.job, self.ctx, s, self.out, self.here):
            if a['id'] == asset_id:
                for e in a['edits']:
                    if e['file'] == file:
                        return a, e
        raise KeyError('that edit is not offered for this asset')

    def open_edit(self, asset_id, file):
        a, e = self.find_edit(asset_id, file)
        if not e['ready']:
            return {'ok': False, 'error': f"{e['program']} is not set up: add it to studio.env; the file is {e['file']}"}
        if e.get('prepare') == 'shotcut_export':
            self.shotcut_export(Path(e['file']))
        cmd = launch_cmd(e, self.out)
        mine = self.load()
        f = Path(e['file'])
        mine['edits'][e['file']] = dict(status='open', asset=asset_id, stage=a['stage'], editor=e['editor'],
                                         rerun=e['rerun'], after=e.get('after'), opened_at=now(),
                                         opened_mtime=f.stat().st_mtime if f.exists() else 0)
        mine['launches'].append(dict(at=now(), cmd=[str(c) for c in cmd]))
        self.save(mine)
        if not self.dry:
            kw = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
            if os.name == 'nt':
                kw['creationflags'] = 0x00000008 | 0x00000200   # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
            else:
                kw['start_new_session'] = True
            subprocess.Popen([str(c) for c in cmd], cwd=str(f.parent if f.parent.exists() else self.out), **kw)
        return {'ok': True, 'opened': e['program'], 'file': e['file'], 'dry': self.dry}

    def shotcut_export(self, mlt):
        mlt.parent.mkdir(parents=True, exist_ok=True)
        name = mlt.stem
        scenes = next(iter(sorted(self.out.glob('*.scenes.v1.json'))), None)
        cmd = [sys.executable, '-I', str(HERE / 'editor_export.py'), '--out', str(mlt.parent), '--name', name, '--no-open']
        if scenes:
            cmd += ['--scenes', str(scenes)]
        if (self.out / 'clips.json').exists():
            cmd += ['--clips', str(self.out / 'clips.json')]
        if (self.out / 'voice').exists():
            cmd += ['--voice-dir', str(self.out / 'voice')]
        r = subprocess.run(cmd, capture_output=True, text=True)
        self.append_log(f'[{now()}] shotcut export: exit {r.returncode}\n' + (r.stdout + r.stderr)[-1500:])

    def decide(self, file, status):
        mine = self.load()
        if file not in mine['edits']:
            mine['edits'][file] = dict(status=status, opened_at=now(), opened_mtime=0)
        mine['edits'][file]['status'] = status
        self.save(mine)
        return {'ok': True}

    def append_log(self, text):
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.log_path, 'a', encoding='utf-8') as fh:
            fh.write(text.rstrip() + '\n')

    def rerender(self, mode='end', start=None):
        if self.proc is not None and self.proc.poll() is None:
            return {'ok': False, 'error': 'a run is going already'}
        mine = self.load()
        saved = {f: r for f, r in mine['edits'].items() if r.get('status') == 'saved'}
        idx = stage_index(self.job)
        rerun = sorted({r['rerun'] for r in saved.values() if r.get('rerun') in idx}, key=idx.get)
        for f, r in saved.items():
            if r.get('after') == 'shotcut_import':
                cmd = [sys.executable, '-I', str(HERE / 'editor_import.py'), '--project', f, '--out', str(self.out),
                       '--name', self.job.get('name', Path(f).stem)]
                rr = subprocess.run(cmd, capture_output=True, text=True)
                self.append_log(f'[{now()}] shotcut import: exit {rr.returncode}\n' + (rr.stdout + rr.stderr)[-1500:])
        start = start or (rerun[0] if rerun else None)
        recs = PL.load_recs(self.out)
        for sid in (rerun or ([start] if start else [])):
            rv = recs.setdefault(sid, {}).setdefault('review', {})
            rv['rerun'] = True
        (self.out / PL.STATUS_JSON).write_text(json.dumps({'job': self.job, 'stages': recs,
                                                           'status': PL.build_status(self.job, self.out, self.ctx, recs)},
                                                          indent=1) + '\n', encoding='utf-8')
        for f in saved:
            mine['edits'][f]['status'] = 'sent'
            mine['edits'][f]['sent_at'] = now()
        self.save(mine)
        # nothing saved and no stage named: just go on (after "Looks right" in stop mode, or to finish a job)
        cmd = [sys.executable, '-I', str(HERE / 'pipeline.py'), 'run', str(self.job_path)] + (['--from', start] if start else []) \
            + ['--review', mode if mode in ('stop', 'end') else 'end']
        self.append_log(f'\n[{now()}] ' + (f're-render from {start}: ' if start else 'run on: ') + ' '.join(cmd[2:]))
        if self.dry:
            return {'ok': True, 'from': start, 'dry': True}
        fh = open(self.log_path, 'a', encoding='utf-8')
        self.proc = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT, cwd=str(STUDIO))
        return {'ok': True, 'from': start}


# ---------------------------------------------------------------- HTTP
def make_handler(desk, key):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):  # quiet
            pass

        def send(self, code, body, ctype='application/json'):
            if isinstance(body, (dict, list)):
                body = json.dumps(body).encode()
            elif isinstance(body, str):
                body = body.encode()
            self.send_response(code)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)

        def ok_key(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            return secrets.compare_digest(q.get('k', [''])[0], key) or \
                secrets.compare_digest(self.headers.get('X-Desk-Key', ''), key)

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            if u.path == '/favicon.ico':
                return self.send(204, b'', 'image/x-icon')
            if u.path.startswith('/three/'):
                return self.file(STUDIO / 'node_modules' / 'three' / u.path[len('/three/'):])
            if not self.ok_key():
                return self.send(403, {'error': 'key'})
            if u.path == '/':
                return self.send(200, DESK_HTML.read_text(encoding='utf-8').replace('__KEY__', key), 'text/html; charset=utf-8')
            if u.path == '/api/state':
                return self.send(200, desk.snapshot())
            if u.path == '/f':
                p = urllib.parse.parse_qs(u.query).get('p', [''])[0]
                return self.file(Path(p))
            return self.send(404, {'error': 'not found'})

        def file(self, p):
            if not desk.allowed(p) or not Path(p).is_file():
                return self.send(404, {'error': 'not found'})
            p = Path(p)
            size = p.stat().st_size
            ctype = mimetypes.guess_type(p.name)[0] or ('model/gltf-binary' if p.suffix == '.glb' else
                                                         'text/plain; charset=utf-8')
            if p.suffix in ('.js', '.mjs'):
                ctype = 'text/javascript'
            rng = self.headers.get('Range')
            start, end = 0, size - 1
            if rng and rng.startswith('bytes='):
                a, _, b = rng[6:].partition('-')
                start = int(a) if a else max(0, size - int(b))
                end = int(b) if (a and b) else size - 1
                end = min(end, size - 1)
            length = max(0, end - start + 1)
            self.send_response(206 if rng else 200)
            self.send_header('Content-Type', ctype)
            self.send_header('Accept-Ranges', 'bytes')
            if rng:
                self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
            self.send_header('Content-Length', str(length))
            self.end_headers()
            try:                     # stream: a video can be hundreds of MB, and the browser may stop reading any time
                with open(p, 'rb') as fh:
                    fh.seek(start)
                    left = length
                    while left > 0:
                        chunk = fh.read(min(left, 1 << 20))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_POST(self):
            if not self.ok_key() or self.headers.get('Origin', 'null') not in ('null', f'http://{self.headers.get("Host")}'):
                return self.send(403, {'error': 'key'})
            n = int(self.headers.get('Content-Length') or 0)
            if n > 40_000_000:
                return self.send(413, {'error': 'too big'})
            raw = self.rfile.read(n)
            u = urllib.parse.urlparse(self.path)
            try:
                if u.path == '/api/picture':
                    q = urllib.parse.parse_qs(u.query)
                    return self.send(200, {'ok': True, 'path': save_picture(desk.here, q['id'][0], q['view'][0], raw)})
                d = json.loads(raw or b'{}')
                if u.path == '/api/open':
                    return self.send(200, desk.open_edit(d['asset'], d['file']))
                if u.path == '/api/decide':
                    if d['status'] not in ('kept', 'saved', 'open'):
                        return self.send(400, {'error': 'status'})
                    return self.send(200, desk.decide(d['file'], d['status']))
                if u.path == '/api/approve':
                    return self.send(200, self.pipe('approve', d['stage']))
                if u.path == '/api/note':
                    return self.send(200, self.pipe('note', d['stage'], d['text']))
                if u.path == '/api/resolve':
                    return self.send(200, self.pipe('resolve', d['stage'], str(int(d.get('n', 1)))))
                if u.path == '/api/rerender':
                    return self.send(200, desk.rerender(d.get('mode', 'end'), d.get('from')))
                if u.path == '/api/fields':
                    save_fields(desk.here, d['group'], d['id'], d['fields'])
                    return self.send(200, {'ok': True})
            except (KeyError, ValueError) as e:
                return self.send(400, {'ok': False, 'error': str(e)})
            return self.send(404, {'error': 'not found'})

        def pipe(self, *args):
            r = subprocess.run([sys.executable, '-I', str(HERE / 'pipeline.py'), args[0], str(desk.job_path), *args[1:]],
                               capture_output=True, text=True)
            return {'ok': r.returncode == 0, 'out': (r.stdout + r.stderr)[-2000:]}
    return H


def open_window(url):
    chrome = env('CHROME_PATH') or shutil.which('google-chrome') or shutil.which('chrome')
    if chrome and (Path(chrome).exists() or shutil.which(chrome)):
        prof = Path(os.environ.get('TEMP') or '/tmp') / 'video-lab-review-desk'
        subprocess.Popen([chrome, f'--app={url}', f'--user-data-dir={prof}', '--window-size=1600,1000', '--no-first-run'],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    import webbrowser
    return webbrowser.open(url)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('job'); ap.add_argument('--port', type=int, default=8770)
    ap.add_argument('--no-window', action='store_true')
    a = ap.parse_args(argv)
    desk = Desk(a.job)
    key = secrets.token_urlsafe(16)
    srv = ThreadingHTTPServer(('127.0.0.1', a.port), make_handler(desk, key))
    srv.daemon_threads = True
    url = f'http://127.0.0.1:{srv.server_address[1]}/?k={key}'
    print(f'review desk for {desk.job.get("name")}: {url}', flush=True)
    if not a.no_window:
        open_window(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
