"""Procedural sound on the cuts: whoosh, riser, boom and impact, synthesised in numpy, placed on the cut times, as 48 kHz stems.

No AI model, no credit line, no network: the sounds are maths (noise through a travelling band-pass, falling sine, exponential decay).
Ported from the owner's earlier engine (D:/Generate_Videos/scripts/studio/audio.py:148-238 for the sounds, 464-469 for placing them on
the cut times), generalised: the sound for each cut comes from the transition type (or from the scene's `sfx_on_cut`), not from a theme.

Reads : timeline.json (plan_timeline.py). Writes: OUT/sfx_<kind>.wav (one full-length stereo stem per kind, silence between the hits)
        and OUT/sfx_events.json (time, kind, gain, stem). mix.py takes the stems with --stems and the events with --timeline.

Auto choice per transition (override per scene with sfx_on_cut = "none" or a list of {kind, offset_s, gain_db}):
  whip, slide-*, wipe-*, hblur, luma   whoosh centred on the blend (pans with the direction)
  zoomblur                              whoosh + soft impact at the middle
  flash                                 riser that ends at the flash + boom on it
  glitch                                short whoosh + impact
  fadeblack, fadewhite, dip             soft downward whoosh
  fade, dissolve, cut, match            nothing (a cross-fade needs no sound)
  outro fade (last scene)               boom at the start of the fade

Things that appear (from OUT/work/cues.json, written by tools/pages.py; --cues):
  pin      a pin drops on the map: a short wooden tick
  stamp    a stamp lands: a low thud with a paper slap
  pen      a route is drawn: soft pen scratch for as long as it draws
  pop      a card, a line of words, a title or a panel appears: a soft paper pop
  splash   water thrown up (a "splash" vfx): a burst of drops
  chime    a sparkle or glow: a small bright bell
Bed: a quiet room-and-air tone under the whole video (sfx_bed.wav, --bed_db, 0 = none), so the gaps between lines are not
digital silence. It fades in over 0.5 s and out with the video.

Library: with --library DIR (OUT/sounds/sfx, made by tools/sa_library.py with Stable Audio), a kind that has DIR/<kind>.wav
uses that recorded-sounding sample instead of the synthesised one, at the same level and place; the pen sample is looped or cut
to the length of the line it draws; DIR/bed.wav is looped (with cross-fades) under the whole video in place of the synthesised bed.

Usage:
  python -I sfx_cuts.py timeline.json --out DIR [--seed 8] [--master_db 0] [--cues OUT/work/cues.json] [--bed_db -48]
                        [--library OUT/sounds/sfx]
"""
import argparse, json, math, sys, wave
from pathlib import Path
import numpy as np

SR = 48000
KINDS = ('whoosh', 'riser', 'boom', 'impact', 'pin', 'stamp', 'pen', 'pop', 'splash', 'chime')
BASE_DB = {'whoosh': -9.0, 'riser': -12.0, 'boom': -8.0, 'impact': -10.0,
           'pin': -16.0, 'stamp': -12.0, 'pen': -26.0, 'pop': -18.0, 'splash': -12.0, 'chime': -20.0}     # peak level of each sound before the mix (STYLE.md: -8 to -6 dBFS peak for effects)


# ---------------------------------------------------------------------------- building blocks (audio.py:38-113)
def t_axis(n):
    return np.arange(n, dtype=np.float32) / SR


def exp_decay(n, tau=0.12, curve=1.0):
    return np.exp(-(t_axis(n) / max(1e-3, tau)) ** curve).astype(np.float32)


def fft_filter(x, low=None, high=None, slope=2.0):
    """Smooth band limits in the frequency domain. low = low-pass corner, high = high-pass corner (as in the old engine)."""
    n = x.shape[0]
    if n < 32:
        return x
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    gain = np.ones_like(freqs, dtype=np.float32)
    if low:
        gain *= 1.0 / np.sqrt(1.0 + (freqs / float(low)) ** (2 * slope))
    if high:
        gain *= 1.0 / np.sqrt(1.0 + (float(high) / np.maximum(freqs, 1e-3)) ** (2 * slope))
    return np.fft.irfft(spec * gain, n=n).astype(np.float32)


def sweep_noise(n, f0=300.0, f1=6000.0, q=0.35, seed=0):
    """Noise through a band-pass that travels from f0 to f1 (36 overlapping windows)."""
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(n, dtype=np.float32)
    chunks = 36
    win = int(math.ceil(n / chunks)) * 2
    hop = win // 2
    acc = np.zeros(n + win, dtype=np.float32)
    norm = np.zeros(n + win, dtype=np.float32)
    window = np.hanning(win).astype(np.float32)
    for i in range(chunks + 1):
        start = i * hop
        if start >= n:
            break
        seg = noise[start:start + win]
        if seg.shape[0] < win:
            seg = np.pad(seg, (0, win - seg.shape[0]))
        centre = f0 * (f1 / f0) ** (i / float(chunks))
        band = max(40.0, centre * q)
        seg = fft_filter(seg, low=centre + band * 0.5, high=max(20.0, centre - band * 0.5), slope=3.0)
        acc[start:start + win] += seg * window
        norm[start:start + win] += window
    return (acc[:n] / np.maximum(norm[:n], 1e-4)).astype(np.float32)


def whoosh(dur=0.55, up=True, seed=8):
    n = int(dur * SR)
    sweep = sweep_noise(n, 700.0 if up else 5200.0, 5200.0 if up else 400.0, q=0.55, seed=seed)
    arc = np.clip(np.sin(np.pi * np.linspace(0.0, 1.0, n, dtype=np.float32)), 0.0, None) ** 1.5
    return (sweep * arc).astype(np.float32)


def riser(dur=3.0, seed=9):
    n = int(dur * SR)
    noise = sweep_noise(n, 220.0, 9500.0, q=0.5, seed=seed)
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    tone = np.sin(2.0 * np.pi * np.cumsum(180.0 * (2.0 ** (3.2 * t))) / SR).astype(np.float32)
    return ((noise * 0.9 + tone * 0.35) * (t ** 1.8)).astype(np.float32)


def boom(dur=1.6, seed=6):
    n = int(dur * SR)
    t = t_axis(n)
    f = 34.0 + 96.0 * np.exp(-t / 0.05)
    body = np.sin(2.0 * np.pi * np.cumsum(f) / SR).astype(np.float32) * exp_decay(n, 0.42, 1.2)
    rng = np.random.default_rng(seed)
    rumble = fft_filter(rng.standard_normal(n, dtype=np.float32), low=220.0) * exp_decay(n, 0.25)
    return (body + rumble * 0.3).astype(np.float32)


def impact(dur=0.9, seed=7):
    """A shorter, punchier hit than boom: the old kick (audio.py:148) body plus a noise click, and a short boom tail."""
    n = int(dur * SR)
    t = t_axis(n)
    f = 46.0 + 132.0 * np.exp(-t / 0.026)
    body = np.sin(2.0 * np.pi * np.cumsum(f) / SR).astype(np.float32) * exp_decay(n, 0.15, 1.5)
    rng = np.random.default_rng(seed)
    click = fft_filter(rng.standard_normal(n, dtype=np.float32) * exp_decay(n, 0.005), high=1800.0)
    return (body + 0.35 * click + 0.5 * boom(dur, seed)).astype(np.float32)


def pin(dur=0.25, seed=3):
    """a pin pushed into a map: a short knock (two damped tones) and a tiny click"""
    n = int(dur * SR)
    t = t_axis(n)
    knock = (np.sin(2 * np.pi * 820 * t) + 0.6 * np.sin(2 * np.pi * 1630 * t)) * exp_decay(n, 0.03)
    rng = np.random.default_rng(seed)
    click = fft_filter(rng.standard_normal(n, dtype=np.float32), high=2500.0) * exp_decay(n, 0.004)
    return (knock + 0.6 * click).astype(np.float32)


def stamp(dur=0.45, seed=4):
    """a rubber stamp on paper: a low thud plus a short slap of filtered noise"""
    n = int(dur * SR)
    t = t_axis(n)
    thud = np.sin(2 * np.pi * np.cumsum(90.0 + 120.0 * np.exp(-t / 0.02)) / SR) * exp_decay(n, 0.07)
    rng = np.random.default_rng(seed)
    slap = fft_filter(rng.standard_normal(n, dtype=np.float32), low=3500.0, high=400.0) * exp_decay(n, 0.025)
    return (thud + 0.7 * slap).astype(np.float32)


def pen(dur=1.6, seed=5):
    """a pen drawing a line: thin high noise with small random strokes, for as long as the line draws"""
    n = max(int(dur * SR), 2400)
    rng = np.random.default_rng(seed)
    hiss = fft_filter(rng.standard_normal(n, dtype=np.float32), low=7000.0, high=1800.0)
    strokes = fft_filter(np.abs(rng.standard_normal(n, dtype=np.float32)), low=12.0) + 0.4
    edge = np.minimum(1.0, np.minimum(np.arange(n), np.arange(n)[::-1]) / (0.05 * SR)).astype(np.float32)
    return (hiss * strokes * edge).astype(np.float32)


def pop(dur=0.18, seed=6):
    """a card or a word appearing: a soft paper pop (a quick falling tone under a puff of noise)"""
    n = int(dur * SR)
    t = t_axis(n)
    tone = np.sin(2 * np.pi * np.cumsum(520.0 * np.exp(-t / 0.05) + 180.0) / SR) * exp_decay(n, 0.04)
    rng = np.random.default_rng(seed)
    puff = fft_filter(rng.standard_normal(n, dtype=np.float32), low=2500.0, high=300.0) * exp_decay(n, 0.02)
    return (0.8 * tone + 0.6 * puff).astype(np.float32)


def splash(dur=1.0, seed=7):
    """water thrown up and falling back: a burst of noise, then many small drops"""
    n = int(dur * SR)
    rng = np.random.default_rng(seed)
    burst = fft_filter(rng.standard_normal(n, dtype=np.float32), low=5000.0, high=250.0) * exp_decay(n, 0.12)
    drops = np.zeros(n, np.float32)
    for _ in range(40):
        at = int(rng.uniform(0.05, 0.9) * n)
        m = min(int(0.03 * SR), n - at)
        f = rng.uniform(900, 2600)
        tt = t_axis(m)
        drops[at:at + m] += np.sin(2 * np.pi * np.cumsum(f * (1 + 2.5 * tt / 0.03)) / SR) * exp_decay(m, 0.008) * rng.uniform(0.2, 0.6)
    return (burst + 0.5 * drops).astype(np.float32)


def chime(dur=1.0, seed=8):
    """a small bell: three inharmonic partials with a slow decay"""
    n = int(dur * SR)
    t = t_axis(n)
    return sum(a * np.sin(2 * np.pi * f * t) * exp_decay(n, d) for f, a, d in
               ((1568.0, 1.0, 0.35), (2349.0, 0.5, 0.22), (3951.0, 0.25, 0.12))).astype(np.float32)


def bed(total_s, seed=11, level_db=-48.0):
    """a quiet room-and-air tone for the whole video: brown-ish noise, low-passed, with a slow swell; RMS at level_db"""
    n = int(total_s * SR)
    rng = np.random.default_rng(seed)
    out = np.zeros((n, 2), np.float32)
    swell = 0.8 + 0.2 * np.sin(2 * np.pi * np.arange(n, dtype=np.float32) / SR / 9.0)
    for c in range(2):
        w = rng.standard_normal(n, dtype=np.float32)
        brown = fft_filter(w, low=500.0, high=40.0, slope=1.0) + 0.25 * fft_filter(w, low=3000.0, high=800.0)
        out[:, c] = brown * swell
    out /= max(1e-9, float(np.sqrt(np.mean(out ** 2))))
    out *= 10 ** (level_db / 20.0)
    fi, fo = int(0.5 * SR), int(1.5 * SR)
    out[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
    out[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
    return out


LIBRARY = {}


def read_wav_48k(path):
    """any wav -> float32 (n, 2) at 48 kHz (soundfile when present, else the wave module for 16-bit files)"""
    try:
        import soundfile as sf
        x, sr = sf.read(str(path), dtype='float32', always_2d=True)
    except ImportError:
        with wave.open(str(path)) as w:
            sr, ch = w.getframerate(), w.getnchannels()
            x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32).reshape(-1, ch) / 32768.0
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    if sr != SR:
        t_new = np.arange(int(len(x) * SR / sr)) / SR
        t_old = np.arange(len(x)) / sr
        x = np.stack([np.interp(t_new, t_old, x[:, c]) for c in range(2)], 1).astype(np.float32)
    return x[:, :2]


def load_library(d):
    LIBRARY.clear()
    if d and Path(d).is_dir():
        for f in Path(d).glob('*.wav'):
            LIBRARY[f.stem] = read_wav_48k(f)
    return sorted(LIBRARY)


def from_library(kind, dur):
    x = LIBRARY[kind].mean(axis=1)
    if kind == 'pen':                                   # as long as the line takes to draw: loop or cut, soft ends
        n = max(int(dur * SR), 2400)
        x = np.tile(x, int(np.ceil(n / len(x))))[:n].copy()
        f = min(n // 4, int(0.06 * SR))
        x[:f] *= np.linspace(0, 1, f, dtype=np.float32); x[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
    return x.astype(np.float32)


def looped_bed(total_s, level_db):
    """the library's bed sample looped with 1 s cross-fades over the whole video, at level_db RMS, faded in and out"""
    src = LIBRARY['bed']
    n, xf = int(total_s * SR), int(1.0 * SR)
    out = np.zeros((n, 2), np.float32)
    pos, step = 0, max(xf * 2, len(src) - xf)
    ramp = np.linspace(0, 1, xf, dtype=np.float32)[:, None]
    while pos < n:
        seg = src[:min(len(src), n - pos)].copy()
        if pos > 0:
            k = min(xf, len(seg))
            seg[:k] *= ramp[:k]
            out[pos:pos + k] *= (1 - ramp[:k])
        out[pos:pos + len(seg)] += seg
        pos += step
    out /= max(1e-9, float(np.sqrt(np.mean(out ** 2))))
    out *= 10 ** (level_db / 20.0)
    fi, fo = int(0.5 * SR), int(1.5 * SR)
    out[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
    out[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
    return out


def make(kind, dur, seed, up=True):
    if kind in LIBRARY:
        return from_library(kind, dur)
    if kind in ('pin', 'stamp', 'pen', 'pop', 'splash', 'chime'):
        return globals()[kind](dur, seed)
    if kind == 'whoosh': return whoosh(dur, up, seed)
    if kind == 'riser': return riser(dur, seed)
    if kind == 'boom': return boom(dur, seed)
    return impact(dur, seed)


def normalise(x, peak_db):
    p = float(np.max(np.abs(x))) or 1.0
    return x / p * (10 ** (peak_db / 20.0))


def pan_gains(n, start, end):
    """Constant-power pan that moves from `start` to `end` (-1 left .. +1 right) across n samples."""
    pos = np.linspace(start, end, n, dtype=np.float32)
    return np.sqrt(0.5 * (1.0 - pos)), np.sqrt(0.5 * (1.0 + pos))


# ---------------------------------------------------------------------------- choose and place
def auto_events(tl):
    """-> list of dict(kind, t, dur, up, pan, gain_db, why) from the timeline's boundaries and outro."""
    ev = []
    sc = {s['id']: s for s in tl['scenes']}
    for b in tl['boundaries']:
        spec = sc[b['from']].get('sfx_on_cut', 'auto')
        mid = (b['win_start_f'] + b['win_end_f']) / 2 / tl['fps'] if not b['hard'] else b['cut_s']
        ov = b['overlap_s']
        ty = b['type']
        d = b['params'].get('direction') or (ty.split('-')[1] if '-' in ty else None)
        pan = {'left': (0.6, -0.6), 'right': (-0.6, 0.6)}.get(d, (0.0, 0.0))
        if spec == 'none':
            continue
        if isinstance(spec, list):
            for e in spec:
                if e['kind'] != 'none':
                    ev.append({'kind': e['kind'], 't': b['cut_s'] + float(e.get('offset_s', 0)), 'dur': 0.6, 'up': True, 'pan': (0.0, 0.0),
                               'gain_db': float(e.get('gain_db', 0.0)), 'why': f'{b["from"]}.sfx_on_cut'})
            continue
        base = {'index': b['index'], 'why': f'{ty} into {b["to"]}'}
        if ty in ('whip', 'hblur', 'luma') or ty.startswith(('slide', 'wipe')):
            ev.append({**base, 'kind': 'whoosh', 't': mid, 'dur': max(0.35, ov + 0.2), 'up': True, 'pan': pan, 'gain_db': 0.0})
        elif ty == 'zoomblur':
            ev.append({**base, 'kind': 'whoosh', 't': mid, 'dur': max(0.4, ov + 0.15), 'up': True, 'pan': (0.0, 0.0), 'gain_db': 0.0})
            ev.append({**base, 'kind': 'impact', 't': mid, 'dur': 0.6, 'up': True, 'pan': (0, 0), 'gain_db': -6.0})
        elif ty == 'flash':
            ev.append({**base, 'kind': 'riser', 't': mid, 'dur': max(0.5, ov), 'up': True, 'pan': (0, 0), 'gain_db': 0.0, 'ends_at_t': True})
            ev.append({**base, 'kind': 'boom', 't': mid, 'dur': 1.2, 'up': True, 'pan': (0, 0), 'gain_db': -2.0})
        elif ty == 'glitch':
            ev.append({**base, 'kind': 'whoosh', 't': mid, 'dur': 0.3, 'up': False, 'pan': (0.5, -0.5), 'gain_db': -3.0})
            ev.append({**base, 'kind': 'impact', 't': mid, 'dur': 0.4, 'up': True, 'pan': (0, 0), 'gain_db': -4.0})
        elif ty in ('fadeblack', 'fadewhite', 'dip'):
            ev.append({**base, 'kind': 'whoosh', 't': mid, 'dur': max(0.6, ov), 'up': False, 'pan': (0, 0), 'gain_db': -5.0})
    o = tl.get('outro')
    if o and sc[tl['scenes'][-1]['id']].get('sfx_on_cut', 'auto') != 'none':
        ev.append({'kind': 'boom', 't': o['start_f'] / tl['fps'], 'dur': 1.6, 'up': True, 'pan': (0, 0), 'gain_db': -6.0, 'why': 'outro'})
    return ev


def cue_events(tl, cues):
    """sound cues from pages.py (clip seconds per scene) -> events on the timeline, kept to where the scene is seen"""
    ev = []
    fps = tl['fps']
    for s in tl['scenes']:
        for c in (cues.get('scenes', {}).get(s['id']) or []):
            t = s['start_f'] / fps + (c['t'] - s['clip']['in_s'])
            if s['start_f'] / fps - 0.05 <= t <= (s['start_f'] + s['dur_f']) / fps:
                kind = c['kind'] if c['kind'] in KINDS else 'pop'
                ev.append({'kind': kind, 't': round(t, 4), 'dur': max(0.15, float(c.get('dur', 0.3))) if kind == 'pen' else
                           {'pin': 0.25, 'stamp': 0.45, 'pop': 0.18, 'splash': 1.0, 'chime': 1.0}.get(kind, 0.6),
                           'up': True, 'pan': (0.0, 0.0), 'gain_db': 0.0, 'why': f'{s["id"]} {c["kind"]}'})
    return ev


def render(tl, events, seed=8, master_db=0.0):
    n = int((tl['total_s'] + 2.5) * SR)
    stems = {k: np.zeros((n, 2), dtype=np.float32) for k in KINDS}
    placed = []
    for i, e in enumerate(events):
        if e['kind'] in LIBRARY and e['kind'] != 'pen':     # a recorded sample keeps its own length; centre a whoosh on its own
            e = dict(e, dur=len(LIBRARY[e['kind']]) / SR)
        x = normalise(make(e['kind'], e['dur'], seed + 31 * i, e.get('up', True)), BASE_DB[e['kind']] + e.get('gain_db', 0.0) + master_db)
        t0 = e['t'] - (e['dur'] if e.get('ends_at_t') else (e['dur'] / 2 if e['kind'] == 'whoosh' else 0.0))
        s = max(0, int(round(t0 * SR)))
        m = min(len(x), n - s, max(0, int(tl['total_s'] * SR) - s))      # nothing rings on past the end of the video
        if 0 < m < len(x):
            x = x.copy(); f = min(m, int(0.15 * SR)); x[m - f:m] *= np.linspace(1, 0, f, dtype=np.float32)
        if m <= 0:
            continue
        gl, gr = pan_gains(m, *e['pan'])
        stems[e['kind']][s:s + m, 0] += x[:m] * gl
        stems[e['kind']][s:s + m, 1] += x[:m] * gr
        placed.append({'kind': e['kind'], 't_start_s': round(s / SR, 4), 't_cut_s': round(e['t'], 4), 'dur_s': round(m / SR, 3),
                       'gain_db': round(BASE_DB[e['kind']] + e.get('gain_db', 0.0) + master_db, 2), 'why': e.get('why'), 'stem': f'sfx_{e["kind"]}.wav'})
    return stems, placed


def write_wav(path, stereo):
    pcm = (np.clip(stereo, -1.0, 1.0) * 32767.0).astype('<i2')
    with wave.open(str(path), 'wb') as fh:
        fh.setnchannels(2); fh.setsampwidth(2); fh.setframerate(SR)
        fh.writeframes(pcm.tobytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('timeline'); ap.add_argument('--out', required=True); ap.add_argument('--seed', type=int, default=8)
    ap.add_argument('--master_db', type=float, default=0.0)
    ap.add_argument('--cues', help='OUT/work/cues.json from pages.py: sounds for pins, stamps, cards, splashes (skipped when missing)')
    ap.add_argument('--library', help='OUT/sounds/sfx from sa_library.py: Stable Audio samples used in place of the synthesised sounds')
    ap.add_argument('--bed_db', type=float, default=-48.0, help='RMS level of the room-and-air bed under the whole video; 0 = no bed')
    a = ap.parse_args()
    tl = json.loads(Path(a.timeline).read_text(encoding='utf-8'))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    cues = json.loads(Path(a.cues).read_text(encoding='utf-8')) if a.cues and Path(a.cues).exists() else {}
    lib = load_library(a.library)
    if lib:
        print('library samples (Stable Audio): ' + ', '.join(lib))
    events = auto_events(tl) + cue_events(tl, cues)
    stems, placed = render(tl, events, a.seed, a.master_db)
    for f in out.glob('sfx_*.wav'):                      # a kind with no sound this time must not linger from an earlier run
        if f.name != 'sfx_events.json':
            f.unlink()
    files = []
    if a.bed_db < 0:
        b = looped_bed(tl['total_s'], a.bed_db) if 'bed' in LIBRARY else bed(tl['total_s'], a.seed + 3, a.bed_db)
        write_wav(out / 'sfx_bed.wav', b); files.append('sfx_bed.wav')
    for k, st in stems.items():
        if any(p['kind'] == k for p in placed):
            write_wav(out / f'sfx_{k}.wav', st); files.append(f'sfx_{k}.wav')
    (out / 'sfx_events.json').write_text(json.dumps({'sample_rate': SR, 'stems': files, 'events': placed, 'seed': a.seed,
                                                     'library': lib, 'credit_required': bool(lib),
                                                     'about': ('Stable Audio samples (Powered by Stability AI) for: ' + ', '.join(lib) + '; the rest procedural')
                                                     if lib else 'procedural (numpy), no model, no credit line'}, indent=1), encoding='utf-8')
    n_cue = sum(1 for p in placed if p['kind'] not in ('whoosh', 'riser', 'boom', 'impact'))
    print(f'{len(placed) - n_cue} sound(s) on {len(tl["boundaries"])} cut(s), {n_cue} on things that appear'
          + (', a bed under it all' if a.bed_db < 0 else '') + f' -> {", ".join(files)} in {out}')


if __name__ == '__main__':
    main()
