"""Music and sound effects with Stable Audio 3 Small (ONNX fp16, CPU). Powered by Stability AI.

Adapted from youtube-dsa/tools/sa_audio.py (copied, not edited in place).
Licence: Stability AI Community License (free under US$1M yearly revenue; commercial use needs the
free registration at stability.ai/community-license; credit "Powered by Stability AI"; never train
other models on the outputs). The T5Gemma text encoder also carries the Gemma Terms of Use.

How it works (first principles): a diffusion model starts from random noise shaped like a
compressed "latent" version of audio and removes noise step by step, steered by the text prompt
(turned into numbers by the text encoder). A decoder turns the finished latent into a waveform.
The seed fixes the starting noise, so prompt + seed + length = the same sound every time.

Usage:
  python -I sa_audio.py music "<prompt>" SECONDS out.wav [--seed 11]
  python -I sa_audio.py sfx   "<prompt>" KEEP_SECONDS out.wav [--seed 3]   # makes 5 s, cuts the event
"""
import argparse, os, sys, time
import numpy as np, soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import P
MUSIC_DIR = P('SA_MUSIC_DIR')     # folder with the fp16 ONNX files of stable-audio-3-small (music)
SFX_DIR = P('SA_SFX_DIR')         # the same for the sfx model
SR = 44100


def load(model_dir):
    sys.path.insert(0, model_dir)
    from pipeline import StableAudio3
    return StableAudio3(model_dir, providers=['CPUExecutionProvider'])


def rms_db(x):
    return 20 * np.log10(max(1e-9, float(np.sqrt(np.mean(np.square(x))))))


def fade(x, fin, fout):
    n_in, n_out = int(fin * SR), int(fout * SR)
    if n_in: x[:n_in] *= np.linspace(0, 1, n_in)[:, None]
    if n_out: x[-n_out:] *= np.linspace(1, 0, n_out)[:, None]
    return x


def cut_event(a, keep, floor_db=-30.0, tail_db=-42.0):
    """Short effects come out as noise, so make 5 s and cut the event: start at the first 10 ms
    frame within 30 dB of the loudest, stop after `keep` s or when it falls 42 dB below the peak."""
    hop = int(0.01 * SR); m = a.mean(axis=1)
    rms = np.sqrt(np.convolve(m * m, np.ones(hop) / hop, 'same'))[::hop] + 1e-9
    top = rms.max(); on = int(np.argmax(rms > top * 10 ** (floor_db / 20)))
    end = min(len(rms), on + int(keep / 0.01))
    q = rms[on + 5:end] < top * 10 ** (tail_db / 20)              # stop at the first 150 ms of continuous quiet, so a
    run = np.convolve(q.astype(float), np.ones(15), 'valid') >= 15  # riffle or scribble is not cut at its first gap
    quiet = np.nonzero(run)[0]
    if len(quiet): end = on + 5 + int(quiet[0]) + 3
    a = a[max(0, on * hop - int(0.005 * SR)): end * hop].copy()
    return fade(a, 0.003, min(0.15, len(a) / SR / 3))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['music', 'sfx']); ap.add_argument('prompt')
    ap.add_argument('seconds', type=float); ap.add_argument('out'); ap.add_argument('--seed', type=int, default=11)
    a = ap.parse_args()
    t0 = time.time()
    sa = load(MUSIC_DIR if a.mode == 'music' else SFX_DIR)
    t1 = time.time()
    if a.mode == 'music':
        audio = fade(sa.generate(a.prompt, min(a.seconds, 118.0), seed=a.seed), 0.5, 1.5)
        audio = audio * 10 ** ((-20.0 - rms_db(audio)) / 20)
    else:
        audio = cut_event(sa.generate(a.prompt, 5.0, seed=a.seed), a.seconds)
        audio = audio * (0.7 / max(1e-9, float(np.abs(audio).max())))
    peak = float(np.abs(audio).max())
    if peak > 0.95: audio *= 0.95 / peak
    sf.write(a.out, audio, SR)
    print(f'RESULT {a.mode} load {t1 - t0:.1f}s generate {time.time() - t1:.1f}s -> {a.out} ({len(audio) / SR:.2f}s)')
