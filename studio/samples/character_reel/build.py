"""Stage commands for the character reel job (samples/character_reel/job.json; run through tools/pipeline.py).

  python -I samples/character_reel/build.py models OUT     copy the owner's GLB models into OUT/models
  python -I samples/character_reel/build.py clips OUT [--preview]   write shots JSON + render the 6 Godot shots
  python -I samples/character_reel/build.py scenes OUT     write character_reel.scenes.v1.json + clips.json
  python -I samples/character_reel/build.py mix OUT        voice + sfx stems -> mix.wav (via tools/mix.py)
  python -I samples/character_reel/build.py verify OUT     probe the delivered mp4 -> verify.json
"""
import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
TOOLS = STUDIO / 'tools'
sys.path.insert(0, str(TOOLS))
from paths import P  # noqa: E402

CHAR = Path(P('CHARACTER_TEST_DIR', 'D:/tins-lms/video-sample/character-test'))   # the owner's sheet3d GLBs
SAMPLES = Path(P('STUDIO_OUT')) / 'samples'
FPS = 30
FRAMES = 180            # 6 s per scene
LOOK = 'pretty'
RENDERER = 'forward_plus'
NAME = 'character_reel'


def sh(cmd, timeout=1800):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def probe_s(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
                       capture_output=True, text=True)
    return round(float(r.stdout.strip()), 3)


def orbit(radius, z, target, lens, n=13):
    # the sheet3d characters face +X (Blender coords), so angle 0 puts the camera at +X (a front view)
    keys = []
    for i in range(n):
        f = 1 + i * FRAMES // (n - 1)
        a = 2 * math.pi * i / (n - 1)
        keys.append([f, [round(radius * math.cos(a), 3), round(radius * math.sin(a), 3), z], target, lens])
    return keys


def shot_defs():
    return {
        'girl': [
            dict(id='girl_front', frames=FRAMES, fps=FPS, still=False, cam=[
                [1, [5.4, 0, 1.05], [0, 0, 0.82], 42],
                [FRAMES + 1, [4.2, 0, 1.00], [0, 0, 0.85], 48]]),
            dict(id='girl_orbit', frames=FRAMES, fps=FPS, still=False, cam_interp='hermite',
                 cam=orbit(4.2, 1.15, [0, 0, 0.82], 45)),
            dict(id='girl_close', frames=FRAMES, fps=FPS, still=False, cam=[
                [1, [1.10, 0.42, 1.46], [0, 0, 1.45], 62],
                [FRAMES + 1, [1.06, -0.38, 1.46], [0, 0, 1.45], 62]]),
            dict(id='girl_low', frames=FRAMES, fps=FPS, still=False, cam=[
                [1, [3.3, -2.7, 0.42], [0, 0, 0.82], 35],
                [FRAMES + 1, [3.7, -0.9, 0.68], [0, 0, 0.84], 35]]),
        ],
        'monkey': [
            dict(id='monkey_orbit', frames=FRAMES, fps=FPS, still=False, cam_interp='hermite',
                 cam=orbit(3.2, 0.92, [0, 0, 0.52], 45)),
            dict(id='monkey_front', frames=FRAMES, fps=FPS, still=False, cam=[
                [1, [3.2, 0.25, 0.78], [0, 0, 0.50], 45],
                [FRAMES + 1, [2.5, 0, 0.70], [0, 0, 0.52], 50]]),
        ],
    }


def clip_name(shot_id):
    return f'{shot_id}_{LOOK}_{RENDERER}_beauty.mp4'


def cmd_models(out):
    (out / 'models').mkdir(parents=True, exist_ok=True)
    # the owner's sheet3d export: model.glb / monkey.glb (the round-5 names were model.bin / monkey.bin; accept both)
    for names, dst in ((('model.glb', 'model.bin'), 'girl.glb'), (('monkey.glb', 'monkey.bin'), 'monkey.glb')):
        src = next((n for n in names if (CHAR / n).exists()), None)
        if src is None:
            raise SystemExit(f'no model file in {CHAR}: expected one of {names}')
        s, d = CHAR / src, out / 'models' / dst
        shutil.copy2(s, d)   # keep the source mtime: a re-copy must not mark the downstream stages stale
        print(f'MODEL {src} -> {dst}  {d.stat().st_size / 1e6:.1f} MB  (glTF binary, sha256 ok by copy)')
    return 0


def cmd_clips(out, preview=False):
    clips = out / 'clips'
    clips.mkdir(parents=True, exist_ok=True)
    for model, shots in shot_defs().items():
        spec = {'glb': (out / 'models' / f'{model}.glb').as_posix(), 'shots': shots}
        sp = out / f'{model}_shots.json'
        sp.write_text(json.dumps(spec, indent=1), encoding='utf-8')
        for s in shots:
            cmd = [sys.executable, '-I', STUDIO / 'catalogue/godot/render_shot.py', '--shot', s['id'], '--look', LOOK,
                   '--renderer', RENDERER, '--shots', sp, '--label', f'char-reel-{s["id"]}']
            if preview:
                pdir = out / 'preview'
                pdir.mkdir(exist_ok=True)
                cmd += ['--out', pdir, '--format', 'png', '--from', '45', '--to', '45']
                rc, log = sh(cmd)
                print(f'PREVIEW {s["id"]}: rc={rc} ' + (log.strip().splitlines() or [''])[-1][:130])
            else:
                cmd += ['--out', clips, '--mp4']
                rc, log = sh(cmd)
                last = next((l for l in reversed(log.splitlines()) if l.startswith(('MEASURE', 'RESULT'))), '')
                print(f'CLIP {s["id"]}: rc={rc} {last[:130]}')
                if rc != 0:
                    print(log[-700:])
                    return 1
    return 0


SCENES = [
    dict(id='c01_girl_front', clip='render:girl_front', beat='Opening', dur=6.0,
         transition=dict(type='fade', length_s=0.5),
         vo='One studio, one minute, and every tool handing off to the next.'),
    dict(id='c02_kinetic', clip='sample:s12_m12_kinetic.mp4', in_s=4.0, beat='Titles', dur=6.0,
         transition=dict(type='dissolve', length_s=0.6),
         vo='Titles are drawn in the browser, one frame at a time.'),
    dict(id='c03_girl_orbit', clip='render:girl_orbit', beat='Model', dur=6.0,
         transition=dict(type='slide-left', length_s=0.5),
         vo='A sheet of pictures became this model in about two seconds.'),
    dict(id='c04_manim', clip='sample:s06_m06_manim.mp4', in_s=6.0, beat='Maths', dur=6.0,
         transition=dict(type='wipe-up', length_s=0.5),
         vo='Maths and diagrams come from another engine entirely.'),
    dict(id='c05_monkey_orbit', clip='render:monkey_orbit', beat='Character', dur=6.0,
         transition=dict(type='luma', length_s=0.5),
         vo='A second character, a cartoon monkey, nearly a million triangles.'),
    dict(id='c06_lottie', clip='sample:s11_m11_lottie.mp4', in_s=3.0, beat='Vectors', dur=6.0,
         transition=dict(type='flash', length_s=0.4, color='#FFFFFF'),
         vo='Vector motion is exported as Lottie, then played and captured.'),
    dict(id='c07_girl_close', clip='render:girl_close', beat='Close-up', dur=6.0,
         transition=dict(type='whip', length_s=0.4, direction='right'),
         vo='Godot renders every shot with one look, frame by frame.'),
    dict(id='c08_animejs', clip='sample:s07_m07_animejs.mp4', in_s=4.0, beat='Pages', dur=6.0,
         transition=dict(type='zoomblur', length_s=0.5),
         vo='Pages become clips. Clips become a timeline.'),
    dict(id='c09_monkey_front', clip='render:monkey_front', beat='Sound', dur=6.0,
         transition=dict(type='dip', length_s=0.5, color='#F59E0B'),
         vo='Voice, cut sounds and captions all come from the script.'),
    dict(id='c10_girl_low', clip='render:girl_low', beat='Final pass', dur=6.0,
         transition=dict(type='fadeblack', length_s=1.0),
         vo='One plan, one finish. The whole lab in a single pass.'),
]


def resolve_clip(out, token):
    kind, name = token.split(':', 1)
    return out / 'clips' / clip_name(name) if kind == 'render' else SAMPLES / name


def cmd_scenes(out):
    scenes, clips = [], {}
    for i, s in enumerate(SCENES):
        path = resolve_clip(out, s['clip'])
        if not path.exists():
            print(f'MISSING clip for {s["id"]}: {path}')
            return 1
        media = probe_s(path)
        in_s = float(s.get('in_s', 0.0))
        sc = dict(id=s['id'], beat=s['beat'], duration_s=s['dur'], transition=s['transition'], vo=s['vo'],
                  vo_lead_s=0.0 if i == 0 else 0.35, vo_trail_s=0.3)
        scenes.append(sc)
        clips[s['id']] = dict(path=path.as_posix(), in_s=in_s, dur_s=s['dur'], media_dur_s=media)
    doc = dict(format='scenes.v1', episode='Character reel: one minute through the studio', fps=FPS, scenes=scenes)
    (out / f'{NAME}.scenes.v1.json').write_text(json.dumps(doc, indent=1), encoding='utf-8')
    (out / 'clips.json').write_text(json.dumps(clips, indent=1), encoding='utf-8')
    print(f'SCENES {len(scenes)} scenes, {sum(s["dur"] for s in SCENES):.0f} s, clips: '
          f'{sum(1 for s in SCENES if s["clip"].startswith("render:"))} Godot + '
          f'{sum(1 for s in SCENES if s["clip"].startswith("sample:"))} samples')
    return 0


def cmd_mix(out):
    stems = sorted((out / 'sfx').glob('sfx_*.wav'))
    cmd = [sys.executable, '-I', TOOLS / 'mix.py', '--timeline', out / 'timeline.json', '--voice-dir', out / 'voice',
           '--stems', ','.join(p.as_posix() for p in stems), '--out', out / 'mix.wav', '--report', out / 'mix.report.json']
    rc, log = sh(cmd)
    print((log.strip().splitlines() or [''])[-1][:220])
    if rc != 0:
        print(log[-900:])
    return rc


def cmd_verify(out):
    tl = json.loads((out / 'timeline.json').read_text(encoding='utf-8'))
    mp4 = out / f'{NAME}_1080p.mp4'
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(mp4)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print('VERIFY FAILED: cannot probe', mp4, r.stderr[-300:])
        return 1
    probe = json.loads(r.stdout)
    v = next((s for s in probe.get('streams', []) if s.get('codec_type') == 'video'), None)
    a = next((s for s in probe.get('streams', []) if s.get('codec_type') == 'audio'), None)
    dur = float(probe['format']['duration'])
    mixr = json.loads((out / 'mix.report.json').read_text(encoding='utf-8'))
    checks = {
        'duration_matches_timeline': abs(dur - tl['total_s']) <= 0.25,
        'video_1920x1080': bool(v) and v.get('width') == 1920 and v.get('height') == 1080,
        'audio_stream': bool(a),
        'mix_loudness_ok': bool(mixr.get('ok')),
        'captions_files': all((out / f).exists() for f in
                              ('captions.srt', 'captions.vtt', 'captions.ass', 'chapters.txt', 'description.txt')),
        'deliver_files': all((out / f).exists() for f in
                             (f'{NAME}_1080p.mp4', f'{NAME}_720p.mp4', f'{NAME}.manifest.json', f'{NAME}.edl',
                              f'{NAME}_sheet.jpg')),
    }
    res = dict(ok=all(checks.values()), checks=checks, duration_s=dur, timeline_s=tl['total_s'],
               width=(v or {}).get('width'), height=(v or {}).get('height'),
               integrated_lufs=mixr.get('integrated_lufs'), true_peak_dbtp=mixr.get('true_peak_dbtp'))
    (out / 'verify.json').write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8')
    print('VERIFY', 'OK' if res['ok'] else 'FAILED', json.dumps(checks))
    return 0 if res['ok'] else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('stage', choices=['models', 'clips', 'scenes', 'mix', 'verify'])
    ap.add_argument('out')
    ap.add_argument('--preview', action='store_true')
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.stage == 'models':
        return cmd_models(out)
    if a.stage == 'clips':
        return cmd_clips(out, a.preview)
    if a.stage == 'scenes':
        return cmd_scenes(out)
    if a.stage == 'mix':
        return cmd_mix(out)
    return cmd_verify(out)


if __name__ == '__main__':
    sys.exit(main())

