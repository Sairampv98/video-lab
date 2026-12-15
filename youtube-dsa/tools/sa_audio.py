"""Background music and sound effects with Stable Audio 3 Small (ONNX, runs on the CPU).

Powered by Stability AI. The weights are under the Stability AI Community License (free under US$1M yearly
revenue; commercial use needs a free registration with Stability AI; show "Powered by Stability AI" where the audio
is used). The T5Gemma text encoder also carries the Gemma Terms of Use.

The model folders are the ONNX builds by moonbox-dev (each has pipeline.py next to the graphs):
  music:  stable-audio-3-small-music-ONNX/fp16
  sfx:    stable-audio-3-small-sfx-ONNX/fp16

Usage:
  python tools/sa_audio.py music <music_model_dir> 01            # work/music/music_ep01.wav, as long as the episode
  python tools/sa_audio.py sfx   <sfx_model_dir>                 # work/sfx/*.wav, the small kit edit_video.py uses
  python tools/sa_audio.py try   <model_dir> "<prompt>" 10 out.wav [seed]
"""
import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
KIT = _os.environ.get('DSA_KIT', _os.path.dirname(_HERE))          # the youtube-dsa folder
WORK = _os.environ.get('DSA_WORK', _os.path.join(KIT, 'work'))     # in-between files
import json, sys, time
import numpy as np, soundfile as sf

SR = 44100
MUSIC_PROMPT = ('calm lo-fi instrumental for a study video, soft electric piano chords, warm round bass, '
                'gentle brushed drums, 76 BPM, relaxed and focused, no vocals')
# Episode keys only vary the seed, so each episode gets its own take of the same mood.
EP_SEEDS = {'01': 11, '02': 23, '03': 37}
SFX = {  # name: (prompt, seconds)
    'whoosh': ('soft short whoosh, airy swish for a slide transition, clean, no music', 1.2),
    'pop':    ('soft gentle UI pop, small bubble click, clean, no music', 0.6),
    'click':  ('small soft wooden click, single short tick, no music', 0.5),
    'chime':  ('bright gentle success chime, two soft bell notes rising, no music', 1.8),
}
CLIP = 118.0      # the model makes up to 120 s; take a little less
XFADE = 6.0       # seconds of crossfade between takes
TARGET_RMS_DB = -24.0


def load(model_dir):
    sys.path.insert(0, _os.path.abspath(model_dir))
    from pipeline import StableAudio3
    return StableAudio3(model_dir, providers=['CPUExecutionProvider'])


def rms_db(x):
    return 20 * np.log10(max(1e-9, float(np.sqrt(np.mean(np.square(x))))))


def set_rms(x, db):
    y = x * 10 ** ((db - rms_db(x)) / 20)
    peak = float(np.abs(y).max())
    return y * (0.95 / peak) if peak > 0.95 else y


def fade(x, fin, fout):
    n_in, n_out = int(fin * SR), int(fout * SR)
    if n_in: x[:n_in] *= np.linspace(0, 1, n_in)[:, None]
    if n_out: x[-n_out:] *= np.linspace(1, 0, n_out)[:, None]
    return x


def music(model_dir, ep):
    T = json.load(open(f'{WORK}/audio/timing_ep{ep}.json'))
    total = T['duration'] + 2.5 + 1.0                   # edit_video.py runs 2.5 s past the voice
    takes = max(1, int(np.ceil((total - XFADE) / (CLIP - XFADE))))
    sa = load(model_dir); seed = EP_SEEDS.get(ep, 1)
    out = None; n_x = int(XFADE * SR)
    for k in range(takes):
        t0 = time.time()
        a = sa.generate(MUSIC_PROMPT, CLIP, seed=seed + k)
        print(f'take {k + 1}/{takes}: {CLIP:.0f} s of music in {time.time() - t0:.0f} s', flush=True)
        a = set_rms(a, TARGET_RMS_DB)
        if out is None:
            out = a
        else:  # equal-power crossfade into the next take
            w = np.sin(np.linspace(0, np.pi / 2, n_x))[:, None]
            out[-n_x:] = out[-n_x:] * w[::-1] + a[:n_x] * w
            out = np.concatenate([out, a[n_x:]])
    out = fade(out[:int(total * SR)].copy(), 3.0, 3.0)
    path = f'{WORK}/music/music_ep{ep}.wav'; _os.makedirs(_os.path.dirname(path), exist_ok=True)
    sf.write(path, set_rms(out, TARGET_RMS_DB), SR)
    print('wrote', path, round(len(out) / SR, 1), 's')


def cut_event(a, keep, floor_db=-30.0, tail_db=-42.0):
    """The model is weak at very short lengths, so effects are made 5 s long and the sound itself is cut out:
    from the first 10 ms frame within 30 dB of the loudest, for `keep` seconds or until it fades away."""
    hop = int(0.01 * SR); m = a.mean(axis=1)
    rms = np.sqrt(np.convolve(m * m, np.ones(hop) / hop, 'same'))[::hop] + 1e-9
    top = rms.max(); on = int(np.argmax(rms > top * 10 ** (floor_db / 20)))
    end = min(len(rms), on + int(keep / 0.01))
    quiet = np.nonzero(rms[on + 5:end] < top * 10 ** (tail_db / 20))[0]
    if len(quiet): end = on + 5 + int(quiet[0]) + 3
    a = a[max(0, on * hop - int(0.005 * SR)): end * hop].copy()
    return fade(a, 0.003, min(0.15, len(a) / SR / 3))


def sfx(model_dir):
    sa = load(model_dir); d = f'{WORK}/sfx'; _os.makedirs(d, exist_ok=True)
    for name, (prompt, secs) in SFX.items():
        t0 = time.time()
        a = cut_event(sa.generate(prompt, 5.0, seed=3), secs)
        peak = float(np.abs(a).max()); a = a * (0.7 / peak) if peak > 0 else a
        sf.write(f'{d}/{name}.wav', a, SR)
        print(f'{name}: {len(a) / SR:.2f} s in {time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    mode, model_dir = sys.argv[1], sys.argv[2]
    if mode == 'music': music(model_dir, sys.argv[3])
    elif mode == 'sfx': sfx(model_dir)
    elif mode == 'try':
        prompt, secs, out = sys.argv[3], float(sys.argv[4]), sys.argv[5]
        seed = int(sys.argv[6]) if len(sys.argv) > 6 else 0
        sa = load(model_dir); t0 = time.time(); a = sa.generate(prompt, secs, seed=seed)
        sf.write(out, a, SR); print('wrote', out, f'in {time.time() - t0:.0f} s')
    else: sys.exit(__doc__)
