"""Narration with Kokoro-82M (Apache-2.0) through kokoro-onnx (MIT), on the CPU. Never an online voice.

How it works: kokoro-onnx turns text into phonemes with espeak-ng (bundled by espeakng-loader,
GPL-3.0, run as a tool), then the 82M-parameter Kokoro model turns phonemes plus a 256-number
"voice style" vector into 24 kHz audio. Same text + same voice + same speed = the same audio.

Word timing: exact, from the model itself. Kokoro decides how many audio frames every phoneme gets before it makes
the sound; the published kokoro-v1.0.onnx just does not hand those durations out. load_kokoro() adds that tensor as a
second output of the graph, in memory (the model file is not changed, the audio is the same to the last sample), and
kokoro-onnx then reports when every phoneme is spoken. The phonemes are grouped into words at their spaces and
matched to the words of the text. A model without that tensor falls back to the old estimate (quiet gaps matched to
commas, words sharing each clause by length).

Usage:
  python -I voice.py text "Find the word quokka." out.wav [--voice am_michael] [--speed 1.0]
  python -I voice.py scenes scripts/ep01.scenes.json OUT_DIR [--ids e01-01,e01-02] [--voice am_michael]
      (a scene's own "voice" wins over --voice; tools/script3d.py vo writes the script's narrator there)
      -> OUT_DIR/<scene_id>.wav and OUT_DIR/<scene_id>.timing.json (sentences, each with its words)
      and OUT_DIR/<scene_id>.phonemes.json: every sound with its start and end, one plain list for the lips (tools/mouth.py)
  A scene's vo may be a list of lines [{who, text, voice, speed}] for several voices; each line is levelled to the same
  loudness, measured as in ITU-R BS.1770 (K-weighted, gated), so a breathy voice is not judged by its peaks.
Model files (not in git): $KOKORO_DIR/{kokoro-v1.0.onnx, voices-v1.0.bin}; KOKORO_DIR comes from studio.env
"""
import argparse, json, os, re, sys, time
import numpy as np, soundfile as sf
from scipy.signal import lfilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import P
MODELS = P('KOKORO_DIR')
SR = 24000
GAP_SENTENCE, GAP_LEAD, GAP_TAIL = 0.28, 0.25, 0.45
ONES = 'zero one two three four five six seven eight nine'.split()
MARKS = set(';:,.!?¡¿—…"«»“”()[]-\'')
LINE_LUFS = -20.0                                     # each voice line of a several-voice scene is levelled to this
DURATION_TENSOR = '/encoder/Clip_output_0'            # kokoro-v1.0.onnx: frames per phoneme (rounded, at least 1)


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


def load_kokoro(models=None):
    """Kokoro with phoneme timings. The published v1.0 graph computes every phoneme's frame count but only outputs the
    audio; this adds that tensor as the output kokoro-onnx looks for ("duration"). Nothing else in the graph changes."""
    from kokoro_onnx import Kokoro
    models = models or MODELS
    path, voices = f'{models}/kokoro-v1.0.onnx', f'{models}/voices-v1.0.bin'
    try:
        import onnx, onnxruntime as ort
    except ImportError:                               # without the onnx package the words are estimated as before
        return Kokoro(path, voices)
    m = onnx.load(path)
    names = {o for n in m.graph.node for o in n.output}
    if 'duration' in {o.name for o in m.graph.output} or DURATION_TENSOR not in names:
        return Kokoro(path, voices)
    m.graph.node.append(onnx.helper.make_node('Cast', [DURATION_TENSOR], ['duration'], name='duration_out',
                                              to=onnx.TensorProto.INT64))
    m.graph.output.append(onnx.helper.make_tensor_value_info('duration', onnx.TensorProto.INT64, None))
    sess = ort.InferenceSession(m.SerializeToString(), providers=['CPUExecutionProvider'])
    sess._model_path = path                           # kokoro-onnx checks that the model file exists
    return Kokoro.from_session(sess, voices)


def phoneme_words(spoken):
    """[(phonemes, start, end)] for every word: phonemes between spaces, timed from the first to the last sound
    (the frames given to a comma or full stop are the pause after the word, not the word)."""
    groups, cur = [], []
    for x in list(spoken) + [None]:
        if x is None or x.phoneme == ' ':
            if cur:
                groups.append(cur)
            cur = []
        else:
            cur.append(x)
    out = []
    for g in groups:
        snd = [x for x in g if x.phoneme not in MARKS]
        if snd:
            out.append((''.join(x.phoneme for x in g), snd[0].start, snd[-1].end))
    return out


def words_from_phonemes(k, text, spoken, t0, lang='en-us'):
    """The text's words with the times of their phonemes. A word can be several phoneme words ("750" is "seven hundred
    fifty"), so each word is phonemized alone to count them; if the counts disagree with the sentence, the phoneme
    words are shared out by spoken length instead, still in order and still on the real sound."""
    pw = phoneme_words(spoken)
    ws = text.split()
    if not pw or not ws:
        return []
    counts = []
    for w in ws:
        core = re.sub(r'^[^\w]+|[^\w]+$', '', w)
        counts.append(len(k.tokenizer.phonemize(core, lang).split()) if core else 0)
    if sum(counts) != len(pw):
        wl = [spoken_len(w) for w in ws]
        tot, acc, counts, used = float(sum(wl)), 0.0, [], 0
        for i, l in enumerate(wl):
            acc += l
            n = len(pw) if i == len(wl) - 1 else int(round(acc / tot * len(pw)))
            n = max(used + (1 if used < len(pw) else 0), n) if i < len(wl) - 1 else n
            counts.append(max(0, n - used)); used += counts[-1]
    out, i, last = [], 0, pw[0][1]
    for w, n in zip(ws, counts):
        if n:
            st, en = pw[i][1], pw[i + n - 1][2]
            i += n
        else:
            st = en = last
        last = en
        out.append({'w': w, 'start': round(t0 + st, 3), 'end': round(t0 + en, 3)})
    return out


def k_weight(a, sr):
    """The K filter of ITU-R BS.1770 (a high shelf, then a high pass), for any sample rate."""
    import math
    f0, g, q = 1681.974450955533, 3.999843853973347, 0.7071752369554196
    k = math.tan(math.pi * f0 / sr); vh = 10 ** (g / 20); vb = vh ** 0.4996667741545416
    a0 = 1 + k / q + k * k
    b1 = [(vh + vb * k / q + k * k) / a0, 2 * (k * k - vh) / a0, (vh - vb * k / q + k * k) / a0]
    a1 = [1, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0]
    f0, q = 38.13547087602444, 0.5003270373238773
    k = math.tan(math.pi * f0 / sr)
    a0 = 1 + k / q + k * k
    b2 = [1, -2, 1]
    a2 = [1, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0]
    return lfilter(b2, a2, lfilter(b1, a1, a))


def lufs(a, sr=SR):
    """Integrated loudness (BS.1770-4: 400 ms blocks, 75 % overlap, -70 LUFS and relative -10 LU gates). A line
    shorter than one block is measured whole."""
    y = k_weight(np.asarray(a, np.float64), sr) ** 2
    blk, hop = int(0.4 * sr), int(0.1 * sr)
    if len(y) < blk:
        return -0.691 + 10 * np.log10(max(1e-12, float(y.mean())))
    z = np.array([y[i:i + blk].mean() for i in range(0, len(y) - blk + 1, hop)])
    l = -0.691 + 10 * np.log10(np.maximum(z, 1e-12))
    z = z[l > -70]
    if not len(z):
        return -70.0
    rel = -0.691 + 10 * np.log10(z.mean()) - 10
    z2 = z[-0.691 + 10 * np.log10(z) > rel]
    return float(-0.691 + 10 * np.log10((z2 if len(z2) else z).mean()))


STRESS, LONG = 'ˈˌ', 'ː'


def sounds_of(spoken, t0):
    """Kokoro's timed phonemes as the plain list the lips read: [{sound, start, end}] in IPA, with the stress marks' time
    given to the sound after them and the length mark's to the sound before it; spaces and punctuation are left out (the
    lips close in what no sound covers). Another voice only has to write the same list (batch 74)."""
    out, lead = [], None
    for x in spoken:
        if x is None or x.start is None:
            continue
        p = x.phoneme
        if p in STRESS:
            lead = x.start if lead is None else lead
        elif p == LONG:
            if out:
                out[-1]['end'] = round(t0 + x.end, 3)
        elif p == ' ' or p in MARKS:
            lead = None
        else:
            out.append({'sound': p, 'start': round(t0 + (lead if lead is not None else x.start), 3), 'end': round(t0 + x.end, 3)})
            lead = None
    return out


def write_sounds(path, timing, voice):
    """<scene>.phonemes.json: the sounds of every sentence of a timing, in one list"""
    sounds = [s for sen in timing for s in sen.pop('_sounds', [])]
    json.dump({'alphabet': 'ipa', 'voice': f'kokoro {voice}', 'sounds': sounds}, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    return len(sounds)


def speak(k, text, voice, speed):
    """Return (audio, timing) for one block of narration, sentence by sentence."""
    parts, timing, t = [np.zeros(int(GAP_LEAD * SR), np.float32)], [], GAP_LEAD
    for s in sentences(text):
        if getattr(k, 'has_timings', False):            # exact phoneme times; no pauses added, so the audio is unchanged
            a, sr, spoken = k.create_timed(s, voice, speed, 'en-us', sentence_pause=0.0, clause_pause=0.0)
            words = words_from_phonemes(k, s, spoken, t)
            snd = sounds_of(spoken, t)
        else:
            a, sr = k.create(s, voice=voice, speed=speed, lang='en-us'); words = []; snd = []
        assert sr == SR
        a = a.astype(np.float32)
        words = words or word_times(s, a, t)
        timing.append({'text': s, 'start': round(t, 3), 'end': round(t + len(a) / SR, 3), 'words': words, '_sounds': snd})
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
        a = a * 10 ** ((LINE_LUFS - lufs(a)) / 20)
        for sen in tm:
            sen['start'] = round(sen['start'] - GAP_LEAD + t, 3); sen['end'] = round(sen['end'] - GAP_LEAD + t, 3)
            sen['who'] = ln.get('who', ''); sen['voice'] = ln.get('voice') or voice
            for w in sen['words'] + sen.get('_sounds', []):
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
    t0 = time.time()
    k = load_kokoro()
    print(f'model loaded in {time.time() - t0:.1f}s; word times {"from the model" if k.has_timings else "estimated"}')
    jobs = []
    if a.mode == 'text':
        jobs = [(a.out, a.src, a.voice)]
    else:
        spec = json.load(open(a.src, encoding='utf-8'))
        os.makedirs(a.out, exist_ok=True)
        ids = set((a.ids or a.only or '').split(',')) - {''}
        for sc in spec['scenes']:
            if ids and sc['id'] not in ids:
                continue
            jobs.append((os.path.join(a.out, sc['id'] + '.wav'), sc.get('vo') or sc.get('voice_over'), sc.get('voice') or a.voice))
    total_audio = 0.0; t1 = time.time()
    for path, text, voice in jobs:
        if a.skip_existing and os.path.exists(path) and os.path.exists(path[:-4] + '.timing.json'):
            continue
        wav, timing = speak_lines(k, text, voice, a.speed) if isinstance(text, list) else speak(k, text, voice, a.speed)
        peak = float(np.abs(wav).max()) or 1.0
        sf.write(path, wav * (0.89 / peak), SR)          # leave headroom; loudness is set in the mix
        write_sounds(path[:-4] + '.phonemes.json', timing, voice)
        json.dump({'voice': voice, 'speed': a.speed, 'duration': round(len(wav) / SR, 3),
                   'word_times': 'model' if k.has_timings else 'estimated', 'sentences': timing},
                  open(path[:-4] + '.timing.json', 'w'), indent=1)
        total_audio += len(wav) / SR
        print(f'{os.path.basename(path)}: {len(wav) / SR:.1f}s audio')
    wall = time.time() - t1
    print(f'RESULT {total_audio:.1f}s of speech in {wall:.1f}s = {total_audio / max(wall, 1e-6):.2f}x real time')


if __name__ == '__main__':
    main()
