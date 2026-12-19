"""Run the recommended join-and-finish pipeline from a composition.json written by tools/editor_import.py.

Stages (the real studio tools, each run as a subprocess and timed into render.report.json):
  validate  validate_scenes.py on the rebuilt scene list
  plan      plan_timeline.py scenes --clips clips.json -> timeline.json (overlap belongs to the incoming scene)
  voice     OUT/work/voice/<scene id>.wav: copied or trimmed (in_s/dur_s) from composition.voice.files; .timing.json
            copied along for captions
  join      join.py timeline.json -> joined.mkv (lossless picture master; only blend windows are re-encoded)
  sfx       sfx_cuts.py timeline.json -> sfx/ stems (procedural whoosh/riser/boom/impact on the cuts)
  mix       mix.py: voice + music bed (ducked) + sfx clips + cut stems -> mix.wav at -14 LUFS / -1 dBTP
  grade     grade.py joined.mkv look.json -> graded.mkv (only when the composition has a look file)
  captions  captions.py -> captions.srt/.vtt/.ass, chapters, description (only when timing json files exist)
  deliver   deliver.py -> NAME_1080p.mp4, NAME_720p.mp4, contact sheet, manifest (sha256), CMX3600 EDL

Usage:
  python -I tools/render_composition.py --composition DIR/composition.json --out DIR/render --name NAME
         [--stages validate,plan,voice,join,sfx,mix,grade,captions,deliver] [--size 1920x1080] [--no-720] [--crf 16] [--title T]
Every stage reads and writes files in --out (or the composition folder), so a single stage can be re-run alone.
"""
import argparse
import json
import shutil
import subprocess as sp
import sys
import time
from pathlib import Path
import wave

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
PY = sys.executable
ALL_STAGES = ['validate', 'plan', 'voice', 'join', 'sfx', 'mix', 'grade', 'captions', 'deliver']


def run(label, cmd, log, **kw):
    t0 = time.time()
    r = sp.run([str(c) for c in cmd], capture_output=True, text=True, encoding='utf-8', errors='replace', **kw)
    wall = round(time.time() - t0, 1)
    tail = (r.stdout + r.stderr).strip().splitlines()[-8:]
    log[label] = {'wall_s': wall, 'exit': r.returncode, 'tail': tail}
    print(f'[{label}] {wall}s exit {r.returncode}  ' + (tail[-1] if tail else ''))
    if r.returncode:
        print('\n'.join(tail))
        raise SystemExit(f'stage {label} failed')
    return tail


def wav_len_s(path):
    try:
        with wave.open(str(path), 'rb') as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return None


def slice_audio(src, dst, in_s, dur_s, sr=48000):
    """Cut [in_s, in_s + dur_s) of src into a 48 kHz stereo PCM wav at dst."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    r = sp.run(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-ss', f'{max(0.0, in_s):.6f}', '-i', str(src),
                '-t', f'{dur_s:.6f}', '-vn', '-ar', str(sr), '-ac', '2', '-c:a', 'pcm_s16le', str(dst)],
               capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'audio slice failed for {src}: {r.stderr[-300:]}')
    return dst


def silent_wav(dst, dur_s, sr=48000):
    dst.parent.mkdir(parents=True, exist_ok=True)
    r = sp.run(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'anullsrc=r={sr}:cl=stereo',
                '-t', f'{dur_s:.6f}', '-c:a', 'pcm_s16le', str(dst)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr[-300:])
    return dst


def delay_wav(path, delay_s):
    """Prepend silence to a wav in place (the mix places every line at its scene start)."""
    tmp = Path(str(path) + '.delay.wav')
    r = sp.run(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-i', str(path), '-af',
                f'adelay={int(round(delay_s * 1000))}:all=1', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s16le', str(tmp)],
               capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'voice delay failed for {path}: {r.stderr[-300:]}')
    tmp.replace(path)
    return path


def prepare_voice(comp, timeline, out, log):
    """-> (voice_dir, silent_path). Copies / trims each included scene's line to OUT/work/voice/<id>.wav."""
    vdir = out / 'work' / 'voice'
    if vdir.exists():
        shutil.rmtree(vdir)
    vdir.mkdir(parents=True, exist_ok=True)
    voice = comp.get('voice') or {}
    files, trims = voice.get('files') or {}, voice.get('trims') or {}
    delays = voice.get('delays') or {}
    scene_ids = [s['id'] for s in timeline['scenes']]
    made = 0
    for sid in scene_ids:
        src = files.get(sid)
        if not src or not Path(src).exists():
            continue
        dst = vdir / f'{sid}.wav'
        trim = trims.get(sid)
        if trim and (float(trim.get('in_s', 0)) > 0.001 or float(trim.get('dur_s', 0)) > 0):
            slice_audio(src, dst, float(trim.get('in_s', 0)), float(trim.get('dur_s') or 0))
        else:
            shutil.copyfile(src, dst)
        delay = float(delays.get(sid, 0) or 0)
        if delay > 0.0005:
            delay_wav(dst, delay)
        tj = Path(src).with_suffix('.timing.json')
        if tj.exists():
            shutil.copyfile(tj, vdir / f'{sid}.timing.json')
        made += 1
    log['voice_prep'] = {'files': made, 'dir': str(vdir)}
    silent = None
    if not made:
        silent = silent_wav(out / 'work' / 'voice_silent.wav', float(timeline['total_s']))
    return vdir, silent


def build_mix_audio(comp, out, total_s):
    """-> (music_args, sfx_arg). A single whole-length music clip becomes mix.py --music (ducked, looped);
    every other music/sfx clip is sliced to its trim and passed as a timed --sfx item with its own gain."""
    music = list(comp.get('music_clips') or [])
    sfx = list(comp.get('sfx_clips') or [])
    adir = out / 'work' / 'audio'
    music_args, items, n = [], [], 0
    if (len(music) == 1 and float(music[0].get('start_s', 0)) <= 0.02 and float(music[0].get('in_s', 0)) <= 0.02
            and float(music[0].get('dur_s', 0)) >= total_s - 0.05 and Path(music[0].get('path') or '').exists()):
        m = music.pop()
        music_args = ['--music', m['path'], '--music_db', f"{float(m.get('gain_db', -20.0)):g}"]
    for c in music + sfx:
        src = c.get('path')
        if not src or not Path(src).exists():
            continue
        n += 1
        dst = slice_audio(src, adir / f'clip{n:03d}_{Path(src).stem}.wav', float(c.get('in_s', 0)),
                          max(0.01, float(c.get('dur_s') or 1.0)))
        items.append(f"{max(0.0, float(c.get('start_s', 0))):.3f}:{dst.as_posix()}@{float(c.get('gain_db', 0.0)):g}")
    return music_args, ','.join(items)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--composition', required=True); ap.add_argument('--out', required=True); ap.add_argument('--name')
    ap.add_argument('--stages', default=''); ap.add_argument('--size', default=''); ap.add_argument('--no-720', action='store_true')
    ap.add_argument('--crf', type=int, default=16); ap.add_argument('--title', default='')
    a = ap.parse_args()
    comp_path = Path(a.composition).resolve(); comp_dir = comp_path.parent
    comp = json.loads(comp_path.read_text(encoding='utf-8'))
    name = a.name or comp.get('name') or 'video'
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    scenes_path = comp_dir / comp.get('scenes_file', f'{name}.scenes.v1.json')
    clips_path = comp_dir / comp.get('clips_file', 'clips.json')
    prof = comp.get('profile') or {}
    size = a.size or f"{int(prof.get('width', 1920))}x{int(prof.get('height', 1080))}"
    tl_path = out / 'timeline.json'
    stages = [s.strip() for s in (a.stages.split(',') if a.stages else ALL_STAGES) if s.strip()]
    log = {'name': name, 'composition': comp_path.as_posix(), 'out': out.as_posix(), 'size': size, 'stages': {}}
    if not scenes_path.exists() or not clips_path.exists():
        raise SystemExit(f'missing {scenes_path.name} or {clips_path.name} next to {comp_path.name}')
    for st in stages:
        if st == 'validate':
            run('validate', [PY, '-I', str(HERE / 'validate_scenes.py'), str(scenes_path)], log['stages'], cwd=STUDIO)
        elif st == 'plan':
            run('plan', [PY, '-I', str(HERE / 'plan_timeline.py'), str(scenes_path), '--clips', str(clips_path),
                         '--out', str(tl_path), '--fps', str(int(comp.get('fps') or 30))], log['stages'], cwd=STUDIO)
        elif st == 'voice':
            if not tl_path.exists():
                raise SystemExit('timeline.json is missing: run the plan stage first')
            t0 = time.time()
            vdir, _silent = prepare_voice(comp, json.loads(tl_path.read_text(encoding='utf-8')), out, log)
            nv = log['voice_prep']['files']
            log['stages']['voice'] = {'wall_s': round(time.time() - t0, 1), 'exit': 0,
                                      'tail': [f'{nv} voice file(s) -> {vdir}']}
            print(f'[voice] {log["stages"]["voice"]["wall_s"]}s  {nv} voice file(s) -> {vdir}')
        elif st == 'join':
            if not tl_path.exists():
                raise SystemExit('timeline.json is missing: run the plan stage first')
            run('join', [PY, '-I', str(HERE / 'join.py'), str(tl_path), '--out', str(out / 'joined.mkv'), '--size', size,
                         '--workdir', str(out / 'work' / 'join')], log['stages'], cwd=STUDIO)
        elif st == 'sfx':
            if not tl_path.exists():
                raise SystemExit('timeline.json is missing: run the plan stage first')
            run('sfx', [PY, '-I', str(HERE / 'sfx_cuts.py'), str(tl_path), '--out', str(out / 'sfx')], log['stages'], cwd=STUDIO)
        elif st == 'mix':
            if not tl_path.exists():
                raise SystemExit('timeline.json is missing: run the plan stage first')
            tl = json.loads(tl_path.read_text(encoding='utf-8'))
            vdir, silent = prepare_voice(comp, tl, out, log)
            cmd = [PY, '-I', str(HERE / 'mix.py'), '--out', str(out / 'mix.wav'), '--report', str(out / 'mix.report.json')]
            if silent:
                cmd += ['--voice', str(silent), '--dur', str(tl['total_s'])]
            else:
                cmd += ['--timeline', str(tl_path), '--voice-dir', str(vdir)]
            music_args, sfx_arg = build_mix_audio(comp, out, float(tl['total_s']))
            cmd += music_args
            if sfx_arg:
                cmd += ['--sfx_db', '0', '--sfx', sfx_arg]
            stems = sorted((out / 'sfx').glob('sfx_*.wav')) if (out / 'sfx').is_dir() else []
            if stems:
                cmd += ['--stems', ','.join(str(s) for s in stems)]
            run('mix', cmd, log['stages'], cwd=STUDIO)
        elif st == 'grade':
            look = comp.get('look')
            if look and Path(look).exists():
                run('grade', [PY, '-I', str(HERE / 'grade.py'), str(out / 'joined.mkv'), str(look), str(out / 'graded.mkv'),
                              '--lossless'], log['stages'], cwd=STUDIO)
            else:
                print('[grade] no look file in the composition: joined.mkv is the master')
        elif st == 'captions':
            vdir = out / 'work' / 'voice'
            if vdir.is_dir() and any(vdir.glob('*.timing.json')) and tl_path.exists():
                run('captions', [PY, '-I', str(HERE / 'captions.py'), '--timeline', str(tl_path), '--timing-dir', str(vdir),
                                 '--out', str(out), '--scenes', str(scenes_path), '--title', a.title or name],
                    log['stages'], cwd=STUDIO)
            else:
                print('[captions] no voice timing json files: captions skipped')
        elif st == 'deliver':
            master = out / 'graded.mkv' if (out / 'graded.mkv').exists() else out / 'joined.mkv'
            if not master.exists() or not (out / 'mix.wav').exists():
                raise SystemExit('deliver needs joined.mkv/graded.mkv and mix.wav: run the join and mix stages first')
            cmd = [PY, '-I', str(HERE / 'deliver.py'), '--video', str(master), '--audio', str(out / 'mix.wav'),
                   '--timeline', str(tl_path), '--out-dir', str(out), '--name', name, '--crf', str(a.crf),
                   '--scenes', str(scenes_path), '--title', a.title or name]
            if (out / 'captions.ass').exists():
                cmd += ['--ass', str(out / 'captions.ass')]
            if a.no_720:
                cmd += ['--no-720']
            run('deliver', cmd, log['stages'], cwd=STUDIO)
        else:
            raise SystemExit(f'unknown stage {st!r}: choose from {", ".join(ALL_STAGES)}')
        (out / 'render.report.json').write_text(json.dumps(log, indent=1), encoding='utf-8')

    log['wall_s'] = round(sum(v.get('wall_s', 0) for v in log['stages'].values()), 1)
    (out / 'render.report.json').write_text(json.dumps(log, indent=1), encoding='utf-8')
    print(f'composition render done: stages {", ".join(stages) or "-"} in {log["wall_s"]} s -> {out}')


if __name__ == '__main__':
    main()