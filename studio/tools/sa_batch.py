"""Many music cues or sound effects from one Stable Audio 3 Small load (ONNX fp16, CPU). Powered by Stability AI.

Same model, prompts, seeds and post-processing as tools/sa_audio.py (it imports its helpers); the difference is
memory and time: the model loads once for the whole list, and the text encoder runs first for every prompt and is
then released, so the DiT and decoder never share RAM with it. CPU memory arenas are off (lower peak, a little slower).

Usage:
  python -I tools/sa_batch.py jobs.json            # jobs.json: {"mode": "music"|"sfx", "jobs": [{"out", "prompt", "seconds", "seed"}]}
Skips a job whose output already exists, so a killed run resumes. Prints one RESULT line per job.
"""
import gc, json, os, sys, time
import numpy as np, soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sa_audio import MUSIC_DIR, SFX_DIR, SR, rms_db, fade, cut_event   # noqa: E402

spec = json.load(open(sys.argv[1], encoding='utf-8'))
mode = spec['mode']
jobs = [j for j in spec['jobs'] if not os.path.exists(j['out'])]
if not jobs:
    print('RESULT nothing to do'); sys.exit(0)
model_dir = MUSIC_DIR if mode == 'music' else SFX_DIR
sys.path.insert(0, model_dir)
import onnxruntime as ort                       # noqa: E402
from tokenizers import Tokenizer                # noqa: E402
from pipeline import StableAudio3               # noqa: E402  (read before use: numpy + onnxruntime only, no I/O beyond its folder)

so = ort.SessionOptions(); so.enable_cpu_mem_arena = False; so.enable_mem_pattern = False
t0 = time.time()
# 1) text encoder alone: conditioning for every prompt, then free it
sa = StableAudio3.__new__(StableAudio3)
from pathlib import Path
sa.dir = Path(model_dir); sa.cfg = json.loads((sa.dir / 'config.json').read_text()); sa.run_options = None
c = sa.cfg
sa.tok = Tokenizer.from_file(str(sa.dir / 'tokenizer.json'))
sa.tok.enable_truncation(c['max_tokens']); sa.tok.enable_padding(length=c['max_tokens'], pad_id=c['pad_id'], pad_token=c['pad_token'])
mk = lambda name: ort.InferenceSession(str(sa.dir / f'{name}.onnx'), so, providers=['CPUExecutionProvider'],
                                         disabled_optimizers=['SimplifiedLayerNormFusion'])
sa.text = mk('text_encoder')
gen_len = lambda j: min(float(j['seconds']), 118.0) if mode == 'music' else 5.0
conds = []
for j in jobs:
    cross, glob, _ = sa.encode_text([j['prompt']], [gen_len(j)])
    conds.append((cross, glob))
del sa.text; gc.collect()
t1 = time.time()
print(f'text encoded {len(jobs)} prompts in {t1 - t0:.1f}s')
# 2) DiT + decoder
sa.dit = mk('dit'); sa.decoder = mk('decoder')
print(f'dit+decoder loaded in {time.time() - t1:.1f}s')
for j, cond in zip(jobs, conds):
    t2 = time.time()
    audio = sa.generate(j['prompt'], gen_len(j), seed=int(j.get('seed', 11)), conditioning=cond)
    if mode == 'music':
        audio = fade(audio, 0.5, 1.5)
        audio = audio * 10 ** ((-20.0 - rms_db(audio)) / 20)
    else:
        audio = cut_event(audio, float(j['seconds']))
        audio = audio * (0.7 / max(1e-9, float(np.abs(audio).max())))
    peak = float(np.abs(audio).max())
    if peak > 0.95:
        audio *= 0.95 / peak
    os.makedirs(os.path.dirname(j['out']), exist_ok=True)
    sf.write(j['out'], audio, SR)
    print(f'RESULT {mode} {os.path.basename(j["out"])} {len(audio) / SR:.2f}s in {time.time() - t2:.1f}s')
print(f'TOTAL {time.time() - t0:.1f}s')
