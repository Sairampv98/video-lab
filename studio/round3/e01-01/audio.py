"""e01-01 (round 3) sound: voice placed at 0, music bed C1 cut to the shot, SFX on the spec's events, mixed by tools/mix.py.

    python -I round3/e01-01/audio.py   -> D:/video-studio-out/round3/audio/e01-01_mix.wav (-14 LUFS, -1 dBTP)
Inputs: timeline.json (written by make_spec.py: duration, sfx events, music cue), the Kokoro voice WAV, the Stable Audio
music cue and SFX WAVs (round3/e01-01/music_jobs.json, sfx_jobs.json; tools/sa_batch.py). Music: Powered by Stability AI.
"""
import json, re, subprocess as sp, sys
from pathlib import Path
import numpy as np, soundfile as sf

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
AUD = Path('D:/video-studio-out/round3/audio')
tl = json.loads((HERE / 'timeline.json').read_text(encoding='utf-8'))
SR = 48000


def read(p):
    a, sr = sf.read(p, dtype='float32', always_2d=True)
    if a.shape[1] == 1:
        a = np.repeat(a, 2, 1)
    if sr != SR:                                     # linear resample: fine for speech and a music bed
        t = np.arange(int(len(a) * SR / sr)) * sr / SR
        a = np.stack([np.interp(t, np.arange(len(a)), a[:, c]) for c in range(2)], 1).astype(np.float32)
    return a


n = int(round(tl['duration'] * SR))
voice = np.zeros((n, 2), np.float32)
v = read(AUD / 'voice' / 'e01-01.wav')[:n]
voice[:len(v)] = v
sf.write(AUD / 'e01-01_voice_track.wav', voice, SR)
m = read(AUD / 'music' / f"{tl['music'][0]['cue']}.wav")[int(0.6 * SR):]     # skip the generator's own fade-in
bed = np.zeros((n, 2), np.float32)
seg = m[:n]
fi, fo = int(0.6 * SR), int(1.8 * SR)
seg[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
seg[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
bed[:len(seg)] = seg
sf.write(AUD / 'e01-01_music_bed.wav', bed, SR)
sfx = ','.join(f"{x['t']:.3f}:{(AUD / 'sfx' / (x['name'] + '.wav')).as_posix()}" for x in tl['sfx'])
cmd = [sys.executable, '-I', str(STUDIO / 'tools/mix.py'), '--voice', str(AUD / 'e01-01_voice_track.wav'),
       '--music', str(AUD / 'e01-01_music_bed.wav'), '--sfx', sfx, '--out', str(AUD / 'e01-01_mix.wav'),
       '--dur', f"{tl['duration']:.3f}", '--music_db', '-17', '--sfx_db', '-10']
r = sp.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
out = r.stdout + r.stderr
mm = re.search(r'integrated (\S+) LUFS, true peak (\S+)', out)
print(out.strip().splitlines()[-1] if out.strip() else '', '|', f'LUFS {mm.group(1)} TP {mm.group(2)}' if mm else '')
sys.exit(r.returncode)
