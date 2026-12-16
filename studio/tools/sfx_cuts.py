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

Usage:
  python -I sfx_cuts.py timeline.json --out DIR [--seed 8] [--master_db 0]
"""
import argparse, json, math, sys, wave
from pathlib import Path
import numpy as np

SR = 48000
KINDS = ('whoosh', 'riser', 'boom', 'impact')
BASE_DB = {'whoosh': -9.0, 'riser': -12.0, 'boom': -8.0, 'impact': -10.0}     # peak level of each sound before the mix (STYLE.md: -8 to -6 dBFS peak for effects)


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


def make(kind, dur, seed, up=True):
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


def render(tl, events, seed=8, master_db=0.0):
    n = int((tl['total_s'] + 2.5) * SR)
    stems = {k: np.zeros((n, 2), dtype=np.float32) for k in KINDS}
    placed = []
    for i, e in enumerate(events):
        x = normalise(make(e['kind'], e['dur'], seed + 31 * i, e.get('up', True)), BASE_DB[e['kind']] + e.get('gain_db', 0.0) + master_db)
        t0 = e['t'] - (e['dur'] if e.get('ends_at_t') else (e['dur'] / 2 if e['kind'] == 'whoosh' else 0.0))
        s = max(0, int(round(t0 * SR)))
        m = min(len(x), n - s)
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
    a = ap.parse_args()
    tl = json.loads(Path(a.timeline).read_text(encoding='utf-8'))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    stems, placed = render(tl, auto_events(tl), a.seed, a.master_db)
    files = []
    for k, st in stems.items():
        if any(p['kind'] == k for p in placed):
            write_wav(out / f'sfx_{k}.wav', st); files.append(f'sfx_{k}.wav')
    (out / 'sfx_events.json').write_text(json.dumps({'sample_rate': SR, 'stems': files, 'events': placed, 'seed': a.seed,
                                                     'credit_required': False, 'about': 'procedural (numpy), no model, no credit line'}, indent=1), encoding='utf-8')
    print(f'{len(placed)} sound(s) on {len(tl["boundaries"])} cut(s) -> {", ".join(files)} in {out}')


if __name__ == '__main__':
    main()
