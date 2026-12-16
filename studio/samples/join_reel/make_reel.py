"""Transition reel: every transition type of scene format v1, between real clips of the studio, through the whole join-and-finish chain.

  python -I samples/join_reel/make_reel.py [--stage NAME ...] [--out D:/video-studio-out/join] [--clip-s 2.8] [--skip-existing]

Stages (each is the real CLI of the stage script, run as a subprocess, and timed):
  scenes    reel.scenes.v1.json + clips.json from the phase-2 samples and the round-3 high-poly render; validate_scenes
  plan      plan_timeline.py            -> timeline.json
  join      join.py                     -> joined.mkv (lossless picture master, blends only re-encoded)
  sfx       sfx_cuts.py                 -> sfx_*.wav stems (procedural, 48 kHz)
  voice     voice.py scenes (Kokoro)    -> voice/<id>.wav + .timing.json
  mix       mix.py --timeline           -> mix.wav (-14 LUFS, J cuts, stems)
  grade     grade.py                    -> graded.mkv
  captions  captions.py                 -> captions.ass/srt/vtt, chapters, description
  deliver   deliver.py                  -> transition_reel_1080p.mp4 (+720p), contact sheet, manifest, EDL
No stage is run on the GPU. One heavy job at a time.
"""
import argparse, json, subprocess as sp, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
TOOLS = STUDIO / 'tools'
sys.path.insert(0, str(TOOLS))
import transitions as T   # noqa: E402
from paths import P       # noqa: E402

SAMPLES = Path(P('STUDIO_OUT')) / 'samples'
ROUND3 = Path(P('STUDIO_OUT')) / 'round3' / 'e01-01_highpoly_1080p.mp4'
ORDER = ['cut', 'fade', 'dissolve', 'slide-left', 'slide-right', 'slide-up', 'slide-down', 'wipe-left', 'wipe-right', 'wipe-up', 'wipe-down',
         'fadeblack', 'fadewhite', 'hblur', 'whip', 'zoomblur', 'glitch', 'luma', 'flash', 'dip', 'match']
SAY = {'cut': 'Cut.', 'fade': 'Fade.', 'dissolve': 'Dissolve.', 'slide-left': 'Slide left.', 'slide-right': 'Slide right.', 'slide-up': 'Slide up.',
       'slide-down': 'Slide down.', 'wipe-left': 'Wipe left.', 'wipe-right': 'Wipe right.', 'wipe-up': 'Wipe up.', 'wipe-down': 'Wipe down.',
       'fadeblack': 'Fade to black.', 'fadewhite': 'Fade to white.', 'hblur': 'Horizontal blur.', 'whip': 'Whip pan.', 'zoomblur': 'Zoom blur.',
       'glitch': 'Glitch.', 'luma': 'Luma.', 'flash': 'Flash.', 'dip': 'Dip to colour.', 'match': 'Match cut.'}
CLIPS = ['s01_m02_flagship', 's02_m01_godot', 's03_m03_cppguide', 's04_m04_threejs', 's05_m05_motioncanvas', 's06_m06_manim', 's07_m07_animejs',
         's08_m08_konva', 's09_m09_twojs', 's10_m10_lume', 's11_m11_lottie', 's12_m12_kinetic', 's13_m13_codetrace', 's14_m15_roughjs', 's15_m17_map',
         's16_m16_blender', 's17_m14_gif', 'voice_ab', 'ROUND3', 's01_m02_flagship', 's02_m01_godot', 's04_m04_threejs']


def dur(p):
    return float(sp.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)], capture_output=True, text=True).stdout.strip())


def run(label, cmd, log, **kw):
    t0 = time.time()
    r = sp.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    wall = round(time.time() - t0, 1)
    tail = (r.stdout + r.stderr).strip().splitlines()[-6:]
    log[label] = {'wall_s': wall, 'exit': r.returncode, 'tail': tail}
    print(f'[{label}] {wall}s exit {r.returncode}  ' + (tail[-1] if tail else ''))
    if r.returncode:
        print('\n'.join(tail)); sys.exit(f'stage {label} failed')


def transition_for(ty, blend_s):
    tr = {'type': ty, 'length_s': 0.0 if ty in ('cut', 'match') else blend_s}
    if ty == 'dip': tr['color'] = '#F59E0B'
    if ty == 'flash': tr['color'] = '#FFFFFF'
    if ty == 'whip': tr['direction'] = 'right'
    return tr


def stage_scenes(o, a):
    """Scene i's transition is the join INTO scene i+1 (scene format v1); the last scene's is the outro."""
    scenes, clips, seen = [], {}, {}
    for i, name in enumerate(CLIPS):
        path = ROUND3 if name == 'ROUND3' else SAMPLES / f'{name}.mp4'
        d = dur(path)
        seen[name] = seen.get(name, 0) + 1
        in_s = round(max(1.0, d * (0.30 + 0.25 * (seen[name] - 1))), 1)           # the 2nd/3rd use of a file starts later in it
        in_s = min(in_s, round(d - a.clip_s - 2.0, 1))                                 # keep a 2 s tail handle
        last = i == len(CLIPS) - 1
        ty = None if last else ORDER[i]
        sc = {'id': f'r{i:02d}', 'beat': 'Transition reel' if i == 0 else ORDER[i - 1], 'duration_s': a.clip_s,
              'transition': {'type': 'fadeblack', 'length_s': 1.0} if last else transition_for(ty, a.blend_s),
              'vo': 'Twenty-one joins.' if i == 0 else SAY[ORDER[i - 1]],
              'vo_lead_s': 0.0 if i == 0 else 0.35, 'vo_trail_s': 0.3}
        if ty == 'match': sc['continues_into_next'] = True
        scenes.append(sc)
        clips[sc['id']] = {'path': str(path).replace('\\', '/'), 'in_s': in_s, 'dur_s': a.clip_s, 'media_dur_s': round(d, 3)}
    doc = {'format': 'scenes.v1', 'episode': 'Transition reel: every join in scene format v1', 'fps': 30, 'scenes': scenes}
    (o / 'reel.scenes.v1.json').write_text(json.dumps(doc, indent=1), encoding='utf-8')
    (o / 'clips.json').write_text(json.dumps(clips, indent=1), encoding='utf-8')
    types = [s['transition']['type'] for s in scenes[:-1]]
    assert sorted(types) == sorted(T.TYPES), 'the reel must show every type once'
    print(f'{len(scenes)} scenes, {len(types)} boundaries, every one of the {len(T.TYPES)} types once')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--stage', action='append'); ap.add_argument('--out', default=str(Path(P('STUDIO_OUT')) / 'join'))
    ap.add_argument('--clip-s', dest='clip_s', type=float, default=2.8); ap.add_argument('--blend-s', dest='blend_s', type=float, default=0.6)
    a = ap.parse_args()
    o = Path(a.out); o.mkdir(parents=True, exist_ok=True)
    py = sys.executable
    all_stages = ['scenes', 'plan', 'join', 'sfx', 'voice', 'mix', 'grade', 'captions', 'deliver']
    stages = a.stage or all_stages
    logf = o / 'reel_run.json'
    log = json.loads(logf.read_text(encoding='utf-8')) if logf.exists() else {}
    for st in stages:
        if st == 'scenes':
            t0 = time.time(); stage_scenes(o, a); log['scenes'] = {'wall_s': round(time.time() - t0, 1), 'exit': 0}
            run('validate', [py, '-I', TOOLS / 'validate_scenes.py', o / 'reel.scenes.v1.json'], log)
        elif st == 'plan':
            run('plan', [py, '-I', TOOLS / 'plan_timeline.py', o / 'reel.scenes.v1.json', '--clips', o / 'clips.json', '--out', o / 'timeline.json', '--fps', '30'], log)
        elif st == 'join':
            run('join', [py, '-I', TOOLS / 'join.py', o / 'timeline.json', '--out', o / 'joined.mkv', '--size', '1920x1080', '--workdir', o / 'work'], log)
        elif st == 'sfx':
            run('sfx', [py, '-I', TOOLS / 'sfx_cuts.py', o / 'timeline.json', '--out', o / 'sfx'], log)
        elif st == 'voice':
            run('voice', [py, '-I', TOOLS / 'voice.py', 'scenes', o / 'reel.scenes.v1.json', o / 'voice', '--voice', 'am_michael'], log)
        elif st == 'mix':
            stems = ','.join(str(p) for p in sorted((o / 'sfx').glob('sfx_*.wav')))
            run('mix', [py, '-I', TOOLS / 'mix.py', '--timeline', o / 'timeline.json', '--voice-dir', o / 'voice', '--stems', stems, '--out', o / 'mix.wav',
                        '--report', o / 'mix.report.json'], log)
        elif st == 'grade':
            run('grade', [py, '-I', TOOLS / 'grade.py', o / 'joined.mkv', HERE / 'reel_look.json', o / 'graded.mkv', '--lossless'], log)
        elif st == 'captions':
            tl = json.loads((o / 'timeline.json').read_text(encoding='utf-8'))
            titles = []
            for b in tl['boundaries']:
                tier = T.TYPES[b['type']]['tier']
                how = {'hard': 'hard join, no blend', 'ffmpeg': f'ffmpeg xfade {T.TYPES[b["type"]]["xfade"]}', 'numpy': 'numpy blend'}[tier]
                t0 = b['win_start_f'] / tl['fps'] if not b['hard'] else b['cut_s']
                titles.append({'start': max(0.0, t0 - 0.15), 'end': b['cut_s'] + 1.1, 'text': b['type'].upper(),
                               'sub': f'{how}' + (f', {b["overlap_s"]:.1f} s' if not b['hard'] else '')})
            (o / 'titles.json').write_text(json.dumps(titles, indent=1), encoding='utf-8')
            run('captions', [py, '-I', TOOLS / 'captions.py', '--timeline', o / 'timeline.json', '--timing-dir', o / 'voice', '--out', o, '--scenes', o / 'reel.scenes.v1.json',
                             '--titles', o / 'titles.json', '--title', 'Transition reel'], log)
        elif st == 'deliver':
            comment = (o / 'description.txt').read_text(encoding='utf-8').split('Credits')[-1].strip().replace('\n', ' ')
            run('deliver', [py, '-I', TOOLS / 'deliver.py', '--video', o / 'graded.mkv', '--audio', o / 'mix.wav', '--timeline', o / 'timeline.json', '--out-dir', o,
                            '--name', 'transition_reel', '--ass', o / 'captions.ass', '--scenes', o / 'reel.scenes.v1.json', '--title', 'Transition reel',
                            '--comment', comment], log)
        logf.write_text(json.dumps(log, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
