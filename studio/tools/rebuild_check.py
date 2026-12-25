"""Rebuild check (plan step 11): compare two runs of the same job, file by file, by what each file holds.

    python -I tools/rebuild_check.py OUT_A OUT_B [--job JOB.json] [--here DIR_A DIR_B] [--report report.json]
    python -I tools/rebuild_check.py --twice SCRIPT.json --work DIR [--synth SCORE.json] [--res 480x270] [--look anime]
                                     [--paint] [--report report.json]

Run the job once, copy only the project files (script, job, look, effects projects, pictures) to a clean folder,
run it again into another out folder, then compare the two. Each file is compared by its content, not its bytes:
  video  decoded frames (ffmpeg framemd5 of the picture), so two encodes of the same frames count as the same
  sound  decoded samples (md5 of 16-bit PCM)
  JSON   the parsed data, with each run's out folder path and times written out of it
  other  bytes (GLB, text, captions, EDL)
A video that differs gets the number of frames that differ and the first one. Prints a table and exit code 0 when
every file matches, 1 otherwise. Without --job it compares every file both folders have.

--twice (cloud batch 30) makes a video script twice and compares the two: for each of DIR/a and DIR/b it copies the script
(and the synth score) into a clean project folder, runs script3d.py's steps (check, env, vo, models, shots, godot, render with
--look and --paint) into a clean out folder, makes the score with synth.py and joins picture and score into film.mp4, then
compares DIR/a/out with DIR/b/out as above. The table of the last run of the newer steps is in docs/REQUIREMENTS.md at R1.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review as RV  # noqa: E402

SKIP_DIRS = {'review', 'work', 'godot'}       # caches, sheets and the generated Godot project (its .import files differ)
SKIP_FILES = {'pipeline_status.json', 'status.html', 'render_times.jsonl'}
VOLATILE = re.compile(r'(seconds|wall_s|started|ended|updated|time|date|date_utc|built|elapsed|duration_ms)$', re.I)


def frame_hashes(p, stream='v:0'):
    r = subprocess.run([RV.FFMPEG, '-v', 'error', '-i', str(p), '-map', '0:' + stream, '-f', 'framemd5', '-'],
                       capture_output=True, text=True, timeout=3600)
    return [l.rsplit(',', 1)[-1].strip() for l in r.stdout.splitlines() if l and not l.startswith('#')]


def audio_hash(p):
    r = subprocess.run([RV.FFMPEG, '-v', 'error', '-i', str(p), '-map', '0:a:0', '-f', 's16le', '-'],
                       capture_output=True, timeout=3600)
    return hashlib.md5(r.stdout).hexdigest() if r.returncode == 0 and r.stdout else None


def clean_json(v, roots):
    if isinstance(v, dict):
        return {k: clean_json(x, roots) for k, x in v.items() if not VOLATILE.search(k)}
    if isinstance(v, list):
        return [clean_json(x, roots) for x in v]
    if isinstance(v, str):
        for r in roots:
            v = v.replace(r, '<OUT>')
        return v
    return v


def compare(a, b, roots):
    k = RV.kind_of(a)
    if k == 'video':
        fa, fb = frame_hashes(a), frame_hashes(b)
        diff = [i for i, (x, y) in enumerate(zip(fa, fb)) if x != y] + list(range(min(len(fa), len(fb)), max(len(fa), len(fb))))
        res = {'kind': 'video', 'frames': len(fa), 'frames_b': len(fb), 'frames_differ': len(diff),
               'first_differ': diff[0] if diff else None}
        if RV.probe(a).get('has_audio'):
            res['sound_same'] = audio_hash(a) == audio_hash(b)
        res['same'] = not diff and res.get('sound_same', True)
        return res
    if k == 'audio':
        same = audio_hash(a) == audio_hash(b)
        return {'kind': 'audio', 'same': same}
    if k == 'data':
        try:
            ja, jb = (clean_json(json.loads(Path(x).read_text(encoding='utf-8')), roots) for x in (a, b))
            if Path(a).name.endswith('.gait.json'):       # a cache: its "model" stamp is the model's size and file time, not content
                ja.pop('model', None); jb.pop('model', None)
            return {'kind': 'data', 'same': ja == jb}
        except Exception as e:  # noqa: BLE001
            return {'kind': 'data', 'same': False, 'error': str(e)}
    ta, tb = Path(a).read_bytes(), Path(b).read_bytes()
    if k == 'text':
        for r in roots:
            ta, tb = ta.replace(r.encode(), b'<OUT>'), tb.replace(r.encode(), b'<OUT>')
        if Path(a).suffix == '.tscn':      # Godot gives every node a random unique_id when it saves a scene
            ta, tb = (re.sub(rb' unique_id=\d+', b'', x) for x in (ta, tb))
    return {'kind': k, 'same': ta == tb}


def files_of(out, job=None):
    out = Path(out)
    if job:
        import pipeline as PL
        j, _, _, ctx = PL.load_job(job)
        ctx = dict(ctx, out=out.as_posix())
        res = {}
        for s in j['stages']:
            for f in PL.outputs_state(s, ctx)[1]:
                res[f.relative_to(out).as_posix()] = s['id']
        return res
    return {p.relative_to(out).as_posix(): '' for p in out.rglob('*')
            if p.is_file() and not (set(p.relative_to(out).parts[:-1]) & SKIP_DIRS) and p.name not in SKIP_FILES}


STEPS = ['check', 'env', 'vo', 'models', 'shots', 'godot']


def make(script, synth, work, res, look, paint):
    """one build of a video script from a clean folder: work/project (the inputs, copied) and work/out (everything made)"""
    tools = Path(__file__).resolve().parent
    if work.exists():
        shutil.rmtree(work)
    proj, out = work / 'project', work / 'out'
    proj.mkdir(parents=True)
    sc = proj / Path(script).name
    shutil.copy(script, sc)
    run = lambda *c: subprocess.run([sys.executable, '-I', *map(str, c)], cwd=tools.parent, check=True,          # noqa: E731
                                    stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT, timeout=7200)
    for st in STEPS:
        run(tools / 'script3d.py', st, sc, '--out', out)
    extra = ['--res', res] + (['--look', look] if look else []) + (['--paint'] if paint else [])
    run(tools / 'script3d.py', 'render', sc, '--out', out, *extra)
    clip = out / 'clips' / 's01.mp4'
    if synth:
        sy = proj / Path(synth).name
        shutil.copy(synth, sy)
        run(tools / 'synth.py', sy, '--out', out / 'score.wav')
        subprocess.run([RV.FFMPEG, '-v', 'error', '-y', '-i', str(clip), '-i', str(out / 'score.wav'), '-shortest', '-c:v', 'libx264',
                        '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'pcm_s16le', str(out / 'film.mkv')], check=True, timeout=3600)
    return proj, out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('a', nargs='?'); ap.add_argument('b', nargs='?'); ap.add_argument('--job'); ap.add_argument('--report')
    ap.add_argument('--here', nargs=2, help='the two project folders, written out of paths like the out folders')
    ap.add_argument('--twice', help='a video script to make twice from clean folders, then compare (needs --work)')
    ap.add_argument('--work', help='with --twice: the folder that gets a/ and b/')
    ap.add_argument('--synth', help='with --twice: a synth score to make and join to the picture')
    ap.add_argument('--res', default='480x270'); ap.add_argument('--look'); ap.add_argument('--paint', action='store_true')
    a = ap.parse_args()
    if a.twice:
        if not a.work:
            ap.error('--twice needs --work')
        made = [make(Path(a.twice).resolve(), a.synth and Path(a.synth).resolve(), Path(a.work).resolve() / x, a.res, a.look, a.paint)
                for x in ('a', 'b')]
        a.a, a.b = made[0][1], made[1][1]
        a.here = [made[0][0], made[1][0]]
    if not (a.a and a.b):
        ap.error('give two out folders, or --twice')
    A, B = Path(a.a).resolve(), Path(a.b).resolve()
    fa, fb = files_of(A, a.job), files_of(B, a.job)
    roots = [A.as_posix(), B.as_posix(), str(A), str(B)]
    if a.here:
        roots += [Path(h).resolve().as_posix() for h in a.here]
    rows = []
    for rel in sorted(set(fa) | set(fb)):
        stage = fa.get(rel) or fb.get(rel) or ''
        if rel not in fa or rel not in fb:
            rows.append(dict(file=rel, stage=stage, same=False, note='only in ' + ('B' if rel not in fa else 'A')))
            continue
        r = compare(A / rel, B / rel, roots)
        rows.append(dict(file=rel, stage=stage, **r))
    same = sum(1 for r in rows if r['same'])
    for r in rows:
        extra = ''
        if r.get('kind') == 'video':
            extra = f"{r['frames_differ']}/{r['frames']} frames differ" + (f" (first {r['first_differ']})" if r['first_differ'] is not None else '') \
                + ('' if r.get('sound_same', True) else ', sound differs')
        print(f"  {'same' if r['same'] else 'DIFF':<5} {r['stage']:<9} {r['file']:<52} {extra or r.get('note', '')}")
    print(f'\nREBUILD CHECK: {same} of {len(rows)} files the same')
    if a.report:
        Path(a.report).write_text(json.dumps({'format': 'rebuild_check.v1', 'a': A.as_posix(), 'b': B.as_posix(),
                                              'same': same, 'files': len(rows), 'rows': rows}, indent=1) + '\n', encoding='utf-8')
    return 0 if same == len(rows) else 1


if __name__ == '__main__':
    sys.exit(main())
