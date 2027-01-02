"""Review desk: a desktop window for the pipeline's review stops, with Edit buttons that open the right program.

    python -I tools/review_desk.py JOB.json [--port 8770] [--no-window] [--page setup]
    start-video-lab.sh / Start video-lab.cmd   the same without a command line (tools/start_desk.py)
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

Projects (spec desk-projects P1 to P3): the first page lists every project; Open turns the desk to another one without
starting it again, and a run going in the old one keeps going or is stopped, as the person chooses. Every request of a page
says the project it was drawn for (X-Desk-Project); a page drawn for another project saves nothing.

Nothing here talks to the internet. The page can only open the programs above on files of this job.
"""
import argparse
import hashlib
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


def mb(n):
    """bytes in words: 820 KB, 14 MB, 2.3 GB"""
    n = float(n or 0)
    return f'{n / 1e9:.1f} GB' if n >= 1e9 else f'{n / 1e6:.0f} MB' if n >= 1e6 else f'{max(1, round(n / 1e3))} KB' if n else '0 KB'


def file_hash(p):
    """sha256 of a file, or '' when it is missing: a save that changed nothing, or a run that rewrote the file the same,
    is not an edit"""
    h = hashlib.sha256()
    try:
        with open(p, 'rb') as fh:
            for b in iter(lambda: fh.read(1 << 20), b''):
                h.update(b)
    except OSError:
        return ''
    return h.hexdigest()


def run_wrote(recs, m):
    """was mtime m inside a pipeline step's run (started from the desk or a command line)?"""
    for r in recs.values():
        t0 = r.get('started_ts')
        if t0 and t0 - 1 <= m <= t0 + float(r.get('wall_s') or 0) + 0.5:
            return True
    return False


def now():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def env(name, default=''):
    try:
        from paths import P
        return P(name, default) or default
    except (Exception, SystemExit):  # noqa: BLE001
        return default


# ---------------------------------------------------------------- plain words for every step
STAGE_HELP = {
    'check': 'Reads script.json and stops early if anything is missing or wrong (a scene with no voice, a character with '
             'no height). Nothing to edit here except the script itself.',
    'pictures': 'Writes the picture prompts for every character, prop and place (PICTURES.md). You make the pictures in '
                'your image model and put them in projects/<id>/pictures/<name>/ (front, back, left, right ...). Use the '
                'Pictures and prompts page to see the prompts, copy them and drop the pictures in.',
    'models': 'Turns the pictures into 3D models with sheet3d (characters get a skeleton, a jaw and blinking eyes), or '
              'makes a plain stand-in when there are no pictures yet. Edit a character in Blender to cut its mouth or '
              'fingers or add bones; the edit is kept.',
    'env': 'Builds the places: the ground, trees and rocks with rootcause, and the set pieces from sculta or from props '
           'built from your pictures, from the "environments" in script.json. Change a place there (biome, seed, set '
           'pieces) and run again from env.',
    'vo': 'Collects the narration and the characters\' lines from the script into one file for the voice step.',
    'voice': 'Speaks every line with the Kokoro voices on the CPU and writes when each word is said (used for captions '
             'and the jaw). Edit a voice in Audacity; your copy is kept in sound_edits/.',
    'shots': 'Plans every 3D shot: where everyone stands, how they move, the camera, the clips (walk, talk) and the face.',
    'godot': 'Makes the Godot project and one scene per shot. Open a shot in Godot to move the camera or a character, '
             'then Project > Tools > Save shot edits: the next run keeps it.',
    'render': 'Godot draws every 3D shot frame by frame (Movie Maker) into clips/sNN.mp4. Godot is the renderer here, not '
              'EffectCraft; effects are added later, in the vfx step.',
    'pages': 'Draws the 2D scenes in the browser: map pages, word cards and sketch strips.',
    'vfx': 'Adds the effects and on-screen text in EffectCraft (one project per scene in projects/<id>/vfx/). Open it in '
           'EffectCraft, change a layer, Ctrl+S: the next run keeps your layers.',
    'validate': 'Checks the scene list (every clip there, lengths add up, transitions fit) before the edit is put '
                'together. Nothing to edit; a failure says what is wrong.',
    'plan': 'Works out the timeline: when each scene starts, where the transitions sit and when each voice starts. '
            'Change the order, cuts and transitions on a timeline in FilmCraft (or Shotcut): press Edit in FilmCraft on the join step\'s video.',
    'join': 'Puts the clips together in order with their transitions into one silent master video.',
    'sounds': 'Makes the music and the sound samples with Stable Audio (Powered by Stability AI): the music from the '
              'script\'s "music" prompt, and one sample each for pins, stamps, the pen, pops, the splash and the rest. Change a '
              'prompt or seed in script.json ("music", "sounds") and run on; or put your own music as sound_edits/music.wav.',
    'sfx': 'Places the sounds: whooshes and hits on the cuts, pins, stamps and pops where things appear, and a quiet bed under it all. Replace one in Audacity (your copy is kept in sound_edits/), or add '
           'your own sound as sound_edits/extra_<name>.wav: it plays from the start of the video.',
    'mix': 'Mixes voices, music and sound effects to YouTube loudness (-14 LUFS). Levels are in projects/<id>/mix.json; '
           'sound files are edited in Audacity (Export as WAV into sound_edits/).',
    'grade': 'Colour: applies look.json (brightness, contrast, warmth) to the whole video.',
    'captions': 'Writes the captions from the voice\'s word times. Fix them in the Captions page, next to the video and '
                'its sound; your edits are kept.',
    'thumbnail': 'Makes 3 or 4 designed thumbnails from the title and the plot (thumbnails.json next to the script): '
                 'the characters drawn from their own 3D models, the sketches and the map of the video, and a frame of '
                 'the video. The sheet shows them all; "pick" in thumbnails.json says which one becomes thumbnail.jpg. '
                 'To change one by hand, open thumbnails/<design>/art.svg (or master.vectorcraft) in VectorCraft, save, '
                 'then run tools/thumbnail.py sync on the output folder: the change goes back into thumbnails.json.',
    'deliver': 'The final files: the 1080p and 720p videos with the sound and burned-in captions, a contact sheet and a '
               'list of every file and tool used.',
    'verify': 'Checks the finished video: its length matches the timeline, 1920x1080, sound present and loud enough, '
              'every scene rendered, captions and delivery files there. Read verify.json for any check that failed.',
}

HOW_TO_SAVE = {
    'godot': 'In Godot: move what you want, then the top menu Project > Tools > Save shot edits (no rebuild). Plain Ctrl+S '
             'only saves the .tscn, which the next run makes again.',
    'effectcraft': 'In EffectCraft: change or add layers, then File > Save (Ctrl+S). If it asks where to save, save over '
                   'this same file (Copy path below).',
    'model_edit': 'In Blender: Ctrl+S. Each save writes the .glb next to the .blend, and the models step uses it.',
    'texturecraft': 'In TextureCraft: paint on the layers (the one named "from the pictures" is the model as built), then '
                    'File > Save (Ctrl+S) over this same project. Press Run on / re-render: the desk exports each piece\'s '
                    'base colour without a window and the models step puts it on the model, on the same UVs.',
    'blender': 'In Blender: Ctrl+S writes this .glb back.',
    'soundcraft': 'In SoundCraft: edit on the tracks (cut, fade, layer, effects on the mixer), then File > Save Session '
                  '(Ctrl+S) over this same session. Press Run on / re-render: the desk bounces the whole session to your copy '
                  'in sound_edits/ (with soundcraft-cli, no window) and the mix plays it.',
    'audacity': 'In Audacity: File > Export Audio (Ctrl+Shift+E). If it first offers audio.com, choose Export to computer '
                'instead. In the Export Audio window set Folder to the folder below (Copy path, then paste the folder part: '
                'Audacity remembers the last folder, which can be another project\'s), keep the same file name, Format WAV, '
                'press Export and say yes to replace it. Then press Show in folder and check the time on the file. Ctrl+S alone '
                'saves an Audacity project, not the sound.',
    'filmcraft': 'In FilmCraft: trim, cut, reorder or delete scenes on V1 (select a scene\'s voice line on A1 with it), put '
                 'one of FilmCraft\'s own video transitions on a cut (dissolves, dips, push, slide, wipes, whip, zoom, flash) or '
                 'a marker such as "transition dissolve 0.5s", then File > Save (Ctrl+S) over this same project. The '
                 'desk reads it back when you press Run on / re-render.',
    'shotcut': 'In Shotcut: change the cuts, order or transitions, then File > Save (Ctrl+S). The desk reads it back when '
               'you press Run on / re-render.',
    'image': 'Save over this same file.',
    'text': 'Save the file (Ctrl+S).',
    'materialcraft': 'In MaterialCraft: change the material\'s graph, then File > Save (Ctrl+S) over this same file. The models '
                     'step exports its maps again on the next run (studio/MATERIALS.md).',
}

GET_PROGRAM = {
    'audacity': ('AUDACITY', 'https://www.audacityteam.org/download/'),
    'blender': ('BLENDER', 'https://www.blender.org/download/'),
    'model_edit': ('BLENDER', 'https://www.blender.org/download/'),
    'godot': ('GODOT_EDITOR', 'https://godotengine.org/download/'),
    'effectcraft': ('EFFECTCRAFT', 'https://getartcraft.com/apps/effectcraft'),
    'filmcraft': ('FILMCRAFT', 'https://getartcraft.com/apps/filmcraft'),
    'shotcut': ('SHOTCUT', 'https://shotcut.org/download/'),
    'image': ('IMAGE_EDITOR', 'https://krita.org/en/download/'),
    'text': ('TEXT_EDITOR', ''),
    'materialcraft': ('MATERIALCRAFT', 'https://getartcraft.com/apps/materialcraft'),
    'soundcraft': ('SOUNDCRAFT', 'https://getartcraft.com/apps/soundcraft'),
    'texturecraft': ('TEXTURECRAFT', 'https://getartcraft.com/apps/texturecraft'),
}

# where Windows installers put these programs, so a default install works with nothing set in studio.env
WIN_GUESS = {
    'audacity': [r'C:\Program Files\Audacity\Audacity.exe', r'C:\Program Files (x86)\Audacity\Audacity.exe'],
    'blender': [r'C:\Program Files\Blender Foundation\Blender *\blender.exe'],
    'filmcraft': [r'C:\Program Files\FilmCraft\FilmCraft.exe', r'%LOCALAPPDATA%\Programs\FilmCraft\FilmCraft.exe'],
    'soundcraft': [r'C:\Program Files\SoundCraft\SoundCraft.exe', r'%LOCALAPPDATA%\Programs\SoundCraft\SoundCraft.exe'],
    'image': [r'C:\Program Files\Krita (x64)\bin\krita.exe', r'C:\Program Files\GIMP *\bin\gimp-*.exe'],
}


def win_guess(editor):
    if os.name != 'nt':
        return None
    import glob
    for pat in WIN_GUESS.get('blender' if editor == 'model_edit' else editor, []):
        hits = sorted(glob.glob(os.path.expandvars(pat)))
        if hits:
            return hits[-1]
    return None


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
    if not found(exe):
        exe = win_guess(editor) or exe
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
    if editor == 'filmcraft':
        exe = env('FILMCRAFT')
        if not exe and env('FILMCRAFT_CLI'):
            cli = Path(env('FILMCRAFT_CLI'))
            gui = cli.with_name('FilmCraft.exe' if cli.suffix == '.exe' else 'filmcraft')
            exe = str(gui) if gui.exists() else ''
        return exe or None, 'FilmCraft'
    if editor in ('blender', 'model_edit'):
        return env('BLENDER') or shutil.which('blender'), 'Blender'
    if editor == 'materialcraft':
        exe = env('MATERIALCRAFT')
        if not exe and env('MATERIALCRAFT_CLI'):
            cli = Path(env('MATERIALCRAFT_CLI'))
            gui = cli.with_name('materialcraft.exe' if cli.suffix == '.exe' else 'materialcraft')
            exe = str(gui) if gui.exists() else ''
        return exe or shutil.which('materialcraft'), 'MaterialCraft'
    if editor == 'audacity':
        return env('AUDACITY') or shutil.which('audacity'), 'Audacity'
    if editor == 'texturecraft':
        import texture_paint as TP
        return TP.app(), 'TextureCraft'
    if editor == 'soundcraft':
        exe = env('SOUNDCRAFT')
        if not exe and env('SOUNDCRAFT_CLI'):
            cli = Path(env('SOUNDCRAFT_CLI'))
            gui = cli.with_name('soundcraft.exe' if cli.suffix == '.exe' else 'soundcraft')
            exe = str(gui) if gui.exists() else ''
        return exe or shutil.which('soundcraft'), 'SoundCraft'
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
    key, url = GET_PROGRAM.get(editor, ('', ''))
    d = dict(editor=editor, label=f'Edit in {name}', file=Path(file).as_posix(), rerun=rerun, note=note,
             ready=bool(exe), program=name, how=HOW_TO_SAVE.get(editor, ''), where=str(Path(file)),
             setting=key, get=url)
    d.update(kw)
    if not exe:
        d['label'] = f'{name} is not installed'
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
    if sid == 'mix':
        res.insert(0, ed('text', here / 'mix.json', 'mix', 'the levels in dB: music_db, sfx_db (added to the made sound '
                         'effects), stem_db (one number, or one per file); made with the defaults the first time',
                         prepare='make_mix_json'))
    if sid == 'thumbnail' and (here / 'thumbnails.json').exists():
        res.append(ed('text', here / 'thumbnails.json', 'thumbnail', 'the thumbnail designs: layers, words, who is in '
                      'them and which one is picked; changes made in VectorCraft come back here with thumbnail.py sync'))
    if sid == 'grade' and (here / 'look.json').exists():
        res.append(ed('text', here / 'look.json', 'grade', 'the colour look'))
    return res


def script_scene_kinds(here):
    p = Path(here) / 'script.json'
    if not p.exists():
        return {}
    d = json.loads(p.read_text(encoding='utf-8'))
    return {sc['id']: sc.get('kind', '3d') for sc in d.get('scenes', [])}


def sound_edit_path(here, out, f):
    """the lasting copy of a voice or sound-effect file in projects/<id>/sound_edits/, or None for other sounds"""
    f, out = Path(f), Path(out)
    if f.parent == out / 'voice' and f.suffix == '.wav':
        return Path(here) / 'sound_edits' / f'voice_{f.name}'
    if f.parent == out / 'sfx' and f.suffix == '.wav':
        return Path(here) / 'sound_edits' / f.name
    return None


def soundcraft_cli():
    """soundcraft-cli (SOUNDCRAFT_CLI in studio.env, or next to the SOUNDCRAFT app), or None"""
    cli = env('SOUNDCRAFT_CLI')
    if not cli and env('SOUNDCRAFT'):
        app = Path(env('SOUNDCRAFT'))
        cli = str(app.with_name('soundcraft-cli.exe' if app.suffix.lower() == '.exe' else 'soundcraft-cli'))
    return found(cli) or found('soundcraft-cli')


def soundcraft_session(mine):
    """the SoundCraft session for one sound's copy: sound_edits/soundcraft/<name>/<name>.scraft, each in its own
    folder because a session keeps its audio in an "Audio Files" folder beside it"""
    mine = Path(mine)
    return mine.parent / 'soundcraft' / mine.stem / f'{mine.stem}.scraft'


def soundcraft_make(session, source, log=print):
    """a new SoundCraft session holding one sound at 0 s, made without a window. Returns (ok, message)."""
    cli = soundcraft_cli()
    if not cli:
        return False, 'soundcraft-cli is not set up (SOUNDCRAFT_CLI in studio.env)'
    Path(session).parent.mkdir(parents=True, exist_ok=True)
    cmd = 'file.import_audio=' + json.dumps({'path': str(Path(source).resolve()), 'at': 0})
    r = subprocess.run([cli, 'run', '--cmd', cmd, '--save', str(session)], capture_output=True, text=True)
    log(f'soundcraft session {Path(session).name}: exit {r.returncode}\n' + (r.stdout + r.stderr)[-600:])
    return r.returncode == 0 and Path(session).exists(), (r.stdout + r.stderr)[-600:]


def soundcraft_bounce(session, wav, log=print):
    """the session's whole mix, bounced to the wav the mix plays. Returns (ok, message)."""
    cli = soundcraft_cli()
    if not cli:
        return False, 'soundcraft-cli is not set up (SOUNDCRAFT_CLI in studio.env)'
    tmp = Path(wav).with_name(Path(wav).stem + '.bounce.wav')
    r = subprocess.run([cli, 'run', '--in', str(session), '--bounce', str(tmp)], capture_output=True, text=True)
    ok = r.returncode == 0 and tmp.exists()
    if ok:
        os.replace(tmp, wav)
    log(f'soundcraft bounce {Path(session).name} -> {Path(wav).name}: exit {r.returncode}\n' + (r.stdout + r.stderr)[-600:])
    return ok, (r.stdout + r.stderr)[-600:]


def script_asset(here, aid):
    """a character or prop of the script by id, or {}"""
    p = Path(here) / 'script.json'
    if not p.exists():
        return {}
    d = json.loads(p.read_text(encoding='utf-8'))
    return next((x for x in d.get('characters', []) + d.get('props', []) if x.get('id') == aid), {})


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
    built = {}
    try:
        built = json.loads((Path(out) / 'models.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        pass
    for f in files:
        k = RV.kind_of(f)
        edits = []
        name = f.stem
        scene = re.match(r'(s\d+)', name)
        scene = scene.group(1) if scene else None
        chars = script_characters(here)
        standin = k == 'model' and f.parent == Path(out) / 'models' and name in built \
            and built[name].get('source') != 'pictures'
        if standin:
            # a stand-in is made again on every run: a Blender edit of it would be thrown away without a word
            edits.append(dict(ed('blender' if name not in chars else 'model_edit', f, 'models', ''), ready=False,
                              blocked=f'{name} is a stand-in, made again on every run, so an edit to it would be lost. '
                                      f'Put its pictures in pictures/{name}/ (the Pictures and prompts page has its prompt) '
                                      f'and run from models; then it can be edited here.',
                              label='Edit in Blender'))
        elif k == 'model' and f.parent == Path(out) / 'models' and name in chars \
                and (Path(out) / 'work' / 'models' / name / 'rigged.glb').exists():
            # a character: cut the mouth, the fingers or any surface and add bones in Blender, kept on every rebuild
            edits.append(ed('model_edit', Path(here) / 'models_edit' / f'{name}.glb', 'models',
                            'opens the character in Blender (Knife: K; bones in the armature\'s Edit Mode; weights in '
                            'Weight Paint). Every save writes models_edit/' + name + '.glb, which the models stage then '
                            'uses on every run', character=name, script=script.as_posix()))
            edits.append(ed('texturecraft', Path(here) / 'models_paint' / name / f'{name}.tcraft', 'models',
                            'paint the character\'s colours in TextureCraft, starting from the colours of its pictures '
                            '(a model built with pictures taken at an angle); the models stage puts your paint on it on '
                            'every run', prepare='texturecraft_project', character=name, after='texturecraft_export',
                            script=script.as_posix()))
        if k == 'model' and f.parent == Path(out) / 'models':
            for piece, src in (script_asset(here, name).get('materials') or {}).items():
                if src.get('from') == 'materialcraft' and src.get('file'):
                    mf = Path(src['file']) if Path(src['file']).is_absolute() else Path(here) / src['file']
                    edits.append(ed('materialcraft', mf, 'models', f'the material of the {piece}: save it and the models step '
                                    'exports its maps again'))
        if standin or (k == 'model' and f.parent == Path(out) / 'models' and name in chars
                       and (Path(out) / 'work' / 'models' / name / 'rigged.glb').exists()):
            pass
        elif k == 'model':
            edits.append(ed('blender', f, 'godot' if 'godot' in stage_index(job) else nxt,
                            'saving the .blend writes this .glb back. A later run of this stage rebuilds the model, '
                            'so lasting changes belong in the script or the pictures'))
        if f.suffix == '.tscn' and proj.exists():
            edits.append(ed('godot', f, 'render', 'press the video-lab Save edits button in Godot to keep them',
                            project=proj.as_posix(),
                            res='res://' + f.relative_to(proj).as_posix() if proj in f.parents else f.as_posix()))
        if k == 'video' and scene:
            if name.endswith('_fx') and sid != 'vfx':
                pass                 # made by the vfx step: edit its effects there, not here
            elif name.endswith('_fx') and (vfx / f'{scene}.ecproj').exists():
                edits.append(ed('effectcraft', vfx / f'{scene}.ecproj', 'vfx', 'the effects of this scene; the vfx stage keeps your edits'))
            elif kinds.get(scene, '3d') == '3d' and (proj / 'shots' / f'{scene}.tscn').exists():
                edits.append(ed('godot', proj / 'shots' / f'{scene}.tscn', 'render',
                                'press the video-lab Save edits button in Godot to keep them',
                                project=proj.as_posix(), res=f'res://shots/{scene}.tscn'))
        if f.suffix == '.ecproj':
            edits.append(ed('effectcraft', f, 'vfx'))
        a_copy = None
        if k == 'audio' and sid not in ('deliver',):
            mine = sound_edit_path(here, out, f)
            if mine is not None and mine.exists():
                a_copy = mine                      # the copy the mix plays: the desk shows it next to this file
            if mine is not None:
                edits.append(ed('audacity', mine, 'mix', 'opens your own copy in sound_edits/ (made from this file the '
                                'first time); the mix uses your copy on every run', prepare='copy_sound', source=f.as_posix()))
                edits.append(ed('soundcraft', soundcraft_session(mine), 'mix', 'a SoundCraft session of this sound (made the '
                                'first time): layer, cut, fade and add effects on tracks; when you save, its mix is bounced '
                                'to your copy in sound_edits/, which the mix plays', prepare='soundcraft_session',
                                source=f.as_posix(), target=mine.as_posix(), after='soundcraft_bounce'))
            else:
                edits.append(ed('audacity', f, nxt, 'a hand edit of this sound file; a later run of this stage replaces it'))
        if k == 'image':
            edits.append(ed('image', f, nxt))
        if sid in ('plan', 'join') and k == 'video':
            edits.append(ed('filmcraft', Path(out) / 'edit' / f'{job.get("name", "job")}.fcproj', 'validate',
                            'cuts, order, lengths and transitions on a timeline like Premiere\'s; read back into the scene '
                            'list when you save', prepare='filmcraft_export', after='editor_import'))
            edits.append(ed('shotcut', Path(out) / 'edit' / f'{job.get("name", "job")}.mlt', 'validate',
                            'cuts, order, lengths and transitions; read back into the scene list when you save',
                            prepare='shotcut_export', after='shotcut_import'))
        if f.name == 'captions.srt':
            edits.append(dict(editor='captions_page', label='Edit captions next to the video', file=(Path(here) / 'captions_edit.json').as_posix(),
                              rerun='captions', note='opens the Captions page: the video with its sound and every caption; '
                              'your edits are kept in captions_edit.json', ready=True, program='the Captions page',
                              how='Change a caption\'s words or times and press Save captions.', where=str(Path(here) / 'captions_edit.json'),
                              setting='', get=''))
        if not script.exists() and k in ('data', 'text') and f.suffix != '.tscn':
            edits.append(ed('text', f, nxt))
        for c in custom:
            for pat in c.get('files', []):
                for hit in PL.match_files(PL.expand(pat, ctx)):
                    if c.get('for') in (None, '*', f.name):
                        edits.append(ed(c.get('editor', 'text'), hit, c.get('rerun', sid), c.get('note', '')))
        a = dict(id=f'{sid}:{f.name}', stage=sid, name=f.name, kind=k, path=f.as_posix(), edits=edits,
                 size=f.stat().st_size, mtime=f.stat().st_mtime)
        if a_copy is not None:
            a['edited_copy'] = a_copy.as_posix()     # your Audacity copy in sound_edits/, which the mix uses
        if standin:
            a['standin'] = True
        if k == 'video' and f.suffix.lower() in NO_BROWSER_PLAY:
            px = proxy_path(out, f)                   # the browser can't play FFV1 .mkv masters: a light H.264 copy
            a['proxy'] = px.as_posix()
            a['proxy_ready'] = px.exists() and px.stat().st_mtime >= f.stat().st_mtime
        res.append(a)
    return res


NO_BROWSER_PLAY = ('.mkv', '.avi', '.mov')


def proxy_path(out, f):
    return Path(out) / 'review' / 'proxy' / (Path(f).stem + '.mp4')


def make_proxy(src, dst, log=None):
    """a 540p H.264 copy that Chrome plays (with the master's sound, if any), written beside the review sheets"""
    dst.parent.mkdir(parents=True, exist_ok=True)
    ff = env('FFMPEG') or shutil.which('ffmpeg') or 'ffmpeg'
    tmp = dst.with_suffix('.tmp.mp4')
    r = subprocess.run([ff, '-y', '-loglevel', 'error', '-i', str(src), '-vf', 'scale=-2:540', '-c:v', 'libx264', '-preset',
                        'veryfast', '-crf', '28', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '96k', '-movflags',
                        '+faststart', str(tmp)], capture_output=True, text=True)
    if r.returncode == 0 and tmp.exists():
        os.replace(tmp, dst)
    elif log:
        log(f'proxy for {Path(src).name} failed: {r.stderr[-300:]}')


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


def safe_name(t):
    return re.sub(r'[^A-Za-z0-9_-]', '_', t)


def kokoro_voices():
    """the voice names in Kokoro's voices file (cached); empty when the model is not here"""
    if not hasattr(kokoro_voices, 'v'):
        try:
            import numpy as np
            kokoro_voices.v = sorted(np.load(Path(env('KOKORO_DIR') or '') / 'voices-v1.0.bin').files)
        except Exception:
            kokoro_voices.v = []
    return kokoro_voices.v


VERSIONS = 10


def keep_version(sp):
    """keep script.json as it is now, before it is written again: as script.json.bak and in versions/ (the last ten, K11)"""
    sp = Path(sp)
    if not sp.exists():
        return None
    shutil.copyfile(sp, sp.with_suffix('.json.bak'))
    vd = sp.parent / 'versions'
    vd.mkdir(exist_ok=True)
    nums = [int(m[1]) for f in vd.glob('script.*.json') if (m := re.match(r'script\.(\d+)\.', f.name))]
    name = f'script.{max(nums, default=0) + 1:06d}.{time.strftime("%Y%m%d-%H%M%S")}.json'     # the number keeps the order
    shutil.copyfile(sp, vd / name)
    for old in sorted(vd.glob('script.[0-9]*.json'))[:-VERSIONS]:
        old.unlink()
    return vd / name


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
    keep_version(sp)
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
        self.procs = getattr(self, 'procs', {})          # desk-projects P3: one run per project, kept when another opens
        self.procs.setdefault(self.job_path.as_posix(), None)
        self.listed = getattr(self, 'listed', set())     # the pictures the Projects page shows (P1)
        self.left = getattr(self, 'left', {})            # P3: job file -> out folder of projects left with their run going
        self.log_path = self.out / 'review' / 'desk_run.log'
        self.dry = bool(os.environ.get('REVIEW_DESK_DRYRUN'))
        self.roots = [self.out.resolve(), self.here.resolve(), (STUDIO / 'node_modules' / 'three').resolve()]
        import shelf as SH
        if SH.folder().exists():
            self.roots.append(SH.folder().resolve())               # the pictures of the ready characters
        pics = self.here / 'pictures'
        if pics.exists():
            self.roots.append(pics.resolve())

    @property
    def proc(self):
        """the run this desk started for the open project (P3: other projects keep theirs in self.procs)"""
        return self.procs.get(self.job_path.as_posix())

    @proc.setter
    def proc(self, p):
        self.procs[self.job_path.as_posix()] = p

    # desk-projects P1 to P3 ----------------------------------------------
    def runs_going(self):
        """the job files whose run, started by this desk, still goes"""
        return {k for k, p in self.procs.items() if p is not None and p.poll() is None}

    def projects_data(self):
        """P1: every project with its title, picture, date, length and state; P3: which of them run"""
        import start_desk
        cards = start_desk.list_projects(self.runs_going())
        self.listed = {Path(c['picture']).resolve() for c in cards if c.get('picture')}
        for c in cards:
            c['open'] = c['job'] == self.job_path.as_posix()
        return {'ok': True, 'projects': cards, 'open': self.here.as_posix(), 'put_away': start_desk.put_away_list(),
                'folder': start_desk.projects().as_posix()}

    def _listed(self, folder):
        import start_desk
        f = Path(str(folder or '')).resolve()
        if f not in start_desk.project_folders():
            raise ValueError(f'{folder} is not one of the projects on the Projects page')
        return start_desk.project_card(f, self.runs_going())

    def open_project(self, folder, run=None):
        """P2: turn the desk to another project without starting it again; P3: a run that goes in this one keeps going
        (run='keep') or is stopped (run='stop'), as the person chooses; without a choice the desk asks"""
        card = self._listed(folder)
        if card['broken']:
            return {'ok': False, 'error': f'"{card["title"]}" cannot be opened: {card["broken"]}'}
        import start_desk
        job = Path(card['job'])
        copied = ''
        if card.get('example'):              # P8: an example that came with video-lab opens as a copy, never in place
            going = (self.proc is not None and self.proc.poll() is None) or PL.alive((PL.read_run(self.out) or {}).get('pid'))
            if going and run not in ('keep', 'stop'):
                mine = self.job.get('title') or self.job.get('name') or self.here.name
                return {'ok': False, 'ask': 'run', 'title': mine,
                        'error': f'A run is going in "{mine}". Keep it going, or stop it, before "{card["title"]}" opens.'}
            job = start_desk.copy_project(card['folder']) / 'job.json'
            copied = f' It is a copy of the example, in {job.parent.as_posix()}; the example stays as it came.'
            card = start_desk.project_card(job.parent, self.runs_going())
        if job == self.job_path:
            return {'ok': True, 'out': f'"{card["title"]}" is open already.'}
        mine = self.job.get('title') or self.job.get('name') or self.here.name
        going = (self.proc is not None and self.proc.poll() is None) or PL.alive((PL.read_run(self.out) or {}).get('pid'))
        said = ''
        if going:
            if run not in ('keep', 'stop'):
                return {'ok': False, 'ask': 'run', 'title': mine,
                        'error': f'A run is going in "{mine}". Keep it going, or stop it, before "{card["title"]}" opens.'}
            if run == 'stop':
                self.stop()
                said = f' The run in "{mine}" is stopped; Run on starts its step again.'
            else:
                said = f' The run in "{mine}" keeps going; the Projects page shows it, with Stop.'
                self.left[self.job_path.as_posix()] = self.out
        self.append_log(f'[{now()}] opened the project {job.parent.as_posix()}')
        self.__init__(job)
        start_desk.remember(job)
        self.append_log(f'[{now()}] opened in the desk' + (f' (left "{mine}" with its run {"going" if run == "keep" else "stopped"})' if going else ''))
        return {'ok': True, 'folder': job.parent.as_posix(), 'out': f'Opened "{card["title"]}".' + copied + said}

    def copy_project(self, folder, title=None):
        """P4: a new project with its own name and out folder, on the list; the desk stays where it is"""
        import start_desk
        card = self._listed(folder)
        if card['broken']:
            return {'ok': False, 'error': f'"{card["title"]}" cannot be copied: {card["broken"]}'}
        dst = start_desk.copy_project(card['folder'], title)
        t = start_desk.project_card(dst)['title']
        return {'ok': True, 'folder': dst.as_posix(), 'out': f'Copied "{card["title"]}" as "{t}" in {dst.as_posix()}. Open runs it.'}

    def rename_project(self, folder, title):
        """P5: a new name and folder; the open project is followed to its new place"""
        import start_desk
        card = self._listed(folder)
        was_open = card['job'] == self.job_path.as_posix()
        if was_open and self.proc is not None and self.proc.poll() is None:
            return {'ok': False, 'error': 'A run is going in this project: stop it first.'}
        dst = start_desk.rename_project(card['folder'], title)
        if was_open:
            self.__init__(dst / 'job.json')
            start_desk.remember(dst / 'job.json')
        return {'ok': True, 'folder': dst.as_posix(), 'reload': was_open,
                'out': f'"{card["title"]}" is "{title.strip()}" now, in {dst.as_posix()}. The next run makes nothing again that did not change.'}

    def put_away(self, folder):
        """P6: the project moves to the put_away folder; Bring back returns it. Never the open one"""
        import start_desk
        card = self._listed(folder)
        if card['job'] == self.job_path.as_posix():
            return {'ok': False, 'error': 'This project is open: open another one first, then put it away.'}
        name = start_desk.put_away(card['folder'])
        return {'ok': True, 'out': f'"{card["title"]}" is put away in {(start_desk.put_away_folder() / name).as_posix()}. '
                                   'Bring back, below the list, returns it.'}

    def bring_back(self, name):
        import start_desk
        dst = start_desk.bring_back(str(name or ''))
        return {'ok': True, 'folder': dst.as_posix(), 'out': f'Brought back to {dst.as_posix()}.'}

    def free_space(self, folder):
        """P7: removes only the files a run makes again"""
        import start_desk
        card = self._listed(folder)
        if card['job'] in self.runs_going():
            return {'ok': False, 'error': 'A run is going in this project: stop it first.'}
        n, b = start_desk.free_space(card['folder'])
        return {'ok': True, 'out': f'Freed {mb(b)} in {n} files that a run makes again. The script, pictures, your sounds and edits '
                                   'are as they were; Run on makes the film again.'}

    # spec/library A2, A4, A8 ---------------------------------------------
    def library_asset(self, asset_id):
        """the file of a model, picture or sound that a step made, by the id the page shows (never a path from the page)"""
        sid = str(asset_id).split(':', 1)[0]
        s = self.stage(sid)
        if not s:
            raise ValueError('no such step')
        a = next((x for x in assets_for(self.job, self.ctx, s, self.out, self.here) if x['id'] == asset_id), None)
        if a is None or a['kind'] not in ('model', 'image', 'audio'):
            raise ValueError('only a model, a picture or a sound of a step can be kept in the library')
        return s, a

    def library_card(self, asset_id):
        """A2: the card the desk fills in for "Keep in library"; A8: or the asset that is kept already"""
        import library as LB
        s, a = self.library_asset(asset_id)
        f = Path(a['path'])
        same = LB.same_files([LB.sha256(f)])
        d = self.script() or {}
        item = next((x for x in d.get('characters', []) + d.get('props', []) if x.get('id') == f.stem), None)
        place = next((x for x in d.get('environments', []) if x.get('id') in (f.stem, f.parent.name)), None)
        prompt = ''
        if a['kind'] == 'model':
            kind = 'character' if item in d.get('characters', []) else 'prop' if item else 'place' if place else 'prop'
            what = (item or place or {}).get('name') or f.stem.replace('_', ' ')
            prompt = (item or place or {}).get('model_prompt') or (item or place or {}).get('look') or ''
        elif a['kind'] == 'image':
            kind, what = 'picture', f.stem.replace('_', ' ')
        else:
            kind = 'voice' if f.parent.name == 'voice' else 'music' if 'music' in f.as_posix().lower() else 'sound'
            what = f.stem.replace('_', ' ')
        stop = {'a', 'an', 'the', 'and', 'with', 'of', 'in', 'on', 'to', 'for', 'at', 'his', 'her', 'its', 'their', 'is', 'are'}
        words = []
        for w in LB.tokens(f'{what} {prompt}'):
            if w not in stop and w not in words and not w.isdigit():
                words.append(w)
        base = f'{kind}/' + (LB.slug(what) or 'asset')
        pics = sorted(p for p in (self.here / 'pictures' / f.stem).glob('*') if p.suffix.lower() in LB.PICTURE) if item else []
        card = {'kind': kind, 'name': LB.free_name(base), 'title': what[:1].upper() + what[1:], 'words': ' '.join(words[:14]),
                'licence': 'unknown', 'private': True, 'notes': '', 'made_for': self.job.get('name') or self.here.name,
                'made_by': {k: v for k, v in (('tool', s.get('tool', '')), ('step', s['id']), ('prompt', prompt),
                                              ('source_pictures', [p.name for p in pics])) if v},
                'file': f.name, 'bytes': f.stat().st_size, 'kinds': list(LB.KINDS)}
        return {'ok': True, 'card': card, 'same': same, 'library': LB.root().as_posix(),
                'out': (f'It is in the library already as {same["name"]} v{same["version"]} ("{same["title"]}").' if same else '')}

    def library_keep(self, asset_id, card):
        """A2: keep the file with the card as corrected on the page; A8: the same file again answers with the one kept"""
        import library as LB
        s, a = self.library_asset(asset_id)
        c = dict(card or {})
        f = Path(a['path'])
        pics = sorted(p for p in (self.here / 'pictures' / f.stem).glob('*') if p.suffix.lower() in LB.PICTURE)
        sheet = self.out / 'review' / s['id'] / 'sheet.jpg'
        preview = pics[0] if pics else (sheet if a['kind'] == 'model' and sheet.exists() else None)
        made_by = self.library_card(asset_id)['card']['made_by']
        r = LB.keep([f], str(c.get('kind') or ''), str(c.get('name') or '').strip(), str(c.get('title') or ''), str(c.get('words') or ''),
                    str(c.get('licence') or 'unknown'), bool(c.get('private', True)), self.job.get('name') or self.here.name,
                    made_by, str(c.get('source') or ''), str(c.get('credit') or ''), str(c.get('notes') or ''), preview,
                    bool(c.get('next_version')))
        self.append_log(f'[{now()}] library: {r["out"]}')
        return r

    def library_find(self, q='', kind=None, licence=None, film=None):
        """A4: the Library page's search, with the lists its filters offer and how long it took"""
        import library as LB
        t0 = time.perf_counter()
        got = LB.find(str(q or ''), kind or None, licence or None, film or None, n=60)
        took = (time.perf_counter() - t0) * 1000
        es = LB.entries()
        return {'ok': True, 'results': [{k: v for k, v in e.items() if k != 'files'} for e in got], 'took_ms': round(took, 1),
                'count': len({e['name'] for e in es}), 'kinds': list(LB.KINDS), 'licences': sorted({e['licence'] for e in es}),
                'films': sorted({f for e in es for f in e['used_in']}), 'library': LB.root().as_posix()}

    def stop_project(self, folder):
        """P3: Stop for a project on the list, the open one or another: its run and every program it started end"""
        card = self._listed(folder)
        if card['job'] == self.job_path.as_posix():
            return self.stop()
        job, _, out, ctx = PL.load_job(card['job'])
        said = PL.stop_run(job, out, ctx)
        p = self.procs.get(card['job'])
        if p is not None and p.poll() is None:
            PL.end_tree(p.pid)
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                pass
            said = 'stopped the run'
        recs = PL.load_recs(out)
        if PL.reconcile(job, out, ctx, recs):
            PL.write_status(job, out, ctx, recs)
        return {'ok': True, 'out': f'"{card["title"]}": ' + (said + '.' if said != 'nothing was running' else 'nothing was running.')}

    def others_running(self):
        """P3: the titles of the other projects whose run this desk started and that still go, for the top line"""
        names, going = [], self.runs_going()
        for k, out in list(self.left.items()):               # a run started by command counts too (pipeline_run.json)
            if k not in going and not PL.alive((PL.read_run(out) or {}).get('pid')):
                del self.left[k]
        for k in sorted((going | set(self.left)) - {self.job_path.as_posix()}):
            try:
                j = json.loads(Path(k).read_text(encoding='utf-8'))
                names.append(j.get('title') or j.get('name') or Path(k).parent.name)
            except (OSError, ValueError):
                names.append(Path(k).parent.name)
        return names

    def new_video(self, title, seed=None):
        """R3: "New video" makes a project folder that runs (tools/start_desk.py), from a story outline when seed names one
        (batch 32), and turns the desk to it"""
        if not title or len(title) > 120:
            return {'ok': False, 'error': 'give the video a title of up to 120 letters'}
        import new_project as NP
        if seed and seed not in NP.seeds():
            return {'ok': False, 'error': f'there is no story outline "{seed}"'}
        import start_desk
        p = start_desk.new_project(title, seed=seed)
        self.__init__(p / 'job.json')
        start_desk.remember(p / 'job.json')
        return {'ok': True, 'folder': p.as_posix(), 'out': f'New video "{title}" in {p.as_posix()}'}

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
        if any(rp == r or r in rp.parents for r in self.roots) or rp in self.listed:
            return True
        import library as LB                                 # spec/library A4: the pictures and files of the library
        lib = LB.root().resolve()
        if lib in rp.parents:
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
        running = (self.proc is not None and self.proc.poll() is None) or PL.alive((PL.read_run(self.out) or {}).get('pid'))
        stages = []
        for v in st['stages']:
            s = self.stage(v['id'])
            assets = assets_for(self.job, self.ctx, s, self.out, self.here) if v['state'] in ('done', 'present', 'drift') else []
            for a in assets:
                if 'proxy' in a and not a['proxy_ready']:
                    self.want_proxy(Path(a['path']), Path(a['proxy']))
            for a in assets:
                for e in a['edits']:
                    rec = mine['edits'].get(e['file'])
                    if rec:
                        try:
                            m = Path(e['file']).stat().st_mtime
                        except OSError:
                            m = 0
                        if rec['status'] == 'open' and m > rec['opened_mtime'] + 0.5:
                            h = file_hash(e['file'])
                            if running or run_wrote(recs, m):
                                # the pipeline wrote it (the vfx step rewrites .ecproj files): not your save
                                rec['opened_mtime'], rec['opened_hash'] = m, h
                            elif 'opened_hash' in rec and h == rec['opened_hash']:
                                rec['opened_mtime'] = m      # saved with no change
                            else:
                                rec['status'], rec['saved_at'] = 'saved', now()
                        e['status'] = rec['status']
            sources = source_edits(self.job, s, self.here)
            for e in sources:
                rec = mine['edits'].get(e['file'])
                if rec:
                    e['status'] = rec['status']
            summ = self.out / 'review' / v['id'] / 'summary.json'
            stages.append(dict(id=v['id'], title=v['title'], tool=v['tool'], state=v['state'], review=v.get('review'),
                               reason=v.get('reason') or (v['detail'] if v['state'] in ('failed', 'stopped', 'drift') else ''),
                               out_of_date=bool(v.get('out_of_date')),
                               tail=(v.get('tail') or []) if v['state'] in ('failed', 'stopped', 'drift') else [],
                               sheet=(self.out / 'review' / v['id'] / 'sheet.jpg').as_posix()
                               if (self.out / 'review' / v['id'] / 'sheet.jpg').exists() else None,
                               prev=(self.out / 'review' / v['id'] / 'prev.jpg').as_posix()
                               if (self.out / 'review' / v['id'] / 'prev.jpg').exists() else None,
                               changed=json.loads(summ.read_text(encoding='utf-8')).get('changed', []) if summ.exists() else [],
                               notes=notes.get(v['id'], []), assets=assets, sources=sources,
                               help=STAGE_HELP.get(v['id'], '')))
        self.save(mine)
        return dict(job=self.job.get('name'), title=self.job.get('title'), headline=st['headline'], stages=stages,
                    edits=mine['edits'], prompts=prompt_sets(self.here, self.out), running=running,
                    proxies=len(self.__dict__.get('_proxy_q', [])), captions=(self.out / 'captions.generated.json').exists() or (self.out / 'captions.srt').exists(),
                    log=self.tail(), dry=self.dry, live=PL.live(self.out), learning=learning_on(),
                    project=self.here.as_posix(), others_running=self.others_running(),
                    mark_ask=self.mark_ask(recs, mine))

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
        if e.get('prepare') == 'filmcraft_export' and not Path(e['file']).exists():
            self.shotcut_export(Path(e['file']), to='filmcraft')      # made once; later opens keep your edits
        if e.get('prepare') == 'make_mix_json' and not Path(e['file']).exists():
            Path(e['file']).write_text(json.dumps({'music_db': -20, 'sfx_db': 0, 'stem_db': {}}, indent=1) + '\n', encoding='utf-8')
        if e.get('prepare') == 'texturecraft_project' and not Path(e['file']).exists():
            import texture_paint as TP
            try:
                TP.make_project(self.out / 'models' / f"{e['character']}.glb", Path(e['file']))
            except SystemExit as err:
                return {'ok': False, 'error': f'could not make the TextureCraft project: {err}'}
        if e.get('prepare') == 'soundcraft_session' and not Path(e['file']).exists():
            src = e['target'] if Path(e['target']).exists() else e['source']     # carry on from an Audacity edit
            ok, msg = soundcraft_make(Path(e['file']), Path(src), self.append_log)
            if not ok:
                return {'ok': False, 'error': f'could not make the SoundCraft session: {msg}'}
        if e.get('prepare') == 'copy_sound' and not Path(e['file']).exists():
            Path(e['file']).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(e['source'], e['file'])
        cmd = launch_cmd(e, self.out)
        mine = self.load()
        f = Path(e['file'])
        mine['edits'][e['file']] = dict(status='open', asset=asset_id, stage=a['stage'], editor=e['editor'],
                                         rerun=e['rerun'], after=e.get('after'), target=e.get('target'), opened_at=now(),
                                         opened_mtime=f.stat().st_mtime if f.exists() else 0,
                                         opened_hash=file_hash(f))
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

    def open_folder(self, asset_id, file):
        """show a file the desk offers (an edit's file, or one it shows) in the computer's file manager"""
        try:
            _, e = self.find_edit(asset_id, file)
            f = Path(e['file'])
        except KeyError:
            f = Path(file)
            if not self.allowed(f):
                raise
        target = f if f.exists() else f.parent
        if not target.exists():
            target.mkdir(parents=True, exist_ok=True)
        if os.name == 'nt':
            cmd = ['explorer', f'/select,{target}'] if target.is_file() else ['explorer', str(target)]
        elif sys.platform == 'darwin':
            cmd = ['open', '-R', str(target)]
        else:
            cmd = ['xdg-open', str(target if target.is_dir() else target.parent)]
        if not self.dry:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {'ok': True, 'folder': str(target), 'dry': self.dry}

    # ---- captions next to the video
    def captions_files(self):
        return (self.out / 'captions.generated.json', self.here / 'captions_edit.json',
                self.out / 'review' / 'captions' / 'preview.mp4')

    def captions_data(self):
        gen, mine, prev = self.captions_files()
        if not gen.exists():
            return {'ok': False, 'error': 'run the captions step first (it writes captions.generated.json)'}
        g = json.loads(gen.read_text(encoding='utf-8'))
        cues, state = g['cues'], 'made by the captions step'
        if mine.exists():
            m = json.loads(mine.read_text(encoding='utf-8'))
            if m.get('made_from') == g.get('made_from'):
                cues, state = m['cues'], 'your edit'
            else:
                state = 'your edit is from an older narration: only texts whose words are unchanged are kept'
        src = self.preview_source()
        fresh = prev.exists() and src and prev.stat().st_mtime >= max(x.stat().st_mtime for x in src)
        return {'ok': True, 'cues': cues, 'generated': g['cues'], 'state': state, 'file': str(mine),
                'preview': prev.as_posix() if prev.exists() else None, 'preview_fresh': bool(fresh),
                'can_preview': bool(src), 'making': getattr(self, 'preview_proc', None) is not None
                and self.preview_proc.poll() is None}

    def preview_source(self):
        v = next((p for p in (self.out / 'graded.mkv', self.out / 'joined.mkv') if p.exists()), None)
        a = self.out / 'mix.wav'
        return [v, a] if v and a.exists() else None

    def want_proxy(self, src, dst):
        """make the light copies one at a time, in the background, so the page never waits for them"""
        if self.dry:
            return
        q = self.__dict__.setdefault('_proxy_q', [])
        if (src, dst) not in q:
            q.append((src, dst))
        if self.__dict__.get('_proxy_busy'):
            return
        self._proxy_busy = True
        def work():
            try:
                while q:
                    a, b = q[0]
                    make_proxy(a, b, self.append_log)
                    q.pop(0)
            finally:
                self._proxy_busy = False
        threading.Thread(target=work, daemon=True).start()

    def captions_preview(self):
        src = self.preview_source()
        if not src:
            return {'ok': False, 'error': 'no picture and mix yet: run up to the mix step first'}
        _, _, prev = self.captions_files()
        prev.parent.mkdir(parents=True, exist_ok=True)
        ff = env('FFMPEG') or shutil.which('ffmpeg') or 'ffmpeg'
        cmd = [ff, '-y', '-loglevel', 'error', '-i', str(src[0]), '-i', str(src[1]), '-map', '0:v:0', '-map', '1:a:0',
               '-vf', 'scale=-2:540', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '27', '-pix_fmt', 'yuv420p',
               '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', str(prev.with_suffix('.tmp.mp4'))]
        if self.dry:
            return {'ok': True, 'dry': True}
        self.preview_proc = subprocess.Popen(cmd)
        def done():
            self.preview_proc.wait()
            if prev.with_suffix('.tmp.mp4').exists():
                os.replace(prev.with_suffix('.tmp.mp4'), prev)
        threading.Thread(target=done, daemon=True).start()
        return {'ok': True, 'out': 'making the preview video (about a minute for every few minutes of video)'}

    def captions_save(self, cues):
        gen, mine, _ = self.captions_files()
        g = json.loads(gen.read_text(encoding='utf-8'))
        clean = []

        def time(c, i, k):
            v = c.get(k)
            try:
                t = float(v)
            except (TypeError, ValueError):
                t = float('nan')
            if t != t or t < 0:                                # K7: said in words, naming the caption
                raise ValueError(f'caption {i + 1}: the {k} "{"" if v is None else v}" is not a time; write it like 0:01.50. '
                                 'Nothing was saved')
            return t
        for i, c in enumerate(cues):
            st, en, tx = time(c, i, 'start'), time(c, i, 'end'), str(c.get('text', ''))[:400]
            if en <= st:
                raise ValueError(f'caption {i + 1} ends before it starts. Nothing was saved')
            kept = {k: v for k, v in c.items() if k not in ('was', 'start', 'end', 'text')}    # K1: what the page does not show
            clean.append({**kept, 'was': str(c.get('was', g['cues'][i]['text'] if i < len(g['cues']) else '')), 'start': round(st, 3),
                          'end': round(en, 3), 'text': tx.strip()})
        if mine.exists():
            shutil.copyfile(mine, mine.with_suffix('.json.bak'))
        mine.write_text(json.dumps({'format': 'captions_edit.v1', 'made_from': g.get('made_from'), 'cues': clean},
                                   indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        st = self.load()
        st['edits'][mine.as_posix()] = dict(status='saved', stage='captions', editor='captions_page', rerun='captions',
                                            opened_at=now(), saved_at=now(), opened_mtime=0)
        self.save(st)
        return {'ok': True, 'out': f'{len(clean)} captions saved to {mine.name}; press Run on / re-render to make the video with them'}

    # ---- choices the user makes any time: the thumbnail design, each speaker's voice, the pacing
    def script(self):
        sp = self.here / 'script.json'
        return json.loads(sp.read_text(encoding='utf-8')) if sp.exists() else None

    def speakers(self, d):
        """[(who, voice, a line they say)] with the narrator first"""
        voices, narrator = d.get('voices', {}), d.get('voices', {}).get('Narrator') or d.get('voice', 'am_michael')
        seen = {'Narrator': [narrator, '']}
        for sc in d.get('scenes', []):
            v = sc.get('vo')
            if isinstance(v, str) and not seen['Narrator'][1]:
                seen['Narrator'][1] = re.split(r'(?<=[.!?])\s+', v.strip())[0]
            for ln in v if isinstance(v, list) else []:
                who = ln.get('who') or 'Narrator'
                if who not in seen:
                    seen[who] = [ln.get('voice') or voices.get(who, narrator), '']
                if not seen[who][1]:
                    seen[who][1] = ln.get('text', '')
        return [(w, v[0], v[1]) for w, v in seen.items()]

    def choices_data(self):
        d = self.script()
        res = {'ok': True, 'thumbnail': None, 'voices': None, 'pacing': None}
        tj = self.out / 'thumbnail.json'
        if tj.exists():
            t = json.loads(tj.read_text(encoding='utf-8'))
            res['thumbnail'] = {'pick': t.get('pick'), 'designs': [
                {'id': x['id'], 'name': x.get('name', x['id']), 'idea': x.get('idea', ''),
                 'preview': (self.out / 'thumbnails' / x['id'] / 'preview.png').as_posix(),
                 'svg': (self.out / 'thumbnails' / x['id'] / 'art.svg').as_posix()}
                for x in t.get('designs', []) if (self.out / 'thumbnails' / x['id'] / 'preview.png').exists()],
                'folder': (self.out / 'thumbnails').as_posix()}
        if d:
            samples = self.out / 'review' / 'voices'
            res['voices'] = {'speakers': [{'who': w, 'voice': v, 'line': l,
                                           'sample': (samples / f'{safe_name(w)}__{v}.wav').as_posix()
                                           if (samples / f'{safe_name(w)}__{v}.wav').exists() else None}
                                          for w, v, l in self.speakers(d)],
                             'all': kokoro_voices()}
            own = [sc['id'] for sc in d.get('scenes', []) if 'hold_s' in sc]
            res['pacing'] = {'hold_s': float(d.get('hold_s', 1.0)), 'own': own,
                             'scenes': len(d.get('scenes', [])) - len(own)}
        return res

    def voice_sample(self, who, voice):
        d = self.script()
        if not re.fullmatch(r'[a-z]{2}_[a-z]+', voice) or voice not in kokoro_voices():
            raise ValueError(f'no Kokoro voice {voice}')
        line = next((l for w, _, l in self.speakers(d) if w == who), None)
        if not line:
            raise ValueError(f'{who} has no line in the script')
        wav = self.out / 'review' / 'voices' / f'{safe_name(who)}__{voice}.wav'
        if not wav.exists() and not self.dry:
            wav.parent.mkdir(parents=True, exist_ok=True)
            r = subprocess.run([sys.executable, '-I', str(HERE / 'voice.py'), 'text', line, str(wav), '--voice', voice],
                               capture_output=True, text=True, timeout=300)
            if r.returncode != 0 or not wav.exists():
                return {'ok': False, 'error': (r.stdout + r.stderr)[-400:]}
        return {'ok': True, 'sample': wav.as_posix(), 'line': line}

    def line_sample(self, text, voice, speed=1.0):
        """S3: one line of a dialogue spoken with its voice and speed, for Listen on the Script page; nothing else is run"""
        text = ' '.join(str(text or '').split())[:400]
        if not text:
            raise ValueError('this line has no words yet')
        if voice not in kokoro_voices():
            raise ValueError(f'no Kokoro voice {voice}')
        try:
            speed = round(float(speed or 1.0), 2)
        except (TypeError, ValueError):
            raise ValueError(f'the speed {speed!r} is not a number')
        if not 0.5 <= speed <= 2.0:
            raise ValueError('the speed is 0.5 to 2')
        key = hashlib.sha256(f'{text}|{voice}|{speed}'.encode()).hexdigest()[:12]
        wav = self.out / 'review' / 'voices' / f'line_{key}.wav'
        if not wav.exists() and not self.dry:
            wav.parent.mkdir(parents=True, exist_ok=True)
            r = subprocess.run([sys.executable, '-I', str(HERE / 'voice.py'), 'text', text, str(wav), '--voice', voice, '--speed', str(speed)],
                               capture_output=True, text=True, timeout=300)
            if r.returncode != 0 or not wav.exists():
                return {'ok': False, 'error': 'the voice could not speak it: ' + (r.stdout + r.stderr)[-300:]}
        return {'ok': True, 'sample': wav.as_posix() if wav.exists() else None,
                'out': None if wav.exists() else 'dry run: nothing is spoken'}

    # ---- spec/learning: the record of choices (tools/learn.py), switched on or off on the Set up page
    def learn_changes(self, before, why=''):
        """T2: each choice a save changed gets its outcome and a new line made by the person; a fault here never stops a save"""
        try:
            import learn as LR
            if LR.enabled():
                LR.changed(self.here, self.out, before, self.script(), who='person (desk)', why=why or '', job=self.job)
        except Exception as e:  # noqa: BLE001
            self.append_log(f'the learning record could not take this change: {e}')

    def learn_switch(self, on):
        import learn as LR
        if on is not None:
            LR.switch(bool(on))
        s = LR.status()
        return dict(s, ok=True, out=(f"Your choices are recorded for learning, in {s['file']}. Nothing leaves this computer."
                                     if s['on'] else 'Your choices are not recorded.') if on is not None else None)

    def choice_save(self, kind, d):
        if kind == 'thumbnail':
            was = (json.loads((self.out / 'thumbnail.json').read_text(encoding='utf-8')).get('pick')
                   if (self.out / 'thumbnail.json').exists() else None)
            r = subprocess.run([sys.executable, '-I', str(HERE / 'thumbnail.py'), 'pick', str(self.out), str(d['design'])],
                               capture_output=True, text=True)
            if r.returncode == 0 and was != d['design']:
                self.learn_thumbnail(was, str(d['design']), d.get('why'))
            return {'ok': r.returncode == 0, 'out': (r.stdout + r.stderr)[-600:] if r.returncode else
                    f'{d["design"]} is the thumbnail now (thumbnail.jpg updated; no re-render needed)'}
        sp = self.here / 'script.json'
        raw = sp.read_text(encoding='utf-8')
        doc = json.loads(raw)
        if kind == 'voice':
            who, voice = str(d['who']), str(d['voice'])
            if voice not in kokoro_voices():
                raise ValueError(f'no Kokoro voice {voice}')
            doc.setdefault('voices', {})[who] = voice
            if who == 'Narrator':
                doc['voice'] = voice
            what, rerun = f'{who} now speaks with {voice}', 'vo'
        elif kind == 'pacing':
            h = round(float(d['hold_s']), 2)
            if not 0.0 <= h <= 5.0:
                raise ValueError('the pause after each scene is 0 to 5 seconds')
            doc['hold_s'] = h
            what, rerun = f'pause after each scene now {h} s', 'shots'
        else:
            raise ValueError(f'unknown choice {kind}')
        self.write_script(sp, raw, [], {k: doc.get(k) for k in ('voices', 'voice', 'hold_s')})
        said = self.refit_job(json.loads(sp.read_text(encoding='utf-8')), sp)
        if rerun not in stage_index(self.job):
            rerun = 'shots' if 'shots' in stage_index(self.job) else None
        st = self.load()
        key = f'{sp.as_posix()}#{kind}'
        st['edits'][key] = dict(status='saved', stage=rerun, editor='choices_page', rerun=rerun,
                                opened_at=now(), saved_at=now(), opened_mtime=0)
        self.save(st)
        return {'ok': True, 'out': f'{what}, saved in script.json' + ''.join(f'; {x}' for x in said) + '; press Run on / re-render to hear and see it'
                                  + (' (tick "draft" for a quick check)' if rerun else '')}

    def mark_ask(self, recs, mine):
        """T3: after a render that made the finished film (deliver done, not a draft), the desk asks once: good, usable or bad.
        None when recording is off, the film already has a newer mark, or the person pressed Not now for this render"""
        try:
            dl = recs.get('deliver') or {}
            if dl.get('state') != 'done' or dl.get('draft') or not learning_on():
                return None
            if mine.get('mark_not_now') == dl.get('ended'):
                return None
            import learn as LR
            film = LR.film_id(self.script(), self.job)
            m = LR.last_mark(film)
            if m and m.get('time', '').replace('T', ' ') >= str(dl.get('ended') or ''):
                return None
            return {'film': film, 'title': self.job.get('title') or film, 'rendered': dl.get('ended'), 'was': (m or {}).get('choice')}
        except Exception:  # noqa: BLE001
            return None

    def mark_film(self, d):
        """T3: one click gives the film its mark (the reason may stay empty); Not now hides the question until the next render"""
        import learn as LR
        recs = PL.load_recs(self.out)
        if d.get('not_now'):
            st = self.load(); st['mark_not_now'] = (recs.get('deliver') or {}).get('ended'); self.save(st)
            return {'ok': True}
        if not LR.enabled():
            return {'ok': False, 'error': 'Your choices are not recorded, so the mark was not kept. Switch it on on the Set up page.'}
        film = LR.film_id(self.script(), self.job)
        LR.mark(film, str(d.get('mark')), str(d.get('why') or ''), who='person (desk)')
        return {'ok': True, 'out': f'Marked {d.get("mark")}' + (f': {d.get("why")}' if d.get('why') else '') + '. Kept in the learning record.'}

    def learn_export(self):
        """T4, T7: the quality lines split by film, into export/ in the learning folder, with the counts in words"""
        import learn as LR
        dest = LR.folder() / 'export'
        c = LR.export(dest)
        return {'ok': True, 'counts': c, 'folder': LR.scrub(str(dest)), 'out': LR.said(c) + '.'}

    def learn_thumbnail(self, was, pick, why=''):
        try:
            import learn as LR
            if not LR.enabled():
                return
            doc = self.script() or {}
            film = LR.film_id(doc, self.job)
            designs = [x['id'] for x in json.loads((self.out / 'thumbnail.json').read_text(encoding='utf-8')).get('designs', [])]
            ask = f'the thumbnail of {doc.get("title") or film}'
            if was and not any(x.get('film') == film and x.get('key') == 'thumbnail' for x in LR.read()):
                LR.record(film, 'asset', 'thumbnail', ask, designs, was, 'program: thumbnail.py', 'thumbnail.json', 'own work')
            LR.outcome(film, 'thumbnail', 'changed', to=pick, who='person (desk)', why=why or '')
            LR.record(film, 'asset', 'thumbnail', ask, designs, pick, 'person (desk)', 'thumbnail.json', 'own work')
        except Exception as e:  # noqa: BLE001
            self.append_log(f'the learning record could not take this change: {e}')

    # ---- the LLM driver (tools/driver.py, studio/DRIVING.md): the LLM set in studio.env takes the review stops
    def driver_data(self):
        import driver as DR
        d = self.out / 'driver'
        log = [json.loads(x) for x in (d / 'log.jsonl').read_text(encoding='utf-8').splitlines()[-30:] if x.strip()] \
            if (d / 'log.jsonl').exists() else []
        qs = [x[6:] for x in (d / 'questions.md').read_text(encoding='utf-8').splitlines() if x.startswith('- [ ] ')] \
            if (d / 'questions.md').exists() else []
        return {'ok': True, 'status': DR.status(), 'running': self.driver_running(), 'log': log, 'questions': qs[-10:],
                'brief': DR.brief_text(DR.brief(self.job_path)),
                'out': ((d / 'auto.log').read_text(encoding='utf-8', errors='replace')[-3000:] if (d / 'auto.log').exists() else '')}

    def driver_running(self):
        pf = self.out / 'driver' / 'auto.pid'
        if not pf.exists():
            return False
        try:
            pid = int(pf.read_text())
            if os.name == 'nt':
                r = subprocess.run(['tasklist', '/FI', f'PID eq {pid}'], capture_output=True, text=True)
                return str(pid) in r.stdout
            os.kill(pid, 0)
            return True
        except (ValueError, OSError):
            return False

    def driver_start(self, steps):
        import driver as DR
        st = DR.status()
        if not st['ready']:
            raise ValueError(f'no LLM set up: {st.get("missing")}')
        if self.driver_running():
            raise ValueError('the driver is already running')
        steps = max(1, min(int(steps), 200))
        d = self.out / 'driver'
        d.mkdir(parents=True, exist_ok=True)
        logf = open(d / 'auto.log', 'w', encoding='utf-8')
        kw = dict(stdin=subprocess.DEVNULL, stdout=logf, stderr=subprocess.STDOUT)
        if os.name == 'nt':
            kw['creationflags'] = 0x00000200
        else:
            kw['start_new_session'] = True
        p = subprocess.Popen([sys.executable, '-I', str(HERE / 'driver.py'), 'auto', str(self.job_path), '--steps', str(steps)], **kw)
        (d / 'auto.pid').write_text(str(p.pid))
        return {'ok': True, 'out': f'{st["provider"]} ({st["model"]}) is driving, up to {steps} steps; its actions show below'}

    # ---- models: how each one is made (pictures, a generator, words), the accelerators, and uploading a model
    # ---- Script: a form that writes script.json, checked after every change (studio/WITHOUT_AN_LLM.md step 4)
    def script_form(self):
        """the script, the schema the form is drawn from, what the lists offer, and what is wrong now"""
        import shelf as SH
        d = self.script()
        if d is None:
            return {'ok': False, 'error': 'No script.json next to the job: python -I tools/script3d.py new FOLDER makes one.'}
        schema = json.loads((STUDIO / 'schemas' / 'video_script.v1.json').read_text(encoding='utf-8'))
        def here(k):
            try:
                return bool(SH.path(k))
            except ValueError:
                return False
        ready = [{'id': k, 'name': v['name'], 'body': v['rig'], 'picture': SH.picture(k).as_posix() if SH.picture(k) else None,
                  'here': here(k)} for k, v in SH.entries().items()]
        import script_check as SC
        joins = {k: {'fields': SC.transition_fields(k), 'usual': SC.transition_usual(k)} for k in SC.TRANSITION_KINDS}
        return {'ok': True, 'script': d, 'schema': schema, 'shelf': ready, 'voices': kokoro_voices(), **{k: v for k, v in self.script_check(d).items() if k in ('problems', 'notes')},
                'joins': joins, 'lens_usual': SC.LENS_USUAL}

    def script_check(self, d):
        """every mistake script3d.py check would name in d, without saving it: it is written beside script.json for a moment,
        so that files named from the project folder are found"""
        import script3d as S3
        import script_check as SC
        if not isinstance(d, dict):
            return {'ok': True, 'problems': ['the script must be one object']}
        tmp = self.here / '.script_form_check.json'
        try:
            tmp.write_text(json.dumps(d, indent=1), encoding='utf-8')
            import contextlib, io
            with contextlib.redirect_stdout(io.StringIO()):
                sc = S3.Script(tmp)
                found, notes = list(sc.errors), list(sc.notes)
        except SystemExit as e:
            found, notes = [str(e)], []
        finally:
            tmp.unlink(missing_ok=True)
        return {'ok': True, 'problems': found, 'notes': notes}     # notes are warnings: the video can still be made (direction D1, D3)

    def script_save(self, d):
        """write the form's script as script.json (the old one kept as script.json.bak and in versions/); when job.json no longer fits it, write
        that again from the script too (the old one kept, as script3d.py new --job does). Saved with mistakes too, so nothing
        typed is lost; the first step of the run names them. The script it replaces is kept (keep_version)"""
        if not isinstance(d, dict) or not isinstance(d.get('scenes'), list):
            raise ValueError('the script must be an object with scenes')
        sp = self.here / 'script.json'
        keep_version(sp)
        sp.write_text(json.dumps(d, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        checked = self.script_check(d)
        problems = checked['problems']
        said = self.refit_job(d, sp, problems)
        self.mark_saved(f'{sp.as_posix()}#script', self.job['stages'][0]['id'])
        return {'ok': True, 'problems': problems, 'notes': checked['notes'], 'out': '; '.join(['script saved' + (f' with {len(problems)} problem(s)' if problems else '')] + said)
                + '; press Run on / re-render to make the video'}

    def refit_job(self, d, sp, problems=None):
        """write job.json again from the script when it no longer fits it (the old one kept, as script3d.py new --job does);
        left alone while the script has mistakes. Returns what it did, in words"""
        import script_check as SC
        import new_project as NP
        if problems is None:
            problems = self.script_check(d)['problems']
        if problems or not SC.job_problems(d, sp) or self.job_path.name != 'job.json':
            return []
        old, n = self.here / 'job.old.json', 2
        while old.exists():
            old, n = self.here / f'job.old{n}.json', n + 1
        self.job_path.replace(old)
        fresh = NP.make_job(d, self.here)
        fresh['out'] = self.job.get('out', fresh['out'])                # the old job's out folder is kept
        NP.write_job(self.job_path, fresh)
        self.job, _, self.out, self.ctx = PL.load_job(self.job_path)
        return [f'job.json written again to fit the script (the old one is {old.name})']

    def script_versions(self):
        """K11: the kept versions of script.json, newest first, with what tells them apart"""
        vd, out = self.here / 'versions', []
        for f in sorted(vd.glob('script.[0-9]*.json'), reverse=True) if vd.is_dir() else []:
            try:
                d = json.loads(f.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                d = {}
            out.append({'name': f.name, 'when': time.strftime('%d %b %H:%M:%S', time.localtime(f.stat().st_mtime)),
                        'title': d.get('title', ''), 'scenes': len(d.get('scenes') or []), 'characters': len(d.get('characters') or [])})
        return {'ok': True, 'versions': out}

    def script_restore(self, name):
        """K11: put a kept version back as script.json; what it replaces is kept as a version too, so a restore can be undone"""
        names = {v['name'] for v in self.script_versions()['versions']}
        if name not in names:
            raise ValueError(f'there is no kept version {name!r}')
        src, sp = self.here / 'versions' / name, self.here / 'script.json'
        d = json.loads(src.read_text(encoding='utf-8'))
        data = src.read_bytes()
        keep_version(sp)
        sp.write_bytes(data)
        said = self.refit_job(d, sp)
        self.mark_saved(f'{sp.as_posix()}#script', self.job['stages'][0]['id'])
        return {'ok': True, 'out': '; '.join([f'the script "{d.get("title", "")}" is back; the one it replaced is kept too'] + said)
                + '; press Run on / re-render to make the video'}

    def parts_data(self):
        """the Parts page (batch 71): every model of this job, its folder and what it made, with its parts, face shapes and clips"""
        import asset_parts as AP
        return {'models': AP.models([self.here, self.out])}

    def models_data(self):
        import gen3d
        d = self.script() or {}
        g = gen3d.list_all(probe=True)
        assets = []
        for kind, group in (('character', 'characters'), ('prop', 'props')):
            for c in d.get(group, []):
                up = self.here / 'models_edit' / f'{c["id"]}.glb'
                extra = {}
                if kind == 'character':
                    extra = {**self.layer_info(c), 'head': c.get('head') or 'carved', 'edits': self.edits(c['id']), 'shelf': c.get('shelf'),
                             **self.hands_info(c['id'])}
                assets.append({**extra, 'id': c['id'], 'kind': kind, 'group': group, 'model_from': c.get('model_from', 'pictures'),
                               'materials': c.get('materials') or {},
                               'model_prompt': c.get('model_prompt', ''), 'model_edit': c.get('model_edit') or {},
                               'uploaded': up.as_posix() if up.exists() else None,
                               'glb': (self.out / 'models' / f'{c["id"]}.glb').as_posix() if (self.out / 'models' / f'{c["id"]}.glb').exists() else None})
        import materials as MT
        mdir = self.here / 'materials'
        lib = {'materialcraft': sorted(f.relative_to(self.here).as_posix() for f in mdir.rglob('*') if f.suffix in ('.sbs', '.mcmat')) if mdir.exists() else [],
               'maps': sorted(f.relative_to(self.here).as_posix() for f in mdir.iterdir() if f.is_dir() and MT.find_maps(f)) if mdir.exists() else []}
        import gnm_head as GH
        import shelf as SH
        ready = [{'id': k, 'name': v['name'], 'body': v['rig'], 'by': v['by'], 'picture': SH.picture(k).as_posix() if SH.picture(k) else None,
                  'here': (SH.folder() / f'{k}.glb').is_file()} for k, v in SH.entries().items()]
        import hand_mesh as HM
        sliders = [{'name': k, 'lo': v[0], 'hi': v[1], 'default': v[2], 'what': v[3]} for k, v in HM.SLIDERS.items() if k != 'fingers']   # fingers: by preset
        return {'ok': True, 'generators': g['generators'], 'system': g['system'], 'folder': g['folder'], 'assets': assets, 'gnm_head': GH.ready(),
                'hand_sliders': sliders, 'hand_presets': list(HM.PRESETS),
                'materials': MT.status(), 'library': lib, 'materials_folder': mdir.as_posix(), 'shelf': ready}

    def edits(self, cid):
        """the hand edits of a character's edit file (tools/char_edit.py) as the desk lists them: [{n, section, words}]"""
        import char_edit as CE
        try:
            x = CE.read(self.here, cid) or {}
        except (SystemExit, Exception) as e:
            return [{'n': 0, 'section': 'problem', 'words': str(e)[:200]}]
        return [{'n': i + 1, 'section': s, 'words': w} for i, (s, _, w) in enumerate(CE.items(x))]

    def edit_add(self, cid, section, value, what=None):
        """add an edit through char_edit.py, the one writer of edit files"""
        import char_edit as CE
        CE.add(self.here, self.script() or {}, cid, section, value, by='desk', what=what)
        return {'ok': True, 'edits': self.edits(cid)}

    def edit_drop(self, cid, n):
        """take one edit out through char_edit.py"""
        import char_edit as CE
        words = CE.drop(self.here, self.script() or {}, cid, int(n), by='desk')
        return {'ok': True, 'removed': words, 'edits': self.edits(cid)}

    def hands_info(self, cid):
        """the "hands" section of a character's edit file for the Models page: the section, and the numbers both hands get from
        it (tools/hand_mesh.py); none when the character keeps its built hands"""
        import char_edit as CE, hand_mesh as HM
        try:
            h = (CE.read(self.here, cid) or {}).get('hands')
        except (SystemExit, Exception):
            h = None
        if not h or HM.problems(h):
            return {'hands': h or None}
        base = {k: v for k, v in h.items() if k not in ('l', 'r', 'sculpt', 'mesh', 'preset')}
        return {'hands': h, 'hands_now': HM.numbers(h.get('preset'), **base)}

    def hands_set(self, cid, values):
        """change the hands through char_edit.py: {slider: value}, a value null takes it out; {"off": true} takes them all out,
        so the character gets its built hands back. Returns the new section and a fresh picture"""
        import char_edit as CE
        h = (CE.read(self.here, cid) or {}).get('hands') or {}
        if values.get('off'):
            if h:
                CE.add(self.here, self.script() or {}, cid, 'hands', {k: None for k in h}, by='desk', what='hands: back to the built ones')
            return {'ok': True, **self.hands_info(cid)}
        words = 'hands: ' + ', '.join(f'{k} {v}' for k, v in values.items())
        CE.add(self.here, self.script() or {}, cid, 'hands', values, by='desk', what=words)
        return {'ok': True, **self.hands_info(cid), 'picture': self.hands_picture(cid)['path']}

    def hands_picture(self, cid):
        """the right hand of the character's "hands" section, from the back and the palm, open, as a fist and pointing
        (tools/hand_mesh.py picture: drawn without Godot, from the kit alone, so it needs no build)"""
        import char_edit as CE, hand_mesh as HM
        h = (CE.read(self.here, cid) or {}).get('hands') or {'preset': 'man'}
        out = self.out / 'work' / 'hands' / f'{cid}_desk.png'
        return {'ok': True, 'path': Path(HM.picture(h, out)).as_posix()}

    def layer_info(self, c):
        """the clothes-and-hair choice of a character: its setting, the base body pictures found, and the colour parts
        of its last build to pick from (tools/layers.py)"""
        import script3d as S3, layers as LY
        pdir = self.here / 'pictures'
        base = sorted(S3.find_views(pdir, c['id'], prefix='base_'))
        reg = self.out / 'work' / 'models' / c['id'] / 'model_regions.glb'
        parts = []
        if reg.exists():
            try:
                parts = LY.parts(reg)
            except (SystemExit, Exception):
                parts = []
        rep = self.out / 'work' / 'models' / c['id'] / 'layers.json'
        last = json.loads(rep.read_text(encoding='utf-8')).get('pieces') if rep.exists() else None
        return {'layers': c.get('layers', 'auto'), 'base_views': base, 'base_ok': S3.can_build('character', {v: 1 for v in base}),
                'parts': parts, 'layers_last': last}

    def write_script(self, sp, raw, path, changes):
        """save script.json with only these keys changed, its own layout kept (tools/json_patch.py)"""
        import json_patch
        keep_version(sp)
        sp.write_text(json_patch.update(raw, path, changes), encoding='utf-8')

    def transitions_back(self):
        """S12: the transitions changed in the video editor go into script.json too, so that the Script form shows them and
        a run from the start makes the same film (editor_import.py writes them only into the out folder). From the import
        report editor_import.py just wrote. Returns what changed, in words"""
        import json_patch
        import script_check as SC
        rp, sp = self.out / 'import.report.json', self.here / 'script.json'
        if not rp.exists() or not sp.exists():
            return []
        changed = (json.loads(rp.read_text(encoding='utf-8')).get('transitions') or {}).get('changed') or []
        raw = sp.read_text(encoding='utf-8')
        doc = json.loads(raw)
        ids = {sc.get('id') for sc in doc.get('scenes', [])}
        said = []
        for t in changed:
            new = {k: v for k, v in (t.get('new') or {}).items() if k in ('type', *SC.TRANSITION_FIELDS_ALL)}
            sc = next((x for x in doc.get('scenes', []) if x.get('id') == t.get('from')), None)
            if sc is None or not new.get('type') or t.get('from') not in ids:
                continue
            new = {k: v for k, v in new.items() if k == 'type' or k in SC.transition_fields(new['type'])}
            if new['type'] in SC.HARD:
                new['length_s'] = 0
            if sc.get('transition') == new:
                continue
            raw = json_patch.update(raw, ['scenes', f'id={sc["id"]}'], {'transition': new})
            sc['transition'] = new
            said.append(f'scene {sc["id"]}: {new["type"]}' + (f' {new["length_s"]:g} s' if new['type'] not in SC.HARD else ''))
        if said:
            keep_version(sp)
            sp.write_text(raw, encoding='utf-8')
        return said

    def models_save(self, group, aid, fields):
        sp = self.here / 'script.json'
        raw = sp.read_text(encoding='utf-8')
        doc = json.loads(raw)
        item = next((x for x in doc.get(group, []) if x.get('id') == aid), None)
        if item is None or group not in ('characters', 'props'):
            raise KeyError(f'{group}/{aid} not in the script')
        import gen3d
        reg = gen3d.registry()
        ch = {}
        mf = str(fields.get('model_from') or 'pictures')
        if mf != 'pictures' and mf not in reg and mf != item.get('model_from'):     # one from another computer stays as it is
            raise ValueError(f'no generator {mf}')
        ch['model_from'] = None if mf == 'pictures' else mf
        ch['model_prompt'] = str(fields['model_prompt'])[:600] if fields.get('model_prompt') else None
        ed = fields.get('model_edit') or {}
        if ed.get('with') and ed.get('prompt'):
            same = ed == {k: (item.get('model_edit') or {}).get(k) for k in ('with', 'prompt')}
            if not same and (ed['with'] not in reg or 'edit_3d' not in reg[ed['with']]['tasks']):
                raise ValueError(f'{ed["with"]} does not change models with words')
            ch['model_edit'] = {**(item.get('model_edit') or {}), 'with': str(ed['with']), 'prompt': str(ed['prompt'])[:600]}
        else:
            ch['model_edit'] = None
        if 'layers' in fields and group == 'characters':
            ly = fields['layers']
            if isinstance(ly, dict):
                names = {p['name'] for p in self.layer_info(item)['parts']}
                ly = {k: [x for x in ly.get(k, []) if x in names] for k in ('clothes', 'hair')}
                if not ly['clothes'] and not ly['hair']:
                    raise ValueError('pick at least one colour part as clothes or hair')
                ch['layers'] = ly
            else:
                ch['layers'] = ly if ly in ('base', 'none') else 'auto' if item.get('layers') == 'auto' else None   # the default, kept if written
        if 'head' in fields and group == 'characters':
            if fields['head'] not in ('carved', 'gnm'):
                raise ValueError(f'a head is carved or gnm, not {fields["head"]}')
            ch['head'] = 'gnm' if fields['head'] == 'gnm' else 'carved' if item.get('head') == 'carved' else None
        if 'shelf' in fields and group == 'characters':
            import shelf as SH
            pick = str(fields['shelf'] or '').strip()
            if pick and SH.problem(pick):
                raise ValueError(SH.problem(pick))
            ch['shelf'] = pick or None
        if 'materials' in fields:
            mats = {}
            for piece, src in (fields['materials'] or {}).items():
                if not src or not src.get('from'):
                    continue
                if piece not in ('model', 'body', 'clothes', 'hair'):
                    raise ValueError(f'no piece {piece}')
                if src['from'] not in ('materialcraft', 'comfyui', 'maps'):
                    raise ValueError(f'a material comes from materialcraft, comfyui or maps')
                keep = {k: src[k] for k in ('from', 'file', 'folder', 'workflow', 'prompt', 'image', 'tile') if src.get(k) not in (None, '')}
                old = ((item.get('materials') or {}).get(piece) or {})
                if old.get('from') == keep['from']:                   # K1: what the page does not show stays
                    keep = {**{k: v for k, v in old.items() if k not in ('file', 'folder', 'workflow', 'prompt', 'image', 'tile')}, **keep}
                    if 'tile' not in old and str(keep.get('tile')) in ('0.3', '0.30'):
                        keep.pop('tile')                              # the box shows the usual 0.3; it is not written unasked
                if 'tile' in keep:
                    keep['tile'] = round(float(keep['tile']), 3)
                    if not 0.01 <= keep['tile'] <= 20:
                        raise ValueError('a tile is 0.01 to 20 metres')
                need = {'materialcraft': 'file', 'maps': 'folder', 'comfyui': 'workflow'}[src['from']]
                if need not in keep:
                    raise ValueError(f'{piece}: choose the {need}')
                mats[piece] = keep
            ch['materials'] = mats or ({} if item.get('materials') == {} else None)
        ch = {k: v for k, v in ch.items() if v != item.get(k)}
        if not ch:
            return {'ok': True, 'out': f'{aid}: nothing changed'}
        self.write_script(sp, raw, [group, f'id={aid}'], ch)
        self.mark_saved(f'{sp.as_posix()}#model_{aid}', 'models')
        return {'ok': True, 'out': f'{aid}: saved; press Run on / re-render to build it again'}

    # ---- Movements: where each character's clips come from, and what it does in each scene (tools/clip_source.py)
    def moves_data(self):
        import clip_source as CS, unimate_cpu as U
        d = self.script()
        if not d:
            return {'ok': False, 'error': 'No script.json next to the job.'}
        mj = self.out / 'models.json'
        built = json.loads(mj.read_text(encoding='utf-8')) if mj.exists() else {}
        people = {}
        for c in d.get('characters', []):
            info, an = (built.get(c['id']) or {}).get('clips') or {}, c.get('animation') or {}
            body = self.body_like(c)
            people[c['id']] = {'id': c['id'], 'name': c.get('name', c['id']), 'from': an.get('from', 'preset'), 'body': an.get('body', ''), 'style': an.get('style', ''),
                               'body_found': body or '', 'presets': sorted(info.get('clips') or CS.PRESETS)}
        # what it has in its hands when the scene starts: '' as the character, '-' nothing, or a prop; and a second prop
        has = lambda c: ([''] if 'holds' not in c else [*(c['holds'] or ['-'])[:2]]) + ['']
        import contacts as CT
        # what touches what (tools/contacts.py): the scene's contacts, and the set pieces with water or soft to touch
        scenes = [{'id': s['id'], 'cast': [{'id': c['id'], 'actions': c.get('actions') or [], 'holds': has(c)[:2]} for c in s.get('cast', []) if c.get('id') in people],
                   'contacts': s.get('contacts') or [],
                   'pieces': [{'id': p['id'], 'name': p.get('name', p['id']), 'kind': 'water' if p.get('water') else 'soft'}
                              for p in CT.pieces_of(d, s).values() if p.get('id') and (p.get('water') or p.get('soft'))]}
                  for s in d.get('scenes', [])]
        envs = {e.get('id'): e for e in d.get('environments', [])}
        for s, sc in zip(scenes, d.get('scenes', [])):
            s['map'] = self.place_map(d, sc, envs.get(sc.get('environment')) or {})
        tall = {c['id']: float((built.get(c['id']) or {}).get('height_m') or c.get('height_m') or 1.7) for c in d.get('characters', [])}
        return {'ok': True, 'people': list(people.values()), 'props': [{'id': p['id'], 'name': p.get('name', p['id'])} for p in d.get('props', [])], 'scenes': [s for s in scenes if s['cast']],
                'tall': tall, 'bends': self.bends_data(d),
                'ready_made': {b: CS.available(b) for b in CS.STAND}, 'clips_folder': str(CS.clips_dir()), 'scripts': CS.scripts(), 'styles': CS.styles(),
                'unimate': (U.model_dir() / 'denoiser.onnx').exists(), 'unimate_note': CS.NOT_COMMERCIAL}

    def place_map(self, d, sc, env):
        """what the page draws on a scene's map, seen from above, in the script's metres: the set pieces (water with its size,
        anything else as a circle as big as the env step measured it, or 1 m) and where the cast stands"""
        built = self.out / 'env' / str(env.get('id')) / 'env.json'
        sizes = {o.get('id'): o.get('radius') for o in (json.loads(built.read_text(encoding='utf-8')).get('objects', []) if built.exists() else [])}
        pieces = []
        for p in env.get('set_pieces', []):
            at = p.get('at') if isinstance(p.get('at'), list) and len(p.get('at')) >= 2 else [0, 0]
            w = p.get('water') if isinstance(p.get('water'), dict) else None
            kind = 'water' if 'water' in p else 'soft' if p.get('soft') else next((k for k in ('flag', 'sheet', 'soft_ball') if k in p), 'piece')
            pieces.append({'id': p.get('id'), 'name': p.get('name', p.get('id')), 'at': [float(at[0]), float(at[1])], 'kind': kind,
                           **({'size': w['size_m']} if w and isinstance(w.get('size_m'), list) else {'r': float(sizes.get(p.get('id')) or 1.0)})})
        cast = [{'id': c.get('id'), 'at': [float(v) for v in (c.get('at') or [0, 0])[:2]]} for c in sc.get('cast', []) if c.get('id')]
        return {'pieces': pieces, 'cast': cast}

    # ---- things that bend (tools/bends.py): capes and hair on characters, flags, sheets and soft balls in a place, and its wind
    def bends_data(self, d):
        import bends as BE
        return {'keys': {k: sorted(v) for k, v in BE.KEYS.items()},
                'characters': [{'id': c['id'], 'name': c.get('name', c['id']), 'biped': c.get('kind') == 'biped', 'bends': c.get('bends') or {}} for c in d.get('characters', [])],
                'places': [{'id': e.get('id'), 'name': e.get('name', e.get('id')), 'wind': e.get('wind'),
                            'pieces': [{'id': p.get('id'), 'name': p.get('name', p.get('id')), 'at': p.get('at', [0, 0]),
                                        'kind': next(k for k in BE.PIECES if k in p), 'settings': p[next(k for k in BE.PIECES if k in p)]}
                                       for p in e.get('set_pieces', []) if any(k in p for k in BE.PIECES)],
                            'others': [p.get('id') for p in e.get('set_pieces', []) if p.get('id') and not any(k in p for k in BE.PIECES)]}
                           for e in d.get('environments', [])]}

    def bends_save(self, d):
        """a character's cape and hair ({character, bends}), or a place's wind and its flags, sheets and soft balls ({place, wind,
        pieces: [{id, at, kind, settings}]}), saved into the script with the checks of `script3d.py check`. Made with the shots"""
        import copy
        import bends as BE
        sp = self.here / 'script.json'
        raw = sp.read_text(encoding='utf-8')
        doc = json.loads(raw)
        new = copy.deepcopy(doc)

        def clean(kind, x):
            """only the settings this kind takes; numbers as numbers, empty boxes left out"""
            out = {}
            for k, v in (x or {}).items():
                if k not in BE.KEYS[kind] or v is None or (isinstance(v, str) and not v.strip()) or v == []:
                    continue
                if k in ('color',):
                    out[k] = str(v)
                elif k == 'on':
                    out[k] = [str(i) for i in (v if isinstance(v, list) else str(v).split(',')) if str(i).strip()]
                elif k == 'size_m' and kind in ('flag', 'sheet'):
                    out[k] = [round(float(i), 3) for i in v]
                elif k in ('strands',):
                    out[k] = int(v)
                else:
                    try:
                        out[k] = round(float(v), 3)
                    except (TypeError, ValueError):
                        raise ValueError(f'{kind}: {k} must be a number, not {v!r}')
            return out
        if 'character' in d:
            cid = str(d['character'])
            item = next((c for c in new.get('characters', []) if c.get('id') == cid), None)
            if item is None:
                raise KeyError(f'{cid} is not in the script')
            b = {k: clean(k, v) for k, v in (d.get('bends') or {}).items() if k in ('cape', 'hair') and v is not None}
            at, ch, what = ['characters', f'id={cid}'], {'bends': b or None}, cid
        elif 'place' in d:
            eid = str(d['place'])
            item = next((e for e in new.get('environments', []) if e.get('id') == eid), None)
            if item is None:
                raise KeyError(f'{eid} is not in the script')
            wind = clean('wind', d.get('wind')) if d.get('wind') else None
            keep = [p for p in item.get('set_pieces', []) if not any(k in p for k in BE.PIECES)]
            mine = {p.get('id'): p for p in item.get('set_pieces', []) if any(k in p for k in BE.PIECES)}
            pieces = []
            for x in d.get('pieces') or []:
                kind, pid = str(x.get('kind')), str(x.get('id') or '').strip()
                if kind not in BE.PIECES or not pid:
                    raise ValueError('each flag, sheet or ball needs a name (its id)')
                try:
                    where = [round(float(v), 3) for v in x.get('at') or [0, 0]][:2]
                except (TypeError, ValueError):
                    raise ValueError(f'{pid}: its place must be two numbers, x and y in metres')
                was = {k: v for k, v in mine.get(pid, {}).items() if k not in BE.PIECES}
                pieces.append({**was, 'id': pid, 'at': where, kind: clean(kind, x.get('settings'))})
            at, what = ['environments', f'id={eid}'], f'the things that bend in {eid}'
            ch = {'wind': wind}
            if [p.get('id') for p in pieces] != list(mine) or any(p != mine.get(p['id']) for p in pieces):
                if len({p['id'] for p in pieces}) < len(pieces) or any(p['id'] in {q.get('id') for q in keep} for p in pieces):
                    raise ValueError('two set pieces of this place have the same name')
                now = {p['id']: p for p in pieces}           # in their places in the list; new ones at its end
                ch['set_pieces'] = [now.get(p.get('id'), p) for p in item.get('set_pieces', []) if p in keep or p.get('id') in now] + \
                    [p for p in pieces if p['id'] not in mine]
        else:
            raise ValueError('nothing to save')
        if all(item.get(k) == v for k, v in ch.items()):
            return {'ok': True, 'out': f'{what}: nothing changed'}
        for k, v in ch.items():
            item.pop(k, None)
            if v is not None:
                item[k] = v
        was = BE.problems(doc)
        wrong = [p for p in BE.problems(new) if p not in was]
        if wrong:
            raise ValueError('; '.join(wrong))
        self.write_script(sp, raw, at, ch)
        self.mark_saved(f'{sp.as_posix()}#bends_{"_".join(at[1::2])}', 'shots')
        return {'ok': True, 'out': f'{what}: saved; press Run on / re-render to see it'}

    def body_like(self, c):
        """which of Mesh2Motion's bodies a character is built like: as the script says, else found from its built model"""
        import clip_source as CS, rig_clips
        glb, body = self.out / 'models' / f'{c["id"]}.glb', (c.get('animation') or {}).get('body')
        return body or (CS.body_of(rig_clips.read_glb(glb)[0].get('nodes', [])) if glb.exists() else None)

    def moves_save(self, d):
        """one character's source ({character, from, body}), its actions in one scene ({scene, character, actions,
        holds: what is in its hands at the start, a prop or a list of two}) or the contacts of one scene ({scene, contacts}).
        A prop somebody is to hold gets a `grip` if it has none"""
        import copy
        import clip_source as CS
        import contacts as CT
        sp = self.here / 'script.json'
        raw = sp.read_text(encoding='utf-8')
        doc = json.loads(raw)
        cid = str(d.get('character'))
        new = copy.deepcopy(doc)
        grip = []
        if 'contacts' in d:
            at = ['scenes', f'id={d.get("scene")}']
            ch, what = {'contacts': [self.contact_of(x) for x in d.get('contacts') or []] or None}, f'the contacts of {d.get("scene")}'
            item = next((s for s in new.get('scenes', []) if s.get('id') == d.get('scene')), None)
        elif 'scene' in d:
            at = ['scenes', f'id={d["scene"]}', 'cast', f'id={cid}']
            acts = []
            for x in d.get('actions') or []:
                a = {'do': ' '.join(str(x.get('do') or '').split())[:200]}
                if not a['do']:
                    raise ValueError('an action needs a clip name or, for UniMate, words')
                if x.get('from'):
                    a['from'] = str(x['from'])
                a['during'] = [round(float(v), 3) for v in x.get('during') or [0.2, 0.8]]
                if x.get('loops') is not None:
                    a['loops'] = bool(x['loops'])
                a.update({k: x[k] for k in ('prop', 'to', 'at', 'up_m', 'with') if x.get(k) is not None})     # what it does to a prop
                acts.append(a)
            ch, what = {'actions': acts or None}, f'{cid} in {d["scene"]}'
            if 'holds' in d:
                has = [str(x) for x in (d['holds'] if isinstance(d['holds'], list) else [d['holds']]) if x]
                ch['holds'] = None if not has else list(dict.fromkeys(x for x in has if x != '-'))
            hold = {x['prop'] for x in acts if x.get('prop')} | set(ch.get('holds') or [])
            grip = [p['id'] for p in new.get('props', []) if p.get('id') in hold and 'grip' not in p]
            for p in new.get('props', []):
                if p.get('id') in grip:
                    p['grip'] = {}
            sc = next((s for s in new.get('scenes', []) if s.get('id') == d['scene']), {})
            item = next((c for c in sc.get('cast', []) if c.get('id') == cid), None)
        else:
            at = ['characters', f'id={cid}']
            item = next((c for c in new.get('characters', []) if c.get('id') == cid), None)
            an = dict((item or {}).get('animation') or {})                   # K1: what the page does not send stays
            for k in ('from', 'body', 'style'):
                if k in d:
                    if d[k]:
                        an[k] = str(d[k])
                    else:
                        an.pop(k, None)
            if an.get('from') == 'preset' and ((item or {}).get('animation') or {}).get('from') != 'preset':
                an.pop('from')                                                # the usual one is not written
            ch, what = {'animation': an or None}, cid
        if item is None:
            raise KeyError(f'{what} is not in the script')
        if all(item.get(k) == v for k, v in ch.items()):
            return {'ok': True, 'out': f'{what}: nothing changed'}
        for k, v in ch.items():
            item.pop(k, None)
            if v is not None:
                item[k] = v
        import handling as HD
        was = CS.problems(doc) + HD.problems(doc) + CT.problems(doc)
        wrong = [p for p in CS.problems(new) + HD.problems(new) + CT.problems(new) if p not in was]
        if ch.get('actions') and not wrong:
            c = next(c for c in new['characters'] if c['id'] == cid)
            usual, body = (c.get('animation') or {}).get('from', 'preset'), self.body_like(c)
            have = CS.available(body) if body else []
            wrong = [f'there is no {body} clip "{x["do"]}"' for x in filter(None, map(CS.played, ch['actions']))
                     if x.get('from', usual) == 'mesh2motion' and have and CS.plain(x['do']) not in have]
            wrong += [CS.no_script(x['do']) for x in filter(None, map(CS.played, ch['actions'])) if x.get('from', usual) == 'script' and CS.no_script(x['do'])]
        if wrong:
            raise ValueError('; '.join(wrong))
        import json_patch
        for pid in grip:
            raw = json_patch.update(raw, ['props', f'id={pid}'], {'grip': {}})
        self.write_script(sp, raw, at, ch)
        if 'contacts' in ch:                                   # contacts are baked with the shots
            self.mark_saved(f'{sp.as_posix()}#contacts_{"_".join(at[1::2])}', 'shots')
        else:
            self.mark_saved(f'{sp.as_posix()}#moves_{"_".join(at[1::2])}', 'models')
        return {'ok': True, 'out': f'{what}: saved; press Run on / re-render to see it'}

    @staticmethod
    def contact_of(x):
        """one contact as the page sends it, in the script's words: only what its kind of contact takes, numbers as numbers"""
        def num(k, kind=float):
            v = x.get(k)
            if v is None or str(v).strip() == '':
                return None
            try:
                return kind(v) if kind is int else round(float(v), 3)
            except (TypeError, ValueError):
                raise ValueError(f'contact {x.get("do")} of {x.get("who")}: {k} must be a number, not {v!r}')
        c = {k: str(x[k]) for k in ('do', 'who', 'on') if x.get(k)}
        try:
            c['during'] = [round(float(v), 3) for v in x.get('during') or [0.2, 0.6]]
        except (TypeError, ValueError):
            raise ValueError(f'contact {c.get("do")} of {c.get("who")}: its start and end must be numbers')
        for k in ('up_m', 'dent_m', 'times'):
            if k in ('dent_m', 'times') and c.get('do') != 'bounce':
                continue
            v = num(k, int if k == 'times' else float)
            if v is not None:
                c[k] = v
        if c.get('do') == 'bounce' and x.get('then') in ('stand', 'sit'):
            c['then'] = x['then']
        for k in ('to', 'at'):                                 # a leap goes in again at `to`; a bounce lands at `at`
            v = x.get(k)
            if (k == 'to') != (c.get('do') == 'leap') or not isinstance(v, list) or len(v) != 2 or any(str(a).strip() == '' for a in v):
                continue
            try:
                c[k] = [round(float(a), 3) for a in v]
            except (TypeError, ValueError):
                raise ValueError(f'contact {c.get("do")} of {c.get("who")}: {k} must be two numbers, x and y')
        return c

    def model_unupload(self, aid):
        """Stop using an uploaded model: it moves to models_edit/_old/<time>/, and the model is built as before."""
        d = self.here / 'models_edit'
        src = d / f'{aid}.glb'
        if not re.fullmatch(r'[A-Za-z0-9_\-]{1,60}', aid) or not src.exists():
            raise ValueError(f'no uploaded model for {aid}')
        keep = d / '_old' / datetime.now().strftime('%Y%m%d_%H%M%S')
        keep.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), keep / src.name)
        self.mark_saved(f'{src.as_posix()}#upload', 'models')
        return {'ok': True, 'out': f'{aid}: your model is set aside in {keep.relative_to(self.here).as_posix()}; it is built as before'}

    def model_upload(self, aid, data):
        if data[:4] != b'glTF':
            raise ValueError('only a .glb model (binary glTF)')
        if not re.fullmatch(r'[A-Za-z0-9_\-]{1,60}', aid):
            raise ValueError('bad model name')
        d = self.here / 'models_edit'
        d.mkdir(parents=True, exist_ok=True)
        dst = d / f'{aid}.glb'
        if dst.exists():
            keep = d / '_old' / datetime.now().strftime('%Y%m%d_%H%M%S')
            keep.mkdir(parents=True, exist_ok=True)
            shutil.move(str(dst), keep / dst.name)
        dst.write_bytes(data)
        self.mark_saved(f'{dst.as_posix()}#upload', 'models')
        return {'ok': True, 'out': f'{aid}: your model is in models_edit/ and is used from now on (it wins over pictures); '
                                   'press Run on / re-render'}

    def mark_saved(self, key, rerun):
        st = self.load()
        st['edits'][key] = dict(status='saved', stage=rerun, editor='models_page', rerun=rerun if rerun in stage_index(self.job) else None,
                                opened_at=now(), saved_at=now(), opened_mtime=0)
        self.save(st)

    def shotcut_export(self, mlt, to='shotcut'):
        mlt.parent.mkdir(parents=True, exist_ok=True)
        name = mlt.stem
        scenes = next(iter(sorted(self.out.glob('*.scenes.v1.json'))), None)
        cmd = [sys.executable, '-I', str(HERE / 'editor_export.py'), '--out', str(mlt.parent), '--name', name, '--no-open',
               '--to', to]
        if scenes:
            cmd += ['--scenes', str(scenes)]
        if (self.out / 'clips.json').exists():
            cmd += ['--clips', str(self.out / 'clips.json')]
        if (self.out / 'voice').exists():
            cmd += ['--voice-dir', str(self.out / 'voice')]
        r = subprocess.run(cmd, capture_output=True, text=True)
        self.append_log(f'[{now()}] {to} export: exit {r.returncode}\n' + (r.stdout + r.stderr)[-1500:])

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

    def run_plan(self, start=None, draft=False):
        """what Run on / re-render would run, with how long each step took last time: shown before it starts"""
        mine = self.load()
        idx = stage_index(self.job)
        saved = [r for r in mine['edits'].values() if r.get('status') == 'saved' and r.get('rerun') in idx]
        start = start or (min((r['rerun'] for r in saved), key=idx.get) if saved else None)
        recs = PL.load_recs(self.out)
        ids = [x['id'] for x in self.job['stages']]
        if start:
            todo = ids[idx[start]:]
        else:
            todo = [i for i in ids if (recs.get(i) or {}).get('state') != 'done']
        steps, total = [], 0.0
        for i in todo:
            st = self.stage(i)
            last = (recs.get(i) or {}).get('wall_s')       # R10: no earlier run, no time: None, never a guess
            if last is not None and draft and st.get('draft_args') is not None and i == 'grade':
                last = min(float(last), 70.0)
            steps.append({'id': i, 'last_s': None if last is None else round(float(last), 1)}); total += float(last or 0)
        why = sorted({Path(f).name for f, r in mine['edits'].items() if r.get('status') == 'saved'})
        return {'ok': True, 'from': start, 'steps': steps, 'total_s': round(total), 'edits': why,
                'unknown': [x['id'] for x in steps if x['last_s'] is None]}

    def rerender(self, mode='end', start=None, draft=False):
        if self.proc is not None and self.proc.poll() is None:
            return {'ok': False, 'error': 'a run is going already'}
        mine = self.load()
        saved = {f: r for f, r in mine['edits'].items() if r.get('status') == 'saved'}
        idx = stage_index(self.job)
        rerun = sorted({r['rerun'] for r in saved.values() if r.get('rerun') in idx}, key=idx.get)
        for f, r in saved.items():
            if r.get('after') == 'texturecraft_export':
                import texture_paint as TP
                try:
                    got = TP.export(Path(f), Path(f).parent / 'textures')
                    self.append_log(f'[{now()}] texturecraft export {Path(f).name}: ' + ', '.join(got))
                except SystemExit as err:
                    self.append_log(f'[{now()}] texturecraft export {Path(f).name} failed: {err}')
            if r.get('after') == 'soundcraft_bounce' and r.get('target'):
                soundcraft_bounce(Path(f), Path(r['target']), self.append_log)
            if r.get('after') in ('shotcut_import', 'editor_import'):
                cmd = [sys.executable, '-I', str(HERE / 'editor_import.py'), '--project', f, '--out', str(self.out),
                       '--name', self.job.get('name', Path(f).stem)]
                rr = subprocess.run(cmd, capture_output=True, text=True)
                self.append_log(f'[{now()}] editor import ({Path(f).suffix}): exit {rr.returncode}\n' + (rr.stdout + rr.stderr)[-1500:])
                if rr.returncode == 0:
                    back = self.transitions_back()
                    if back:
                        self.append_log(f'[{now()}] the transitions changed in the editor are in script.json now: ' + '; '.join(back))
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
            + ['--review', mode if mode in ('stop', 'end') else 'end'] + (['--draft'] if draft else [])
        self.append_log(f'\n[{now()}] ' + (f're-render from {start}: ' if start else 'run on: ') + ' '.join(cmd[2:]))
        if self.dry:
            return {'ok': True, 'from': start, 'dry': True}
        self.launch(cmd)
        return {'ok': True, 'from': start}

    def launch(self, cmd):
        """start pipeline.py as a program of its own, its output into the desk's log; Stop ends it and its steps (R1)"""
        fh = open(self.log_path, 'a', encoding='utf-8')
        kw = {'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == 'nt' else {'start_new_session': True}
        self.proc = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT, cwd=str(STUDIO), **kw)
        fh.close()

    def run_step(self, sid, how, mode='end', draft=False):
        """R6: "Run only this step" (pipeline.py run --only S --redo S) or "Run from here" (--from S --redo S)"""
        if self.stage(sid) is None or how not in ('only', 'from'):
            raise ValueError('no such step')
        if self.proc is not None and self.proc.poll() is None:
            return {'ok': False, 'error': 'a run is going already'}
        cmd = [sys.executable, '-I', str(HERE / 'pipeline.py'), 'run', str(self.job_path), '--only' if how == 'only' else '--from', sid,
               '--redo', sid, '--review', mode if mode in ('stop', 'end') else 'end'] + (['--draft'] if draft else [])
        self.append_log(f'\n[{now()}] ' + ('run only ' if how == 'only' else 'run from ') + f'{sid}: ' + ' '.join(cmd[2:]))
        if not self.dry:
            self.launch(cmd)
        return {'ok': True, 'out': (f'Running only {sid}; the later steps that use it will show "out of date".' if how == 'only'
                                    else f'Running from {sid} on.'), 'dry': self.dry}

    def fix_note(self, sid):
        """R7: "Run again with this note": pipeline.py fix --stage S --again, the stage made again with its open notes"""
        if self.stage(sid) is None:
            raise ValueError('no such step')
        if self.proc is not None and self.proc.poll() is None:
            return {'ok': False, 'error': 'a run is going already'}
        cmd = [sys.executable, '-I', str(HERE / 'pipeline.py'), 'fix', str(self.job_path), '--stage', sid, '--again']
        self.append_log(f'\n[{now()}] run {sid} again with its notes: ' + ' '.join(cmd[2:]))
        if not self.dry:
            self.launch(cmd)
        return {'ok': True, 'out': f'Making {sid} again with its open notes.', 'dry': self.dry}

    def stop(self):
        """desk-run R1: end the run and every program it started, and no others; its step shows as stopped (R2) and
        its half-made files go (R3). The same as pipeline.py stop"""
        said = PL.stop_run(self.job, self.out, self.ctx)
        if self.proc is not None and self.proc.poll() is None:
            PL.end_tree(self.proc.pid)
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                pass
            said = 'stopped the run'
        recs = PL.load_recs(self.out)
        if PL.reconcile(self.job, self.out, self.ctx, recs):
            PL.write_status(self.job, self.out, self.ctx, recs)
        self.append_log(f'[{now()}] Stop: {said}')
        return {'ok': True, 'out': said[0].upper() + said[1:] + '. Run on starts that step again.' if said != 'nothing was running' else 'Nothing was running.'}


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
            # desk-projects P2: a page drawn for another project (open in a second window, or from before Open) saves nothing
            drawn = urllib.parse.unquote(self.headers.get('X-Desk-Project', ''))
            if drawn and u.path not in PROJECT_WIDE and drawn != desk.here.as_posix():
                return self.send(409, {'ok': False, 'project': desk.here.as_posix(),
                                       'error': f'This page was drawn for the project {Path(drawn).name}; the desk shows '
                                                f'{desk.here.name} now. Nothing was saved. The page loads again with {desk.here.name}.'})
            try:
                if u.path == '/api/model_upload':
                    q = urllib.parse.parse_qs(u.query)
                    return self.send(200, desk.model_upload(q['id'][0], raw))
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
                if u.path == '/api/edit_add':
                    return self.send(200, desk.edit_add(d['id'], d['section'], d['value'], d.get('what')))
                if u.path == '/api/edit_drop':
                    return self.send(200, desk.edit_drop(d['id'], d['n']))
                if u.path == '/api/hands_set':
                    return self.send(200, desk.hands_set(d['id'], d.get('values') or {}))
                if u.path == '/api/hands_picture':
                    return self.send(200, desk.hands_picture(d['id']))
                if u.path == '/api/approve':
                    return self.send(200, self.pipe('approve', d['stage']))
                if u.path == '/api/note':
                    return self.send(200, self.pipe('note', d['stage'], d['text']))
                if u.path == '/api/resolve':
                    return self.send(200, self.pipe('resolve', d['stage'], str(int(d.get('n', 1)))))
                if u.path == '/api/plan':
                    return self.send(200, desk.run_plan(d.get('from'), bool(d.get('draft'))))
                if u.path == '/api/run_step':
                    return self.send(200, desk.run_step(d['stage'], d.get('how'), d.get('mode', 'end'), bool(d.get('draft'))))
                if u.path == '/api/fix_note':
                    return self.send(200, desk.fix_note(d['stage']))
                if u.path == '/api/unapprove':
                    return self.send(200, self.pipe('unapprove', d['stage']))
                if u.path == '/api/stop':
                    return self.send(200, desk.stop())
                if u.path == '/api/rerender':
                    return self.send(200, desk.rerender(d.get('mode', 'end'), d.get('from'), bool(d.get('draft'))))
                if u.path == '/api/folder':
                    return self.send(200, desk.open_folder(d.get('asset', ''), d['file']))
                if u.path == '/api/captions':
                    return self.send(200, desk.captions_data())
                if u.path == '/api/captions_save':
                    return self.send(200, desk.captions_save(d['cues']))
                if u.path == '/api/captions_preview':
                    return self.send(200, desk.captions_preview())
                if u.path == '/api/script_form':
                    return self.send(200, desk.script_form())
                if u.path == '/api/script_check':
                    return self.send(200, desk.script_check(d.get('script')))
                if u.path == '/api/line_sample':
                    return self.send(200, desk.line_sample(d.get('text'), str(d.get('voice')), d.get('speed')))
                if u.path == '/api/script_versions':
                    return self.send(200, desk.script_versions())
                saves = {'/api/script_restore': lambda: desk.script_restore(str(d.get('name'))),
                         '/api/script_save': lambda: desk.script_save(d.get('script')),
                         '/api/models_save': lambda: desk.models_save(d['group'], d['id'], d['fields']),
                         '/api/moves_save': lambda: desk.moves_save(d), '/api/bends_save': lambda: desk.bends_save(d),
                         '/api/choice': lambda: desk.choice_save(d['kind'], d),
                         '/api/fields': lambda: save_fields(desk.here, d['group'], d['id'], d['fields']) or {'ok': True}}
                if u.path in saves:                       # spec/learning T2: what a save changed goes into the learning record
                    before = desk.script()
                    res = saves[u.path]()
                    if res.get('ok', True):
                        desk.learn_changes(before, d.get('why'))
                    return self.send(200, res)
                if u.path == '/api/mark':
                    return self.send(200, desk.mark_film(d))
                if u.path == '/api/learn_export':
                    return self.send(200, desk.learn_export())
                if u.path == '/api/learn':
                    return self.send(200, desk.learn_switch(d.get('on')))
                if u.path == '/api/models':
                    return self.send(200, desk.models_data())
                if u.path == '/api/parts':
                    return self.send(200, desk.parts_data())
                if u.path == '/api/moves':
                    return self.send(200, desk.moves_data())
                if u.path == '/api/model_unupload':
                    return self.send(200, desk.model_unupload(d['id']))
                if u.path == '/api/driver':
                    return self.send(200, desk.driver_data())
                if u.path == '/api/driver_start':
                    return self.send(200, desk.driver_start(d.get('steps', 20)))
                if u.path == '/api/choices':
                    return self.send(200, desk.choices_data())
                if u.path == '/api/voice_sample':
                    return self.send(200, desk.voice_sample(d['who'], d['voice']))
                if u.path == '/api/setup':
                    return self.send(200, setup_list())
                if u.path == '/api/projects':
                    return self.send(200, desk.projects_data())
                if u.path == '/api/open_project':
                    return self.send(200, desk.open_project(d.get('folder'), d.get('run')))
                if u.path == '/api/stop_project':
                    return self.send(200, desk.stop_project(d.get('folder')))
                if u.path == '/api/library_find':
                    return self.send(200, desk.library_find(d.get('q'), d.get('kind'), d.get('licence'), d.get('film')))
                if u.path == '/api/library_card':
                    return self.send(200, desk.library_card(d.get('asset')))
                if u.path == '/api/library_keep':
                    return self.send(200, desk.library_keep(d.get('asset'), d.get('card')))
                if u.path == '/api/copy_project':
                    return self.send(200, desk.copy_project(d.get('folder'), d.get('title')))
                if u.path == '/api/rename_project':
                    return self.send(200, desk.rename_project(d.get('folder'), str(d.get('title') or '')))
                if u.path == '/api/put_away':
                    return self.send(200, desk.put_away(d.get('folder')))
                if u.path == '/api/bring_back':
                    return self.send(200, desk.bring_back(d.get('name')))
                if u.path == '/api/free_space':
                    return self.send(200, desk.free_space(d.get('folder')))
                if u.path == '/api/new':
                    return self.send(200, desk.new_video(str(d.get('title') or '').strip(), d.get('seed') or None))
                if u.path == '/api/seeds':
                    import new_project as NP
                    return self.send(200, {'ok': True, 'seeds': [{'id': k, 'name': o['name'], 'hook': o['hook']} for k, o in NP.seeds().items()]})
                if u.path == '/api/looks_fake':
                    return self.send(200, {'ok': True, 'text': LOOKS_FAKE.read_text(encoding='utf-8') if LOOKS_FAKE.exists() else ''})
            except (KeyError, ValueError) as e:
                return self.send(400, {'ok': False, 'error': str(e)})
            except Exception as e:                                # K7: any other fault is said in words, and the desk goes on
                import traceback
                desk.append_log(f'{u.path} failed: ' + traceback.format_exc(limit=4))
                return self.send(500, {'ok': False, 'error': f'That did not work ({type(e).__name__}: {e}), so nothing was saved. '
                                                             'The desk log at the bottom has the details.'})
            return self.send(404, {'error': 'not found'})

        def pipe(self, *args):
            r = subprocess.run([sys.executable, '-I', str(HERE / 'pipeline.py'), args[0], str(desk.job_path), *args[1:]],
                               capture_output=True, text=True)
            return {'ok': r.returncode == 0, 'out': (r.stdout + r.stderr)[-2000:]}
    return H


# desk-projects P2: what any page may ask, whichever project it was drawn for (the rest must be drawn for the open one)
PROJECT_WIDE = {'/api/projects', '/api/open_project', '/api/stop_project', '/api/new', '/api/seeds', '/api/setup', '/api/looks_fake',
                '/api/copy_project', '/api/rename_project', '/api/library_find', '/api/put_away', '/api/bring_back', '/api/free_space'}

LOOKS_FAKE = Path(__file__).resolve().parents[2] / '.claude' / 'skills' / 'film' / 'looks_fake.md'   # the film skill's checklist


def learning_on():
    """spec/learning T5: whether this computer records choices (tools/learn.py)"""
    try:
        import learn as LR
        return LR.enabled()
    except Exception:  # noqa: BLE001
        return False


def setup_list():
    """The Set up page: what this computer has and needs (tools/setup_check.py --json), run fresh each time."""
    r = subprocess.run([sys.executable, '-I', str(HERE / 'setup_check.py'), '--json'], capture_output=True, text=True, timeout=300)
    try:
        import learn as LR
        return dict(json.loads(r.stdout), ok_run=True, learning=LR.status())
    except ValueError:
        return {'ok': False, 'error': 'setup_check.py did not answer: ' + (r.stderr or r.stdout)[-600:]}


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
    ap.add_argument('--page', help='the page to open on, such as setup')
    a = ap.parse_args(argv)
    desk = Desk(a.job)
    key = secrets.token_urlsafe(16)
    srv = ThreadingHTTPServer(('127.0.0.1', a.port), make_handler(desk, key))
    srv.daemon_threads = True
    url = f'http://127.0.0.1:{srv.server_address[1]}/?k={key}' + (f'&page={urllib.parse.quote(a.page)}' if a.page else '')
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
