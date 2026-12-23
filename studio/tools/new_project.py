"""Makes a project folder that runs: script.json, look.json and job.json.

    python -I tools/script3d.py new FOLDER [--title "My video"]     a new project, or the missing files of one
    python -I tools/script3d.py new FOLDER --job                    write job.json again after the script's places or scenes changed

FOLDER is a path, or a bare name for studio/projects/<name>. script.json starts as one scene with a stand-in character, so
the project runs before any picture is made. A file that is there is never overwritten; --job keeps the old job.json as
job.old.json. The steps come from templates/job.json; the file names each step makes and waits for come from the script.
"""
import argparse, json, re
from pathlib import Path

import script_check as SC
from paths import STUDIO

TEMPLATES = STUDIO / 'templates'
ONLY_3D = ('models', 'env', 'godot', 'render')


def starter(pid, title):
    """one 3D scene, every choice taken from the schema's lists"""
    return {
        'format': 'video_script.v1', 'id': pid, 'title': title, 'fps': 24, 'voice': 'am_michael',
        'style': 'Warm storybook look, soft shapes, clear colours.',
        'characters': [{'id': 'hero', 'name': 'Hero', 'kind': 'biped', 'height_m': 1.7,
                        'look': 'a friendly traveller in a blue coat, brown trousers and boots'}],
        'props': [],
        'environments': [{'id': 'meadow', 'name': 'Meadow', 'look': 'an open green meadow with a few trees', 'biome': 'temperate',
                          'terrain': 'gentle', 'time_of_day': 'morning', 'sky': 'fair', 'seed': 7}],
        'scenes': [{'id': 's01', 'vo': 'This is the first scene. Change these words, and run it again.', 'environment': 'meadow',
                    'cast': [{'id': 'hero', 'at': [0, 0]}], 'camera': {'shot': 'medium', 'on': ['hero']}}],
    }


def make_job(d, folder):
    """job.json for the script d"""
    pid, title = d['id'], d.get('title', d['id'])
    scenes = d.get('scenes', [])
    in3d = [s['id'] for s in scenes if s.get('kind', '3d') == '3d']
    pages = [s['id'] for s in scenes if s.get('kind') == 'page']
    cards = any(s.get('cards') for s in scenes)
    fx = SC.fx_scenes(d, folder)
    envs = [e['id'] for e in d.get('environments', [])]
    out = []
    for st in json.loads((TEMPLATES / 'job.json').read_text(encoding='utf-8'))['stages']:
        sid = st['id']
        if (sid in ONLY_3D and not in3d) or (sid == 'pages' and not (pages or cards)) or (sid == 'vfx' and not fx):
            continue
        st = {k: [x.replace('{ID}', pid).replace('{TITLE}', title) for x in v] if isinstance(v, list) else v for k, v in st.items()}
        for flag, value in (('--fps', str(d.get('fps', 24))), ('--voice', d.get('voice', 'am_michael'))):
            if flag in st['cmd']:
                st['cmd'][st['cmd'].index(flag) + 1] = value
        env_files = [f'{{out}}/env/{e}/env.json' for e in envs]
        if sid == 'env':
            st['outputs'] = env_files
        if sid == 'shots':
            st['inputs'] = (['{out}/models.json', *env_files] if in3d else ['{here}/script.json']) + ['{out}/voice/*.wav']
        if sid == 'pages':
            st['outputs'] = [f'{{out}}/clips/{s}.mp4' for s in pages] + (['{out}/work/cards/cards.json'] if cards else []) + ['{out}/work/cues.json']
        if sid == 'sfx' and (pages or cards):       # the sounds that page scenes and cards ask for
            st['cmd'] += ['--cues', '{out}/work/cues.json']
            st['watch'] = st.get('watch', []) + ['{out}/work/cues.json']
        if sid == 'vfx':
            plain = [s['id'] for s in scenes if s['id'] in fx and s.get('kind') != 'layout']
            st['inputs'] = ['{here}/script.json'] + [f'{{out}}/clips/{s}.mp4' for s in plain] + (['{out}/work/cards/cards.json'] if cards else [])
            st['outputs'] = [f'{{out}}/clips/{s}_fx.mp4' for s in fx] + ['{out}/clips.json']
        out.append(st)
    return {'format': 'pipeline_job.v1', 'name': pid, 'title': title, 'out': '{env:STUDIO_OUT}/projects/' + pid, 'stages': out}


def write_job(path, job):
    head = {k: v for k, v in job.items() if k != 'stages'}
    rows = ',\n'.join('  ' + json.dumps(s, ensure_ascii=False) for s in job['stages'])
    path.write_text(json.dumps(head, ensure_ascii=False, indent=1)[:-2] + ',\n "stages": [\n' + rows + '\n ]\n}\n', encoding='utf-8')


def main(argv):
    ap = argparse.ArgumentParser(prog='script3d.py new', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder')
    ap.add_argument('--title')
    ap.add_argument('--job', action='store_true', help='write job.json again from the script (the old one is kept as job.old.json)')
    a = ap.parse_args(argv)
    folder = STUDIO / 'projects' / a.folder if re.fullmatch(r'[\w-]+', a.folder) else Path(a.folder).resolve()
    script, look, job = folder / 'script.json', folder / 'look.json', folder / 'job.json'
    if a.job and not script.exists():
        print(f'NEW: there is no {script}; run it without --job to start a project'); return 2
    if not script.exists():
        pid = re.sub(r'[^a-z0-9]+', '_', folder.name.lower()).strip('_')
        if not pid:
            print('NEW: the folder\'s name needs a letter or digit (a to z, 0 to 9); it becomes the project\'s id'); return 2
        folder.mkdir(parents=True, exist_ok=True)
        script.write_text(json.dumps(starter(pid, a.title or pid.replace('_', ' ').capitalize()), indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        print(f'NEW wrote {script}')
    elif a.title:
        print('NEW: script.json is there already, so --title was not used; change "title" in it')
    import script3d as S
    s = S.Script(script)
    if s.errors:
        print('SCRIPT has problems; put them right, then run this again:\n  ' + '\n  '.join(s.errors)); return 2
    if not s.scenes:
        print('SCRIPT has no scenes, so there is no video to make a job.json for'); return 2
    if not look.exists():
        look.write_bytes((TEMPLATES / 'look.json').read_bytes()); print(f'NEW wrote {look}')
    if a.job or not job.exists():
        if job.exists():
            old, n = folder / 'job.old.json', 2
            while old.exists():
                old, n = folder / f'job.old{n}.json', n + 1
            job.replace(old); print(f'NEW kept the old job.json as {old.name}')
        write_job(job, make_job(s.d, folder)); print(f'NEW wrote {job}')
    bad = SC.job_problems(s.d, script)
    if bad:
        print('The project has problems:\n  ' + '\n  '.join(bad)); return 2
    print(f'Next:  python -I tools/pipeline.py run "{job}" --draft')
    return 0
