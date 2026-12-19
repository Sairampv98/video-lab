"""Narration with Kokoro-82M (Apache-2.0) through kokoro-onnx (MIT), on the CPU. Never an online voice.

How it works: kokoro-onnx turns text into phonemes with espeak-ng (bundled by espeakng-loader,
GPL-3.0, run as a tool), then the 82M-parameter Kokoro model turns phonemes plus a 256-number
"voice style" vector into 24 kHz audio. Same text + same voice + same speed = the same audio.

Word timing (phase 2): Kokoro gives no word times, so they are estimated per sentence. The quiet gaps
inside a sentence's audio (Kokoro pauses at commas) are matched to the commas in the text, and inside
each clause the words share the spoken time by their length. Good to about 0.1 s, enough to land a
visual beat or a sound effect on a word.

Usage:
  python -I voice.py text "Find the word quokka." out.wav [--voice am_michael] [--speed 1.0]
  python -I voice.py scenes scripts/ep01.scenes.json OUT_DIR [--ids e01-01,e01-02] [--voice am_michael]
      -> OUT_DIR/<scene_id>.wav and OUT_DIR/<scene_id>.timing.json (sentences, each with its words)
  A scene's vo may be a list of lines [{who, text, voice, speed}] for several voices; each line is levelled to the same loudness.
Model files (not in git): $KOKORO_DIR/{kokoro-v1.0.onnx, voices-v1.0.bin}; KOKORO_DIR comes from studio.env
"""
import argparse, json, os, re, sys, time
import numpy as np, soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import P
MODELS = P('KOKORO_DIR')
SR = 24000
GAP_SENTENCE, GAP_LEAD, GAP_TAIL = 0.28, 0.25, 0.45
ONES = 'zero one two three four five six seven eight nine'.split()


def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+', text.strip()) if s.strip()]


def spoken_len(word):
    """Rough spoken length of a word in letters; digits are read as words, so weigh them more."""
    w = re.sub(r'[^\w]', '', word)
    if not w:
        return 1
    if w.isdigit():
        return sum(len(ONES[int(c)]) for c in w) * 0.8 + 2
    return len(w) + 1


def speech_runs(a, sr=SR, hop_s=0.01, floor_db=-38.0, min_gap=0.07):
    """Return (speech_start, speech_end, gaps) where gaps are quiet runs inside the speech [(start, end), ...]."""
    hop = int(hop_s * sr)
    n = len(a) // hop
    if n == 0:
        return 0.0, len(a) / sr, []
    rms = np.sqrt(np.mean(a[:n * hop].reshape(n, hop) ** 2, axis=1)) + 1e-9
    loud = rms > rms.max() * 10 ** (floor_db / 20)
    idx = np.nonzero(loud)[0]
    if len(idx) == 0:
        return 0.0, len(a) / sr, []
    s, e = idx[0], idx[-1] + 1
    gaps, run = [], None
    for i in range(s, e):
        if not loud[i]:
            run = i if run is None else run
        elif run is not None:
            if (i - run) * hop_s >= min_gap:
                gaps.append((run * hop_s, i * hop_s))
            run = None
    return s * hop_s, e * hop_s, gaps


def word_times(text, a, t0):
    """Estimate start/end of every word of one sentence whose audio `a` starts at t0 in the scene."""
    s, e, gaps = speech_runs(a)
    clauses = [c.strip() for c in re.split(r'(?<=[,;:])\s+', text) if c.strip()]
    need = len(clauses) - 1
    bounds = []
    if need > 0 and len(gaps) >= need:
        pick = sorted(sorted(gaps, key=lambda g: g[1] - g[0], reverse=True)[:need])
        bounds = pick
    elif need > 0:                                  # not enough pauses found: treat the text as one clause
        clauses = [text]
    spans, cur = [], s
    for g in bounds:
        spans.append((cur, g[0])); cur = g[1]
    spans.append((cur, e))
    out = []
    for clause, (cs, ce) in zip(clauses, spans):
        ws = clause.split()
        wl = [spoken_len(w) for w in ws]
        tot = float(sum(wl)) or 1.0
        acc = 0.0
        for w, l in zip(ws, wl):
            st = cs + (ce - cs) * acc / tot
            acc += l
            out.append({'w': w, 'start': round(t0 + st, 3), 'end': round(t0 + cs + (ce - cs) * acc / tot, 3)})
    return out


def speak(k, text, voice, speed):
    """Return (audio, timing) for one block of narration, sentence by sentence."""
    parts, timing, t = [np.zeros(int(GAP_LEAD * SR), np.float32)], [], GAP_LEAD
    for s in sentences(text):
        a, sr = k.create(s, voice=voice, speed=speed, lang='en-us')
        assert sr == SR
        a = a.astype(np.float32)
        timing.append({'text': s, 'start': round(t, 3), 'end': round(t + len(a) / SR, 3), 'words': word_times(s, a, t)})
        parts += [a, np.zeros(int(GAP_SENTENCE * SR), np.float32)]
        t += len(a) / SR + GAP_SENTENCE
    parts.append(np.zeros(int(GAP_TAIL * SR), np.float32))
    return np.concatenate(parts), timing


def speak_lines(k, lines, voice, speed):
    """A scene told by several voices: lines [{who, text, voice?, speed?}] one after another, each line levelled to the same
    speech loudness so the voices match, 0.34 s apart. Timing sentences carry who said them."""
    parts, timing, t = [np.zeros(int(GAP_LEAD * SR), np.float32)], [], GAP_LEAD
    for i, ln in enumerate(lines):
        a, tm = speak(k, ln['text'], ln.get('voice') or voice, float(ln.get('speed', speed)))
        a = a[int(GAP_LEAD * SR):len(a) - int(GAP_TAIL * SR)]           # speak() pads both ends; keep the speech
        loud = a[np.abs(a) > 0.02 * (np.abs(a).max() or 1)]
        a = a * (0.1 / max(1e-6, float(np.sqrt(np.mean(loud ** 2))) if len(loud) else 1.0))
        for sen in tm:
            sen['start'] = round(sen['start'] - GAP_LEAD + t, 3); sen['end'] = round(sen['end'] - GAP_LEAD + t, 3)
            sen['who'] = ln.get('who', ''); sen['voice'] = ln.get('voice') or voice
            for w in sen['words']:
                w['start'] = round(w['start'] - GAP_LEAD + t, 3); w['end'] = round(w['end'] - GAP_LEAD + t, 3)
        timing += tm
        parts.append(a.astype(np.float32)); t += len(a) / SR
        if i < len(lines) - 1:
            parts.append(np.zeros(int(0.34 * SR), np.float32)); t += 0.34
    parts.append(np.zeros(int(GAP_TAIL * SR), np.float32))
    return np.concatenate(parts), timing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['text', 'scenes'])
    ap.add_argument('src'); ap.add_argument('out')
    ap.add_argument('--voice', default='am_michael'); ap.add_argument('--speed', type=float, default=1.0)
    ap.add_argument('--only', default=None, help='one scene id (old flag)')
    ap.add_argument('--ids', default=None, help='comma-separated scene ids')
    ap.add_argument('--skip-existing', action='store_true')
    a = ap.parse_args()
    from kokoro_onnx import Kokoro
    t0 = time.time()
    k = Kokoro(f'{MODELS}/kokoro-v1.0.onnx', f'{MODELS}/voices-v1.0.bin')
    print(f'model loaded in {time.time() - t0:.1f}s')
    jobs = []
    if a.mode == 'text':
        jobs = [(a.out, a.src)]
    else:
        spec = json.load(open(a.src, encoding='utf-8'))
        os.makedirs(a.out, exist_ok=True)
        ids = set((a.ids or a.only or '').split(',')) - {''}
        for sc in spec['scenes']:
            if ids and sc['id'] not in ids:
                continue
            jobs.append((os.path.join(a.out, sc['id'] + '.wav'), sc.get('vo') or sc.get('voice_over')))
    total_audio = 0.0; t1 = time.time()
    for path, text in jobs:
        if a.skip_existing and os.path.exists(path) and os.path.exists(path[:-4] + '.timing.json'):
            continue
        wav, timing = speak_lines(k, text, a.voice, a.speed) if isinstance(text, list) else speak(k, text, a.voice, a.speed)
        peak = float(np.abs(wav).max()) or 1.0
        sf.write(path, wav * (0.89 / peak), SR)          # leave headroom; loudness is set in the mix
        json.dump({'voice': a.voice, 'speed': a.speed, 'duration': round(len(wav) / SR, 3), 'sentences': timing},
                  open(path[:-4] + '.timing.json', 'w'), indent=1)
        total_audio += len(wav) / SR
        print(f'{os.path.basename(path)}: {len(wav) / SR:.1f}s audio')
    wall = time.time() - t1
    print(f'RESULT {total_audio:.1f}s of speech in {wall:.1f}s = {total_audio / max(wall, 1e-6):.2f}x real time')


if __name__ == '__main__':
    main()
