"""A small synth: a score and its sound effects made from maths alone, no samples and no model (cloud batch 19,
docs/ANIME_FROM_CODE.md A5). numpy only; 48 kHz stereo; the same score always gives the same file, byte for byte.

Instruments
  piano  a struck string: a few slightly stretched harmonics, each fading at its own rate, and a short felt knock at the start
  bell   a struck bell: the inharmonic partials of a bell (0.56, 0.92, 1.19, 1.71, 2, 2.74, 3, 3.76, 4.07 times the note), long fades
  pad    three slightly detuned saw waves through a soft low-pass, slow to come and go: chords under a scene
  pluck  a plucked string (Karplus-Strong), seeded
  hit    a soft thump with a burst of noise: a foot, a door, a drop on wood
  tick   a short bright click: a clock, a tap on glass
Beds (continuous)
  rain   filtered noise with single seeded drops in it
  room   very quiet low air, so a gap is never digital silence

Score (synth_score.v1, JSON):
  {"format": "synth_score.v1", "tempo": 90, "length_s": 20, "seed": 3,
   "tracks": [{"instrument": "piano", "gain_db": -6, "pan": -0.2, "notes": [[0, "C4", 1, 0.8], [1, "E4 G4", 2, 0.6], ...]}],
   "beds":   [{"kind": "rain", "from": 0, "to": 20, "gain_db": -24}],
   "foley":  [{"kind": "bell", "at": "drop_freezes", "note": "G5", "gain_db": -8, "offset_s": 0.0}, {"kind": "hit", "at": 3.5}]}
  A note is [beat, "pitch or chord", beats long, velocity 0..1]; beats follow the tempo. A sound effect's "at" is seconds or the
  name of an event; events come from --events (a shot's or a timeline's list of {"name", "t"}, or a JSON object name -> t),
  so a bell lands exactly where the film says the drop is touched.

    python -I tools/synth.py SCORE.json --out music.wav [--events EVENTS.json]

The file is peaked at -1 dBFS; tools/mix.py takes it as a stem and brings the whole mix to -14 LUFS.
"""
import argparse, json, math, re, sys, wave
from pathlib import Path

import numpy as np

RATE = 48000
NAMES = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def hz(name):
    """'A4' -> 440.0; 'C#5', 'Eb3' and plain numbers (Hz) work too"""
    if isinstance(name, (int, float)):
        return float(name)
    m = re.fullmatch(r'([A-Ga-g])([#b]?)(-?\d)', name.strip())
    if not m:
        raise ValueError(f'not a note: {name!r}')
    n = NAMES[m[1].upper()] + {'#': 1, 'b': -1, '': 0}[m[2]] + 12 * (int(m[3]) + 1)
    return 440.0 * 2 ** ((n - 69) / 12)


def t_axis(n):
    return np.arange(n) / RATE


def lowpass(x, cutoff):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    X *= 1.0 / np.sqrt(1.0 + (f / cutoff) ** 4)
    return np.fft.irfft(X, len(x))


def env(n, attack, release_s, dur_s):
    """attack and release in seconds; holds at 1 until dur_s, then fades"""
    t = t_axis(n)
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    r = np.clip(1 - (t - dur_s) / max(release_s, 1e-4), 0, 1)
    return a * r


def piano(f, dur, vel, rng):
    n = int((dur + 1.6) * RATE)
    t = t_axis(n)
    x = np.zeros(n)
    B = 0.0004                                   # string stiffness: the harmonics run a little sharp
    for k in range(1, 9):
        fk = f * k * math.sqrt(1 + B * k * k)
        if fk > RATE / 2.2:
            break
        x += (0.6 ** (k - 1)) * np.sin(2 * np.pi * fk * t) * np.exp(-t * (1.2 + 0.9 * k) * (f / 440) ** 0.3)
    knock = rng.standard_normal(n) * np.exp(-t / 0.004) * 0.15
    x = (x + lowpass(knock, 3000)) * env(n, 0.002, 0.25, dur)
    return x * vel


BELL = [(0.56, 1.0, 1.0), (0.92, 0.67, 0.9), (1.19, 1.0, 0.65), (1.71, 1.8, 0.55), (2.0, 2.67, 0.325),
        (2.74, 1.67, 0.35), (3.0, 1.46, 0.25), (3.76, 1.33, 0.2), (4.07, 1.33, 0.15)]


def bell(f, dur, vel, rng):
    n = int(max(dur, 2.5) * RATE)
    t = t_axis(n)
    x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (0.9 * d)) for r, a, d in BELL)
    return x * np.clip(t / 0.0015, 0, 1) * vel / 3.0


def pad(f, dur, vel, rng):
    n = int((dur + 1.5) * RATE)
    t = t_axis(n)
    x = np.zeros(n)
    for det in (-0.006, 0.0, 0.007):
        ph = (f * (1 + det) * t) % 1.0
        x += 2 * ph - 1
    x = lowpass(x / 3.0, min(1800.0, f * 4))
    return x * env(n, 0.8, 1.2, dur) * vel * 0.6


def pluck(f, dur, vel, rng):
    n = int((dur + 0.8) * RATE)
    p = max(2, int(RATE / f))
    buf = rng.uniform(-1, 1, p)
    out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * 0.996
    return out * vel * env(n, 0.001, 0.3, dur)


def hit(f, dur, vel, rng):
    n = int(0.5 * RATE)
    t = t_axis(n)
    thump = np.sin(2 * np.pi * (f or 70.0) * t * (1 - 0.3 * t)) * np.exp(-t / 0.09)
    noise = lowpass(rng.standard_normal(n), 1800) * np.exp(-t / 0.02) * 0.6
    return (thump + noise) * vel * np.clip(t / 0.001, 0, 1)


def tick(f, dur, vel, rng):
    n = int(0.08 * RATE)
    t = t_axis(n)
    return np.sin(2 * np.pi * (f or 3200.0) * t) * np.exp(-t / 0.008) * vel * np.clip(t / 0.0005, 0, 1)


VOICES = {'piano': piano, 'bell': bell, 'pad': pad, 'pluck': pluck, 'hit': hit, 'tick': tick}


def rain(n, rng):
    hiss = lowpass(rng.standard_normal(n), 5000) * 0.25
    drops = np.zeros(n)
    for at in rng.integers(0, max(1, n - 4000), size=max(1, n // 2400)):
        k = np.arange(1200)
        drops[at:at + 1200] += np.sin(2 * np.pi * rng.uniform(1500, 4000) * k / RATE) * np.exp(-k / 160.0) * rng.uniform(0.1, 0.5)
    return hiss + drops


def room(n, rng):
    return lowpass(rng.standard_normal(n), 300) * 0.3


def gain(db):
    return 10 ** (db / 20.0)


def pan2(x, p):
    p = max(-1.0, min(1.0, float(p)))
    a = (p + 1) * math.pi / 4
    return np.stack([x * math.cos(a), x * math.sin(a)], -1)


def add(out, at, x):
    i = int(round(at * RATE))
    if i >= len(out):
        return
    j = min(len(out), i + len(x))
    out[i:j] += x[:j - i]


def read_events(path):
    if not path:
        return {}
    d = json.loads(Path(path).read_text(encoding='utf-8'))
    if isinstance(d, dict) and 'events' in d:
        d = d['events']
    if isinstance(d, dict):
        return {k: float(v) for k, v in d.items()}
    return {e['name']: float(e['t']) for e in d}


def render(score, events=None):
    """the score as float32 (n, 2) at 48 kHz, peaked at -1 dBFS"""
    events = events or {}
    seed = int(score.get('seed', 1))
    beat = 60.0 / float(score.get('tempo', 90))
    n = int(float(score['length_s']) * RATE)
    out = np.zeros((n, 2))
    for ti, tr in enumerate(score.get('tracks', [])):
        voice = VOICES[tr['instrument']]
        rng = np.random.default_rng(seed * 1000 + ti)
        for b, pitch, length, vel in tr.get('notes', []):
            for p in str(pitch).split():
                x = voice(hz(p), length * beat, float(vel), rng)
                add(out, b * beat, pan2(x * gain(tr.get('gain_db', 0)), tr.get('pan', 0)))
    for bi, bd in enumerate(score.get('beds', [])):
        rng = np.random.default_rng(seed * 1000 + 500 + bi)
        a, z = float(bd.get('from', 0)), float(bd.get('to', score['length_s']))
        m = int((z - a) * RATE)
        x = {'rain': rain, 'room': room}[bd['kind']](m, rng) * gain(bd.get('gain_db', -24))
        fade = np.minimum(1, np.minimum(np.arange(m), m - np.arange(m)) / (0.5 * RATE))
        add(out, a, pan2(x * fade, 0) * math.sqrt(2))
    for fi, fx in enumerate(score.get('foley', [])):
        at = fx['at']
        if isinstance(at, str):
            if at not in events:
                raise SystemExit(f'synth: no event {at!r} (events: {", ".join(sorted(events)) or "none"})')
            at = events[at]
        rng = np.random.default_rng(seed * 1000 + 900 + fi)
        note = hz(fx['note']) if fx.get('note') else None
        x = VOICES[fx['kind']](note or (hz('C6') if fx['kind'] == 'bell' else 0.0), float(fx.get('dur_s', 0.5)), float(fx.get('vel', 0.9)), rng)
        add(out, float(at) + float(fx.get('offset_s', 0.0)), pan2(x * gain(fx.get('gain_db', 0)), fx.get('pan', 0)))
    peak = np.abs(out).max()
    if peak > 0:
        out *= gain(-1.0) / peak
    return out.astype(np.float32)


def write_wav(path, x):
    pcm = np.round(np.clip(x, -1, 1) * 32767).astype('<i2')
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(pcm.tobytes())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('score'); ap.add_argument('--out', required=True); ap.add_argument('--events')
    a = ap.parse_args(argv)
    score = json.loads(Path(a.score).read_text(encoding='utf-8'))
    x = render(score, read_events(a.events))
    write_wav(a.out, x)
    print(f'SYNTH {len(x) / RATE:.1f} s, {len(score.get("tracks", []))} tracks, {len(score.get("foley", []))} sounds -> {a.out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
