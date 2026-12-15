"""Calm background music made from scratch in code (no AI, no samples), free to use.
Usage: python make_music.py out.wav seconds key_semitones progression_id"""
import sys, numpy as np, soundfile as sf
out, secs = sys.argv[1], float(sys.argv[2])
import os; os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
key = int(sys.argv[3]) if len(sys.argv) > 3 else 0
prog_id = int(sys.argv[4]) if len(sys.argv) > 4 else 0
SR = 44100; BPM = 76; beat = 60 / BPM; bar = 4 * beat
rng = np.random.default_rng(7 + prog_id)
PROGS = [  # chords as semitones from C, 4 notes each
    [[0, 4, 7, 11], [-3, 0, 4, 7], [-7, -3, 0, 4], [-5, -1, 2, 7]],      # Cmaj7 Am7 Fmaj7 G6
    [[-3, 0, 4, 7], [-7, -3, 0, 4], [0, 4, 7, 11], [-5, -1, 2, 5]],      # Am7 Fmaj7 Cmaj7 G7
    [[2, 5, 9, 12], [-5, -1, 2, 7], [0, 4, 7, 11], [-3, 0, 4, 9]],       # Dm7 G Cmaj7 Am
]
prog = PROGS[prog_id % len(PROGS)]
n = int(secs * SR); mix = np.zeros((n, 2), np.float32)
def hz(semi, octave=4): return 261.63 * 2 ** ((semi + key) / 12 + (octave - 4))
def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR); y = np.empty_like(x); acc = 0.0
    from scipy.signal import lfilter
    return lfilter([1 - a], [1, -a], x).astype(np.float32)
def add(sig, start, pan=0.0, gain=1.0):
    s = max(0, int(start * SR)); e = min(n, s + len(sig))
    if s >= n: return
    l = gain * np.sqrt(0.5 * (1 - pan)); r = gain * np.sqrt(0.5 * (1 + pan))
    mix[s:e, 0] += sig[:e - s] * l; mix[s:e, 1] += sig[:e - s] * r
bars = int(np.ceil(secs / bar)) + 1
for b in range(bars):
    ch = prog[b % 4]; t0 = b * bar
    # pad: three detuned triangle-ish voices per note, slow attack, lowpassed
    L = int((bar + 1.5) * SR); t = np.arange(L) / SR
    env = np.minimum(1, t / 1.2) * np.minimum(1, np.maximum(0, (bar + 1.5 - t) / 1.5))
    pad = np.zeros(L, np.float32)
    for semi in ch:
        for det in (-0.08, 0, 0.07):
            f = hz(semi, 3) * 2 ** (det / 12)
            pad += (2 / np.pi) * np.arcsin(np.sin(2 * np.pi * f * t + rng.random() * 6)).astype(np.float32)
    pad = lowpass(pad * env.astype(np.float32), 900) * 0.035
    add(pad, t0, pan=-0.15)
    # bass on beat 1 and 3
    for k_, off in enumerate((0, 2 * beat)):
        Lb = int(1.6 * beat * SR); tb = np.arange(Lb) / SR
        bass = np.sin(2 * np.pi * hz(ch[0], 2) * tb) * np.exp(-tb * 2.2)
        add(bass.astype(np.float32) * 0.16, t0 + off)
    # pluck arpeggio in eighths, skipping some notes for space
    for i in range(8):
        if rng.random() < 0.25: continue
        semi = ch[[0, 2, 1, 3, 2, 1, 3, 2][i]] + (12 if i in (3, 6) else 0)
        Lp = int(1.2 * SR); tp = np.arange(Lp) / SR
        f = hz(semi, 5)
        pl = (np.sin(2 * np.pi * f * tp) + 0.3 * np.sin(4 * np.pi * f * tp)) * np.exp(-tp * 5.5) * np.minimum(1, tp / 0.004)
        add(pl.astype(np.float32) * 0.05, t0 + i * beat / 2 + rng.normal(0, 0.006), pan=0.35 if i % 2 else -0.05)
    # soft brush hat on off-beats
    for i in range(4):
        Lh = int(0.08 * SR); noise = rng.normal(0, 1, Lh).astype(np.float32)
        hat = np.diff(noise, prepend=0) * np.exp(-np.arange(Lh) / SR * 60)
        add(hat * 0.012, t0 + i * beat + beat / 2, pan=0.4)
# simple stereo reverb: a few feedback delays
from scipy.signal import lfilter
wet = np.zeros_like(mix)
for d, g in ((0.0297, 0.72), (0.0371, 0.70), (0.0411, 0.68), (0.0437, 0.66)):
    D = int(d * SR); a = np.zeros(D + 1); a[0] = 1; a[D] = -g
    for c in range(2): wet[:, c] += lfilter([1], a, mix[:, c]).astype(np.float32) * 0.18
out_sig = mix + wet
fade = int(3 * SR); out_sig[:fade] *= np.linspace(0, 1, fade)[:, None]; out_sig[-fade:] *= np.linspace(1, 0, fade)[:, None]
out_sig = out_sig / np.abs(out_sig).max() * 0.8
sf.write(out, out_sig, SR)
print('wrote', out, secs, 's')
