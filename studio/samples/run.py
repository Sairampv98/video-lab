"""Phase-2 sample runner: one command remakes one finished sample, stage by stage.

    python -I samples/run.py s07                       # every stage: audio, render, encode, sheet
    python -I samples/run.py s07 --stages render,encode
    python -I samples/run.py s01 --stages render --steps natron-0     # one render step (long renders run chunk by chunk)
    python -I samples/run.py list                      # the samples and what is done

Stages (each is a plain command that reads and writes files; heavy ones run through tools/measure.py):
  audio   timeline.json (voice placed, word times, events), voice.wav, music bed, SFX, mix.wav at -14 LUFS / -1 dBTP
  render  the method's own commands from samples.json ("render"), silent video or frames in WORK
  encode  video + mix.wav -> $STUDIO_OUT/samples/<slug>.mp4 (1920x1080, 30 fps) and <slug>_720p.mp4
  sheet   contact sheet, one frame every 2 s -> samples/<slug>/sheet.jpg (look at it before calling it done)
Stage times and peak RAM go to samples/<slug>/stats.json (used by samples/make_index.py).

Anchors (samples.json "events", "sfx", "music"): a number (seconds), "w:word" (first spoken word that matches),
"w:word#2" (second match), "w:word@e01-02" (inside that scene), "s:3" (sentence 3 starts; sentences counted over the
whole sample), "se:3" (sentence 3 ends), "ev:name" (another event), "end" (sample end); any of them may end in +0.4 or -0.4.
"""
import json, math, os, re, shutil, subprocess as sp, sys, time
from pathlib import Path
import numpy as np, soundfile as sf

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P  # noqa: E402

PY = sys.executable
OUT = Path(P('STUDIO_OUT')) / 'samples'
AUDIO = OUT / 'audio'
SPEC = json.loads((HERE / 'samples.json').read_text(encoding='utf-8'))
SR = 48000


def sample(sid):
    for s in SPEC['samples']:
        if s['id'] == sid:
            return s
    sys.exit(f'no sample {sid}')


def work(s):
    d = OUT / 'work' / s['id']; d.mkdir(parents=True, exist_ok=True); return d


def home(s):
    d = HERE / s['slug']; d.mkdir(parents=True, exist_ok=True); return d


def measured(label, cmd, frames=0, note='', min_free=3.0, cwd=None):
    """Run cmd through measure.py; return (exit, record dict)."""
    m = [PY, '-I', str(STUDIO / 'tools/measure.py'), '--label', label, '--frames', str(frames), '--note', note,
         '--min-free-gb', str(min_free), '--'] + [str(c) for c in cmd]
    r = sp.run(m, cwd=cwd or STUDIO, capture_output=True, text=True, encoding='utf-8', errors='replace')
    log = r.stdout + r.stderr
    keep = [l for l in log.splitlines() if re.search(r'MEASURE|RESULT|rror|not ready|Only .* GB free|NATRON|SAVED|RENDERED|frames at', l)]
    print('\n'.join(keep[-25:]))
    rec = {}
    mm = re.findall(r'MEASURE (\{.*\})', log)
    if mm:
        rec = json.loads(mm[-1])
    return r.returncode, rec, log


def stat(s, stage, rec, extra=None):
    f = home(s) / 'stats.json'
    st = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    cur = st.get(stage, {'wall_s': 0, 'peak_tree_ram_mb': 0})
    if extra and extra.get('accumulate'):
        cur = {'wall_s': round(cur['wall_s'] + rec.get('wall_s', 0), 1), 'peak_tree_ram_mb': max(cur['peak_tree_ram_mb'], rec.get('peak_tree_ram_mb', 0))}
    else:
        cur = {'wall_s': rec.get('wall_s', 0), 'peak_tree_ram_mb': rec.get('peak_tree_ram_mb', 0)}
    if extra:
        cur.update({k: v for k, v in extra.items() if k != 'accumulate'})
    st[stage] = cur
    f.write_text(json.dumps(st, indent=1), encoding='utf-8')


# ------------------------------------------------------------------ timeline
def norm(w):
    return re.sub(r'[^\w]', '', w.lower())


class TL:
    def __init__(self, s):
        self.s = s
        self.words, self.sentences, self.scenes = [], [], []
        vdir = AUDIO / f"voice_{s.get('voice', SPEC['voice'])}"
        t = float(s.get('lead', 0.6))
        si = 0
        for sc in s['scenes']:
            t += float(sc.get('gap', 0))
            tj = json.loads((vdir / f"{sc['id']}.timing.json").read_text())
            sents = tj['sentences']
            first = int(sc.get('from_sentence', 0)); last = int(sc.get('to_sentence', len(sents) - 1))
            sents = sents[first:last + 1]
            base = t - sents[0]['start'] + 0.05            # scene audio starts right at its first kept sentence
            for k, x in enumerate(sents):
                self.sentences.append({'scene': sc['id'], 'i': si, 'text': x['text'], 'start': round(base + x['start'], 3), 'end': round(base + x['end'], 3)})
                for w in x.get('words', []):
                    self.words.append({'w': w['w'], 'start': round(base + w['start'], 3), 'end': round(base + w['end'], 3), 'scene': sc['id'], 's': si})
                si += 1
            end = base + sents[-1]['end']
            self.scenes.append({'id': sc['id'], 'offset': round(t, 3), 'end': round(end, 3), 'src_from': round(sents[0]['start'] - 0.05, 3),
                                'src_to': round(sents[-1]['end'] + 0.12, 3), 'wav': str(vdir / f"{sc['id']}.wav")})
            t = end + float(sc.get('hold', 0.35))
        self.duration = round(max(t, float(s.get('min_duration', 0))) + float(s.get('tail', 1.2)), 3)
        if s.get('duration'):
            self.duration = float(s['duration'])
        self.frames = int(round(self.duration * SPEC['fps']))
        self.duration = self.frames / SPEC['fps']
        self.events = {}
        for k, v in s.get('events', {}).items():
            self.events[k] = round(self.at(v), 3)

    def at(self, a):
        if isinstance(a, (int, float)):
            return float(a)
        m = re.match(r'^(.*?)([+-]\d*\.\d+)?$', a.strip())     # offsets need a decimal point: +0.4, -2.0
        body, off = m.group(1), float(m.group(2) or 0)
        if body == 'end':
            return self.duration + off
        if body.startswith('ev:'):
            return self.events[body[3:]] + off
        if body.startswith(('s:', 'se:')):
            i = int(body.split(':')[1])
            x = self.sentences[i]
            return (x['start'] if body.startswith('s:') else x['end']) + off
        if body.startswith('w:'):
            mm = re.match(r'w:([^#@]+)(?:#(\d+))?(?:@(.+))?', body)
            want, n, scene = norm(mm.group(1)), int(mm.group(2) or 1), mm.group(3)
            hits = [w for w in self.words if norm(w['w']) == want and (scene is None or w['scene'] == scene)]
            if len(hits) < n:
                raise SystemExit(f'anchor {a}: word not found')
            return hits[n - 1]['start'] + off
        return float(body) + off

    def json(self):
        sfx = []
        for x in self.s.get('sfx', []):
            sfx.append({'name': x['name'], 't': round(self.at(x['at']), 3), 'db': x.get('db', 0)})
        music = [{'cue': m['cue'], 'from': round(self.at(m.get('from', 0)), 3), 'to': round(self.at(m.get('to', 'end')), 3)} for m in self.s['music']]
        return {'sid': self.s['id'], 'slug': self.s['slug'], 'fps': SPEC['fps'], 'duration': self.duration, 'frames': self.frames,
                'scenes': self.scenes, 'sentences': self.sentences, 'words': self.words, 'events': self.events, 'sfx': sfx, 'music': music,
                'params': self.s.get('params', {})}


def read_wav(path, sr=SR):
    a, r = sf.read(path, dtype='float32', always_2d=True)
    if r != sr:                                       # linear resample is fine for speech/music beds at these rates
        n = int(round(len(a) * sr / r))
        x = np.linspace(0, len(a) - 1, n)
        a = np.stack([np.interp(x, np.arange(len(a)), a[:, c]) for c in range(a.shape[1])], 1).astype(np.float32)
    if a.shape[1] == 1:
        a = np.repeat(a, 2, 1)
    return a


def ramp(n, up=True):
    r = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n))      # equal-power-ish raised cosine
    return (r if up else r[::-1]).astype(np.float32)[:, None]


def loop_to(a, n, xf):
    """Repeat music `a` to n samples, crossfading xf samples at each seam."""
    out = a.copy()
    while len(out) < n:
        k = min(xf, len(a) // 3, len(out))
        head = a[:k] * ramp(k, True); tail = out[-k:] * ramp(k, False)
        out = np.concatenate([out[:-k], tail + head, a[k:]])
    return out[:n]


def stage_audio(s):
    tl = TL(s); tj = tl.json(); w = work(s)
    (home(s) / 'timeline.json').write_text(json.dumps(tj, indent=1), encoding='utf-8')
    (w / 'timeline.json').write_text(json.dumps(tj, indent=1), encoding='utf-8')
    n = int(round(tl.duration * SR))
    # voice track: each scene's kept sentences at its offset
    voice = np.zeros((n, 2), np.float32)
    for sc in tl.scenes:
        a = read_wav(sc['wav'])
        a = a[int(sc['src_from'] * SR):int(sc['src_to'] * SR)].copy()
        k = min(len(a), int(0.04 * SR)); a[-k:] *= ramp(k, False)
        o = int(sc['offset'] * SR); a = a[:max(0, n - o)]
        voice[o:o + len(a)] += a
    sf.write(w / 'voice.wav', voice, SR)
    no_music = os.environ.get('VL_NO_MUSIC') == '1'       # a machine without the Stable Audio models: narration (+ any SFX found) only
    if not no_music and not all((AUDIO / 'music' / f"{m['cue']}.wav").exists() for m in tj['music']):
        print(f"timeline {tl.duration:.2f}s {tl.frames} frames (music not made yet: mix skipped; VL_NO_MUSIC=1 mixes narration only); "
              f"events {tj['events']}")
        return
    # music bed: cues looped to their segment, 1.5 s crossfade between cues, fade in and out
    bed = np.zeros((n, 2), np.float32)
    xf = int(1.5 * SR)
    for i, m in enumerate([] if no_music else tj['music']):
        a = read_wav(AUDIO / 'music' / f"{m['cue']}.wav")
        a = a[int(0.6 * SR):]                          # skip the generator's own 0.5 s fade-in
        s0 = max(0, int(m['from'] * SR) - (xf // 2 if i else 0)); s1 = min(n, int(m['to'] * SR) + (xf // 2 if i < len(tj['music']) - 1 else 0))
        seg = loop_to(a, s1 - s0, int(2.0 * SR))
        fi = xf if i else int(float(s.get('music_fade_in', 0.6)) * SR)
        fo = xf if i < len(tj['music']) - 1 else int(float(s.get('music_fade_out', 1.8)) * SR)
        fi, fo = min(fi, len(seg) // 2), min(fo, len(seg) // 2)
        if fi: seg[:fi] *= ramp(fi, True)
        if fo: seg[-fo:] *= ramp(fo, False)
        bed[s0:s1] += seg
    sf.write(w / 'music.wav', bed, SR)
    sfx_arg = ','.join(f"{x['t']:.3f}:{(AUDIO / 'sfx' / (x['name'] + '.wav')).as_posix()}" + (f"@{x['db']}" if x.get('db') else '')
                       for x in tj['sfx'] if x['t'] < tl.duration - 0.2
                       and (not no_music or (AUDIO / 'sfx' / (x['name'] + '.wav')).exists()))
    cmd = [PY, '-I', str(STUDIO / 'tools/mix.py'), '--voice', w / 'voice.wav', '--music', w / 'music.wav', '--out', w / 'mix.wav',
           '--music_db', str(s.get('music_db', -17)), '--sfx_db', str(s.get('sfx_db', -10))]
    if sfx_arg:
        cmd += ['--sfx', sfx_arg]
    code, rec, log = measured(f"{s['id']}-mix", cmd, note='voice+music+sfx loudnorm')
    if code:
        sys.exit('mix failed')
    m = re.search(r'integrated (\S+) LUFS, true peak (\S+)', log)
    stat(s, 'audio', rec, {'lufs': m.group(1) if m else '', 'true_peak': m.group(2) if m else '', 'duration': tl.duration,
                           **({'music': 'none (VL_NO_MUSIC=1)'} if no_music else {})})
    print(f"timeline {tl.duration:.2f}s {tl.frames} frames; events {tj['events']}")


# ------------------------------------------------------------------ render / encode / sheet
def fill(x, s, tj):
    w = work(s)
    return (str(x).replace('{PY}', PY).replace('{WORK}', w.as_posix()).replace('{HOME}', home(s).as_posix())
            .replace('{STUDIO}', STUDIO.as_posix()).replace('{DUR}', f"{tj['duration']:.4f}").replace('{FRAMES}', str(tj['frames']))
            .replace('{SID}', s['id']).replace('{SLUG}', s['slug']).replace('{OUT}', OUT.as_posix()).replace('{GODOT}', P('GODOT'))
            .replace('{NODE}', 'node').replace('{NPX}', 'npx.cmd' if os.name == 'nt' else 'npx')
            .replace('{MANIM_PY}', P('MANIM_PY', 'D:/video-studio-out/venvs/manim/Scripts/python.exe'))
            .replace('{BLENDER}', P('BLENDER')))


def stage_render(s):
    tj = json.loads((work(s) / 'timeline.json').read_text(encoding='utf-8'))
    only = sys.argv[sys.argv.index('--steps') + 1].split(',') if '--steps' in sys.argv else None
    for k, step in enumerate(s.get('render', [])):
        if only and step.get('name', str(k)) not in only:
            continue
        cmd = [fill(c, s, tj) for c in step['cmd']]
        label = f"{s['id']}-render-{step.get('name', k)}"
        frames = tj['frames'] if step.get('frames', True) else 0
        code, rec, log = measured(label, cmd, frames=frames, note=step.get('note', ''), min_free=step.get('min_free', 3.0))
        if code:
            print(log[-3000:]); sys.exit(f'{label} failed')
        stat(s, 'render:' + step.get('name', str(k)), rec)


def final_paths(s):
    return OUT / f"{s['slug']}.mp4", OUT / f"{s['slug']}_720p.mp4"


def stage_encode(s):
    tj = json.loads((work(s) / 'timeline.json').read_text(encoding='utf-8'))
    w = work(s); full, small = final_paths(s)
    src = fill(s.get('video', '{WORK}/video.mp4'), s, tj)
    vin = ['-framerate', '30', '-start_number', str(s.get('start_number', 0)), '-i', src] if '%' in src else ['-i', src]
    vf = s.get('vf', 'scale=1920:1080:flags=lanczos,fps=30,format=yuv420p')
    t0 = time.time()
    cmd = ['ffmpeg', '-v', 'error', '-y', *vin, '-i', str(w / 'mix.wav'), '-map', '0:v', '-map', '1:a', '-vf', vf,
           '-t', f"{tj['duration']:.4f}", '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-threads', '4', '-pix_fmt', 'yuv420p',
           '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000',
           '-movflags', '+faststart', str(full)]
    code, rec, _ = measured(f"{s['id']}-encode", cmd, frames=tj['frames'], note='x264 crf17 slow + aac')
    if code:
        sys.exit('encode failed')
    sp.run(['ffmpeg', '-v', 'error', '-y', '-i', str(full), '-vf', 'scale=1280:720:flags=lanczos', '-c:v', 'libx264', '-preset', 'medium',
            '-crf', '22', '-threads', '4', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', str(small)], check=True)
    probe = sp.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames', '-show_entries', 'stream=nb_read_frames,width,height,r_frame_rate',
                    '-of', 'json', str(full)], capture_output=True, text=True)
    v = json.loads(probe.stdout)['streams'][0]
    stat(s, 'encode', rec, {'frames': int(v['nb_read_frames']), 'size': f"{v['width']}x{v['height']}", 'rate': v['r_frame_rate'],
                            'mb': round(full.stat().st_size / 2**20, 1)})
    print('RESULT', full, v)


def stage_sheet(s):
    full, _ = final_paths(s)
    tj = json.loads((work(s) / 'timeline.json').read_text(encoding='utf-8'))
    n = math.ceil(tj['duration'] / 2)
    cols = 5; rows = math.ceil(n / cols)
    out = home(s) / 'sheet.jpg'
    sp.run(['ffmpeg', '-v', 'error', '-y', '-i', str(full), '-vf',
            f"fps=0.5,scale=480:-1,drawtext=fontfile='{(STUDIO / 'fonts/JetBrainsMono-Regular.ttf').as_posix().replace(':', chr(92) + ':')}':text='%{{pts\\:hms}}':x=8:y=8:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.6,tile={cols}x{rows}:padding=4:color=white",
            '-frames:v', '1', '-q:v', '3', str(out)], check=True)
    print('SHEET', out)


def main():
    if sys.argv[1] == 'list':
        for s in SPEC['samples']:
            st = home(s) / 'stats.json'
            print(s['id'], s['slug'], 'done' if final_paths(s)[0].exists() else '-', st.exists())
        return
    s = sample(sys.argv[1])
    stages = sys.argv[sys.argv.index('--stages') + 1].split(',') if '--stages' in sys.argv else ['audio', 'render', 'encode', 'sheet']
    for st in stages:
        t = time.time()
        {'audio': stage_audio, 'render': stage_render, 'encode': stage_encode, 'sheet': stage_sheet}[st](s)
        print(f'STAGE {st} {time.time() - t:.1f}s')


if __name__ == '__main__':
    main()
