"""Read an episode's beats JSON aloud with Kokoro (open-source, runs on CPU).
Writes one narration WAV and a timing JSON (start/end of every sentence)."""
import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
KIT = _os.environ.get('DSA_KIT', _os.path.dirname(_HERE))          # the youtube-dsa folder
WORK = _os.environ.get('DSA_WORK', _os.path.join(KIT, 'work'))     # in-between files
MODELS = _os.environ.get('DSA_MODELS', _os.path.join(KIT, 'models'))  # Kokoro model files
import json, sys, numpy as np, soundfile as sf, time
from kokoro_onnx import Kokoro

beats_path, out_wav, out_json = sys.argv[1:4]
import os; os.makedirs(os.path.dirname(os.path.abspath(out_wav)), exist_ok=True)
voice = sys.argv[4] if len(sys.argv) > 4 else 'af_heart'
models = MODELS
k = Kokoro(f'{models}/kokoro-v1.0.onnx', f'{models}/voices-v1.0.bin')
SR = 24000
GAP_SENT, GAP_PARA, GAP_SEG, GAP_BEAT = 0.30, 0.65, 0.9, 1.4
beats = json.load(open(beats_path))
audio = [np.zeros(int(0.6 * SR), dtype=np.float32)]; t = 0.6
timing = []
t0 = time.time()
for bi, bt in enumerate(beats):
    for si, sg in enumerate(bt['segments']):
        sg_start = t
        for pi, p in enumerate(sg['paras']):
            for xi, s in enumerate(p['sentences']):
                samples, sr = k.create(s['say'], voice=voice, speed=1.0, lang='en-us')
                assert sr == SR
                samples = samples.astype(np.float32)
                timing.append({'beat': bi, 'seg': si, 'para': pi, 'show': s['show'], 'start': round(t, 3), 'end': round(t + len(samples) / SR, 3)})
                audio.append(samples); t += len(samples) / SR
                gap = GAP_SENT if xi < len(p['sentences']) - 1 else GAP_PARA
                audio.append(np.zeros(int(gap * SR), dtype=np.float32)); t += gap
        sg['start'] = round(sg_start, 3); sg['end'] = round(t, 3)
        audio.append(np.zeros(int(GAP_SEG * SR), dtype=np.float32)); t += GAP_SEG
    audio.append(np.zeros(int(GAP_BEAT * SR), dtype=np.float32)); t += GAP_BEAT
    print(f'beat {bi+1}/{len(beats)} done at {t:.0f}s audio, {time.time()-t0:.0f}s wall', flush=True)
wav = np.concatenate(audio)
wav = wav / max(1e-6, np.abs(wav).max()) * 0.89
sf.write(out_wav, wav, SR)
json.dump({'duration': round(t, 3), 'voice': voice, 'sentences': timing, 'beats': beats}, open(out_json, 'w'), indent=1, ensure_ascii=False)
print('DONE', out_wav, round(t, 1), 's')
